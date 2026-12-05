#!/usr/bin/env python3
"""Generate the sinking of the ships: a 'sink' action next to 'idle' in every ship
action set (content/gfx/units/ships/*/as_*/sink, used by
horizons/world/combateffects.py when a ship is destroyed).

Each frame is the idle image of that direction, lowered into the water and heeling
over a little. A soft, rippling waterline covers the hull as it goes under. Broken
foam follows the hull and rings linger on the water after the masts disappear.

	uv run --no-project --with numpy --with pillow python development/make_sink_frames.py
"""

import glob
import math
import os
import shutil

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SHIPS = os.path.join(os.path.dirname(__file__), '..', 'content', 'gfx', 'units', 'ships')
FRAMES = 48 # of the sinking and ripples, 4 s (SINK_DURATION in horizons/world/combateffects.py)
# then nothing for 1 s: the wreck is removed when the sinking is over, and until then
# (late at high game speed) the engine shows these empty frames. Once the animation has
# ended it would show the ship's idle image again.
TAIL = 12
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
	depth = bottom - top + 8 # deep enough for the top of the masts to go under
	heel = rng.choice((-1, 1)) * rng.uniform(5, 9) # degrees
	ax, ay = w / 2, h - w / 4
	y, x = np.mgrid[:h, :w]
	phase = rng.uniform(0, 2 * math.pi)
	# Width of the hull at the water, rather than the sails above it.
	hull_columns = np.nonzero(alpha[max(top, bottom - int(w * 0.18)):bottom + 1].max(axis=0) > 32)[0]
	cx = (hull_columns[0] + hull_columns[-1]) / 2
	half_hull = max(w * 0.2, (hull_columns[-1] - hull_columns[0]) / 2)
	foam_points = [(a, rng.uniform(0.8, 1.2)) for a in np.linspace(0, 2 * math.pi, 100, endpoint=False)]
	frames = []
	for f in range(FRAMES):
		t = f / (FRAMES - 1)
		# The last fifth belongs to the disturbed water, after the ship has gone.
		progress = min(1, t / 0.8)
		sink = depth * progress ** 1.7 # slowly at first, then faster
		angle = heel * min(1, progress * 1.6)
		img = idle.rotate(angle, resample=Image.BICUBIC, center=(ax, ay))
		moved = Image.new('RGBA', (w, h))
		moved.alpha_composite(img, (0, int(round(sink))))
		rgba = np.asarray(moved, float).copy()
		# Waves move continuously between frames; fresh random noise would shimmer.
		wave = (0.9 * np.sin(x * 0.16 + t * 9 + phase)
		        + 0.5 * np.sin(x * 0.37 - t * 13 + phase))
		line = water + wave + (bottom + 3 - water) * max(0, 1 - t / 0.08)
		distance = line - y
		rgba[..., 3] *= np.clip((distance + 1) / 2, 0, 1)
		# Pale, broken foam hugs the submerged edge and hides the cut in the sprite.
		strength = min(1, t / 0.1) * max(0, 1 - (t - 0.65) / 0.2)
		foam = np.clip(1 - np.abs(distance - 1) / 3, 0, 1)
		foam *= (0.65 + 0.35 * np.sin(x * 0.4 + t * 8 + phase)) * strength
		rgba[..., :3] = rgba[..., :3] * (1 - foam[..., None]) + FOAM * foam[..., None]
		# Submerge the last pieces gently, leaving only ripples behind.
		rgba[..., 3] *= max(0, 1 - max(0, (progress - 0.85) / 0.15))
		ship = Image.fromarray(np.clip(rgba, 0, 255).astype(np.uint8))
		rings = Image.new('RGBA', (w, h))
		draw = ImageDraw.Draw(rings)
		for lag in (0.05, 0.28, 0.5):
			r = (t - lag) / (1 - lag)
			if not 0 < r < 1:
				continue
			fade = min(1, r / 0.15) * (1 - r) ** 1.2
			# Spread beyond the whole hull, including directions where only its bow
			# meets the lowest waterline. Keep the wake inside the anchored sprite.
			rx = min(half_hull * (0.85 + 0.65 * r), (cx - 5) / 1.025, (w - cx - 5) / 1.025)
			ry = min(2 + min(20, w * 0.1) * r, (h - water - 5) / 1.025)
			for a, k in foam_points:
				if k < 0.9:
					continue # gaps keep the foam from becoming a drawn ellipse
				wave_radius = 1 + 0.025 * math.sin(a * 5 + phase + t * 4)
				px = cx + math.cos(a) * rx * wave_radius
				py = water + math.sin(a) * ry * wave_radius
				opacity = int(150 * fade * k)
				draw.ellipse((px - 1.2, py - 0.6, px + 1.2, py + 0.6),
				             fill=(*FOAM.astype(int), opacity))
		rings = rings.filter(ImageFilter.GaussianBlur(0.4))
		# The rear of the ring lies behind the hull; its front lies over the waterline.
		back = rings.copy()
		back.paste((0, 0, 0, 0), (0, water, w, h))
		back.alpha_composite(ship)
		rings.paste((0, 0, 0, 0), (0, 0, w, water))
		back.alpha_composite(rings)
		frames.append(back)
	frames[0] = idle.copy() # preserve even faint antialiased pixels at the handover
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
			hd_suffix = '@2x' if '@2x' in os.path.basename(first[0]) else ''
			os.makedirs(os.path.join(out, rotation))
			for i, frame in enumerate(sink_frames(idle, rng)):
				frame.save(os.path.join(out, rotation, f'{i:02d}{hd_suffix}.png'), optimize=True)
		print(os.path.relpath(out), 'done')


if __name__ == '__main__':
	main()
