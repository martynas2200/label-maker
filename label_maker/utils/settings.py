from typing import Any

import frappe

SETTINGS_DOCTYPE = "Label Maker Settings"


class LabelMakerSettings:
	@staticmethod
	def get() -> Any:
		"""Return the cached settings document, or an empty mapping if missing."""
		try:
			return frappe.get_cached_doc(SETTINGS_DOCTYPE)
		except frappe.DoesNotExistError:
			return frappe._dict()

	@staticmethod
	def default_warehouse() -> str | None:
		"""Warehouse used for stock level lookups, if configured."""
		return LabelMakerSettings.get().get("default_warehouse")

	@staticmethod
	def selling_price_list() -> str | None:
		"""Price List used for selling price lookups, if configured."""
		return LabelMakerSettings.get().get("selling_price_list")

	@staticmethod
	def bin_filters(item_code: str) -> dict[str, Any]:
		"""Return ``Bin`` filters scoped to the configured warehouse when set."""
		filters: dict[str, Any] = {"item_code": item_code}
		warehouse = LabelMakerSettings.default_warehouse()
		if warehouse:
			filters["warehouse"] = warehouse
		return filters

	@staticmethod
	def day_number() -> int:
		"""Days back a stock check still counts as the item's last check."""
		value = LabelMakerSettings.get().get("day_number")
		try:
			return int(value) if value not in (None, "") else 14
		except (TypeError, ValueError):
			return 14
