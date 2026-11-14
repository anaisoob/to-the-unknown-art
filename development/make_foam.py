#!/usr/bin/env python3
"""Generate looping foam attached to the bow and a dissolving stern trail.

Run with Python and Pillow: python development/make_foam.py
The eight rotations are screen headings, as for ship graphics. FIFE chooses the
heading from the patch facing and camera rotation. All animation frames sample
the same noise field: the bow ripples locally and the stern foam dissolves.
"""

import math
import random
from pathlib import Path

from PIL import Image

OUT = Path(__file__).resolve().parents[1] / 'content/gfx/units/water/as_foam0'
FRAMES = 14
DURATION_MS = 1200 # keep in sync with LIFETIME in horizons/world/wakes.py
TILE_PX = 64 / math.sqrt(2)
FOAM = (222, 238, 234)

# action: (half length, initial half width, final half width, image width)
SIZES = {
	'foam': (0.38, 0.065, 0.085, 80),
	'foam_small': (0.20, 0.035, 0.05, 40),
	'trail': (0.36, 0.13, 0.13, 80),
	'trail_small': (0.18, 0.06, 0.06, 40),
}


def noise(size, seed):
	"""A reproducible mix of broad gaps and small bubbles, without extra dependencies."""
	rng = random.Random(seed)
	field = [0.0] * (size * size)
	for cells, weight in ((6, 0.35), (16, 0.4), (36, 0.25)):
		grid = Image.new('L', (cells, cells))
		grid.putdata([rng.randrange(256) for _ in range(cells * cells)])
		for i, value in enumerate(grid.resize((size, size), Image.Resampling.BICUBIC).tobytes()):
			field[i] += weight * value / 255
	return field


def patch(width, length, w0, w1, rotation, trail=False):
	"""A local bow ripple or a fixed stern texture fading uniformly in place."""
	height = width // 2
	texture = noise(width, seed=17)
	angle = math.radians(rotation)
	hx, hy = math.cos(angle), math.sin(angle)
	points = []
	for y in range(height):
		for x in range(width):
			# Undo the isometric flattening, then resolve along/across the crest.
			u = (x + 0.5 - width / 2) / TILE_PX
			v = -(y + 0.5 - height / 2) / (TILE_PX / 2)
			along, across = u * hx + v * hy, -u * hy + v * hx
			# Sample in crest coordinates: all headings depict the same texture.
			ix = max(0, min(width - 1, int((along / 1.8 + 0.5) * width)))
			iy = max(0, min(width - 1, int((across / 1.8 + 0.5) * width)))
			points.append((along, across, texture[iy * width + ix]))
	frames = []
	for frame in range(FRAMES):
		t = frame / (FRAMES - 1)
		beam = w0
		fade = (1 - t) ** 1.6
		threshold = 0.25
		bend_phase = 0.5
		if not trail:
			# Attached bow foam ripples locally; it never grows into a departing wave.
			phase = 2 * math.pi * t
			beam = (w0 + w1) / 2 + (w1 - w0) / 2 * math.sin(phase)
			fade = 0.72 + 0.14 * math.cos(phase)
			threshold = 0.25 + 0.03 * math.sin(phase)
			bend_phase = 0.5 + 0.1 * math.sin(phase)
		pixels = []
		for along, across, grain in points:
			# A fine crest, with gently irregular edges instead of a round splash.
			bend = 0.025 * math.sin(along * 12) * bend_phase
			edge = math.exp(-((along / length) ** 4) - ((across + bend) / beam) ** 2)
			lace = max(0.0, min(1.0, (grain - threshold) / 0.24))
			alpha = (0.48 if trail else 0.68) * fade * edge * lace
			pixels.append((*FOAM, round(255 * alpha)))
		image = Image.new('RGBA', (width, height))
		image.putdata(pixels)
		frames.append(image)
	if not trail:
		frames[-1] = frames[0].copy()
	return frames


def main():
	for action, (length, w0, w1, width) in SIZES.items():
		duration = DURATION_MS
		# Replace only this generated action's previous timing marker.
		for previous in (OUT / action).glob('tm_*'):
			if previous.name != f'tm_{duration}':
				(previous / '.keepme').unlink()
				previous.rmdir()
		timing = OUT / action / f'tm_{duration}'
		timing.mkdir(parents=True, exist_ok=True)
		(timing / '.keepme').touch()
		for rotation in range(0, 360, 45):
			folder = OUT / action / str(rotation)
			folder.mkdir(parents=True, exist_ok=True)
			for i, image in enumerate(patch(width, length, w0, w1, rotation,
			                                trail=action.startswith('trail'))):
				image.save(folder / f'{i}.png', optimize=True)


if __name__ == '__main__':
	main()
