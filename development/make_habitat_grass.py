#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later

"""Bake the approved grass mixture into a bounded shared @2x terrain library.

Reuses preview_grass_types' CC0 materials and polyhaven-trees coastline algorithm.
An 8x8 repeating world-space material gives 64 land patterns, plus the coastline
shapes/orientations. Camera views are projected from the same world material.
Tree litter is a separate shared soft decal; it is never baked into savegames.
"""

import math
import random
import re
from pathlib import Path

import preview_grass_types as preview
from PIL import Image, ImageChops, ImageOps

PERIOD = 8 # keep in sync with horizons/world/grass.py
BASE = Path('content/gfx/base/moderate')


def save(image, path):
	path.parent.mkdir(parents=True, exist_ok=True)
	image.save(path, optimize=True)


def habitat_material(materials):
	# Mirroring a native-resolution quadrant closes both repeating edges without
	# enlarging source pixels. Broad masks keep the main grass calm around buildings.
	size = PERIOD * preview.CELL // 2
	def mask(seed, threshold, gain):
		rng = random.Random(seed)
		image = Image.new('L', (4, 4))
		image.putdata([rng.randrange(256) for _ in range(16)])
		return image.resize((size, size), Image.Resampling.BICUBIC).point(
			lambda value: max(0, min(190, round((value - threshold) * gain))))
	box = (0, 0, size, size)
	quarter = Image.composite(materials['dry'].crop(box), materials['fresh'].crop(box), mask(7, 80, 1.6))
	quarter = Image.composite(materials['flowers'].crop(box), quarter, mask(9, 135, 2.2))
	half = Image.new('RGB', (size * 2, size))
	half.paste(quarter, (0, 0))
	half.paste(ImageOps.mirror(quarter), (size, 0))
	image = Image.new('RGB', (size * 2, size * 2))
	image.paste(half, (0, 0))
	image.paste(ImageOps.flip(half), (0, size))
	return image


def tree_litter(material):
	image = material.transform((512, 320), Image.Transform.AFFINE,
	                           (0.5, -1, 576, 0.5, 1, 192), Image.Resampling.BILINEAR).convert('RGBA')
	alpha = Image.new('L', image.size)
	px = alpha.load()
	for y in range(image.height):
		for x in range(image.width):
			wx = (0.5 * (x - 256) - (y - 192)) / 64
			wy = (0.5 * (x - 256) + (y - 192)) / 64
			distance = math.hypot(wx, wy)
			weight = min(1, max(0, (2.6 - distance) / 1.7))
			weight = weight * weight * (3 - 2 * weight)
			px[x, y] = round(185 * weight)
	image.putalpha(alpha)
	return image


def main():
	materials = {name: Image.open(preview.OUT / f'{name}-material.png').convert('RGB') for name in preview.STYLES}
	material = habitat_material(materials)
	tools = preview.donor_tools()
	mask = Image.open(BASE / 'ts_beach0/straight/45/0.png').getchannel('A').resize((128, 128), Image.Resampling.NEAREST)
	coasts = {(shape, rotation): preview.coast_mask(tools, shape, rotation)
	          for shape in ('straight', 'curve_in', 'curve_out') for rotation in preview.ROTATIONS}
	beaches = {r: Image.open(BASE / f'ts_beach0/straight/{r}/0.png').convert('RGBA').resize((128, 128), Image.Resampling.NEAREST)
	           for r in preview.ROTATIONS}
	for x in range(PERIOD):
		for y in range(PERIOD):
			index = x * PERIOD + y
			for camera in preview.ROTATIONS:
				texture = preview.tile_texture(material, x, y, rotation=camera, tint=False)
				land = texture.copy()
				land.putalpha(mask)
				save(land, BASE / f'ts_habitat{index}/straight/{camera}/0@2x.png')
				for orientation in preview.ROTATIONS:
					image_angle = (orientation + camera - 45) % 360
					for shape in ('straight', 'curve_in', 'curve_out'):
						edge = coasts[shape, image_angle]
						grass = ImageChops.multiply(texture, edge.convert('RGB')).convert('RGBA')
						grass.putalpha(edge.getchannel('A'))
						image = Image.alpha_composite(beaches[image_angle], grass)
						save(image, BASE / f'ts_habitatcoast{index}_r{orientation}/{shape}/{camera}/0@2x.png')
	patch = tree_litter(materials['forest'])
	for rotation in preview.ROTATIONS:
		save(patch, Path(f'content/gfx/terrain/ambient/as_forest_litter0/idle/{rotation}/0@2x.png'))
	path = Path('content/game.sql')
	sql = re.sub(r'^INSERT INTO "tile_set" VALUES\([34],.*\);\n', '', path.read_text(), flags=re.MULTILINE)
	entries = []
	for index in range(PERIOD * PERIOD):
		entries.append(f'INSERT INTO "tile_set" VALUES(3, \'ts_habitat{index}\');')
		for orientation in preview.ROTATIONS:
			entries.append(f'INSERT INTO "tile_set" VALUES(4, \'ts_habitatcoast{index}_r{orientation}\');')
	anchor = 'INSERT INTO "tile_set" VALUES(2, \'ts_shallow-deep0\');'
	assert anchor in sql
	path.write_text(sql.replace(anchor, anchor + '\n' + '\n'.join(entries)))
	print('Generated 64 land patterns, 256 oriented coast sets and shared tree litter.')


if __name__ == '__main__':
	main()
