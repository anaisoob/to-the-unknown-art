# SPDX-License-Identifier: GPL-2.0-or-later

from pathlib import Path

import pytest
from PIL import Image, ImageChops, ImageFilter, ImageOps, ImageStat

from horizons.util.loaders.loader import GeneralLoader

ROOT = Path('content/gfx/base/moderate')


@pytest.mark.parametrize('shape', ['straight', 'curve_in', 'curve_out'])
@pytest.mark.parametrize('rotation', [45, 135, 225, 315])
def test_coast_loop_preserves_alpha_and_shared_edges(shape, rotation):
	directory = ROOT / 'ts_beach-shallow-waves0' / shape / str(rotation)
	base = Image.open(ROOT / 'ts_beach-shallow0' / shape / str(rotation) / '0.png').convert('RGBA')
	hd = (directory / '0@2x.png').exists()
	alpha = base.getchannel('A')
	if hd:
		alpha = alpha.resize((128, 128), Image.Resampling.NEAREST)
		base = Image.open(directory / '0@2x.png').convert('RGBA')
	inner = ImageOps.expand(alpha, 1).filter(ImageFilter.MinFilter(3)).crop(
		(1, 1, base.width + 1, base.height + 1))
	protected = inner.point(lambda value: 255 if value < 255 else 0)
	frames = [Image.open(directory / f'{frame}{"@2x" if hd else ""}.png').convert('RGBA') for frame in range(32)]
	assert len({frame.tobytes() for frame in frames}) > 1
	for frame in frames:
		assert frame.size == base.size
		# D uses translucent depth/foam layers over the shared animated sea.
		# Their silhouette may become more transparent, never expand beyond shore.
		actual_alpha = frame.getchannel('A')
		assert ImageChops.subtract(actual_alpha, alpha).getbbox() is None
		assert actual_alpha.getextrema()[1] == 255, 'dry beach stays opaque'
		difference = ImageChops.difference(base.convert('RGB'), frame.convert('RGB'))
		for channel in difference.split():
			assert ImageChops.multiply(channel, protected).getbbox() is None
		alpha_difference = ImageChops.difference(frame.getchannel('A'), base.getchannel('A'))
		assert ImageChops.multiply(alpha_difference, protected).getbbox() is None
	steps = [sum(ImageStat.Stat(ImageChops.difference(a.convert('RGB'), b.convert('RGB'))).mean)
	         for a, b in zip(frames, frames[1:] + frames[:1], strict=True)]
	assert steps[-1] <= max(steps[:-1]) * 1.5
	loaded = GeneralLoader._load_rotation(str(directory.parent))
	assert len(loaded[rotation]) == 32
	assert max(loaded[rotation].values()) == pytest.approx(8)
