"""
Python port of Alois Zingl's compact C/JS implementation
(https://zingl.github.io/)

Public helpers:
	``get_datamatrix_matrix(text)`` - 0/1 module matrix
	``to_path(matrix)``             - SVG path for the matrix
	``make_datamatrix_svg(text)``   - self-contained SVG string
"""

import math
from html import escape


def _set(mat: list[list[int]], y: int, x: int, value: int) -> None:
	"""Write a cell, extending the row the way a JS sparse array would."""
	if y < 0 or y >= len(mat) or x < 0:
		return
	row = mat[y]
	if x >= len(row):
		row.extend([0] * (x + 1 - len(row)))
	row[x] = value


def get_datamatrix_matrix(text: str, rect: bool = False) -> list[list[int]]:
	"""Encode *text* into an ECC200 Data Matrix 0/1 module matrix.

	Args:
		text: Text to encode (ASCII plus Western characters; UTF-16 code units
		      are used, matching JavaScript ``charCodeAt``).
		rect: Allow rectangular symbols for short messages.

	Returns:
		List of rows, each a list of 0/1 ints. Empty list if the message does
		not fit.
	"""
	enc: list[int] = []
	cw = 0
	ce = 0

	def push(val: int) -> None:
		nonlocal cw, ce
		cw = 40 * cw + val
		ce += 1
		if ce == 3:  # 3 chars in 2 bytes
			cw += 1
			enc.append(cw >> 8)
			enc.append(cw & 255)
			ce = 0
			cw = 0

	def cost_ascii(c: int) -> int:
		return 6 if ((c - 48) & 255) < 10 else (12 if c < 128 else 24)

	def cost_c40(c: int) -> int:
		if ((c - 48) & 255) < 10 or ((c - 65) & 255) < 26 or c == 32:
			return 8
		return 16 if c < 128 else 16 + cost_c40(c & 127)

	def cost_text(c: int) -> int:
		if ((c - 48) & 255) < 10 or ((c - 97) & 255) < 26 or c == 32:
			return 8
		return 16 if c < 128 else 16 + cost_text(c & 127)

	def cost_x12(c: int) -> int:
		if ((c - 48) & 255) < 10 or ((c - 65) & 255) < 26 or c in (32, 13, 62, 42):
			return 8
		return int(1e9)

	def cost_edifact(c: int) -> int:
		return 9 if 32 <= c < 95 else int(1e9)

	def cost_base256(c: int) -> int:
		return 12

	cost = [cost_ascii, cost_c40, cost_text, cost_x12, cost_edifact, cost_base256]
	latch = [0, 24, 24, 24, 21, 25]  # latch+unlatch costs
	count = [0, 12, 12, 12, 12, 25]  # actual costs (start by latch only)

	n = len(text)

	def ch(index: int) -> int:
		return ord(text[index]) if 0 <= index < n else 0

	# Cost table in 1/12 bytes, computed by dynamic programming from the back
	bytes_cost: list[list[int]] = [[] for _ in range(n + 1)]
	bytes_cost[n] = list(count)
	for p in range(n - 1, -1, -1):
		c = 1e9
		for i in range(6):
			count[i] += cost[i](ch(p))  # accumulate costs from back
			c = min(c, math.ceil(count[i] / 12) * 12)
		# ascii mode: if non digit round up to full byte
		if cost[0](ch(p)) > 6:
			count[0] = math.ceil(count[0] / 12) * 12
		for i in range(6):  # latch to shorter mode?
			if c + latch[i] < count[i]:
				count[i] = int(c + latch[i])
		bytes_cost[p] = list(count)

	# Encode text
	p = 0
	cm = 0
	nm = 0
	steps = [0, 2, 2, 2, 3, 0]
	while True:
		if p > n:
			break
		c = bytes_cost[p][cm] - latch[cm]
		if p + steps[cm] >= n:
			nm = 0  # finished, return to ascii
		else:
			# check if another mode is shorter (lowest matching mode wins)
			for i in range(5, -1, -1):
				if math.ceil((bytes_cost[p + 1][i] + cost[i](ch(p))) / 12) * 12 == c:
					nm = i

		if cm != nm and cm > 0:  # return to ascii mode
			if cm < 4:
				enc.append(254)  # unlatch c40/text/x12
			elif cm == 4:
				enc.append(31 | (cw & 255))  # unlatch edifact, add last byte
			else:  # encode base256 in 255 state rand algo
				if ce > 249:  # high
					enc.append(int(ce / 250 + 250 + (149 * (len(enc) + 1)) % 255) & 255)
				# encode low length
				enc.append((ce % 250 + (149 * (len(enc) + 1)) % 255 + 1) & 255)
				while ce > 0:  # encode base256 data
					enc.append((ch(p - ce) + (149 * (len(enc) + 1)) % 255 + 1) & 255)
					ce -= 1
		if p >= n:
			break  # encoding finished
		if cm != nm:
			cw = ce = 0  # reset packing
		if cm != nm and nm > 0:  # latch to c40/text/x12/edifact/base256
			enc.append([230, 239, 238, 240, 231][nm - 1])

		if nm == 0:  # encode ascii
			c = ch(p)
			p += 1
			i = (c - 48) & 255
			if i < 10 and p < n and ((ch(p) - 48) & 255) < 10:
				enc.append(i * 10 + ch(p) - 48 + 130)  # two digits
				p += 1
			else:
				if c > 127:
					enc.append(235)  # upper shift
				enc.append((c & 127) + 1)  # encode data
			if cm == 4 or ce < 0:
				ce -= 1  # count post edifact chars
		elif nm < 4:  # encode c40, text, x12
			charset = [
				[31, 0, 32, 119, 47, 133, 57, 179, 64, 173, 90, 207, 95, 277, 127, 386, 255, 1],
				[31, 0, 32, 119, 47, 133, 57, 179, 64, 173, 90, 258, 95, 277, 122, 335, 127, 386, 255, 1],
				[13, 55, 32, 119, 42, 167, 57, 179, 62, 243, 90, 207, 255, 3],
			][nm - 1]
			while True:  # set contains char range duplicates: value, shift*4+set-1
				c = ch(p)
				p += 1
				if c > 127:
					push(1)
					push(30)
					c &= 127
				i = 0
				while c > charset[i]:
					i += 2
				if (charset[i + 1] & 3) < 3:
					push(charset[i + 1] & 3)  # select set
				push(c - (charset[i + 1] >> 2))
				if not ce > 0:
					break
		elif nm == 4:  # encode edifact
			if ce > 0:
				enc.append((cw + (ch(p) & 63)) & 255)  # 3rd byte
				p += 1
			cw = ce = 0
			while ce < 3:
				cw = 64 * (cw + (ch(p) & 63))
				p += 1
				ce += 1
			enc.append(cw >> 16)  # 4 chars in 3 bytes
			enc.append((cw >> 8) & 255)
		else:  # count base256 chars
			p += 1
			ce += 1
		cm = nm

	el = len(enc)  # compute symbol size
	j = -1
	nc = 1
	nr = 1
	fw = 1
	fh = 1
	b = 1
	w = h = 0
	l = 0
	s = 0

	if ce == -1 or (cm and cm < 5):
		nm = 1  # c40/text/x12/edifact unlatch removable

	if rect and el - nm < 50:  # rectangular symbol possible
		k = [16, 7, 28, 11, 24, 14, 32, 18, 32, 24, 44, 28]  # width, checkwords
		while True:
			j += 1
			w = k[j]  # width w/o finder pattern
			h = 6 + (j & 12)  # height
			l = w * h // 8  # number of bytes in symbol
			j += 1
			if not (l - k[j] < el - nm):  # data + check fit in symbol?
				break
		if w > 25:
			nc = 2  # column regions
	else:  # square symbol
		w = h = 6
		i = 2  # size increment
		k = [
			5,
			7,
			10,
			12,
			14,
			18,
			20,
			24,
			28,
			36,
			42,
			48,
			56,
			68,
			84,
			112,
			144,
			192,
			224,
			272,
			336,
			408,
			496,
			620,
		]  # RS checkwords
		while True:
			j += 1
			if j == len(k):
				return []  # message too long for Data Matrix
			if w > 11 * i:
				i = (4 + i) & 12  # advance increment
			w = h = w + i
			l = (w * h) >> 3
			if not (l - k[j] < el - nm):
				break
		if w > 27:
			nr = nc = 2 * (w // 54) + 2  # regions
		if l > 255:
			b = 2 * (l >> 9) + 2  # blocks

	s = k[j]  # RS checkwords
	if l - s + 1 == el and nm > 0:  # remove last unlatch to fit smaller symbol
		el -= 1  # replace edifact unlatch by char
		if ce == -1:
			enc[el - 1] ^= 31 ^ ((enc[el] - 1) & 63)

	fw = w // nc
	fh = h // nr  # region size
	if el < l - s:
		enc.append(129)  # first padding
		el += 1
	while el < l - s:  # add more padding
		# JS evaluates `enc[el++]` before the right-hand side, so the formula
		# sees the already incremented index.
		el += 1
		enc.append(((149 * el) % 253 + 130) % 254)

	s //= b  # compute Reed Solomon error detection and correction
	rs = [0] * 70
	rc = [0] * 70
	lg: list[int | None] = [None] * 256  # log table (index 0 is undefined, as in JS)
	ex = [0] * 255  # exp table
	j = 1
	for i in range(255):  # compute log/exp table of Galois field
		ex[i] = j
		lg[j] = i
		j += j
		if j > 255:
			j ^= 301  # GF polynomial a^8+a^5+a^3+a^2+1 = 100101101b = 301

	rs[s] = 0
	for i in range(1, s + 1):  # compute RS generator polynomial
		j = s - i
		rs[j] = 1
		while j < s:
			coeff = rs[j]
			term = 0 if coeff == 0 else ex[(lg[coeff] + i) % 255]  # type: ignore[operator]
			rs[j] = rs[j + 1] ^ term
			j += 1

	for cblock in range(b):  # compute RS correction data for each block
		for i in range(s + 1):
			rc[i] = 0
		i = cblock
		while i < el:
			kval = rc[0] ^ enc[i]
			for j in range(s):
				if kval:
					coeff = rs[j]
					term = 0 if coeff == 0 else ex[(lg[coeff] + lg[kval]) % 255]  # type: ignore[operator]
				else:
					term = 0
				rc[j] = rc[j + 1] ^ term
			i += b
		for i in range(s):  # add interleaved correction data
			idx = el + cblock + i * b
			while len(enc) <= idx:
				enc.append(0)
			enc[idx] = rc[i]

	# Layout perimeter finder pattern
	mat: list[list[int]] = [[] for _ in range(h + 2 * nr)]
	i = 0
	while i < w + 2 * nc:  # vertical
		for j in range(h):
			_set(mat, j + (j // fh) * 2 + 1, i, 1)
			if (j & 1) == 1:
				_set(mat, j + (j // fh) * 2, i + fw + 1, 1)
		i += fw + 2
	i = 0
	while i < h + 2 * nr:  # horizontal
		for j in range(w + 2 * nc):
			_set(mat, i + fh + 1, j, 1)
			if (j & 1) == 0:
				_set(mat, i, j, 1)
		i += fh + 2

	# Layout data
	s = 2
	c = 0
	r = 4  # step, column, row of data position
	i = 0
	while i < l:  # diagonal steps
		if r == h - 3 and c == -1:  # corner A layout
			k = [w, 6 - h, w, 5 - h, w, 4 - h, w, 3 - h, w - 1, 3 - h, 3, 2, 2, 2, 1, 2]
		elif r == h + 1 and c == 1 and (w & 7) == 0 and (h & 7) == 6:  # corner D layout
			k = [
				w - 2,
				-h,
				w - 3,
				-h,
				w - 4,
				-h,
				w - 2,
				-1 - h,
				w - 3,
				-1 - h,
				w - 4,
				-1 - h,
				w - 2,
				-2,
				-1,
				-2,
			]
		else:
			if r == 0 and c == w - 2 and (w & 3):
				# corner B: omit upper left
				r -= s
				c += s
				continue
			if r < 0 or c >= w or r >= h or c < 0:  # outside
				s = -s
				r += 2 + s // 2
				c += 2 - s // 2  # turn around
				while r < 0 or c >= w or r >= h or c < 0:
					r -= s
					c += s
			if r == h - 2 and c == 0 and (w & 3):  # corner B layout
				k = [w - 1, 3 - h, w - 1, 2 - h, w - 2, 2 - h, w - 3, 2 - h, w - 4, 2 - h, 0, 1, 0, 0, 0, -1]
			elif r == h - 2 and c == 0 and (w & 7) == 4:  # corner C layout
				k = [w - 1, 5 - h, w - 1, 4 - h, w - 1, 3 - h, w - 1, 2 - h, w - 2, 2 - h, 0, 1, 0, 0, 0, -1]
			elif r == 1 and c == w - 1 and (w & 7) == 0 and (h & 7) == 6:
				# omit corner D
				r -= s
				c += s
				continue
			else:  # nominal L-shape layout
				k = [0, 0, -1, 0, -2, 0, 0, -1, -1, -1, -2, -1, -1, -2, -2, -2]

		value = enc[i]
		i += 1
		j = 0
		while value > 0:  # layout each bit
			if value & 1:
				x = c + k[j]
				y = r + k[j + 1]
				if x < 0:  # wrap around
					x += w
					y += 4 - ((w + 4) & 7)
				if y < 0:
					y += h
					x += 4 - ((h + 4) & 7)
				_set(mat, y + 2 * (y // fh) + 1, x + 2 * (x // fw) + 1, 1)  # add region gap
			j += 2
			value >>= 1
		r -= s
		c += s

	i = w
	while i & 3:  # unfilled corner
		_set(mat, i, i, 1)
		i -= 1

	return mat


def to_path(mat: list[list[int]]) -> str:
	"""Convert a 0/1 module matrix to an SVG path (``d`` attribute).

	Each row is emitted as horizontal runs of modules, which renders crisp and
	seam-free at any scale. Cells beyond a row's current length are treated as 0.
	"""
	width = max((len(row) for row in mat), default=0)
	parts: list[str] = []
	for y, row in enumerate(mat):
		x = 0
		while x < width:
			if x < len(row) and row[x]:
				start = x
				while x < len(row) and row[x]:
					x += 1
				parts.append(f"M{start} {y}h{x - start}v1h-{x - start}")
			else:
				x += 1
	return "".join(parts)


def make_datamatrix_svg(value: str, rect: bool = False) -> str:
	"""Return a self-contained Data Matrix SVG, or ``""`` when encoding fails."""
	matrix = get_datamatrix_matrix(value, rect)
	if not matrix:
		return ""
	path = to_path(matrix)
	if not path:
		return ""
	width = max((len(row) for row in matrix), default=0)
	height = len(matrix)
	return (
		f'<svg class="datamatrix" role="img" aria-label="{escape(value, quote=True)}" '
		f'viewBox="0 0 {width} {height}" shape-rendering="crispEdges" '
		f'xmlns="http://www.w3.org/2000/svg"><path d="{path}"/></svg>'
	)


__all__: list[str] = ["get_datamatrix_matrix", "make_datamatrix_svg", "to_path"]
