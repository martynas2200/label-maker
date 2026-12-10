# Label Maker App for Frappe/ERPNext

<!-- add logo -->
<p align="center">
  <img src="./label_maker/public/logo.svg" alt="Label Maker Logo" width="200" style="width:200px; height:auto;" />
</p>

A specialized Frappe/ERPNext application designed for efficient label generation and printing in retail environments.

Built as a custom solution for small grocery stores, this app streamlines the process of creating and printing product labels with support for barcodes, pricing information, and audio feedback.

## Features

**Label design**
- Fully template-driven labels: every **Label Type** stores its own Jinja2 HTML/CSS, dimensions, margins and column count - no more hardcoded label layouts
- Template helpers out of the box: Code 128 (`code128_svg`, automatic Code C compaction), Data Matrix (`datamatrix_svg`) and a `|bold` text filter
- Every item field is available in templates as `item.*` (including custom fields), so any field can be printed without extra mapping configuration
- Per-label-type **options** defined in Label Maker Settings (for example could be *Add package fee*, *Add manufacturer*): rendered as checkboxes in the print dialog and exposed to templates as `option_1`, `option_2`, … or `options['Name']`
- Local Code 128 and Data Matrix generation — no external barcode services
- Configurable label sizes and multi-column sheets (ships with a Dymo Medium examples)

**Printing**
- HTML label types open in a print popup (`window.print()`); run the browser in kiosk mode (`--kiosk-printing`) for silent output
- ZPL label types print silently through **Zebra Browser Print** — the local agent on `https://localhost:9101` — with no dialog and no certificate signing. Each workstation installs the agent, trusts `https://localhost:9101` once and allows the site origin
- Selling prices resolved from **Item Price** (`Selling = 1`), with `Item.standard_rate` as fallback
- Per-unit price, deposit ("tara") lines and barcode PLU lines configurable per template

**Retail workflow**
- Weighted-item modal with label-type selector, scale integration, expiry date, live total.
- Barcode scanner support via WebSocket, with configurable **Barcode Rules** for packaged and variable-weight barcodes
- Google Text-to-Speech announcements for scanned prices
- Stock taking mode with Stock Check Log history, plus stock level and reorder-level editing
- Item details, recently scanned and recently modified views tuned for a counter workflow


## Possible Improvements
- **Printer Profiles**: Multiple printer configurations with per-printer label type mapping. QZ is a good candidate for this, but it requires a signed certificate, and has heavy dependencies. Current workaround is still using silent printing flag for the browser, and simply using multiple workstations with different printers using HTML label types.

## Printer setup (ZPL label types)
1. Install and start **Zebra Browser Print** on the workstation that prints labels.
2. Open `https://localhost:9101` once in the browser and accept the self-signed certificate.
3. In the Label Type form, click **Detect Printers** (ZPL format only) and pick the printer. This stores `printer_name` and `printer_uid` on the Label Type.
4. If the printer is on another machine, set its name/UID manually; the name is matched first, the UID is the fallback.

### Testing without a printer
Run `node scripts/dev/browserprint-stub.mjs` from `apps/label_maker` — it serves a fake agent on `http://localhost:9101` with one "Dev Zebra ZD220-203dpi ZPL" device and writes every received ZPL payload to `dev-zpl.log`. In the app console set `localStorage.zebraPrintBaseUrl = "http://localhost:9101"`, point a `zpl` Label Type at that printer name, and print. Remove the override with `localStorage.removeItem("zebraPrintBaseUrl")`.
