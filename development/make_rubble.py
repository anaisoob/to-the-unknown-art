#!/usr/bin/env python3
"""Generate the rubble that a building shot down by ships leaves on each of its tiles
(content/gfx/buildings/rubble/as_rubble0..3, used by content/objects/buildings/rubble.yaml).

Each tile is a rhombus cut from the inner part of the ruined tent (bare earth, a broken
plank, stones), darkened a little and with patches of ash, so that a footprint of
several tiles reads as one burnt ground. The cut is a hard rhombus: neighbouring
tiles join without a seam. Four action sets (picked at random per tile), each with
four rotations from different cuts.

	uv run --no-project --with pillow python development/make_rubble.py
"""

import os
import random
import shutil

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = os.path.join(os.path.dirname(__file__), '..')
SOURCE = os.path.join(ROOT, 'content', 'gfx', 'buildings', 'sailors', 'ruined_tent',
                      'as_ruined_tent0', 'idle', '{}', '0.png')
OUT = os.path.join(ROOT, 'content', 'gfx', 'buildings', 'rubble')
ROTATIONS = (45, 135, 225, 315)
VARIANTS = 4
TILE_W, TILE_H = 64, 32
# where the cuts lie, from the middle of the 2x2 ruin (pixels): all within its earth
OFFSETS = ((0, 0), (-12, -6), (12, -6), (-12, 6), (12, 6))
DARKEN = 0.82
ASH = (58, 52, 46)


def rhombus_mask():
	scale = 4
	mask = Image.new('L', (TILE_W * scale, TILE_H * scale), 0)
	w, h = TILE_W * scale, TILE_H * scale
	ImageDraw.Draw(mask).polygon([(w / 2, 0), (w - 1, h / 2), (w / 2, h - 1), (0, h / 2)], fill=255)
	return mask.resize((TILE_W, TILE_H), Image.LANCZOS)


def ash(rand):
	"""Soft dark patches, as left by fire."""
	layer = Image.new('L', (TILE_W, TILE_H), 0)
	draw = ImageDraw.Draw(layer)
	for _ in range(rand.randint(2, 4)):
		x, y = rand.uniform(10, TILE_W - 10), rand.uniform(6, TILE_H - 6)
		rx, ry = rand.uniform(5, 11), rand.uniform(2.5, 5)
		draw.ellipse((x - rx, y - ry, x + rx, y + ry), fill=rand.randint(90, 150))
	return layer.filter(ImageFilter.GaussianBlur(2.5))


def cut(source, offset, rand, mask):
	cx, cy = source.width // 2, source.height - TILE_H
	x, y = cx + offset[0], cy + offset[1]
	tile = source.crop((x - TILE_W // 2, y - TILE_H // 2, x + TILE_W // 2, y + TILE_H // 2))
	r, g, b, a = tile.split()
	r, g, b = (band.point(lambda v: int(v * DARKEN)) for band in (r, g, b))
	tile = Image.merge('RGBA', (r, g, b, a))
	soot = Image.new('RGBA', tile.size, ASH + (255,))
	tile = Image.composite(soot, tile, ash(rand))
	# Broken beams and pale masonry read as wreckage above the scorched earth.
	debris = Image.new('RGBA', tile.size)
	draw = ImageDraw.Draw(debris)
	for _ in range(2):
		x, y = rand.uniform(17, 43), rand.uniform(12, 21)
		length = rand.uniform(9, 17)
		slope = rand.choice((-0.45, 0.45))
		draw.line((x - length / 2, y - length * slope / 2,
		           x + length / 2, y + length * slope / 2), fill=(65, 48, 34, 255), width=4)
		draw.line((x - length / 2, y - length * slope / 2 - 1,
		           x + length / 2, y + length * slope / 2 - 1), fill=(127, 99, 66, 255), width=1)
	for _ in range(3):
		x, y = rand.uniform(20, 44), rand.uniform(10, 22)
		draw.polygon([(x - 3, y), (x - 1, y - 3), (x + 3, y - 2), (x + 4, y + 1)],
		             fill=(145, 135, 113, 255))
	tile = Image.alpha_composite(tile, debris)
	tile.putalpha(ImageChops.multiply(a, mask))
	return tile


def main():
	rand = random.Random(73)
	mask = rhombus_mask()
	sources = [Image.open(SOURCE.format(rotation)).convert('RGBA') for rotation in ROTATIONS]
	if os.path.isdir(OUT):
		shutil.rmtree(OUT)
	for variant in range(VARIANTS):
		for i, rotation in enumerate(ROTATIONS):
			source = sources[(i + variant) % len(sources)]
			offset = OFFSETS[(i + 2 * variant) % len(OFFSETS)]
			directory = os.path.join(OUT, f'as_rubble{variant}', 'idle', str(rotation))
			os.makedirs(directory)
			cut(source, offset, rand, mask).save(os.path.join(directory, '0.png'), optimize=True)


if __name__ == '__main__':
	main()
