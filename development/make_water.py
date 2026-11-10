#!/usr/bin/env python3
"""Generate the water ground tiles (content/gfx/base/moderate/ts_{deep,shallow,shallow-deep,beach-shallow}0)
from the original Unknown Horizons tiles.

The water depth of every pixel is estimated from the colour of the original tile
(deep blue -> shallow green -> sand), smoothed, and painted with a new palette.
The fine painted grain of the original is kept, a soft ripple pattern is added
that repeats once per map cell (so neighbouring tiles join without seams), foam
marks the shore.

	mkdir -p /tmp/water-orig && git archive 36c33abf8 content/gfx/base/moderate | tar -x -C /tmp/water-orig
	uv run --no-project --with numpy --with pillow python development/make_water.py \
		/tmp/water-orig/content/gfx/base/moderate content/gfx/base/moderate
"""

import glob
import math
import os
import sys

import numpy as np
from PIL import Image

SETS = ('ts_deep0', 'ts_shallow0', 'ts_shallow-deep0', 'ts_beach-shallow0')

# depth scale t: 0 deep sea, 1 shallow water, 2 sand (anchors in the original tiles)
ANCHOR_RB = (-88.0, -15.0, 50.0)   # red minus blue of deep, shallow, sand

# new palette: (t, rgb)
PALETTE = [
	(0.00, (22, 86, 128)),
	(0.45, (28, 112, 146)),
	(0.85, (52, 152, 160)),
	(1.10, (92, 178, 168)),
	(1.40, (158, 200, 176)),
	(1.60, (196, 206, 178)),
]
FOAM = np.array((236, 242, 236), float)
SAND_FROM = 1.55   # above this the original (sand) shows through fully at 1.75
SAND_TO = 1.75


def depth_from_colour(rgb):
	rb = rgb[..., 0] - rgb[..., 2]
	d, s, b = ANCHOR_RB
	return np.where(rb < s, (rb - d) / (s - d), 1 + (rb - s) / (b - s)).clip(0, 2)


def palette(t):
	ts = np.array([p[0] for p in PALETTE])
	cols = np.array([p[1] for p in PALETTE], float)
	return np.stack([np.interp(t, ts, cols[:, c]) for c in range(3)], axis=-1)


def cell_coords(width, height, top_x, top_y, cell_w=64):
	"""Map cell coordinates (u, v) of every pixel; whole numbers at cell corners."""
	y, x = np.mgrid[0:height, 0:width].astype(float)
	dx = (x + 0.5 - top_x) / cell_w
	dy = (y + 0.5 - top_y) / (cell_w / 2)
	return dy / 2 + dx, dy / 2 - dx


def ripples(u, v):
	"""Soft wave crests, periodic with one map cell (integer frequencies only)."""
	tau = 2 * math.pi
	warp = 0.08 * np.sin(tau * (u + 2 * v)) + 0.06 * np.sin(tau * (3 * u - v))
	w = (np.sin(tau * (2 * u + 3 * v + warp)) * 0.55
	     + np.sin(tau * (4 * u - 1 * v - warp)) * 0.30
	     + np.sin(tau * (5 * u + 5 * v + 2 * warp)) * 0.15)
	# sharpen into thin bright crests
	return np.clip(w, 0, None) ** 4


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


def grain(rgb, alpha):
	"""The original's fine texture: deviation of the luminance from its blurred self."""
	lum = rgb.mean(axis=-1)
	return (lum - smooth(lum, alpha, 3)) * (alpha > 0)


def render(src, dst):
	img = np.asarray(Image.open(src).convert('RGBA')).astype(float)
	rgb, alpha = img[..., :3], img[..., 3]
	h, w = alpha.shape
	big = w > 64
	if big:   # deep sea: a 10x10 cell diamond with its top corner at (w/2, 0)
		u, v = cell_coords(w, h, w / 2, 0)
		t = np.zeros_like(alpha)
	else:     # one cell, diamond in the lower half
		u, v = cell_coords(w, h, w / 2, h / 2)
		t = smooth(depth_from_colour(rgb), alpha, 2.5)

	water = palette(t)
	water += grain(rgb, alpha)[..., None] * 0.55
	shade = np.interp(t, (0, 1.2, 1.5), (1.0, 0.7, 0.0))   # ripples fade out on the shore
	water += ripples(u, v)[..., None] * 24 * shade[..., None]

	# foam: a broken band just before the sand
	foam_band = np.exp(-((t - 1.47) / 0.07) ** 2)
	broken = 0.55 + 0.45 * np.sin(2 * math.pi * (3 * u + 2 * v) + 2.0 * np.sin(2 * math.pi * (u - 3 * v)))
	foam = (foam_band * broken).clip(0, 1)[..., None] * 0.8
	water = water * (1 - foam) + FOAM * foam

	sand = ((t - SAND_FROM) / (SAND_TO - SAND_FROM)).clip(0, 1)[..., None]
	out_rgb = water * (1 - sand) + rgb * sand
	out = np.dstack([out_rgb.clip(0, 255), alpha])
	Image.fromarray(out.astype(np.uint8), 'RGBA').save(dst)


def main(src_root, dst_root):
	for name in SETS:
		for src in sorted(glob.glob(os.path.join(src_root, name, '*', '*', '0.png'))):
			dst = os.path.join(dst_root, os.path.relpath(src, src_root))
			render(src, dst)


if __name__ == '__main__':
	main(sys.argv[1], sys.argv[2])
