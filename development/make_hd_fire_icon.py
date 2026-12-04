#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Paint the burning-building status icon (as_on_fire) in native HD.

The replacement is a procedural 128-pixel animation referenced to the shipped fire: a bright yellow-white body with orange patches and dark burnt
specks low down, red tongues rising out of its top into grey smoke. 21 frames in 1 s,
as the SD set; the noise scrolls upwards and the last frame leads into the first.

	uv run --no-project --with numpy --with pillow python development/make_hd_fire_icon.py [--out DIR]
writes DIR/as_on_fire/idle/45/001@2x.png ... 021@2x.png (128x128, logical 64x64).
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'external/uh-gfx/hd-status-icons/native'
SIZE = 128
FRAMES = 21
# the SD silhouette at twice the size: body from x 32 to 96, bottom at y 118, tongues to y 14
CX, BOTTOM, HALF, BODY = 64, 117, 31, 62


def value_noise(rng, height, width, cells):
	"""Smooth noise 0..1 of the given cell size, made from a random grid scaled up."""
	grid = rng.random((height // cells + 3, width // cells + 3)).astype(np.float32)
	image = Image.fromarray((grid * 255).astype(np.uint8)).resize(
		((width // cells + 3) * cells, (height // cells + 3) * cells), Image.Resampling.BICUBIC)
	return np.asarray(image, np.float32)[:height, :width] / 255


def fbm(rng, height, width, octaves):
	total = np.zeros((height, width), np.float32)
	norm = 0
	for cells, weight in octaves:
		total += weight * value_noise(rng, height, width, cells)
		norm += weight
	total /= norm
	# spread to 0..1 so that thresholds mean the same for every field
	lo, hi = np.percentile(total, (1, 99))
	return np.clip((total - lo) / (hi - lo), 0, 1)


def stretched(field, height):
	"""Stretch a field to the given height: tall streaks, like flames."""
	image = Image.fromarray((field * 255).astype(np.uint8)).resize((field.shape[1], height), Image.Resampling.BICUBIC)
	return np.asarray(image, np.float32) / 255


def ramp(x, stops):
	"""Colour ramp: stops are (position, (r, g, b)) in 0..255."""
	positions = np.array([p for p, _ in stops], np.float32)
	colours = np.array([c for _, c in stops], np.float32)
	return np.stack([np.interp(x, positions, colours[:, k]) for k in range(3)], -1)


def smoothstep(a, b, x):
	t = np.clip((x - a) / (b - a), 0, 1)
	return t * t * (3 - 2 * t)


def main():
	parser = argparse.ArgumentParser()
	parser.add_argument('--out', type=Path, default=OUT)
	args = parser.parse_args()
	rng = np.random.default_rng(2012)
	travel = SIZE  # pixels the flames rise in one loop
	tall = SIZE + 2 * travel
	flames = stretched(fbm(rng, tall // 2, SIZE, ((16, .35), (8, .3), (4, .22), (2, .13))), tall)
	tongues = stretched(fbm(rng, tall // 3, SIZE, ((12, .5), (6, .32), (3, .18))), tall)
	specks = fbm(rng, SIZE, SIZE, ((3, .5), (2, .5)))
	edge_noise = fbm(rng, SIZE, SIZE, ((10, .7), (5, .3)))
	y, x = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
	u = (x + .5 - CX) / HALF                # -1 .. 1 across the body
	v = (BOTTOM - y - .5) / BODY            # 0 at the bottom, 1 where the tongues begin
	folder = args.out / 'as_on_fire' / 'idle' / '45'
	folder.mkdir(parents=True, exist_ok=True)
	(args.out / 'as_on_fire' / 'idle' / 'tm_1000').touch()
	for frame in range(FRAMES):
		t = frame / FRAMES

		n = rising_field(flames, t, travel)
		g = rising_field(tongues, t, travel)
		# the body: a rounded egg, its rim frayed by the flames
		body = (np.abs(u) / (.78 + .3 * np.clip(v, 0, .75))) ** 2.6 + np.abs((v - .5) / .52) ** 2.2
		frayed = body + .35 * (n - .5) + .2 * (edge_noise - .5)
		inside = 1 - smoothstep(.9, 1.0, frayed)
		# tongues above the body: thinner and fewer the higher they reach
		above = np.clip(v - .62, 0, None)
		width = np.clip(1 - (np.abs(u) / (.88 - .35 * above)) ** 3, 0, 1)
		lick = g * width - .06 - .4 * above
		tongue = smoothstep(.0, .08, lick)
		alpha = np.clip(np.maximum(inside, tongue * (v > .55)), 0, 1)
		# heat: hottest in the middle and low, cooler at the rim and up in the tongues
		heat = .97 - .35 * np.abs(u) ** 2 - .8 * np.clip(v - .6, 0, None) + .85 * (n - .5) - .35 * smoothstep(.4, .0, v)
		heat = heat - .55 * smoothstep(.78, 1.0, frayed) * smoothstep(.85, .6, v)
		# in the tongues: yellow at their roots and cores, red to smoky at the tips
		tip = .3 + 2.8 * lick - .4 * above
		heat = inside * heat + (1 - inside) * tip
		colour = ramp(heat, ((.05, (78, 66, 60)), (.2, (125, 80, 66)), (.32, (190, 80, 52)), (.45, (246, 120, 66)),
		                     (.58, (255, 168, 80)), (.7, (255, 226, 104)), (.82, (255, 255, 128)), (.98, (255, 255, 160)),
		                     (1.2, (255, 255, 232))))
		# burnt pieces of the building in the lower part, almost still
		speck = (specks > .68 + .03 * np.sin(2 * np.pi * t)) & (v < .55) & (inside > .5) & (np.abs(u) < .8)
		dark = smoothstep(.68, .76, specks) * speck
		colour = colour * (1 - dark[..., None] * .82) + dark[..., None] * np.array((86, 34, 22), np.float32) * .82
		# a dark, glowing bottom and a thin dark rim, as in the SD frames
		bottom = smoothstep(.16, .0, v + .08 * (n - .5)) * inside
		colour = colour * (1 - .8 * bottom[..., None]) + .8 * bottom[..., None] * np.array((60, 26, 18), np.float32)
		smoke = smoothstep(.95, 1.35, v)
		alpha = alpha * (1 - .55 * smoke)
		rgba = np.dstack([np.clip(colour, 0, 255), np.clip(alpha * 255, 0, 255)]).astype(np.uint8)
		Image.fromarray(rgba, 'RGBA').save(folder / ('%03d@2x.png' % (frame + 1)), optimize=True)


def rising_field(field, t, travel):
	"""A SIZE-high window of a field (SIZE + 2 * travel high) moving up by travel in one
	loop, crossfaded so that t=1 shows what t=0 showed."""
	shift = int(round(t * travel))
	first = field[travel + shift:travel + shift + SIZE]
	second = field[shift:shift + SIZE]
	return (1 - t) * first + t * second

if __name__ == '__main__':
	main()
