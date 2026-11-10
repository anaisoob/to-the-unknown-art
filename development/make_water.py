#!/usr/bin/env python3
"""Generate the water ground tiles (content/gfx/base/moderate/ts_{deep,shallow,shallow-deep,beach-shallow}0)
from the original Unknown Horizons tiles, in one of several STYLES.

The water depth of every pixel is estimated from the colour of the original tile
(deep blue -> shallow green -> sand). Every pixel keeps the painted texture of
the original: it is shifted by the difference between the style's colour and the
original's colour at that depth. Foam along the beach is broken up by the
original's own texture, so it shows no repeating pattern. The sand stays as it is.

	mkdir -p /tmp/water-orig && git archive 36c33abf8 content/gfx/base/moderate | tar -x -C /tmp/water-orig
	uv run --no-project --with numpy --with pillow python development/make_water.py \\
		/tmp/water-orig/content/gfx/base/moderate content/gfx/base/moderate [style]
"""

import glob
import os
import sys

import numpy as np
from PIL import Image

SETS = ('ts_deep0', 'ts_shallow0', 'ts_shallow-deep0', 'ts_beach-shallow0')

# depth scale t: 0 deep sea, 1 shallow water, 2 sand (anchors in the original tiles)
ANCHOR_RB = (-88.0, -15.0, 50.0)   # red minus blue of deep, shallow, sand
ORIGINAL = [(0.0, (49, 105, 139)), (1.0, (126, 152, 143)), (2.0, (194, 181, 144))]

STYLES = {
	# close to the original, clearer shallows where the sand shows through
	'natural': {
		'palette': [(0.0, (44, 100, 140)), (0.6, (50, 118, 150)), (1.0, (96, 158, 156)),
		            (1.35, (150, 178, 156)), (1.75, (194, 181, 144))],
		'foam': 0.55, 'foam_at': 1.45, 'foam_width': 0.09,
	},
	# bright turquoise lagoon
	'lagoon': {
		'palette': [(0.0, (34, 104, 156)), (0.6, (40, 134, 168)), (1.0, (70, 180, 178)),
		            (1.35, (140, 204, 184)), (1.75, (194, 181, 144))],
		'foam': 0.7, 'foam_at': 1.45, 'foam_width': 0.08,
	},
	# dark green-blue open sea, emerald shallows
	'deep': {
		'palette': [(0.0, (26, 76, 104)), (0.6, (32, 100, 116)), (1.0, (58, 146, 132)),
		            (1.35, (128, 176, 150)), (1.75, (194, 181, 144))],
		'foam': 0.6, 'foam_at': 1.45, 'foam_width': 0.08,
	},
	# the open sea of 'natural', the shallows and surf of 'lagoon'
	'mix': {
		'palette': [(0.0, (44, 100, 140)), (0.6, (42, 124, 160)), (1.0, (70, 180, 178)),
		            (1.35, (140, 204, 184)), (1.75, (194, 181, 144))],
		'foam': 0.7, 'foam_at': 1.45, 'foam_width': 0.08,
	},
}
DEFAULT_STYLE = 'mix'
FOAM = np.array((238, 240, 232), float)


def depth_from_colour(rgb):
	rb = rgb[..., 0] - rgb[..., 2]
	d, s, b = ANCHOR_RB
	return np.where(rb < s, (rb - d) / (s - d), 1 + (rb - s) / (b - s)).clip(0, 2)


def interpolate(points, t):
	ts = np.array([p[0] for p in points])
	cols = np.array([p[1] for p in points], float)
	return np.stack([np.interp(t, ts, cols[:, c]) for c in range(3)], axis=-1)


def blur(field, radius):
	"""Separable gaussian blur of a 2D array (edges padded with the nearest value)."""
	r = int(3 * radius) + 1
	k = np.exp(-0.5 * (np.arange(-r, r + 1) / radius) ** 2)
	k /= k.sum()
	padded = np.pad(field, r, mode='edge')
	rows = np.apply_along_axis(lambda line: np.convolve(line, k, mode='valid'), 1, padded)
	return np.apply_along_axis(lambda line: np.convolve(line, k, mode='valid'), 0, rows)


def smooth(field, alpha, radius):
	"""Blur only over the opaque part of the tile."""
	mask = (alpha > 0).astype(float)
	return blur(field * mask, radius) / np.maximum(blur(mask, radius), 1e-6)


def render(src, dst, style):
	img = np.asarray(Image.open(src).convert('RGBA')).astype(float)
	rgb, alpha = img[..., :3], img[..., 3]
	# depth per pixel from the colour, smoothed only a little: the originals already
	# match along the tile edges, a wide blur inside each tile would break that
	t = smooth(depth_from_colour(rgb), alpha, 1.0)

	# keep the painted texture, move its colour to the style's colour at this depth
	water = rgb + interpolate(style['palette'], t) - interpolate(ORIGINAL, t)

	# foam just before the sand, broken up by the original's own texture
	lum = rgb.mean(axis=-1)
	grain = lum - smooth(lum, alpha, 2.0)
	band = np.exp(-((t - style['foam_at']) / style['foam_width']) ** 2)
	foam = (band * (0.55 + grain / 18.0)).clip(0, 1)[..., None] * style['foam']
	water = water * (1 - foam) + FOAM * foam

	out = np.dstack([water.clip(0, 255), alpha])
	Image.fromarray(out.astype(np.uint8), 'RGBA').save(dst)


def main(src_root, dst_root, style_name=DEFAULT_STYLE):
	style = STYLES[style_name]
	for name in SETS:
		for src in sorted(glob.glob(os.path.join(src_root, name, '*', '*', '0.png'))):
			dst = os.path.join(dst_root, os.path.relpath(src, src_root))
			render(src, dst, style)


if __name__ == '__main__':
	main(*sys.argv[1:4])
