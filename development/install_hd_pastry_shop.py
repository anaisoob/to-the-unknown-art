# SPDX-License-Identifier: GPL-2.0-or-later
"""Compose the native pastry shop sprites and preserve their original SD frames."""

import math
from pathlib import Path
from shutil import copyfile

from PIL import Image, ImageChops

ASSETS = Path("external/uh-gfx/pastry-shop")
DIRT = Path("external/polyhaven/dirt_floor/dirt_floor_diff_2k.png")
TARGET = Path("content/gfx/buildings/citizens/as_pastryshop0")
HEADINGS = (45, 135, 225, 315)
AZIMUTHS = (-45, -125, -225, -315)
# Align the base of each view with the original sprite's footprint.
OFFSETS = {45: (2, 1), 135: (-8, 5), 225: (-4, 10), 315: (6, 8)}
SIZE = 256
SCALE = SIZE / math.sqrt(8)
WORK_FRAMES = range(85, 101)


def camera_basis(angle):
	theta = math.radians(AZIMUTHS[HEADINGS.index(angle)])
	return math.sin(theta), math.cos(theta)


def ground(angle):
	"""Project a soft dirt yard and contact shadow beneath the building."""
	sin, cos = camera_basis(angle)
	with Image.open(DIRT) as texture:
		dirt = texture.convert("RGB").resize((384, 384), Image.Resampling.LANCZOS)
	texels = dirt.load()
	image = Image.new("RGBA", (SIZE, SIZE))
	pixels = image.load()
	for py in range(120, SIZE):
		depth = 2 * (py + 0.5 - 192) / SCALE
		for px in range(SIZE):
			side = (px + 0.5 - 128) / SCALE
			x, y = -sin * side + cos * depth, cos * side + sin * depth
			# A lighter main yard, stronger contact shadow, and a worn doorstep.
			edge = (abs((x + 0.10) / 1.01) ** 4 + abs((y - 0.01) / 0.97) ** 4) ** 0.25
			contact = math.exp(-((x + 0.19) ** 4 / 0.26 + (y - 0.015) ** 4 / 0.40))
			doorstep = math.exp(-((x + 0.59) ** 2 / 0.125 + (y + 0.84) ** 2 / 0.087))
			awning = math.exp(-((x - 0.62) ** 2 / 0.132 + y**4 / 0.43))
			alpha = max(0, min(1, (1.15 - edge) * 3.4)) * (0.16 + 0.48 * contact + 0.31 * awning)
			alpha = max(alpha, doorstep * 0.27, awning * 0.58)
			alpha *= min(1, (SIZE - py) / 12)
			if alpha < 0.008:
				continue
			soil = texels[int((x + 2.4) * 155) % 384, int((y + 2.4) * 155) % 384]
			shade = 1 - 0.62 * contact - 0.23 * awning
			color = tuple(
				round((color * 0.46 + tint * 0.54) * shade)
				for color, tint in zip(soil, (135, 106, 76))
			)
			pixels[px, py] = (*color, round(255 * alpha))
	return image


def smoke(angle, frame):
	"""Project a continuous looping chimney plume with soft edges."""
	sin, cos = camera_basis(angle)
	phase = (frame - WORK_FRAMES.start) * math.tau / len(WORK_FRAMES)
	puffs = []
	for i in range(7):
		height = i / 6
		sway = math.sin(phase - 3.2 * height)
		x = -0.23 + 0.090 * height + 0.035 * height * sway
		y = 0.779 + 0.056 * height - 0.046 * height * math.cos(phase - 4 * height)
		z = 1.62 + height * (0.35 + 0.029 * sway)
		px = 128 + SCALE * (-sin * x + cos * y)
		py = 192 + SCALE * (0.5 * (cos * x + sin * y) - math.sqrt(0.75) * z)
		radius = 2.1 + height * 2.7
		opacity = (0.18 - 0.115 * height) * (0.93 + 0.07 * sway)
		puffs.append((px, py, radius, opacity))
	mask = Image.new("L", (SIZE, SIZE))
	pixels = mask.load()
	x0 = max(0, int(min(x - 3 * r for x, y, r, a in puffs)))
	x1 = min(SIZE, 1 + int(max(x + 3 * r for x, y, r, a in puffs)))
	y0 = max(0, int(min(y - 3 * r for x, y, r, a in puffs)))
	y1 = min(SIZE, 1 + int(max(y + 3 * r for x, y, r, a in puffs)))
	for y in range(y0, y1):
		for x in range(x0, x1):
			alpha = sum(
				a * math.exp(-((x - px) ** 2 + (y - py) ** 2) / (2 * r * r))
				for px, py, r, a in puffs
			)
			mist = (
				0.83
				+ 0.11 * math.sin(x * 0.77 + y * 0.53 + phase)
				+ 0.06 * math.cos(x * 1.3 - y * 0.99)
			)
			pixels[x, y] = round(255 * min(0.58, alpha * mist) * min(1, y / 9))
	plume = Image.new("RGBA", (SIZE, SIZE), (77, 75, 69))
	plume.putalpha(mask)
	return plume


def action_frames(angle):
	with Image.open(ASSETS / "native" / f"{angle}.png") as building:
		if building.mode != "RGBA" or building.size != (SIZE, SIZE):
			raise ValueError(f"Unexpected render format for {angle} degrees")
		dx, dy = OFFSETS[angle]
		bounds = building.getchannel("A").point(lambda alpha: 255 if alpha > 125 else 0).getbbox()
		if not bounds or not (
			0 < bounds[0] + dx < bounds[2] + dx < SIZE
			and 0 < bounds[1] + dy < bounds[3] + dy < SIZE
		):
			raise ValueError(f"Empty or clipped building at {angle} degrees")
		idle = Image.alpha_composite(ground(angle), building)
		offset = (1, 0, -dx, 0, 1, -dy)
		idle = idle.transform(idle.size, Image.Transform.AFFINE, offset)
	work = {
		frame: Image.alpha_composite(
			idle, smoke(angle, frame).transform(idle.size, Image.Transform.AFFINE, offset)
		)
		for frame in WORK_FRAMES
	}
	if not ImageChops.difference(work[85], work[93]).getbbox(alpha_only=False):
		raise ValueError(f"Smoke plume does not move at {angle} degrees")
	return {"idle": {0: idle}, "work": work}


def main():
	files = []
	for angle in HEADINGS:
		for action, frames in action_frames(angle).items():
			for frame, image in frames.items():
				relative = Path(action, str(angle), f"{frame}.png")
				old = TARGET / relative
				backup = ASSETS / "original-sd" / relative
				if old.exists() and backup.exists() and old.read_bytes() != backup.read_bytes():
					raise ValueError(f"SD backup differs: {backup}")
				with Image.open(old if old.exists() else backup) as original:
					original.load()
					if original.size != (128, 128) or original.mode != "RGBA":
						raise ValueError(f"Unexpected SD sprite format: {old}")
				files.append((image, old, backup))
	for image, old, backup in files:
		if not backup.exists():
			backup.parent.mkdir(parents=True, exist_ok=True)
			copyfile(old, backup)
		image.save(old.with_name(old.stem + "@2x.png"))
		old.unlink(missing_ok=True)
	print(f"Installed {len(files)} native HD pastry shop frames and retained the SD backups.")


if __name__ == "__main__":
	main()
