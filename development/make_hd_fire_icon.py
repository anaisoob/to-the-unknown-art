#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Make the burning-building status icon (as_on_fire) at HD size from the SD frames.

A painted HD flame looked far less real than Daniel Stephens' 2012 frames, so for now
the SD frames are scaled up (Lanczos) and sharpened a little, to sit with the other HD
icons. A real HD fire (a Blender fire simulation, say) may replace this later.

	uv run --no-project --with pillow python development/make_hd_fire_icon.py
reads external/uh-gfx/hd-status-icons/original-sd/as_on_fire and writes
external/uh-gfx/hd-status-icons/native/as_on_fire/idle/45/001@2x.png ... 021@2x.png.
"""
from pathlib import Path

from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'external/uh-gfx/hd-status-icons'


def upscale(path):
	with Image.open(path) as small:
		big = small.convert('RGBA').resize((2 * small.width, 2 * small.height), Image.Resampling.LANCZOS)
	alpha = big.getchannel('A')
	sharp = big.convert('RGB').filter(ImageFilter.UnsharpMask(radius=1.6, percent=90, threshold=2)).convert('RGBA')
	sharp.putalpha(alpha)
	return sharp


def main():
	source = ASSETS / 'original-sd/as_on_fire'
	target = ASSETS / 'native/as_on_fire'
	frames = sorted(source.rglob('*.png'))
	assert frames, source
	for path in frames:
		out = target / path.relative_to(source).with_name(path.stem + '@2x.png')
		out.parent.mkdir(parents=True, exist_ok=True)
		upscale(path).save(out, optimize=True)
	print(len(frames), 'fire frames')


if __name__ == '__main__':
	main()
