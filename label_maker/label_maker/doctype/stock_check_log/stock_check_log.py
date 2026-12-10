import frappe
from frappe import _
from frappe.model.document import Document


class StockCheckLog(Document):
	"""Records a single stock-taking check for an item."""

	def before_save(self):
		if not self.is_new():
			frappe.throw(
				_("Stock Check Log entries are immutable."),
				title=_("Not Allowed"),
			)

	def on_trash(self):
		frappe.throw(
			_("Stock Check Log entries are immutable."),
			title=_("Not Allowed"),
		)
