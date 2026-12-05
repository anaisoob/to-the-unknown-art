# SPDX-License-Identifier: GPL-2.0-or-later
"""Compose and install the approved brewery sprites at native 2x resolution."""

import math
from pathlib import Path
from shutil import copyfile

from PIL import Image, ImageChops

ASSETS = Path("external/uh-gfx/brewery")
APPROVED = Path("external/uh-gfx/brewery-touchup/c")
TARGET = Path("content/gfx/buildings/pioneers/brewery/as_brewery0")
HEADINGS = (45, 135, 225, 315)
SIZE = 256
WORK_FRAMES = 16
STEAM_START = 5


def ground(angle, assets=None):
	"""Project the flat yard with the orthographic render camera's basis."""
	assets = ASSETS if assets is None else assets
	theta = math.radians(-45 - HEADINGS.index(angle) * 90)
	sin, cos = math.sin(theta), math.cos(theta)
	scale = SIZE / math.sqrt(8)
	dx = (-sin / scale, 2 * cos / scale)
	dy = (cos / scale, 2 * sin / scale)
	with Image.open(assets / "yard.png") as yard:
		u = (yard.width - 1) / (2 * 0.99)
		v = (yard.height - 1) / (2 * 1.04)
		return yard.transform(
			(SIZE, SIZE),
			Image.Transform.AFFINE,
			(
				u * dx[0],
				u * dx[1],
				u * (0.99 - 0.024 - 128 * dx[0] - 192 * dx[1]),
				-v * dy[0],
				-v * dy[1],
				v * (1.04 - 0.122 + 128 * dy[0] + 192 * dy[1]),
			),
			resample=Image.Resampling.BICUBIC,
		)


def render_actions(heading, assets=None):
	assets = ASSETS if assets is None else assets
	with Image.open(assets / "native" / f"{heading}-000.png") as structure:
		idle = Image.alpha_composite(ground(heading, assets), structure)
	bounds = idle.getchannel("A").point(lambda alpha: 255 if alpha > 125 else 0).getbbox()
	if not bounds or min(bounds[:2]) <= 0 or max(bounds[2:]) >= SIZE:
		raise ValueError(f"Empty or clipped brewery silhouette at {heading} degrees")

	actions = {"idle": [idle], "idle_full": [idle], "work": [idle] * STEAM_START}
	for frame in range(STEAM_START, WORK_FRAMES):
		with Image.open(assets / "native" / f"{heading}-{frame:03}-steam.pgm") as mask:
			if mask.mode != "L" or mask.size != idle.size:
				raise ValueError(f"Unexpected steam mask format for {heading}/{frame}")
			vapor = Image.new("RGBA", idle.size, (114, 110, 102))
			vapor.putalpha(mask)
		actions["work"].append(Image.alpha_composite(idle, vapor))
	if not ImageChops.difference(idle, actions["work"][14]).getbbox(alpha_only=False):
		raise ValueError(f"Missing steam plume at {heading} degrees")
	return actions


def main():
	files = []
	for heading in HEADINGS:
		for action, images in render_actions(heading, APPROVED).items():
			for frame, image in enumerate(images):
				relative = Path(action, str(heading), f"{frame:03}.png")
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
		image.save(old.with_name(old.stem + "@2x.png"), optimize=True)
		old.unlink(missing_ok=True)
	print(f"Installed {len(files)} native HD brewery frames and retained the SD backups.")


if __name__ == "__main__":
	main()
