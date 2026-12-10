"""Regression tests for the pure-Python Code 128 encoder.

The expected symbol values were verified against the legacy div-based
generator previously shipped in ``src/helpers/barcodeGenerator.ts``.
"""

import hashlib
import re
import unittest

from label_maker.utils.code128 import get_code128_values, make_code128_svg


class TestCode128(unittest.TestCase):
	def test_ean13_uses_code_c(self):
		# Start C, digit pairs, then Code B for the odd trailing digit
		self.assertEqual(
			get_code128_values("8410036002015"),
			[105, 84, 10, 3, 60, 2, 1, 100, 21],
		)

	def test_text_uses_code_b(self):
		self.assertEqual(get_code128_values("AB"), [104, 33, 34])

	def test_svg_emits_one_rect_per_bar_run(self):
		svg = make_code128_svg("8410036002015")
		self.assertEqual(len(re.findall(r"<rect", svg)), 34)
		# 111 modules + checksum + stop = 123 modules of 11 bits
		self.assertIn('viewBox="0 0 123 50"', svg)
		self.assertEqual(
			hashlib.sha256(svg.encode()).hexdigest(),
			"64d593ba12f12c7a2ca455b640818b6dcdc892c294acbabdc4b0faa85361bd28",
		)

	def test_geometry_arguments(self):
		svg = make_code128_svg("8410036002015", height=15, module_width=2, quiet_zone=3)
		self.assertIn('viewBox="0 0 258 15"', svg)
		self.assertIn('height="15"', svg)

	def test_invalid_input_returns_empty_svg(self):
		self.assertEqual(make_code128_svg(""), "")
		self.assertEqual(make_code128_svg("caf\u00e9"), "")


if __name__ == "__main__":
	unittest.main()
