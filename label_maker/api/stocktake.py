"""Stock take API: save checks and build draft Stock Reconciliations."""

from datetime import datetime
from typing import Any

import frappe
from frappe import _
from frappe.utils import add_to_date, cint, flt, getdate, now, nowdate, nowtime

from label_maker.utils.settings import LabelMakerSettings


@frappe.whitelist()
def save_stock_check(
	item_code: str,
	actual_qty: float,
	barcode: str | None = None,
	system_qty: float | None = None,
) -> dict[str, Any]:
	"""Save a stock check for an item and return the created log entry."""
	frappe.only_for("Label Maker User", message=True)

	if actual_qty is None:
		frappe.throw(_("Actual quantity is required"))

	if actual_qty < 0:
		frappe.throw(_("Actual quantity cannot be negative"))

	if system_qty is None:
		try:
			bin_entry = frappe.get_value(
				"Bin",
				filters=LabelMakerSettings.bin_filters(item_code),
				fieldname="actual_qty",
			)
			system_qty = bin_entry if bin_entry is not None else 0
		except Exception:
			system_qty = 0

	difference = float(actual_qty) - float(system_qty)

	try:
		doc = frappe.get_doc(
			{
				"doctype": "Stock Check Log",
				"item_code": item_code,
				"barcode": barcode or "",
				"system_qty": float(system_qty),
				"actual_qty": float(actual_qty),
				"difference": difference,
				"checked_by": frappe.session.user,
				"checked_at": now(),
			}
		)
		doc.insert(ignore_permissions=True)
		# For receipt printer bridge
		if difference != 0 and frappe.request.cookies.get("no-receipts") is None:
			frappe.publish_realtime(event="stock_take", room="website", message=doc)
		return doc.as_dict()
	except Exception as e:
		frappe.log_error(f"Failed to save stock check for {item_code}: {e!s}")
		frappe.throw(_("Failed to save stock check: {0}").format(str(e)))


@frappe.whitelist()
def get_last_check(item_code: str) -> dict[str, Any] | None:
	"""Return the newest check for an item within the lookback window, or None."""
	frappe.only_for("Label Maker User", message=True)

	if not item_code:
		return None

	try:
		cutoff = add_to_date(now(), days=-LabelMakerSettings.day_number())
		checks = frappe.get_all(
			"Stock Check Log",
			filters={
				"item_code": item_code,
				"checked_at": (">", cutoff),
			},
			fields=["*"],
			order_by="checked_at desc",
			limit_page_length=1,
		)
		return checks[0] if checks else None
	except Exception as e:
		frappe.log_error(f"Failed to fetch last check for {item_code}: {e!s}")
		return None


@frappe.whitelist()
def get_last_checks(item_codes: list[str]) -> dict[str, dict[str, Any]]:
	"""Return the newest check per item code."""
	frappe.only_for("Label Maker User", message=True)

	if not item_codes:
		return {}

	try:
		result = {}
		for code in item_codes:
			result[code] = get_last_check(code)
		return result
	except Exception as e:
		frappe.log_error(f"Failed to fetch last checks: {e!s}")
		return {}


@frappe.whitelist()
def get_recent_checks(limit: int = 50) -> list[dict[str, Any]]:
	"""Return the most recent checks across all items."""
	frappe.only_for("Label Maker User", message=True)

	try:
		return frappe.get_all(
			"Stock Check Log",
			fields=["*"],
			order_by="checked_at desc",
			limit_page_length=limit,
		)
	except Exception as e:
		frappe.log_error(f"Failed to fetch recent checks: {e!s}")
		return []


def _parse_log_names(log_names: str | list[str] | None) -> list[str]:
	"""Normalise a JSON string or list of log names into a unique list."""
	if not log_names:
		return []
	if isinstance(log_names, str):
		try:
			log_names = frappe.parse_json(log_names)
		except (TypeError, ValueError):
			log_names = [log_names]
	if not isinstance(log_names, list | tuple):
		log_names = [log_names]
	return list(dict.fromkeys(name for name in log_names if name))


def _skip_reason(log: dict[str, Any], reason: str) -> dict[str, str]:
	return {
		"log": log.get("name") or "",
		"item_code": log.get("item_code") or "",
		"reason": reason,
	}


@frappe.whitelist()
def create_stock_reconciliation(
	log_names: str | list[str],
	warehouse: str | None = None,
	posting_date: str | None = None,
) -> dict[str, Any]:
	"""Create a draft Stock Reconciliation from log rows: qty = current Bin qty + difference."""
	frappe.only_for(("Stock Manager", "System Manager"), message=True)

	names = _parse_log_names(log_names)
	if not names:
		frappe.throw(_("Select at least one Stock Check Log row."))

	warehouse = warehouse or LabelMakerSettings.default_warehouse()
	if not warehouse:
		frappe.throw(_("Set a Default Warehouse in Label Maker Settings before generating a reconciliation."))

	warehouse_details = frappe.db.get_value("Warehouse", warehouse, ["company", "is_group"], as_dict=True)
	if not warehouse_details:
		frappe.throw(_("Warehouse {0} does not exist.").format(warehouse))
	if warehouse_details.is_group:
		frappe.throw(_("Warehouse {0} is a group warehouse.").format(warehouse))
	company = warehouse_details.company

	logs = frappe.get_all(
		"Stock Check Log",
		filters={"name": ("in", names)},
		fields=["name", "item_code", "difference", "checked_at"],
	)
	skipped: list[dict[str, str]] = [
		{
			"log": name,
			"item_code": "",
			"reason": _("Stock Check Log row not found"),
		}
		for name in sorted(set(names) - {log["name"] for log in logs})
	]

	# Newest check per item wins; older checks would apply the same correction twice.
	latest: dict[str, dict[str, Any]] = {}
	for log in sorted(logs, key=lambda row: row["checked_at"] or datetime.min, reverse=True):
		if log["item_code"] in latest:
			skipped.append(_skip_reason(log, _("Older check for the same item was ignored")))
			continue
		latest[log["item_code"]] = log

	rows: list[dict[str, Any]] = []
	included_logs: list[str] = []
	for log in latest.values():
		if not flt(log["difference"]):
			skipped.append(_skip_reason(log, _("Recorded difference is zero")))
			continue

		item = frappe.get_cached_value(
			"Item",
			log["item_code"],
			[
				"item_name",
				"stock_uom",
				"is_stock_item",
				"disabled",
				"end_of_life",
				"has_batch_no",
				"has_serial_no",
			],
			as_dict=True,
		)
		if not item:
			skipped.append(_skip_reason(log, _("Item no longer exists")))
			continue
		if not item.is_stock_item:
			skipped.append(_skip_reason(log, _("Item is not a stock item")))
			continue
		if item.disabled:
			skipped.append(_skip_reason(log, _("Item is disabled")))
			continue
		if item.has_batch_no or item.has_serial_no:
			skipped.append(_skip_reason(log, _("Serial/batch items must be reconciled manually")))
			continue
		if (
			item.end_of_life
			and str(item.end_of_life) != "0000-00-00"
			and getdate(item.end_of_life) <= getdate()
		):
			skipped.append(_skip_reason(log, _("Item has reached its end of life")))
			continue

		bin_details = frappe.db.get_value(
			"Bin",
			{"item_code": log["item_code"], "warehouse": warehouse},
			["actual_qty", "valuation_rate"],
			as_dict=True,
		)
		current_qty = flt((bin_details or {}).get("actual_qty"))
		target_qty = current_qty + flt(log["difference"])

		if target_qty < 0:
			skipped.append(
				_skip_reason(
					log,
					_("Target quantity would be negative ({0} + {1})").format(
						current_qty, flt(log["difference"])
					),
				)
			)
			continue

		must_be_whole = frappe.get_cached_value("UOM", item.stock_uom, "must_be_whole_number")
		if must_be_whole and cint(target_qty) != target_qty:
			skipped.append(
				_skip_reason(
					log,
					_("Target quantity {0} is not a whole number for UOM {1}").format(
						target_qty, item.stock_uom
					),
				)
			)
			continue

		rows.append(
			{
				"item_code": log["item_code"],
				"item_name": item.item_name,
				"warehouse": warehouse,
				"stock_uom": item.stock_uom,
				"qty": target_qty,
				"valuation_rate": flt((bin_details or {}).get("valuation_rate")),
			}
		)
		included_logs.append(log["name"])

	if not rows:
		details = "<br>".join(
			_("{0}: {1}").format(entry["item_code"] or entry["log"], entry["reason"]) for entry in skipped
		)
		frappe.throw(_("Nothing to reconcile.") + "<br>" + details)

	doc = frappe.new_doc("Stock Reconciliation")
	doc.company = company
	doc.purpose = "Stock Reconciliation"
	doc.posting_date = posting_date or nowdate()
	doc.posting_time = nowtime()
	doc.set_posting_time = 1
	doc.expense_account = frappe.db.get_value("Company", company, "stock_adjustment_account")

	for row in rows:
		doc.append("items", row)

	doc.insert(ignore_permissions=True)
	doc.add_comment(
		"Info",
		text=_("Generated from Stock Check Log: {0}").format(", ".join(included_logs)),
	)

	return {
		"name": doc.name,
		"company": company,
		"warehouse": warehouse,
		"items": len(rows),
		"skipped": skipped,
	}
