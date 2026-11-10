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

import argparse
import glob
import os

import numpy as np
from PIL import Image, ImageFilter, ImageOps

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


def render(src, dst, style, phase=None):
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
	static_water = water * (1 - foam) + FOAM * foam
	if phase is None:
		water = static_water
	else:
		# Move the painted water slightly along the shoreline's depth gradient.
		# Only the narrow band of shallows moves; the sand and tile silhouette stay put.
		gy, gx = np.gradient(t)
		length = np.maximum(np.hypot(gx, gy), 0.02)
		y, x = np.indices(t.shape, dtype=float)
		displacement = 0.8 * np.sin(phase)
		sx = (x - displacement * gx / length).clip(0, t.shape[1] - 1)
		sy = (y - displacement * gy / length).clip(0, t.shape[0] - 1)
		x0, y0 = sx.astype(int), sy.astype(int)
		x1 = np.minimum(x0 + 1, t.shape[1] - 1)
		y1 = np.minimum(y0 + 1, t.shape[0] - 1)
		fx, fy = (sx - x0)[..., None], (sy - y0)[..., None]
		shifted = ((water[y0, x0] * (1 - fx) + water[y0, x1] * fx) * (1 - fy)
		           + (water[y1, x0] * (1 - fx) + water[y1, x1] * fx) * fy)
		wet = np.exp(-((t - 1.3) / 0.23) ** 2)[..., None]
		water += (shifted - water) * wet

		# A broken, soft wave approaches the beach, then fades as it recedes.
		crest = style['foam_at'] - 0.15 + 0.13 * np.sin(phase)
		band = np.exp(-((t - crest) / (style['foam_width'] * 0.85)) ** 2)
		strength = style['foam'] * (0.65 + 0.25 * np.cos(phase))
		foam = (band * (0.55 + grain / 18.0)).clip(0, 1)[..., None] * strength
		water = water * (1 - foam) + FOAM * foam

		# Adjacent tiles can have different animation phases. Keep their shared
		# edges identical to the static artwork to avoid visible seams.
		mask = ImageOps.expand(Image.fromarray(alpha.astype(np.uint8)), 4, fill=0)
		inner = np.asarray(mask.filter(ImageFilter.MinFilter(3)))[4:-4, 4:-4] == 255
		fade = np.asarray(mask.filter(ImageFilter.MinFilter(7)).filter(
			ImageFilter.GaussianBlur(1.5)), dtype=float)[4:-4, 4:-4] / 255
		fade *= inner
		fade *= (t < 1.7)
		water = static_water + (water - static_water) * fade[..., None]

	out = np.dstack([water.clip(0, 255), alpha])
	Image.fromarray(out.astype(np.uint8), 'RGBA').save(dst)


def main(src_root, dst_root, style_name=DEFAULT_STYLE):
	style = STYLES[style_name]
	for name in SETS:
		for src in sorted(glob.glob(os.path.join(src_root, name, '*', '*', '0.png'))):
			dst = os.path.join(dst_root, os.path.relpath(src, src_root))
			render(src, dst, style)


def animate_coast(src_root, dst_root, style_name=DEFAULT_STYLE):
	"""Generate a 3.84 second loop from the same originals as the static water.

	Run with --animate-coast before the three positional arguments documented above.
	Only Pillow and numpy are needed to regenerate the checked-in artwork; neither
	this generator nor numpy is used while playing the game.
	"""
	style = STYLES[style_name]
	source_set = 'ts_beach-shallow0'
	target_set = 'ts_beach-shallow-waves0'
	for src in sorted(glob.glob(os.path.join(src_root, source_set, '*', '*', '0.png'))):
		relative = os.path.relpath(os.path.dirname(src), os.path.join(src_root, source_set))
		directory = os.path.join(dst_root, target_set, relative)
		os.makedirs(directory, exist_ok=True)
		for frame in range(24):
			render(src, os.path.join(directory, f'{frame}.png'), style, 2 * np.pi * frame / 24)
		marker = os.path.join(os.path.dirname(directory), 'tm_3840')
		os.makedirs(marker, exist_ok=True)
		with open(os.path.join(marker, '.keepme'), 'w'):
			pass


if __name__ == '__main__':
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument('--animate-coast', action='store_true')
	parser.add_argument('src_root')
	parser.add_argument('dst_root')
	parser.add_argument('style_name', nargs='?', default=DEFAULT_STYLE, choices=STYLES)
	args = parser.parse_args()
	generate = animate_coast if args.animate_coast else main
	generate(args.src_root, args.dst_root, args.style_name)
