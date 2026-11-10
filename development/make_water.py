#!/usr/bin/env python3
"""Generate the water ground tiles (content/gfx/base/moderate/ts_{deep,shallow,shallow-deep,beach-shallow}0)
from the original Unknown Horizons tiles.

The water depth of every pixel is estimated from the colour of the original tile
(deep blue -> shallow green -> sand), smoothed, and painted with a new palette.
The fine painted grain of the original is kept, a soft ripple pattern is added
that repeats once per map cell (so neighbouring tiles join without seams), foam
marks the shore.

With FRAMES > 1 every tile becomes an animation looping in DURATION_MS (the
ripples travel a whole number of wavelengths per loop, the surf breathes).
The game cannot show animated ground tiles yet: tiles whose FIFE object has an
action are drawn half a cell off in some rotations. Until that is solved FRAMES is 1.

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
	(0.50, (30, 114, 148)),
	(1.00, (66, 160, 164)),
	(1.30, (120, 190, 172)),
	(1.55, (186, 204, 178)),
]
FOAM = np.array((236, 242, 236), float)
FRAMES = 1
DURATION_MS = 4000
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


def ripples(u, v, phase=0.0):
	"""Soft wave crests, periodic with one map cell (integer frequencies only).
	`phase` 0..1 is the time in the animation loop; every wave moves a whole number
	of wavelengths per loop."""
	tau = 2 * math.pi
	p = tau * phase
	warp = 0.08 * np.sin(tau * (u + 2 * v) + p) + 0.06 * np.sin(tau * (3 * u - v) - p)
	w = (np.sin(tau * (2 * u + 3 * v + warp) - p) * 0.55
	     + np.sin(tau * (4 * u - 1 * v - warp) - 2 * p) * 0.30
	     + np.sin(tau * (5 * u + 5 * v + 2 * warp) + p) * 0.15)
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


def render(src, dst, phase=0.0):
	img = np.asarray(Image.open(src).convert('RGBA')).astype(float)
	rgb, alpha = img[..., :3], img[..., 3]
	h, w = alpha.shape
	big = w > 64
	if big:   # deep sea: a 10x10 cell diamond with its top corner at (w/2, 0)
		u, v = cell_coords(w, h, w / 2, 0)
	else:     # one cell, diamond in the lower half
		u, v = cell_coords(w, h, w / 2, h / 2)
	# depth per pixel from the colour, smoothed only a little: the originals already
	# match along the tile edges, a wide blur inside each tile would break that
	t = smooth(depth_from_colour(rgb), alpha, 1.0)

	water = palette(t)
	water += grain(rgb, alpha)[..., None] * 0.55
	shade = np.interp(t, (0, 1.2, 1.5), (1.0, 0.7, 0.0))   # ripples fade out on the shore
	water += ripples(u, v, phase)[..., None] * 24 * shade[..., None]

	# foam: a broken band just before the sand that rolls in and out
	wave = math.sin(2 * math.pi * phase)
	foam_band = np.exp(-((t - 1.46 - 0.04 * wave) / (0.07 + 0.015 * wave)) ** 2)
	broken = 0.55 + 0.45 * np.sin(2 * math.pi * (3 * u + 2 * v + phase)
	                              + 2.0 * np.sin(2 * math.pi * (u - 3 * v)))
	foam = (foam_band * broken).clip(0, 1)[..., None] * 0.8
	water = water * (1 - foam) + FOAM * foam

	sand = ((t - SAND_FROM) / (SAND_TO - SAND_FROM)).clip(0, 1)[..., None]
	out_rgb = water * (1 - sand) + rgb * sand
	out = np.dstack([out_rgb.clip(0, 255), alpha])
	Image.fromarray(out.astype(np.uint8), 'RGBA').save(dst)


def main(src_root, dst_root):
	for name in SETS:
		for src in sorted(glob.glob(os.path.join(src_root, name, '*', '*', '0.png'))):
			rotation_dir = os.path.dirname(os.path.join(dst_root, os.path.relpath(src, src_root)))
			for old in glob.glob(os.path.join(rotation_dir, '*.png')):
				os.remove(old)
			for frame in range(FRAMES):
				render(src, os.path.join(rotation_dir, f'{frame}.png'), frame / FRAMES)
			# the animation length of a shape: an empty file tm_<milliseconds> next to the rotations
			shape_dir = os.path.dirname(rotation_dir)
			for old in glob.glob(os.path.join(shape_dir, 'tm_*')):
				os.remove(old)
			if FRAMES > 1:
				open(os.path.join(shape_dir, f'tm_{DURATION_MS}'), 'w').close()


if __name__ == '__main__':
	main(sys.argv[1], sys.argv[2])
