"""
Seed the example Label Types and Barcode Rules exactly once per site.
"""

import json

import frappe

LABEL_TYPES_FILE = "data/label_types.json"
BARCODE_RULES_FILE = "data/barcode_rules.json"


def _load_documents(seed_file: str) -> list[dict]:
	path = frappe.get_app_path("label_maker", seed_file)
	with open(path, encoding="utf-8") as f:
		return json.load(f)


def _seed_doctype(doctype: str, seed_file: str) -> list[str]:
	created = []

	for document in _load_documents(seed_file):
		name = document.get("name")
		if not name or frappe.db.exists(doctype, name):
			continue

		doc = frappe.get_doc({**document, "doctype": doctype})
		doc.insert(ignore_permissions=True)
		created.append(name)

	return created


def seed_label_types() -> list[str]:
	return _seed_doctype("Label Type", LABEL_TYPES_FILE)


def seed_barcode_rules() -> list[str]:
	return _seed_doctype("Barcode Rule", BARCODE_RULES_FILE)


def after_install() -> None:
	seed_label_types()
	seed_barcode_rules()
