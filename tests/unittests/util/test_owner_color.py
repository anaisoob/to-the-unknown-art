# SPDX-License-Identifier: GPL-2.0-or-later

from pathlib import Path

from PIL import Image

from horizons.util.loaders.ownercolor import owner_colored_frame
from horizons.util.loaders.sqliteanimationloader import image_scale


def test_owner_color_changes_only_masked_rgb_and_preserves_picking_alpha(tmp_path):
	base = Image.new('RGBA', (8, 8), (100, 100, 100, 255))
	base.putpixel((2, 2), (100, 100, 100, 64))
	mask = Image.new('RGBA', base.size)
	mask.putpixel((2, 2), (255, 0, 255, 255))
	mask.putpixel((3, 2), (255, 0, 255, 128))
	base_path, mask_path = tmp_path / 'base@2x.png', tmp_path / 'mask@2x.png'
	base.save(base_path)
	mask.save(mask_path)
	path = owner_colored_frame(base_path, mask_path, (255, 0, 0), 128, tmp_path / 'cache')
	with Image.open(path) as result:
		assert result.getchannel('A').tobytes() == base.getchannel('A').tobytes()
		assert result.getpixel((0, 0)) == base.getpixel((0, 0))
		r, g, b, a = result.getpixel((2, 2))
		assert r > 170 and g < 60 and b < 60 and a == 64
		assert result.getpixel((3, 2))[0] < r
	assert image_scale(path) == 0.5


def test_owner_color_cache_distinguishes_owner_and_changed_assets(tmp_path):
	base_path, mask_path = tmp_path / 'base@2x.png', tmp_path / 'mask@2x.png'
	Image.new('RGBA', (8, 8), (100, 100, 100, 255)).save(base_path)
	Image.new('RGBA', (8, 8), (255, 0, 255, 255)).save(mask_path)
	cache = tmp_path / 'cache'
	red = owner_colored_frame(base_path, mask_path, (255, 0, 0), 128, cache)
	green = owner_colored_frame(base_path, mask_path, (0, 255, 0), 128, cache)
	assert red != green and Path(red).exists() and Path(green).exists()
	assert owner_colored_frame(base_path, mask_path, (255, 0, 0), 128, cache) == red
	Image.new('RGBA', (8, 8), (50, 50, 50, 255)).save(base_path)
	assert owner_colored_frame(base_path, mask_path, (255, 0, 0), 128, cache) != red
