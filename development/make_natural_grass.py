#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later

"""Install bounded native HD habitats blending the approved B/C grass densities.

Twelve world tiles per axis, without mirrored quadrants. Crop transparent tops
to reduce terrain atlas memory; place_image retains the exact ground anchor.
"""

import argparse
import json
import re
from pathlib import Path

from PIL import Image, ImageChops, ImageEnhance

from development import preview_grass_types as source, preview_natural_grass as natural
from development.make_hd_sand import shared_beach

PERIOD = 12
BASE = Path('content/gfx/base/moderate')
OUT = Path('dist/previews/natural-grass-installed')


def prepare():
	OUT.mkdir(parents=True, exist_ok=True)
	natural.OUT = OUT.resolve()
	natural.SIZE = PERIOD * source.CELL
	natural.data.cache_clear()
	natural.tuft_sprite.cache_clear()
	natural.texture.cache_clear()
	size = natural.SIZE
	previous = Path('dist/previews/grass-types')
	base = source.repeat(Image.open(previous / 'fresh-material.png').convert('RGB'), size)
	base = source.recolor(ImageEnhance.Contrast(base).enhance(0.82), (66, 82, 38))
	dry = source.repeat(source.recolor(Image.open(previous / 'dry-material.png').convert('RGB'), (99, 94, 53)), size)
	soil = Image.open(source.SOURCES[1]).convert('RGB').resize((1024, 1024), Image.Resampling.LANCZOS)
	# Fine soil detail stays at its native sampling scale.
	soil = source.repeat(source.recolor(soil, (84, 76, 49)), size)
	def noise(seed, octaves):
		return natural.blend_noise(seed, tuple(max(2, round(n * size / 2048)) for n in octaves))
	dry_mask = natural.ramp(noise(8107, (6, 13, 31, 79)), 107, 174, 225)
	soil_mask = ImageChops.multiply(dry_mask, natural.ramp(noise(1317, (11, 29, 83)), 137, 199, 175))
	ground = Image.composite(dry, base, dry_mask)
	ground = Image.composite(soil, ground, soil_mask)
	light = noise(337, (4, 19, 67)).point(lambda value: round(230 + value * 25 / 255))
	ground = ImageChops.multiply(ground, light.convert('RGB'))
	density = natural.ramp(noise(5103, (9, 23, 53)), 105, 175)
	density = ImageChops.multiply(density, dry_mask.point(lambda value: 255 - round(value * 0.65)))
	meadow = natural.ramp(noise(7331, (5, 13, 37)), 105, 165)
	for name, image in (('ground', ground), ('dry', dry_mask), ('density', density), ('meadow', meadow)):
		image.save(OUT / f'{name}.png')
	# Copy existing coast geometry. Their colors, masks and sand are unchanged.
	for path in Path('dist/previews/natural-grass').glob('coast-*.png'):
		(OUT / path.name).write_bytes(path.read_bytes())
	return meadow


def save(image, path, top):
	# Ground art is anchored relative to its bottom edge. Top-only cropping and
	# place_image's width/height formula preserve its position in both loaders.
	assert image.getchannel('A').crop((0, 0, 128, top)).getbbox() is None, path
	path.parent.mkdir(parents=True, exist_ok=True)
	image.crop((0, top, 128, 128)).save(path, optimize=True)


def main():
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument('--coast-only', type=Path, metavar='DESTINATION',
	                    help='write only the new coast sprites to a staging directory')
	options = parser.parse_args()
	meadow = prepare()
	beach = shared_beach()
	destination = options.coast_only or BASE
	frames = 0
	for x in range(PERIOD):
		for y in range(PERIOD):
			index = x * PERIOD + y
			for camera in source.ROTATIONS:
				if options.coast_only is None:
					image = natural.tile(x, y, camera=camera, style='mixed')
					save(image, destination / f'ts_habitat{index}/straight/{camera}/0@2x.png', 60)
					frames += 1
				for orientation in source.ROTATIONS:
					for shape in ('straight', 'curve_in', 'curve_out'):
						image = natural.tile(x, y, shape, orientation, camera, coast=True, style='mixed', beach=beach)
						save(image, destination / f'ts_habitatcoast{index}_r{orientation}/{shape}/{camera}/0@2x.png', 48)
						frames += 1
		print(f'Generated row {x + 1}/{PERIOD}', flush=True)
	if options.coast_only is not None:
		print(f'Staged {frames} native HD coast tiles.')
		return
	path = Path('content/game.sql')
	sql = re.sub(r'^INSERT INTO "tile_set" VALUES\([34],.*\);\n', '', path.read_text(), flags=re.MULTILINE)
	entries = []
	for index in range(PERIOD ** 2):
		entries.append(f'INSERT INTO "tile_set" VALUES(3, \'ts_habitat{index}\');')
		for orientation in source.ROTATIONS:
			entries.append(f'INSERT INTO "tile_set" VALUES(4, \'ts_habitatcoast{index}_r{orientation}\');')
	anchor = 'INSERT INTO "tile_set" VALUES(2, \'ts_shallow-deep0\');'
	assert anchor in sql
	path.write_text(sql.replace(anchor, anchor + '\n' + '\n'.join(entries)))
	(OUT / 'manifest.json').write_text(json.dumps({
		'period': PERIOD, 'frames': frames, 'land_pixels': [128, 68],
		'coast_pixels': [128, 80], 'logical_scale': 0.5,
		'density': 'continuous B-to-C mixture, 1.0 to 1.6 tuft probability multiplier',
		'meadow_mask_range': meadow.getextrema(),
		'derived_art_license': 'CC BY-SA 3.0',
	}, indent=2) + '\n')
	print(f'Installed {frames} native HD terrain frames.')


if __name__ == '__main__':
	main()
