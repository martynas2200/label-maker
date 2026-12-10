"""
Jinja filters available to every Label Maker template.

Registered globally through the ``jinja`` hook in ``hooks.py`` so the same
filters work during Label Type validation, label rendering and any other
``get_jenv()``-based rendering path.
"""

import re
from typing import Any

_BOLD_PATTERN = re.compile(r'(„[^“]+“|"[^"]+"|[A-ZŽĄČĘĖĮŠŲŪ]{3,})')


def bold(text: Any) -> str:
	"""Wrap quoted strings and 3+-char uppercase words in <b> tags.

	Usage in a Label Type template::

	        {{item.item_name | bold}}
	"""
	if text is None:
		return ""
	return _BOLD_PATTERN.sub(r"<b>\1</b>", str(text))


def uppercase_bold(text: Any) -> str:
	"""Alias of :func:`bold`, kept for template readability."""
	return bold(text)
