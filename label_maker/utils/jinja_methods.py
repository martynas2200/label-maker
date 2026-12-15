"""
Jinja globals contributed by Label Maker.
Resolve the optional app lazily, at call time, against the current site.
"""

import frappe


# Optional app integration: raso_sync
def get_item_promotions(item_code: str) -> list[dict]:
	"""Return raso_sync's promotion rows for one item (label templates)."""
	if "raso_sync" not in frappe.get_active_apps():
		return []

	try:
		from raso_sync.api.promotions import promotions_for_items
	except ImportError:
		return []

	return promotions_for_items([item_code], throw_on_denied=False, ignore_permissions=True).get(
		item_code, []
	)
