"""
Totally unnecessary functionality to serve the app logo for the language of the current request.

Logos prefer, in this order:

- `logo_<lang>.svg` if the file exists
- `logo_no_text.svg` + injected text
- `logo.svg`
"""

import os
import re
import unicodedata
from xml.sax.saxutils import escape

import frappe
from frappe import _

BLANK_LOGO = "logo_no_text.svg"
DEFAULT_LOGO = "logo.svg"

TEXT_CENTER_X = 404.5
TEXT_BASELINE_Y = 500
TEXT_MAX_WIDTH = 400
TEXT_MAX_FONT_SIZE = 133.333
MONO_ADVANCE = 0.6
TEXT_FONT_FAMILY = "'SF Mono', 'SF NS Mono', Menlo, Consolas, 'DejaVu Sans Mono', monospace"
TEXT_FILL = "#000000"
TITLE_SOURCE = "Labels"

LANG_PATTERN = re.compile(r"[a-z]{2,3}")


def _lang() -> str:
	lang = (frappe.local.lang or "").replace("_", "-").split("-")[0].lower()
	return lang if LANG_PATTERN.fullmatch(lang) else "en"


def _public_file(filename: str) -> bytes | None:
	path = frappe.get_app_path("label_maker", "public", filename)
	if not os.path.exists(path):
		return None

	with open(path, "rb") as f:
		return f.read()


def _advance(word: str) -> float:
	"""Width of `word` in ems: one em per full-width glyph, `MONO_ADVANCE` for the rest."""
	return sum(1.0 if unicodedata.east_asian_width(ch) in ("W", "F") else MONO_ADVANCE for ch in word)


def _compose(word: str) -> bytes | None:
	"""Draw `word` into the empty text slot of `logo_no_text.svg`."""
	blank = _public_file(BLANK_LOGO)
	if blank is None:
		return None

	advance = _advance(word)
	size = min(TEXT_MAX_FONT_SIZE, TEXT_MAX_WIDTH / advance)
	text = (
		f'<text x="{TEXT_CENTER_X}" y="{TEXT_BASELINE_Y}" text-anchor="middle"'
		f' font-family="{TEXT_FONT_FAMILY}" font-weight="600" font-size="{size:.2f}"'
		f' fill="{TEXT_FILL}" textLength="{size * advance:.2f}">'
		f"{escape(word)}</text>"
	)

	return blank.decode().replace("</svg>", f"{text}\n</svg>").encode()


def _logo() -> tuple[str, bytes]:
	lang = _lang()

	if content := _public_file(f"logo_{lang}.svg"):
		return f"logo_{lang}.svg", content

	title = _("Labels").strip()
	if title and title != TITLE_SOURCE and (content := _compose(title.upper())):
		return f"logo_{lang}.svg", content

	return DEFAULT_LOGO, _public_file(DEFAULT_LOGO) or b""


@frappe.whitelist(allow_guest=True, methods=["GET"])
def app_logo():
	"""Return the app logo as `image/svg+xml`, in the request's language."""
	filename, content = _logo()

	frappe.local.response.update(
		{
			# `download` maps to `frappe.utils.response.as_raw`, which streams `filecontent`
			# with the `content_type` below instead of JSON-encoding it.
			"type": "download",
			"filename": filename,
			"content_type": "image/svg+xml",
			"display_content_as": "inline",
			"filecontent": content,
		}
	)
