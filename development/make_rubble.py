#!/usr/bin/env python3
"""Generate the native HD rubble sprites used on demolished building tiles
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

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = os.path.join(os.path.dirname(__file__), '..')
SOURCE = os.path.join(ROOT, 'content', 'gfx', 'buildings', 'sailors', 'ruined_tent',
                      'as_ruined_tent0', 'idle', '{}', '0@2x.png')
OUT = os.path.join(ROOT, 'content', 'gfx', 'buildings', 'rubble')
ROTATIONS = (45, 135, 225, 315)
VARIANTS = 4
TILE_W, TILE_H = 64, 32
NATIVE_SCALE = 2
PIXEL_W, PIXEL_H = TILE_W * NATIVE_SCALE, TILE_H * NATIVE_SCALE
# where the cuts lie, from the middle of the 2x2 ruin (pixels): all within its earth
OFFSETS = ((0, 0), (-12, -6), (12, -6), (-12, 6), (12, 6))
DARKEN = 0.82
ASH = (58, 52, 46)


def rhombus_mask():
	scale = 4
	w, h = PIXEL_W * scale, PIXEL_H * scale
	mask = Image.new('L', (w, h), 0)
	ImageDraw.Draw(mask).polygon([(w / 2, 0), (w - 1, h / 2), (w / 2, h - 1), (0, h / 2)], fill=255)
	return mask.resize((PIXEL_W, PIXEL_H), Image.Resampling.LANCZOS)


def ash(rand):
	"""Soft dark patches, as left by fire."""
	layer = Image.new('L', (PIXEL_W, PIXEL_H), 0)
	draw = ImageDraw.Draw(layer)
	for _ in range(rand.randint(2, 4)):
		x = rand.uniform(10, TILE_W - 10) * NATIVE_SCALE
		y = rand.uniform(6, TILE_H - 6) * NATIVE_SCALE
		rx = rand.uniform(5, 11) * NATIVE_SCALE
		ry = rand.uniform(2.5, 5) * NATIVE_SCALE
		draw.ellipse((x - rx, y - ry, x + rx, y + ry), fill=rand.randint(90, 150))
	return layer.filter(ImageFilter.GaussianBlur(2.5 * NATIVE_SCALE))


def cut(source, offset, rand, mask):
	cx, cy = source.width // 2, source.height - PIXEL_H
	x, y = cx + offset[0] * NATIVE_SCALE, cy + offset[1] * NATIVE_SCALE
	tile = source.crop((x - PIXEL_W // 2, y - PIXEL_H // 2, x + PIXEL_W // 2, y + PIXEL_H // 2))
	r, g, b, a = tile.split()
	r, g, b = (band.point(lambda v: int(v * DARKEN)) for band in (r, g, b))
	tile = Image.merge('RGBA', (r, g, b, a))
	soot = Image.new('RGBA', tile.size, ASH + (255,))
	tile = Image.composite(soot, tile, ash(rand))
	# Broken beams and pale masonry read as wreckage above the scorched earth.
	debris = Image.new('RGBA', tile.size)
	draw = ImageDraw.Draw(debris)
	for _ in range(2):
		x = rand.uniform(17, 43) * NATIVE_SCALE
		y = rand.uniform(12, 21) * NATIVE_SCALE
		length = rand.uniform(9, 17) * NATIVE_SCALE
		slope = rand.choice((-0.45, 0.45))
		draw.line((x - length / 2, y - length * slope / 2,
		           x + length / 2, y + length * slope / 2), fill=(65, 48, 34, 255), width=4 * NATIVE_SCALE)
		draw.line((x - length / 2, y - length * slope / 2 - NATIVE_SCALE,
		           x + length / 2, y + length * slope / 2 - NATIVE_SCALE),
		          fill=(127, 99, 66, 255), width=NATIVE_SCALE)
	for _ in range(3):
		x, y = rand.uniform(20, 44), rand.uniform(10, 22)
		polygon = [(x - 3, y), (x - 1, y - 3), (x + 3, y - 2), (x + 4, y + 1)]
		draw.polygon([(px * NATIVE_SCALE, py * NATIVE_SCALE) for px, py in polygon],
		             fill=(145, 135, 113, 255))
	tile = Image.alpha_composite(tile, debris)
	tile.putalpha(ImageChops.multiply(a, mask))
	return tile


def main():
	rand = random.Random(73)
	mask = rhombus_mask()
	sources = []
	for rotation in ROTATIONS:
		with Image.open(SOURCE.format(rotation)) as image:
			expected_size = (256, 192 if rotation == 45 else 256)
			if image.mode != 'RGBA' or image.size != expected_size:
				raise ValueError('Unexpected tent ruin sprite: {}'.format(image.filename))
			sources.append(image.copy())
	for variant in range(VARIANTS):
		for i, rotation in enumerate(ROTATIONS):
			source = sources[(i + variant) % len(sources)]
			offset = OFFSETS[(i + 2 * variant) % len(OFFSETS)]
			directory = os.path.join(OUT, f'as_rubble{variant}', 'idle', str(rotation))
			os.makedirs(directory, exist_ok=True)
			cut(source, offset, rand, mask).save(os.path.join(directory, '0@2x.png'), optimize=True)
			old_sprite = os.path.join(directory, '0.png')
			if os.path.isfile(old_sprite):
				os.unlink(old_sprite)


if __name__ == '__main__':
	main()
