"""Regression tests for the pure-Python Data Matrix encoder.

The expected digests were produced by the Python port and verified against
Alois Zingl's JavaScript implementation (https://zingl.github.io/)
module-by-module for these inputs.
"""

import hashlib
import re
import unittest

from label_maker.utils.datamatrix import (
	get_datamatrix_matrix,
	make_datamatrix_svg,
	to_path,
)


def _normalized(matrix: list[list[int]]) -> str:
	"""Rows padded to a uniform width and joined, for stable digests."""
	width = max((len(row) for row in matrix), default=0)
	return "\n".join("".join(str(row[x] if x < len(row) else 0) for x in range(width)) for row in matrix)


class TestDataMatrix(unittest.TestCase):
	def test_numeric_square(self):
		matrix = get_datamatrix_matrix("1234567890")
		self.assertEqual((len(matrix), max(len(r) for r in matrix)), (12, 12))
		self.assertEqual(
			hashlib.sha256(_normalized(matrix).encode()).hexdigest(),
			"6c410e0f29b866636685f6e6981c7463f753aca2209abb1463c5c35e5fd1cc73",
		)

	def test_alphanumeric(self):
		matrix = get_datamatrix_matrix("ABC-123")
		self.assertEqual((len(matrix), max(len(r) for r in matrix)), (14, 14))
		self.assertEqual(
			hashlib.sha256(_normalized(matrix).encode()).hexdigest(),
			"cb2c4e429fb687ab38ccb335139be36ce524d645b787dab5a31f792e8eaf26e5",
		)

	def test_weighted_payload_rectangular(self):
		payload = "1102\t1\n220012345678901230500\t1\n\r"
		matrix = get_datamatrix_matrix(payload, rect=True)
		self.assertEqual((len(matrix), max(len(r) for r in matrix)), (12, 36))
		self.assertEqual(
			hashlib.sha256(_normalized(matrix).encode()).hexdigest(),
			"1849901b0c15e806259f858f372bfff8ba1283beb5d547d8f4352f27fd02c0a5",
		)

	def test_path_reproduces_matrix(self):
		matrix = get_datamatrix_matrix("OBUOLIAI 1 KG")
		width = max(len(row) for row in matrix)
		grid = [[0] * width for _ in matrix]
		for match in re.finditer(r"M(\d+) (\d+)h(\d+)v1h-\3", to_path(matrix)):
			x, y, w = (int(match.group(i)) for i in (1, 2, 3))
			for xx in range(x, x + w):
				grid[y][xx] += 1
		for y, row in enumerate(matrix):
			for x in range(width):
				expected = 1 if x < len(row) and row[x] else 0
				self.assertEqual(grid[y][x], expected)

	def test_svg_viewbox_matches_symbol(self):
		svg = make_datamatrix_svg("1234567890")
		self.assertIn('viewBox="0 0 12 12"', svg)
		rect_svg = make_datamatrix_svg("1102\t1\n220012345678901230500\t1\n\r", rect=True)
		self.assertIn('viewBox="0 0 36 12"', rect_svg)

	def test_empty_input_still_encodes(self):
		self.assertTrue(get_datamatrix_matrix(""))


if __name__ == "__main__":
	unittest.main()
