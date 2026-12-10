"""
Minimal Code 128 barcode encoder.
"""

from html import escape

CODE128_PATTERNS = (
	"11011001100",
	"11001101100",
	"11001100110",
	"10010011000",
	"10010001100",
	"10001001100",
	"10011001000",
	"10011000100",
	"10001100100",
	"11001001000",
	"11001000100",
	"11000100100",
	"10110011100",
	"10011011100",
	"10011001110",
	"10111001100",
	"10011101100",
	"10011100110",
	"11001110010",
	"11001011100",
	"11001001110",
	"11011100100",
	"11001110100",
	"11101101110",
	"11101001100",
	"11100101100",
	"11100100110",
	"11101100100",
	"11100110100",
	"11100110010",
	"11011011000",
	"11011000110",
	"11000110110",
	"10100011000",
	"10001011000",
	"10001000110",
	"10110001000",
	"10001101000",
	"10001100010",
	"11010001000",
	"11000101000",
	"11000100010",
	"10110111000",
	"10110001110",
	"10001101110",
	"10111011000",
	"10111000110",
	"10001110110",
	"11101110110",
	"11010001110",
	"11000101110",
	"11011101000",
	"11011100010",
	"11011101110",
	"11101011000",
	"11101000110",
	"11100010110",
	"11101101000",
	"11101100010",
	"11100011010",
	"11101111010",
	"11001000010",
	"11110001010",
	"10100110000",
	"10100001100",
	"10010110000",
	"10010000110",
	"10000101100",
	"10000100110",
	"10110010000",
	"10110000100",
	"10011010000",
	"10011000010",
	"10000110100",
	"10000110010",
	"11000010010",
	"11001010000",
	"11110111010",
	"11000010100",
	"10001111010",
	"10100111100",
	"10010111100",
	"10010011110",
	"10111100100",
	"10011110100",
	"10011110010",
	"11110100100",
	"11110010100",
	"11110010010",
	"11011011110",
	"11011110110",
	"11110110110",
	"10101111000",
	"10100011110",
	"10001011110",
	"10111101000",
	"10111100010",
	"11110101000",
	"11110100010",
	"10111011110",
	"10111101110",
	"11101011110",
	"11110101110",
	"11010000100",
	"11010010000",
	"11010011100",
	"1100011101011",
)


def get_code128_values(value: str) -> list[int]:
	"""Encode text as Code 128 symbol values (auto Code B / Code C).

	Numeric runs are packed with Code C (two digits per symbol), matching the
	previous div-based generator, so numeric payloads such as EAN-13 barcodes
	stay compact. Text uses Code B.
	"""
	codes: list[int] = []
	mode: str | None = None
	index = 0
	total = len(value)

	def digits_from(pos: int) -> int:
		end = pos
		while end < total and "0" <= value[end] <= "9":
			end += 1
		return end - pos

	while index < total:
		run = digits_from(index)
		at_start = mode is None

		if mode == "C":
			if run >= 2:
				pairs = run - (run % 2)
				for offset in range(0, pairs, 2):
					codes.append(int(value[index + offset : index + offset + 2]))
				index += pairs
				if run % 2:
					# Odd digit left over: switch to Code B for it
					codes.append(100)
					mode = "B"
				continue
			# Not enough digits: leave Code C
			codes.append(100)
			mode = "B"

		if run >= 4 or (at_start and run >= 2 and (run == total or run % 2 == 0)):
			codes.append(105 if at_start else 99)
			mode = "C"
			continue

		if at_start:
			codes.append(104)
			mode = "B"
		codes.append(ord(value[index]) - 32)
		index += 1

	return codes


def make_code128_svg(
	value: str,
	height: float = 50,
	module_width: float = 1,
	quiet_zone: float = 0,
) -> str:
	"""Return a self-contained Code 128 SVG for a printable barcode value.

	Uses Code C for numeric runs and Code B for text (auto mode selection).

	Args:
		value:        Text to encode (printable ASCII only).
		height:       Bar height in px.
		module_width: Width in px of one narrow bar/space module (the width factor).
		quiet_zone:   Blank margin, in modules, on each side of the symbol.

	Returns:
		SVG string, or ``""`` when *value* is empty or not printable ASCII.
	"""
	if not value or any(ord(char) < 32 or ord(char) > 127 for char in value):
		return ""

	try:
		height = max(1.0, float(height))
		module_width = max(0.1, float(module_width))
		quiet_zone = max(0.0, float(quiet_zone))
	except (TypeError, ValueError):
		height, module_width, quiet_zone = 50.0, 1.0, 0.0

	values = get_code128_values(value)
	checksum = (values[0] + sum(index * item for index, item in enumerate(values[1:], 1))) % 103
	pattern = "".join(CODE128_PATTERNS[item] for item in (*values, checksum, 106))
	modules = len(pattern)

	rects = []
	position = 0
	while position < modules:
		if pattern[position] == "1":
			end = position + 1
			while end < modules and pattern[end] == "1":
				end += 1
			rects.append(
				f'<rect x="{(quiet_zone + position) * module_width:g}" '
				f'width="{(end - position) * module_width:g}" height="{height:g}"/>'
			)
			position = end
		else:
			position += 1

	width = (modules + 2 * quiet_zone) * module_width
	return (
		f'<svg class="barcode-svg" role="img" aria-label="{escape(value, quote=True)}" '
		f'viewBox="0 0 {width:g} {height:g}" preserveAspectRatio="none" '
		f'shape-rendering="crispEdges" '
		f'xmlns="http://www.w3.org/2000/svg">{"".join(rects)}</svg>'
	)


__all__: list[str] = ["CODE128_PATTERNS", "get_code128_values", "make_code128_svg"]
