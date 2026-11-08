#!/usr/bin/env python3
"""Generate content/gui/images/background/mainmenu/menu_panel.png, the dark panel
behind the main menu entries (stretched to the window height at runtime):
a nearly opaque dark area that fades out to the right, with a thin gold edge."""

import sys

from PIL import Image

WIDTH, HEIGHT = 620, 4
SOLID = 250            # fully dark up to here, then fade out
DARK = (12, 16, 22)
ALPHA = 215
EDGE_X, EDGE = 2, (198, 160, 92, 160)   # thin gold line on the left edge


def main(path):
	img = Image.new('RGBA', (WIDTH, HEIGHT))
	px = img.load()
	for x in range(WIDTH):
		if x < SOLID:
			alpha = ALPHA
		else:
			t = (x - SOLID) / (WIDTH - SOLID)
			alpha = int(ALPHA * (1 - t * t * (3 - 2 * t)))  # smoothstep fade
		for y in range(HEIGHT):
			px[x, y] = EDGE if x < EDGE_X else (*DARK, alpha)
	img.save(path)


if __name__ == '__main__':
	main(sys.argv[1] if len(sys.argv) > 1 else 'content/gui/images/background/mainmenu/menu_panel.png')
