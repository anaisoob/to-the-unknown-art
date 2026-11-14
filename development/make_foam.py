#!/usr/bin/env python3
"""Generate the foam patches that moving ships leave in the water
(content/gfx/units/water/as_foam0, used by horizons/world/wakes.py).

A patch is a round splash of foam lying flat on the water (drawn isometric, twice
as wide as high) that spreads out, breaks up into lace and fades away. The two
actions are the same patch in two sizes: 'foam' for ships, 'foam_small' for the
fishing boats. The eight "rotations" of an action are eight differently broken up
patches: the game picks one at random by the facing of the patch.

	uv run --no-project --with numpy --with pillow python development/make_foam.py
"""

import math
import os
import shutil

import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(__file__), '..', 'content', 'gfx', 'units', 'water', 'as_foam0')

FRAMES = 14
DURATION_MS = 2100 # keep in sync with LIFETIME in horizons/world/wakes.py
TILE_PX = 64 / math.sqrt(2) # screen pixels of one tile along a map axis (zoom 1)
FOAM = (238, 242, 240)

# action: (radius in tiles at the start, at the end, image width)
SIZES = {
	'foam': (0.32, 0.8, 80),
	'foam_small': (0.14, 0.36, 40),
}


def noise(rng, size, scales):
	"""Smooth random field in [0, 1]: a sum of upscaled random grids."""
	field = np.zeros((size, size))
	for cells, weight in scales:
		grid = rng.random((cells, cells))
		img = Image.fromarray((grid * 255).astype(np.uint8)).resize((size, size), Image.BICUBIC)
		field += weight * np.asarray(img, float) / 255
	field -= field.min()
	return field / field.max()


def patch(width, r0, r1, seed):
	"""The frames of one foam patch, RGBA images of width x width/2."""
	height = width // 2
	rng = np.random.default_rng(seed)
	grid = 96 # resolution of the noise on the ground, covering 2 x r1 tiles
	bubbles = noise(rng, grid, ((5, 0.45), (12, 0.35), (26, 0.3), (48, 0.2)))
	# screen pixel -> ground coordinates (tiles, relative to the centre of the patch)
	sy, sx = np.mgrid[0:height, 0:width]
	u = (sx + 0.5 - width / 2) / TILE_PX
	v = (sy + 0.5 - height / 2) / (TILE_PX / 2)
	gx, gy = (u + v) / math.sqrt(2), (v - u) / math.sqrt(2)
	dist = np.hypot(gx, gy)
	# the noise lies on the water: sample it at the ground point of each pixel
	ix = np.clip(((gx / (2 * r1) + 0.5) * (grid - 1)).astype(int), 0, grid - 1)
	iy = np.clip(((gy / (2 * r1) + 0.5) * (grid - 1)).astype(int), 0, grid - 1)
	texture = bubbles[iy, ix]
	frames = []
	for f in range(FRAMES):
		t = (f + 0.5) / FRAMES
		radius = r0 + (r1 - r0) * (1 - (1 - t) ** 2) # spreads quickly, then slower
		# soft disc; a little denser towards its rim as the foam is pushed outwards
		edge = np.exp(-(dist / radius) ** 4)
		rim = 0.6 + 0.4 * np.clip(dist / radius, 0, 1)
		# the foam breaks up into lace: ever less of the texture stays above the threshold
		threshold = 0.32 + 0.38 * t
		lace = np.clip((texture - threshold) / 0.12, 0, 1)
		fade = min(1.0, t / 0.12) * (1 - t) ** 1.2
		alpha = 0.95 * fade * edge * rim * lace
		rgba = np.zeros((height, width, 4), np.uint8)
		rgba[..., :3] = FOAM
		rgba[..., 3] = np.clip(alpha * 255, 0, 255).astype(np.uint8)
		frames.append(Image.fromarray(rgba, 'RGBA'))
	frames[-1] = Image.new('RGBA', (width, height)) # nothing left when the patch is removed
	return frames


def main():
	if os.path.isdir(OUT):
		shutil.rmtree(OUT)
	for n, (action, (r0, r1, width)) in enumerate(SIZES.items()):
		os.makedirs(os.path.join(OUT, action, f'tm_{DURATION_MS}'))
		open(os.path.join(OUT, action, f'tm_{DURATION_MS}', '.keepme'), 'w').close()
		for variant, rotation in enumerate(range(0, 360, 45)):
			folder = os.path.join(OUT, action, str(rotation))
			os.makedirs(folder)
			for i, frame in enumerate(patch(width, r0, r1, seed=100 * n + variant)):
				frame.save(os.path.join(folder, f'{i}.png'), optimize=True)


if __name__ == '__main__':
	main()
