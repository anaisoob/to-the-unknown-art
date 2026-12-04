#!/usr/bin/env python3
"""Generate the effects of sea combat (content/gfx/units/effects/as_combatfx0, used by
horizons/world/combateffects.py):

- smoke: a puff of powder smoke at the side of a ship that fires (for ships whose
  graphics have no fire animation of their own), rising and drifting apart;
- splash: a column of water where a ball falls into the sea, with a ring of foam;
- hit: a flash on the hull, splinters flying and a little dark smoke.

The images are anchored like the units: the point on the water is the centre of a
rhombus as wide as the image at its bottom (y = height - width / 4). The eight
"rotations" of an action are differently shaped variants, picked at random.

	uv run --no-project --with numpy --with pillow python development/make_combat_fx.py [--hd] [--out DIR]

--hd draws the same effects at twice the resolution (N@2x.png, native HD).
"""

import argparse
import math
import os
import shutil

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = os.path.join(os.path.dirname(__file__), '..', 'content', 'gfx', 'units', 'effects', 'as_combatfx0')

# action: (width, height, frames, duration in ms)
# keep the durations in sync with DURATIONS in horizons/world/combateffects.py
# Each animation ends with empty frames for TAIL_MS. The effect is removed when its
# animation is over (DURATIONS), and until then the engine shows these. Without them,
# the engine may show the first frame again for a moment as the animation ends.
TAIL_MS = 600

ACTIONS = {
	'smoke': (96, 112, 24, 1600),
	'splash': (48, 64, 20, 1200),
	'hit': (72, 80, 12, 900),
}
HULL = 24 # pixels above the water where a ball hits the hull, at zoom 1
CANNONS = 14 # pixels above the water where the cannons fire, at zoom 1
S = 1 # pixels per logical pixel: 2 for the native HD images (--hd)


def anchor(width, height):
	return width / 2, height - width / 4


def blob(rng, size, cells=6):
	"""Soft round cloud with a lumpy edge, values 0..1, size x size."""
	y, x = np.mgrid[0:size, 0:size]
	c = (size - 1) / 2
	d = np.hypot(x - c, y - c) / (size / 2)
	angle = np.arctan2(y - c, x - c)
	lumps = sum(rng.uniform(0.04, 0.1) * np.cos(k * angle + rng.uniform(0, 6)) for k in range(2, cells))
	return np.clip(1 - (d / (0.8 + lumps)) ** 3, 0, 1)


def paste(canvas, rgb, alpha, cx, cy):
	"""Composite an image (rgb colour, alpha array) centred at (cx, cy) onto canvas."""
	h, w = alpha.shape
	layer = np.zeros((h, w, 4), np.uint8)
	layer[..., :3] = rgb
	layer[..., 3] = np.clip(alpha * 255, 0, 255).astype(np.uint8)
	img = Image.fromarray(layer, 'RGBA')
	canvas.alpha_composite(img, (int(round(cx - w / 2)), int(round(cy - h / 2))))


def smoke(width, height, frames, rng):
	ax, ay = anchor(width, height)
	# A small lead-in differs between variants: the guns do not all vent at once.
	delay = rng.uniform(0, 0.1)
	puffs = [(rng.uniform(-8, 8), rng.uniform(-3, 3), rng.uniform(0.8, 1.1), rng.uniform(-5, 5))
	         for _ in range(5)]
	shapes = [blob(rng, 64 * S) for _ in puffs]
	out = []
	for f in range(frames):
		t = max(0, ((f + 0.5) / frames - delay) / (1 - delay))
		img = Image.new('RGBA', (width, height))
		for (dx, dy, scale, drift), shape in zip(puffs, shapes):
			# Fast expansion joins neighbouring puffs into a thinning cloud.
			size = int(S * (10 + 52 * scale * (1 - (1 - t) ** 3)))
			s = np.asarray(Image.fromarray((shape * 255).astype(np.uint8)).resize((size, size), Image.BILINEAR), float) / 255
			# a little darker than white sails, so it is seen in front of them
			grey = int(184 + 18 * t)
			alpha = s * 0.65 * min(1, t / 0.07) * (1 - t) ** 1.3
			paste(img, (grey, grey, grey - 6), alpha, ax + S * (dx + drift * t), ay - S * (CANNONS - dy + 19 * t))
		out.append(img.filter(ImageFilter.GaussianBlur(0.6 * S)))
	return out


def splash(width, height, frames, rng):
	ax, ay = anchor(width, height)
	# drops of different heights make a column; each lands back at the end of its flight
	tall = rng.uniform(26, 38) # the variants differ in height
	drops = [(rng.normal(0, 1.4), rng.uniform(5, tall), rng.uniform(0.8, 1.6), rng.uniform(0, 0.15))
	         for _ in range(60)]
	foam = [(rng.uniform(0, 2 * math.pi), rng.uniform(0.8, 1.2), rng.uniform(0.8, 1.4)) for _ in range(30)]
	out = []
	for f in range(frames):
		t = (f + 0.5) / frames
		img = Image.new('RGBA', (width, height))
		draw = ImageDraw.Draw(img)
		# The spray lands early, leaving time for ripples to spread and fade.
		spray_time = min(1, t / 0.72)
		fade = 1 - max(0.0, (spray_time - 0.55) / 0.45)
		# the body of the column while it shoots up
		if spray_time < 0.45:
			top = S * 0.8 * tall * spray_time / 0.45
			body = S * 2.5 * (1 - spray_time)
			draw.ellipse((ax - body, ay - top, ax + body, ay), fill=(232, 241, 246, 200))
		for vx, up, r, delay in drops:
			s = (spray_time - delay) / (1 - delay)
			if s <= 0:
				continue
			h = S * up * 4 * s * (1 - s)
			x = ax + S * vx * (1 + 4 * s)
			r *= S
			draw.ellipse((x - r, ay - h - r, x + r, ay - h + r), fill=(235, 243, 248, int(230 * fade)))
		# foam spreading on the water around it
		for ring, lag in enumerate((0, 0.22)):
			s = max(0, (t - lag) / (1 - lag))
			alpha = min(1, s / 0.1) * (1 - s) ** 0.8
			for angle, k, r in foam:
				x = ax + S * math.cos(angle) * (3 + 17 * s) * (0.95 + 0.05 * k)
				y = ay + S * math.sin(angle) * (1.5 + 7 * s) * (0.95 + 0.05 * k)
				r *= S
				draw.ellipse((x - r, y - r / 2, x + r, y + r / 2),
				             fill=(226, 239, 242, int(210 * alpha / (ring + 1))))
		out.append(img.filter(ImageFilter.GaussianBlur(0.5 * S)))
	return out


def hit(width, height, frames, rng):
	ax, ay = anchor(width, height)
	cy = ay - S * HULL
	chips = [(rng.uniform(0, 2 * math.pi), rng.uniform(18, 40), rng.uniform(1.0, 2.2)) for _ in range(18)]
	shapes = [blob(rng, 48 * S) for _ in range(3)]
	out = []
	for f in range(frames):
		t = (f + 0.5) / frames
		img = Image.new('RGBA', (width, height))
		# dark smoke where the ball went in
		for i, shape in enumerate(shapes):
			size = int(S * (14 + 34 * t))
			s = np.asarray(Image.fromarray((shape * 255).astype(np.uint8)).resize((size, size), Image.BILINEAR), float) / 255
			alpha = s * 0.85 * min(1, t / 0.12) * (1 - t) ** 1.1
			paste(img, (70, 64, 58), alpha, ax + S * (i - 1) * 6, cy - S * (4 + 16 * t))
		# the flash: bright for the first frames
		if t < 0.3:
			k = 1 - t / 0.3
			y, x = np.mgrid[0:56 * S, 0:56 * S]
			d = np.hypot(x - (56 * S - 1) / 2, y - (56 * S - 1) / 2) / (28 * S)
			paste(img, (255, 214, 120), np.clip(1 - d, 0, 1) ** 1.5 * k, ax, cy)
			paste(img, (255, 250, 225), np.clip(1 - 2 * d, 0, 1) * k, ax, cy)
		# splinters flying out and falling
		draw = ImageDraw.Draw(img)
		for angle, speed, r in chips:
			x = ax + S * math.cos(angle) * speed * t
			y = cy + S * (math.sin(angle) * speed * t * 0.6 - 18 * t + 40 * t * t)
			r *= S
			a = int(255 * (1 - t))
			draw.rectangle((x - r, y - r / 2, x + r, y + r / 2), fill=(96, 66, 40, a))
		out.append(img)
	return out


MAKERS = {'smoke': smoke, 'splash': splash, 'hit': hit}


def main():
	global S
	parser = argparse.ArgumentParser()
	parser.add_argument('--hd', action='store_true')
	parser.add_argument('--out', default=OUT)
	args = parser.parse_args()
	S, suffix = (2, '@2x') if args.hd else (1, '')
	out = args.out
	for action in ACTIONS:
		if os.path.isdir(os.path.join(out, action)):
			shutil.rmtree(os.path.join(out, action))
	for n, (action, (width, height, frames, duration)) in enumerate(ACTIONS.items()):
		width, height = S * width, S * height
		frame_ms = duration / frames
		tail = math.ceil(TAIL_MS / frame_ms)
		folder = os.path.join(out, action, f'tm_{round(frame_ms * (frames + tail))}')
		os.makedirs(folder)
		open(os.path.join(folder, '.keepme'), 'w').close()
		for variant, rotation in enumerate(range(0, 360, 45)):
			folder = os.path.join(out, action, str(rotation))
			os.makedirs(folder)
			images = MAKERS[action](width, height, frames, np.random.default_rng(100 * n + variant))
			images[-1] = Image.new('RGBA', (width, height)) # nothing left when it is removed
			images += [Image.new('RGBA', (width, height)) for _ in range(tail)]
			for i, image in enumerate(images):
				image.save(os.path.join(folder, f'{i}{suffix}.png'), optimize=True)


if __name__ == '__main__':
	main()
