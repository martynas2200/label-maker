"""
Jinja globals contributed by Label Maker.
Resolve the optional app lazily, at call time, against the current site.
"""

import frappe


# Optional app integration: raso_sync
def get_item_overview(item_code: str) -> dict | None:
	"""
	Return raso_sync's active promotions.
	"""
	if "raso_sync" not in frappe.get_active_apps():
		return None

	try:
		from raso_sync.api.promotions import get_item_overview as _get_item_overview
	except ImportError:
		return None

	return _get_item_overview(item_code)
