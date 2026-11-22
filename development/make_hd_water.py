#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Bake native @2x water surfaces and 24-frame surf from original shore guides.

Original SD artwork supplies only coastline coverage, low-frequency depth/colour
and the unchanged dry sand. Water normals, reflected light and broken foam are
sampled analytically at the output resolution, rather than enlarging SD detail.
Uses the same mixed palette, 3.84s loop and tile IDs as make_water.py.

Recover the original guides from git revision 36c33abf8 (not recoloured tiles).
Example: uv run --no-project --with numpy --with pillow python
  development/make_hd_water.py external/uh-gfx/water/original-36c33abf8 /tmp/hd-water
"""

import argparse
from pathlib import Path

import numpy as np
from make_water import FOAM, ORIGINAL, STYLES, depth_from_colour, interpolate, smooth
from PIL import Image, ImageFilter, ImageOps

SETS = ('ts_deep0', 'ts_shallow0', 'ts_shallow-deep0', 'ts_beach-shallow-waves0')
FRAMES = 24
DURATION = 3840


def upsample(field):
	"""Reconstruct a continuous guide, never the final water surface texture."""
	image = Image.fromarray(field.astype(np.float32))
	return np.asarray(image.resize((image.width * 2, image.height * 2), Image.Resampling.BICUBIC))


def surface(width, height):
	"""Periodic world-plane waves: adjacent tile origins differ by integral u/v.

	Evaluate at native pixel centres. Frequencies are integral in the isometric
	ground basis, so tiles meet without resetting the fine water normals.
	"""
	y, x = np.indices((height, width), dtype=float)
	x, y = (x + .5) / 2, (y + .5) / 2
	u, v = x / 64 + y / 32, -x / 64 + y / 32
	wave = np.zeros_like(x)
	for a, b, weight, phase in ((2, 1, .55, .4), (3, -2, .3, 1.9),
	                             (7, 3, .3, 3.2), (11, -5, .16, 2.1),
	                             (19, -8, .08, 1.3)):
		warp = .35 * np.sin(2 * np.pi * (u - v) + phase)
		wave += weight * np.sin(2 * np.pi * (a * u + b * v) + phase + warp)
	# A narrow reflected crest, with subdued troughs, rather than random grain.
	light = 8.0 * wave + 12.0 * np.maximum(wave - .2, 0) ** 3
	broken = .5 + .25 * np.sin(2 * np.pi * (13 * u + 7 * v) + .7)
	broken += .25 * np.sin(2 * np.pi * (5 * u - 11 * v) + 2.3)
	return light, broken


def guides(path):
	image = Image.open(path).convert('RGBA')
	pixels = np.asarray(image, dtype=float)
	rgb, alpha = pixels[..., :3], pixels[..., 3]
	depth = upsample(smooth(depth_from_colour(rgb), alpha, 1.0)).clip(0, 2)
	# Remove the old pixel-scale painted water texture before synthesising detail.
	broad = np.stack([upsample(smooth(rgb[..., c], alpha, 2.0)) for c in range(3)], axis=-1)
	paint = np.asarray(image.resize((image.width * 2, image.height * 2), Image.Resampling.BICUBIC), dtype=float)[..., :3]
	coverage = image.getchannel('A').resize((image.width * 2, image.height * 2), Image.Resampling.NEAREST)
	return depth, broad, paint, coverage


def render(path, destination, animated=False):
	depth, broad, paint, alpha = guides(path)
	style = STYLES['mix']
	light, broken = surface(alpha.width, alpha.height)
	water = broad + interpolate(style['palette'], depth) - interpolate(ORIGINAL, depth)
	wet = np.clip((1.8 - depth) / .3, 0, 1)[..., None]
	# Dry sand stays compatible with the surrounding existing beach artwork.
	base = paint * (1 - wet) + (water + light[..., None] * np.array((.75, .95, 1.0))) * wet
	# Freeze the border in every phase: neighbours have independent surf phases.
	padded = ImageOps.expand(alpha, 8)
	inner = padded.filter(ImageFilter.MinFilter(13)).filter(ImageFilter.GaussianBlur(2))
	fade = np.asarray(inner, dtype=float)[8:-8, 8:-8] / 255
	protected = np.asarray(padded.filter(ImageFilter.MinFilter(7)))[8:-8, 8:-8] == 255
	fade *= protected
	count = FRAMES if animated else 1
	for frame in range(count):
		phase = 2 * np.pi * frame / FRAMES if animated else 0
		crest = style['foam_at'] - .15 + .13 * np.sin(phase)
		band = np.exp(-((depth - crest) / (style['foam_width'] * .85)) ** 2)
		strength = style['foam'] * (.65 + .25 * np.cos(phase))
		foam = (band * (.35 + .6 * broken) * strength)[..., None]
		# Subtle displacement of reflected crests accompanies advancing foam.
		shimmer = (.9 * np.sin(phase) * light * np.exp(-((depth - 1.3) / .23) ** 2))[..., None]
		result = (base + shimmer) * (1 - foam) + FOAM * foam
		result = base + (result - base) * fade[..., None]
		result = np.dstack((np.rint(result).clip(0, 255).astype(np.uint8), np.asarray(alpha)))
		destination.mkdir(parents=True, exist_ok=True)
		Image.fromarray(result).save(destination / f'{frame}@2x.png', optimize=True)
	if animated:
		marker = destination.parent / f'tm_{DURATION}'
		marker.mkdir(exist_ok=True)
		(marker / '.keepme').touch()


def main(source, destination):
	for name in SETS:
		guide = 'ts_beach-shallow0' if name == SETS[-1] else name
		for path in sorted((source / guide).glob('*/*/0.png')):
			target = destination / name / path.parent.relative_to(source / guide)
			render(path, target, animated=name == SETS[-1])
	print('Generated308 native HD water/surf frames.')


if __name__ == '__main__':
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument('source', type=Path)
	parser.add_argument('destination', type=Path)
	args = parser.parse_args()
	main(args.source, args.destination)
