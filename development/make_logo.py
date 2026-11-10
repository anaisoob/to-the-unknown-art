#!/usr/bin/env python3
"""Generate content/gfx/uh.png, the To The Unknown logo, from the Unknown Horizons
logo (CC-BY-SA 3.0, the Unknown Horizons team): the ship stays, the name on the
parchment banner is replaced.

	git show 2019.1:content/gfx/uh.png > /tmp/uh-original.png
	development/make_logo.py /tmp/uh-original.png content/gfx/uh.png
"""

import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT = 'content/fonts/LinLibertineB.ttf'
TEXT = 'To The Unknown'
INK = (20, 14, 6)

# the banner text of the original lies in these columns and rows
X0, X1 = 12, 290
Y0, Y1 = 256, 306
CENTER = (150, 280)   # middle of the banner where the new name goes
MAX_WIDTH = 252


def _lum(rgb):
	r, g, b = rgb[:3]
	return 0.3 * r + 0.59 * g + 0.11 * b


def _parchment_hue(rgb):
	r, g, b = rgb[:3]
	return r > 120 and 60 < r - b < 160 and g > b + 30


def erase_text(img):
	"""Fill the old lettering with the parchment colors above and below it, column by column.

	A pixel is parchment if it has the parchment's hue and is not much darker than the
	parchment of its column (which darkens towards the rolled ends of the banner)."""
	px = img.load()
	for x in range(X0, X1):
		column = [px[x, y] for y in range(Y0, Y1)]
		lums = sorted(_lum(c) for c in column if _parchment_hue(c))
		if len(lums) < 2:
			continue
		light = lums[len(lums) * 3 // 4]

		def is_parchment(y):
			return _parchment_hue(px[x, y]) and _lum(px[x, y]) > light - 14

		rows = [y for y in range(Y0, Y1) if is_parchment(y)]
		if len(rows) < 2:
			continue
		top, bottom = rows[0], rows[-1]
		y = top
		while y < bottom:
			if is_parchment(y):
				y += 1
				continue
			start = y
			while y < bottom and not is_parchment(y):
				y += 1
			# include the anti-aliased rim on both sides of the stroke
			above, below = max(top, start - 1), min(bottom, y)
			c0, c1 = px[x, above], px[x, below]
			for yy in range(above + 1, below):
				t = (yy - above) / (below - above)
				px[x, yy] = tuple(round(a + (b - a) * t) for a, b in zip(c0, c1))


def draw_name(img):
	size = 40
	while True:
		font = ImageFont.truetype(FONT, size)
		left, top, right, bottom = font.getbbox(TEXT)
		if right - left <= MAX_WIDTH:
			break
		size -= 1
	layer = Image.new('RGBA', img.size, (0, 0, 0, 0))
	draw = ImageDraw.Draw(layer)
	x = CENTER[0] - (right - left) / 2 - left
	y = CENTER[1] - (bottom - top) / 2 - top
	# a soft light edge under the ink, like the printed original
	shadow = Image.new('RGBA', img.size, (0, 0, 0, 0))
	ImageDraw.Draw(shadow).text((x + 1, y + 1), TEXT, font=font, fill=(255, 225, 170, 140))
	img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(0.6)))
	draw.text((x, y), TEXT, font=font, fill=INK + (255,))
	img.alpha_composite(layer)


def main(src, dst):
	img = Image.open(src).convert('RGBA')
	erase_text(img)
	draw_name(img)
	img.save(dst)


if __name__ == '__main__':
	main(sys.argv[1], sys.argv[2])
