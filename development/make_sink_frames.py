#!/usr/bin/env python3
"""Generate the sinking of the ships: a 'sink' action next to 'idle' in every ship
action set (content/gfx/units/ships/*/as_*/sink, used by
horizons/world/combateffects.py when a ship is destroyed).

Each frame is the idle image of that direction, lowered into the water and heeling
over a little. The water surface is a line at the bottom of the hull: what is below
it is cut away, so the ship goes under instead of sliding over the sea, and a band
of foam marks where the hull enters the water. The last frames fade out.

	uv run --no-project --with numpy --with pillow python development/make_sink_frames.py
"""

import glob
import os
import shutil

import numpy as np
from PIL import Image

SHIPS = os.path.join(os.path.dirname(__file__), '..', 'content', 'gfx', 'units', 'ships')
FRAMES = 24 # of the sinking, 4 s (SINK_DURATION in horizons/world/combateffects.py)
# then nothing for 1 s: the wreck is removed when the sinking is over, and until then
# (late at high game speed) the engine shows these empty frames. Once the animation has
# ended it would show the ship's idle image again.
TAIL = 6
DURATION_MS = 5000
FOAM = np.array((236, 242, 242), float)


def sink_frames(idle, rng):
	"""Frames of *idle* (an RGBA image) going under."""
	w, h = idle.size
	alpha = np.asarray(idle.getchannel('A'))
	rows = np.nonzero(alpha.max(axis=1) > 32)[0]
	top, bottom = rows[0], rows[-1]
	# the water line: a little above the lowest pixel of the hull, which lies in the water
	water = bottom - max(2, int(0.04 * w))
	depth = (bottom - top) * 0.95 # deep enough for the top of the masts to go under
	heel = rng.choice((-1, 1)) * rng.uniform(5, 9) # degrees
	ax, ay = w / 2, h - w / 4
	frames = []
	for f in range(FRAMES):
		t = f / (FRAMES - 1)
		sink = depth * t ** 1.7 # slowly at first, then faster
		angle = heel * min(1, t * 1.6)
		img = idle.rotate(angle, resample=Image.BICUBIC, center=(ax, ay))
		moved = Image.new('RGBA', (w, h))
		moved.alpha_composite(img, (0, int(round(sink))))
		rgba = np.asarray(moved, float).copy()
		# everything below the water line is under water
		rgba[water + 1:, :, 3] = 0
		# foam along the water line where the hull enters it, and a little above
		band = slice(max(0, water - 3), water + 1)
		hull = rgba[band, :, 3] > 40
		if t > 0.02 and hull.any():
			noise = rng.uniform(0.5, 1.0, hull.shape)
			strength = min(1.0, t * 4) * (1 - max(0.0, (t - 0.8) / 0.2))
			mix = (hull * noise * strength * 0.85)[..., None]
			rgba[band, :, :3] = rgba[band, :, :3] * (1 - mix) + FOAM * mix
		# fade out at the end
		fade = 1 - max(0.0, (t - 0.75) / 0.25)
		rgba[..., 3] *= fade
		frames.append(Image.fromarray(np.clip(rgba, 0, 255).astype(np.uint8), 'RGBA'))
	frames[-1] = Image.new('RGBA', (w, h))
	return frames + [Image.new('RGBA', (w, h)) for _ in range(TAIL)]


def main():
	rng = np.random.default_rng(5)
	for action_set in sorted(glob.glob(os.path.join(SHIPS, '*', 'as_*'))):
		idle_dir = os.path.join(action_set, 'idle')
		if not os.path.isdir(idle_dir):
			continue
		out = os.path.join(action_set, 'sink')
		if os.path.isdir(out):
			shutil.rmtree(out)
		os.makedirs(os.path.join(out, f'tm_{DURATION_MS}'))
		open(os.path.join(out, f'tm_{DURATION_MS}', '.keepme'), 'w').close()
		for rotation in sorted(os.listdir(idle_dir)):
			first = sorted(glob.glob(os.path.join(idle_dir, rotation, '*.png')))
			if not first:
				continue
			idle = Image.open(first[0]).convert('RGBA')
			os.makedirs(os.path.join(out, rotation))
			for i, frame in enumerate(sink_frames(idle, rng)):
				frame.save(os.path.join(out, rotation, f'{i:02d}.png'), optimize=True)
		print(os.path.relpath(out), 'done')


if __name__ == '__main__':
	main()
