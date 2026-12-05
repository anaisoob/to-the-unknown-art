#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later

"""Preview calm ground with irregular dry habitats and native classic-grass tufts.

This does not install game assets. Reuses the credited materials and native 2x
classic renders from the previous comparisons. No source pixels are enlarged.
"""

import json
import math
import random
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageEnhance

from development import preview_grass_types as grass

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'dist/previews/natural-grass'
SIZE = 2048
PERIOD = SIZE // grass.CELL
ROTATIONS = grass.ROTATIONS
SD_BEACH = ROOT / 'development/art-candidates/beach-sand/original-sd'
AXES = {45: (0.5, -1, 0.5, 1), 135: (-0.5, -1, 0.5, -1),
        225: (-0.5, 1, -0.5, -1), 315: (0.5, 1, -0.5, 1)}


def periodic_noise(seed, cells):
	"""Smooth periodic noise with independently randomized edges, without mirroring."""
	rng = random.Random(seed)
	grid = Image.new('L', (cells, cells))
	grid.putdata([rng.randrange(256) for _ in range(cells * cells)])
	tiled = Image.new('L', (cells * 3, cells * 3))
	for y in range(3):
		for x in range(3):
			tiled.paste(grid, (x * cells, y * cells))
	return tiled.resize((SIZE * 3, SIZE * 3), Image.Resampling.BICUBIC).crop((SIZE, SIZE, SIZE * 2, SIZE * 2))


def blend_noise(seed, octaves):
	result = periodic_noise(seed, octaves[0])
	for index, cells in enumerate(octaves[1:], 1):
		result = Image.blend(result, periodic_noise(seed + index * 149, cells), 0.35)
	return result


def ramp(image, low, high, strength=255):
	def smooth(value):
		t = min(1, max(0, (value - low) / (high - low)))
		return round(strength * t * t * (3 - 2 * t))
	return image.point(smooth)


def prepare():
	OUT.mkdir(parents=True, exist_ok=True)
	previous = ROOT / 'dist/previews/grass-types'
	base = grass.repeat(Image.open(previous / 'fresh-material.png').convert('RGB'), SIZE)
	base = ImageEnhance.Contrast(base).enhance(0.82)
	base = grass.recolor(base, (66, 82, 38))
	dry = Image.open(previous / 'dry-material.png').convert('RGB')
	dry = grass.repeat(grass.recolor(dry, (99, 94, 53)), SIZE)
	soil = Image.open(grass.SOURCES[1]).convert('RGB').resize((1024, 1024), Image.Resampling.LANCZOS)
	soil = grass.repeat(grass.recolor(soil, (84, 76, 49)), SIZE)
	# Several independent spatial scales avoid the previous four-by-four mirrored
	# blobs. Soil is a separate subset, not a brown copy of every dry patch.
	dry_mask = ramp(blend_noise(8107, (6, 13, 31, 79)), 107, 174, 225)
	soil_mask = ImageChops.multiply(dry_mask, ramp(blend_noise(1317, (11, 29, 83)), 137, 199, 175))
	ground = Image.composite(dry, base, dry_mask)
	ground = Image.composite(soil, ground, soil_mask)
	light = blend_noise(337, (4, 19, 67)).point(lambda v: round(230 + v * 25 / 255))
	ground = ImageChops.multiply(ground, light.convert('RGB'))
	# Dense vegetation and dry ground use different noise fields, so tuft patches
	# do not simply trace all brown borders. Neither is mirrored or tile-sized.
	density = ramp(blend_noise(5103, (9, 23, 53)), 105, 175)
	density = ImageChops.multiply(density, dry_mask.point(lambda v: 255 - round(v * 0.65)))
	for name, image in (('ground', ground), ('dry', dry_mask), ('density', density)):
		image.save(OUT / f'{name}.png')
	tools = grass.donor_tools()
	for shape in ('straight', 'curve_in', 'curve_out'):
		for rotation in ROTATIONS:
			grass.coast_mask(tools, shape, rotation).save(OUT / f'coast-{shape}-{rotation}.png')
	(OUT / 'manifest.json').write_text(json.dumps({
		'preview_only': True, 'material_pixels': SIZE, 'world_period_tiles': PERIOD,
		'variants': ['balanced', 'meadow'], 'native_tile_pixels': [128, 128],
		'sources': ['dist/previews/grass-types/*-material.png',
		            'dist/previews/classic-grass/ts_classic_hd{0,3}/straight/*/0@2x.png'],
		'licenses': 'CC0 base materials; CC BY-SA 3.0 Jana Weigel / Unknownscribe grass tufts',
		'coast_note': 'Coast geometry and sand retain the existing resolution.',
	}, indent=2) + '\n')
	print(OUT)


@lru_cache(maxsize=None)
def data(name):
	return Image.open(OUT / f'{name}.png').copy()


@lru_cache(maxsize=None)
def tuft_sprite(index, rotation, dry_level):
	rng = random.Random(index + 172)
	variant = rng.choice((0, 3)) # these native renders contain no flowers
	image = Image.open(ROOT / f'dist/previews/classic-grass/ts_classic_hd{variant}/straight/{rotation}/0@2x.png').convert('RGB')
	w, h = rng.randrange(12, 22), rng.randrange(14, 23)
	x, y = rng.randrange(48, 75), rng.randrange(78, 92)
	image = image.crop((x - w // 2, y - h // 2, x + (w + 1) // 2, y + (h + 1) // 2))
	image = ImageEnhance.Color(image).enhance(0.72)
	image = grass.recolor(image, (69 + dry_level * 10, 87 + dry_level * 2, 35 + dry_level * 7))
	# Retain native strand contrast but soften the patch's ground into its habitat.
	alpha = Image.new('L', image.size)
	px = alpha.load()
	for py in range(h):
		for pxx in range(w):
			d = math.hypot((pxx - w / 2) / (w / 2), (py - h / 2) / (h / 2))
			px[pxx, py] = round(210 * max(0, 1 - d) ** 0.65)
	image = image.convert('RGBA')
	image.putalpha(alpha)
	return image


@lru_cache(maxsize=8)
def texture(x, y, rotation=45, style='balanced'):
	image = grass.tile_texture(data('ground'), x, y, rotation=rotation, tint=False).convert('RGBA')
	ax, ay, bx, by = AXES[rotation]
	det = ax * by - ay * bx
	# Jittered world-space anchors are shared by adjacent tiles and all cameras.
	# Draw complete overlapping tufts before clipping the final ground diamond.
	anchors = []
	for gy in range((y - 1) * 4, (y + 2) * 4):
		for gx in range((x - 1) * 4, (x + 2) * 4):
			# Wrap seeds as well as material coordinates: pre-baked tiles must also
			# agree where the bounded library repeats in either world direction.
			period = data('ground').width // grass.CELL * 4
			sx, sy = gx % period, gy % period
			wx = (gx + grass.hash01(sx, sy, 31)) / 4
			wy = (gy + grass.hash01(sx, sy, 73)) / 4
			mx, my = int(wx * 64) % SIZE, int(wy * 64) % SIZE
			density = data('density').getpixel((mx, my)) / 255
			factor = 1.6 if style == 'meadow' else 1
			if style == 'mixed':
				factor = 1 + 0.6 * data('meadow').getpixel((mx, my)) / 255
			chance = (0.09 + density * 0.65) * factor
			if grass.hash01(sx, sy, 97) >= chance:
				continue
			u, v = 64 * (wx - x - 0.5), 64 * (wy - y - 0.5)
			px, py = 64 + (by * u - ay * v) / det, 94 + (-bx * u + ax * v) / det
			anchors.append((py, px, sx, sy, mx, my))
	for py, px, gx, gy, mx, my in sorted(anchors):
		dry = data('dry').getpixel((mx, my)) // 86
		index = int(grass.hash01(gx, gy, 153) * 24)
		sprite = tuft_sprite(index, rotation, dry)
		image.alpha_composite(sprite, (round(px - sprite.width / 2), round(py - sprite.height + 3)))
		if density_at(mx, my) > 0.4 and grass.hash01(gx, gy, 211) < 0.025:
			draw = ImageDraw.Draw(image)
			draw.line((px, py, px, py - 4), fill=(58, 78, 30, 255))
			draw.ellipse((px - 1, py - 5, px + 1, py - 3), fill=(181, 169, 117, 255))
	return image


def density_at(x, y):
	return data('density').getpixel((x, y)) / 255


def tile(x, y, shape='straight', orientation=45, camera=45, coast=False, style='balanced', beach=None):
	image = texture(x, y, camera, style).copy()
	if coast:
		angle = (orientation + camera - 45) % 360
		edge = data(f'coast-{shape}-{angle}')
		grass_layer = ImageChops.multiply(image.convert('RGB'), edge.convert('RGB')).convert('RGBA')
		grass_layer.putalpha(edge.getchannel('A'))
		if beach is None:
			beach = Image.open(SD_BEACH / f'straight/{angle}/0.png').convert('RGBA').resize(
				(128, 128), Image.Resampling.NEAREST)
		return Image.alpha_composite(beach, grass_layer)
	mask = Image.open(SD_BEACH / 'straight/45/0.png').getchannel('A').resize((128, 128), Image.Resampling.NEAREST)
	image.putalpha(mask)
	return image


if __name__ == '__main__':
	prepare()
