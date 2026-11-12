#!/usr/bin/env python3
"""Make the hunter's action set for coming home with a rabbit: the walking hunter
(move, idle) with a rabbit hanging head down from the hand that holds no bow.

	external/blender-4.5.16-linux-x64/blender -b --factory-startup \\
		--python development/render_unit.py -- --model development/models/rabbit.glb \\
		--name rabbit_hanging --action idle=Bunny_idle --frames 1 --length-px 14 \\
		--hang 80 --rotations 270 --out /tmp/hanging
	development/make_hunter_rabbit.py /tmp/hanging/as_rabbit_hanging/idle/270/0.png

Writes content/gfx/units/hunter/as_hunterunit0/move_full_rabbit and
idle_full_rabbit; HunterCollector uses them after hunting a rabbit.

The hand is found as the lowest skin-coloured pixel on the free side of the
body in each image; where the hand is hidden, the mean of the other frames of
that rotation is used.
"""

import os
import sys

from PIL import Image

ACTION_SET = 'content/gfx/units/hunter/as_hunterunit0'
ROTATIONS = (0, 45, 90, 135, 180, 225, 270, 315)
# screen side of the hand without the bow, per rotation (-1 left, +1 right)
FREE_SIDE = {0: -1, 45: -1, 90: 1, 135: 1, 180: 1, 225: -1, 270: -1, 315: -1}
RABBIT_HEIGHT = 10   # pixels, hanging
ACTIONS = (('move', 'move_full_rabbit'), ('idle', 'idle_full_rabbit'))


def is_skin(rgba):
	r, g, b, a = rgba
	return a > 200 and r > 150 and r > g + 25 and g > b


def is_body(rgba):
	r, g, b, a = rgba
	return a > 200 and r + g + b > 120   # not the half transparent dark shadow


def body_box(img):
	px = img.load()
	points = [(x, y) for y in range(img.height) for x in range(img.width) if is_body(px[x, y])]
	xs = sorted(x for x, _ in points)
	ys = [y for _, y in points]
	return xs[len(xs) // 2], min(ys), max(ys)


def find_hand(img, side):
	"""(x, y) of the free hand, or None when it is hidden."""
	px = img.load()
	centre, top, bottom = body_box(img)
	band = range(top + (bottom - top) // 3, top + 3 * (bottom - top) // 4)
	hands = [(x, y) for y in band for x in range(img.width)
	         if is_skin(px[x, y]) and (x - centre) * side > 0]
	if not hands:
		return None
	return max(hands, key=lambda p: (p[1], abs(p[0] - centre)))


def load_rabbit(path):
	rabbit = Image.open(path).convert('RGBA')
	rabbit = rabbit.crop(rabbit.getbbox())
	width = max(1, round(rabbit.width * RABBIT_HEIGHT / rabbit.height))
	return rabbit.resize((width, RABBIT_HEIGHT), Image.LANCZOS)


def carry(hunter, hand, rabbit):
	out = hunter.copy()
	x, y = hand
	out.alpha_composite(rabbit, (x - rabbit.width // 2, y))
	return out


def frames(action, rotation):
	folder = os.path.join(ACTION_SET, action, str(rotation))
	return [os.path.join(folder, name) for name in sorted(os.listdir(folder)) if name.endswith('.png')]


def main(rabbit_path):
	rabbit = load_rabbit(rabbit_path)
	for source, target in ACTIONS:
		for rotation in ROTATIONS:
			paths = frames(source, rotation)
			images = [Image.open(p).convert('RGBA') for p in paths]
			hands = [find_hand(img, FREE_SIDE[rotation]) for img in images]
			known = [h for h in hands if h] or [find_hand(Image.open(p).convert('RGBA'), FREE_SIDE[rotation])
			                                    for p in frames('move', rotation)]
			known = [h for h in known if h]
			mean = (round(sum(x for x, _ in known) / len(known)), round(sum(y for _, y in known) / len(known)))
			out_dir = os.path.join(ACTION_SET, target, str(rotation))
			os.makedirs(out_dir, exist_ok=True)
			for path, img, hand in zip(paths, images, hands):
				carry(img, hand or mean, rabbit).save(os.path.join(out_dir, os.path.basename(path)), optimize=True)


if __name__ == '__main__':
	main(sys.argv[1])
