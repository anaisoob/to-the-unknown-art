# SPDX-License-Identifier: GPL-2.0-or-later

from PIL import Image

from horizons.world.healthbar import building_health_bar_y, unit_health_bar_y


def test_hd_bar_uses_visible_roof_and_ignores_faint_shadow(tmp_path):
	path = tmp_path / '0@2x.png'
	image = Image.new('RGBA', (256, 256), (0, 0, 0, 1))
	image.paste((180, 160, 120, 255), (50, 100, 220, 240))
	image.save(path)
	assert building_health_bar_y(str(path), 256, 256) == -50


def test_ordinary_sprite_keeps_existing_placement():
	# Ordinary images need no disk read.
	assert building_health_bar_y('0.png', 128, 96) == -52


def test_empty_hd_sprite_falls_back_to_canvas(tmp_path):
	path = tmp_path / '0@2x.png'
	Image.new('RGBA', (256, 256)).save(path)
	assert building_health_bar_y(str(path), 256, 256) == -84


def test_hd_ship_bar_clears_all_views_and_owner_pennant(tmp_path):
	paths = []
	for name, top in (('idle45', 85), ('idle90', 90), ('pennant', 72)):
		path = tmp_path / f'{name}0@2x.png'
		image = Image.new('RGBA', (384, 384), (0, 0, 0, 1))
		image.paste((160, 140, 100, 255), (170, top, 200, 320))
		image.save(path)
		paths.append(str(path))
	assert unit_health_bar_y(tuple(paths), -150) == -112
	assert unit_health_bar_y(tuple(reversed(paths)), -150) == -112


def test_starting_sd_ship_bar_uses_visible_mast(tmp_path):
	path = tmp_path / '0.png'
	image = Image.new('RGBA', (192, 192))
	image.paste((160, 140, 100, 255), (45, 38, 161, 168))
	image.save(path)
	assert unit_health_bar_y((str(path),), -150) == -110


def test_missing_ship_actions_retain_class_offset():
	assert unit_health_bar_y((), -220) == -220
