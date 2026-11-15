#!/usr/bin/env python3
"""Generate the modern dialog backgrounds (content/gui/images/background/cards/):
same sizes as the old book and notice images, so the existing layouts fit.
A dark frame with a thin gold line (like the main menu panel) around a flat,
dark body."""

import os
import sys

from PIL import Image, ImageDraw, ImageFilter

SS = 4                        # supersampling for smooth edges
SHADOW = 6                    # transparent margin for the drop shadow
FRAME = (18, 24, 33, 250)
GOLD = (123, 104, 70, 255)
BODY = (17, 24, 29, 255)

CARDS = {
	'card_book.png': (800, 580),
	'card_230.png': (374, 230),
	'card_290.png': (472, 290),
	'card_350.png': (569, 350),
}


def card(size):
	w, h = size
	big = Image.new('RGBA', (w * SS, h * SS), (0, 0, 0, 0))

	# soft drop shadow
	shadow = Image.new('RGBA', big.size, (0, 0, 0, 0))
	ImageDraw.Draw(shadow).rounded_rectangle(
		(SHADOW * SS, (SHADOW + 2) * SS, (w - SHADOW) * SS, (h - SHADOW + 2) * SS),
		radius=14 * SS, fill=(0, 0, 0, 150))
	big = Image.alpha_composite(big, shadow.filter(ImageFilter.GaussianBlur(4 * SS)))

	d = ImageDraw.Draw(big)
	frame = (SHADOW * SS, SHADOW * SS, (w - SHADOW) * SS, (h - SHADOW) * SS)
	d.rounded_rectangle(frame, radius=12 * SS, fill=FRAME)
	inset = 5 * SS
	gold = (frame[0] + inset, frame[1] + inset, frame[2] - inset, frame[3] - inset)
	d.rounded_rectangle(gold, radius=8 * SS, fill=GOLD)
	body = tuple(v + s for v, s in zip(gold, (2 * SS, 2 * SS, -2 * SS, -2 * SS)))
	d.rounded_rectangle(body, radius=7 * SS, fill=BODY)
	return big.resize(size, Image.LANCZOS)


def main(directory):
	os.makedirs(directory, exist_ok=True)
	for name, size in CARDS.items():
		card(size).save(os.path.join(directory, name))


if __name__ == '__main__':
	main(sys.argv[1] if len(sys.argv) > 1 else 'content/gui/images/background/cards/dark')
