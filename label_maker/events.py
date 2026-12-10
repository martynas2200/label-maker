import frappe

from label_maker.utils.settings import LabelMakerSettings


def mark_doctype_for_sync(doc, method):
	"""
	Sends a message to update list of changed prices.
	"""

	if doc.doctype == "Item Price" and not doc.get("selling"):
		return

	if method == "on_update" and not doc.has_value_changed("price_list_rate"):
		return

	item_code = doc.get("item_code")
	item = (
		frappe.db.get_value(
			"Item",
			item_code,
			["item_name", "stock_uom", "disabled"],
			as_dict=True,
		)
		or {}
	)
	bin_filters = LabelMakerSettings.bin_filters(item_code)
	stock_qty = frappe.db.get_value("Bin", bin_filters, "actual_qty") or 0

	frappe.publish_realtime(
		"label_maker:item_price_changed",
		{
			"doctype": doc.doctype,
			"name": doc.name,
			"method": method,
			"item_code": item_code,
			"item_name": item.get("item_name"),
			"standard_rate": float(doc.get("price_list_rate") or 0),
			"uom": doc.get("uom") or item.get("stock_uom"),
			"stock_uom": item.get("stock_uom"),
			"stock_qty": stock_qty,
			"disabled": bool(item.get("disabled")),
		},
		room="all",
	)
