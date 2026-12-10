"""
Label rendering API for Label Maker application.

Renders Jinja2 templates defined in the Label Type doctype and returns
either an HTML string (for browser-based printing) or a ZPL string
(for raw printing to thermal label printers).
"""

import re
from typing import Any

import frappe
from frappe import _
from frappe.utils import cstr
from frappe.utils.jinja import get_jenv

from label_maker.api.items import get_item_selling_price
from label_maker.utils.code128 import make_code128_svg
from label_maker.utils.datamatrix import make_datamatrix_svg


@frappe.whitelist()
def get_label_types() -> list[dict[str, Any]]:
	"""
	Returns all Label Type documents as plain dicts.

	Returns:
		list of dicts with all Label Type fields
	"""
	frappe.only_for("Label Maker User", message=True)

	try:
		docs = frappe.get_all(
			"Label Type",
			fields=[
				"name",
				"description",
				"print_format",
				"weighted",
				"columns",
				"width",
				"height",
				"margin_top",
				"margin_left",
				"template",
				"css",
				"zpl_template",
				"printer_name",
				"printer_uid",
			],
			order_by="name asc",
		)
		return docs
	except Exception as e:
		frappe.log_error(f"Failed to fetch label types: {e!s}")
		return []


@frappe.whitelist(allow_guest=False)
def render_label(item_data: dict, label_type_name: str, extra_context: dict | None = None) -> dict[str, Any]:
	"""
	Renders a single label using the Jinja2 template defined in a Label Type.

	Args:
		item_data:       Dict with item fields (same shape as _fetch_item_details).
		label_type_name: Name of the Label Type document to use.
		extra_context:   Optional dict merged into the Jinja context

	Returns:
		{ "format": "html", "html": "<div class='label'>…</div>", "css": "…" }
		{ "format": "zpl", "zpl": "^XA…^XZ" }
		Dict described above, or raises frappe.ValidationError on template error.
	"""
	frappe.only_for("Label Maker User", message=True)

	lt = frappe.get_doc("Label Type", label_type_name)

	context = _build_context(item_data, lt, extra_context or {})

	if lt.print_format == "zpl":
		return _render_zpl(lt, context)
	else:
		return _render_html(lt, context)


@frappe.whitelist(allow_guest=False)
def render_labels_batch(
	items_data: list[dict],
	label_type_name: str,
	extra_contexts: list[dict] | None = None,
) -> list[dict[str, Any]]:
	"""
	Renders multiple labels in one request.

	Args:
		items_data:      List of item dicts.
		label_type_name: Label Type name.
		extra_contexts:  Optional list of per-item extra context dicts (same
		                 length as items_data, or omitted).

	Returns:
		List of render results in the same order as items_data.
	"""
	frappe.only_for("Label Maker User", message=True)

	lt = frappe.get_doc("Label Type", label_type_name)
	results = []

	for idx, item_data in enumerate(items_data):
		extra = (extra_contexts[idx] if extra_contexts and idx < len(extra_contexts) else {}) or {}
		context = _build_context(item_data, lt, extra)
		if lt.print_format == "zpl":
			results.append(_render_zpl(lt, context))
		else:
			results.append(_render_html(lt, context))

	return results


def _build_context(item_data: dict, label_type: Any, extra: dict) -> dict:
	"""Assembles the Jinja2 template context from item data and label type."""
	stock_uom = cstr(item_data.get("stock_uom")).strip()
	label_uom = cstr(item_data.get("uom")).strip() or stock_uom
	barcode, barcode_uom = _select_barcode(item_data.get("barcodes") or [], label_uom)
	selling_rate = get_item_selling_price(cstr(item_data.get("item_code")), uom=barcode_uom)
	price: str = "" if selling_rate is None else f"{selling_rate:.2f}"
	price_per_unit = _compute_price_per_unit(item_data.get("item_name", ""), selling_rate)

	context = {
		"item": item_data,
		"barcode": barcode,
		"barcode_uom": barcode_uom,
		"barcode_svg": make_code128_svg(barcode),
		"code128_svg": make_code128_svg,
		"datamatrix_svg": _make_datamatrix_svg,
		"price": price,
		"selling_rate": selling_rate,
		"price_per_unit": price_per_unit,
		"stock_uom": stock_uom,
		"uom": label_uom,
		"label_type": {
			"name": label_type.name,
			"width": label_type.width,
			"height": label_type.height,
			"margin_top": label_type.margin_top,
			"margin_left": label_type.margin_left,
			"columns": label_type.columns,
			"weighted": label_type.weighted,
			"print_format": label_type.print_format,
		},
		**extra,
	}
	# Per-label-type option names come from settings; their values come from the print form
	context.update(_get_label_options(getattr(label_type, "name", ""), extra))
	return context


def _get_label_options(label_type_name: str, extra: dict) -> dict[str, Any]:
	"""Return the label type's named options with values from the print form.

	Label Options in Label Maker Settings defines the available option names for
	each label type. The modal sends their state as::
	    extra = {"options": {"Add package fee": True, "Add manufacturer": False}}
	"""
	if not label_type_name:
		return {}

	supplied = extra.get("options") or {}
	if not isinstance(supplied, dict):
		return {}

	try:
		settings = frappe.get_cached_doc("Label Maker Settings")
	except Exception:
		return {}

	context: dict[str, Any] = {}
	by_name: dict[str, bool] = {}
	index = 0
	for row in settings.get("label_options") or []:
		if row.get("label_type") != label_type_name:
			continue
		name = cstr(row.get("option_name")).strip()
		if not name:
			continue

		index += 1
		value = bool(supplied.get(name))
		context[f"option_{index}"] = value
		by_name[name] = value

	context["options"] = by_name
	return context


def _make_datamatrix_svg(payload: str) -> str:
	"""Render a Data Matrix SVG for *payload*; never break printing on failure."""
	if not payload:
		return ""
	try:
		return make_datamatrix_svg(payload)
	except Exception as e:
		frappe.log_error(f"Data Matrix render failed: {e!s}")
		return ""


def _select_barcode(barcodes: list, label_uom: str) -> tuple[str, str]:
	"""Return ``(barcode, uom)`` for the barcode this label may print."""
	wanted = cstr(label_uom).strip()

	for entry in barcodes:
		if not isinstance(entry, dict):
			continue

		code = cstr(entry.get("barcode")).strip()
		if not code:
			continue

		uom = cstr(entry.get("uom")).strip() or wanted
		if uom == wanted:
			return code, uom

	return "", wanted


def _render_html(label_type: Any, context: dict) -> dict:
	"""Renders HTML template + CSS and returns a dict with 'format', 'html', 'css'."""
	template_src = label_type.template or ""
	css_src = label_type.css or ""

	rendered_html = _jinja_render(template_src, context, label_type.name) if template_src else ""
	rendered_css = _jinja_render(css_src, context, label_type.name) if css_src else ""

	# Auto-generate dimension CSS so the label is always sized correctly
	dimension_css = (
		f".label {{ width: {label_type.width}mm; height: {label_type.height}mm; "
		f"margin-top: {label_type.margin_top}mm; margin-left: {label_type.margin_left}mm; "
		f"box-sizing: border-box; overflow: hidden; }}"
	)

	return {
		"format": "html",
		"html": rendered_html,
		"css": dimension_css + "\n" + rendered_css,
	}


def _render_zpl(label_type: Any, context: dict) -> dict:
	"""Renders ZPL template and returns a dict with 'format', 'zpl'."""
	template_src = label_type.zpl_template or ""
	rendered_zpl = _jinja_render(template_src, context, label_type.name) if template_src else ""

	return {
		"format": "zpl",
		"zpl": rendered_zpl,
	}


def _jinja_render(template_src: str, context: dict, label_type_name: str) -> str:
	"""
	Renders a Jinja2 template string with the given context using Frappe's
	Jinja environment (which includes all standard Frappe filters and globals).

	Raises frappe.ValidationError with a human-readable message on error.
	"""
	try:
		env = get_jenv()
		tmpl = env.from_string(template_src)
		return tmpl.render(**context)
	except Exception as e:
		frappe.log_error(f"Jinja render error in Label Type '{label_type_name}': {e!s}")
		frappe.throw(
			_("Template render error in Label Type '{0}': {1}").format(label_type_name, str(e)),
			frappe.ValidationError,
		)


def _compute_price_per_unit(item_name: str, price: float | None) -> str | None:
	"""
	Extracts a unit quantity from the item name and computes a normalised
	price-per-unit string.  Returns None if the name does not contain a
	recognisable quantity or if the per-unit price equals the item price.
	"""
	if price is None:
		return None

	pattern = re.compile(
		r"(?:,?\s*)?(?:(\d+)\s*x\s*)?(\d+(?:\.\d+)?(?:,\d+)?)[\s]*(k?g|m?l|vnt|pak|rul)\b",
		re.IGNORECASE,
	)
	match = pattern.search(item_name)
	if not match:
		return None

	# Reject ambiguous names with two quantity-like matches
	remainder = item_name.replace(match.group(0), "", 1)
	if pattern.search(remainder):
		return None

	multiplier = int(match.group(1)) if match.group(1) else 1
	amount = float(match.group(2).replace(",", ".")) * multiplier
	unit = match.group(3).lower()

	if unit in ("g", "ml"):
		per_unit = price / (amount / 1000)
		suffix = " €/l" if unit == "ml" else " €/kg"
	else:
		per_unit = price / amount
		suffix = f" €/{unit}"

	formatted = f"{per_unit:.2f}{suffix}"

	# Skip if it's trivially the same as the stated price
	if abs(per_unit - price) < 0.005:
		return None

	return formatted
