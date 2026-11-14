#!/usr/bin/env python3
"""Draw the text cursor (I-beam) shown over text fields, in the colours of
content/gui/images/cursors/cursor.png (gold with a dark outline).

    python development/make_text_cursor.py  ->  content/gui/images/cursors/cursor_text.png

The click point is the middle of the beam: horizons/engine/engine.py sets the
image shift to TEXT_CURSOR_HOTSPOT.
"""

import os

from PIL import Image

OUT = os.path.join(os.path.dirname(__file__), '..', 'content', 'gui', 'images', 'cursors', 'cursor_text.png')
GOLD = (190, 175, 100, 255)
DARK = (50, 45, 21, 255)
WIDTH, HEIGHT = 11, 21


def main():
	shape = set()
	for y in range(HEIGHT):
		shape.add((WIDTH // 2, y))           # the beam
	for x in range(WIDTH // 2 - 3, WIDTH // 2 + 4):
		if x != WIDTH // 2:
			shape.add((x, 0))                # top serif
			shape.add((x, HEIGHT - 1))       # bottom serif
	image = Image.new('RGBA', (WIDTH + 2, HEIGHT + 2), (0, 0, 0, 0))
	# dark outline around every gold pixel, then the gold on top
	for x, y in shape:
		for dx in (-1, 0, 1):
			for dy in (-1, 0, 1):
				image.putpixel((x + 1 + dx, y + 1 + dy), DARK)
	for x, y in shape:
		image.putpixel((x + 1, y + 1), GOLD)
	image.save(OUT)
	print(OUT, image.size)


if __name__ == '__main__':
	main()
