// Copyright (c) 2026, Martynas Miliauskas and contributors
// For license information, please see license.txt

frappe.listview_settings["Stock Check Log"] = {
	onload(listview) {
		if (!frappe.user.has_role(["Stock Manager", "System Manager"])) {
			return;
		}

		listview.page.add_inner_button(__("Create Stock Reconciliation"), () => {
			const selected = listview.get_checked_items() || [];
			if (!selected.length) {
				frappe.msgprint(__("Select the Stock Check Log rows you want to reconcile."));
				return;
			}

			frappe.confirm(
				__(
					"Create a draft Stock Reconciliation for {0} selected row(s)? Only the newest check per item is used.",
					[selected.length]
				),
				() => {
					frappe.call({
						method: "label_maker.api.stocktake.create_stock_reconciliation",
						args: { log_names: selected.map((row) => row.name) },
						freeze: true,
						freeze_message: __("Creating Stock Reconciliation…"),
						callback: ({ message }) => {
							if (message) {
								show_reconciliation_result(message);
							}
						},
					});
				}
			);
		});
	},
};

function show_reconciliation_result(result) {
	const escape = (value) => frappe.utils.escape_html(String(value ?? ""));
	let message = `<p>${__("Created draft {0} with {1} item(s).", [
		`<b>${escape(result.name)}</b>`,
		result.items,
	])}</p>`;

	if (result.skipped && result.skipped.length) {
		const rows = result.skipped
			.map(
				(entry) =>
					`<li>${escape(entry.item_code || entry.log)} — ${escape(entry.reason)}</li>`
			)
			.join("");
		message += `<p class="mt-3">${__("Skipped rows:")}</p><ul>${rows}</ul>`;
	}

	frappe.msgprint({
		title: __("Stock Reconciliation"),
		indicator: "green",
		message,
	});
	frappe.set_route("Form", "Stock Reconciliation", result.name);
}
