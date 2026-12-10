// ZPL label types print through the local Zebra Browser Print agent.
// This adds a one-click way to pick the printer visible on this workstation.

const BROWSER_PRINT_BASE_URL = "https://localhost:9101";
const BROWSER_PRINT_SDK_PATHS = ["/browserprint.js", "/BrowserPrint.js"];

frappe.ui.form.on("Label Type", {
	refresh(frm) {
		if (frm.doc.print_format !== "zpl") return;
		frm.add_custom_button(__("Detect Printers"), () => detect_printers(frm));
	},
});

async function detect_printers(frm) {
	try {
		await load_browser_print_sdk();
	} catch (e) {
		show_agent_unreachable();
		return;
	}

	window.BrowserPrint.getLocalDevices(
		(devices) => pick_printer(frm, devices || []),
		() => show_agent_unreachable(),
		"printer"
	);
}

async function load_browser_print_sdk() {
	if (window.BrowserPrint) return;

	for (const path of BROWSER_PRINT_SDK_PATHS) {
		try {
			await new Promise((resolve, reject) => {
				const script = document.createElement("script");
				script.src = BROWSER_PRINT_BASE_URL + path;
				script.async = true;
				script.onload = () => resolve();
				script.onerror = () => {
					script.remove();
					reject(new Error(path));
				};
				document.head.appendChild(script);
			});
			if (window.BrowserPrint) return;
		} catch (e) {
			// Try the next candidate SDK path.
		}
	}

	throw new Error("Zebra Browser Print SDK not available");
}

function pick_printer(frm, devices) {
	if (!devices.length) {
		frappe.msgprint(__("No Zebra printers were found on this computer."));
		return;
	}

	frappe.prompt(
		[
			{
				fieldtype: "Select",
				fieldname: "printer",
				label: __("Printer"),
				options: devices.map((device) => device.name),
				default: devices[0].name,
				reqd: 1,
			},
		],
		({ printer }) => {
			const picked = devices.find((device) => device.name === printer);
			if (!picked) return;
			frm.set_value("printer_name", picked.name);
			frm.set_value("printer_uid", picked.uid || "");
			frappe.show_alert({ message: __("Printer set"), indicator: "green" });
		},
		__("Select Printer")
	);
}

function show_agent_unreachable() {
	frappe.msgprint({
		title: __("Zebra Browser Print not reachable"),
		indicator: "red",
		message: __(
			"Install and start Zebra Browser Print on this computer, then open {0} once to trust its certificate.",
			[BROWSER_PRINT_BASE_URL]
		),
	});
}
