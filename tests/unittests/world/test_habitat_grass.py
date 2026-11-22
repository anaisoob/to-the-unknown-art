# SPDX-License-Identifier: GPL-2.0-or-later

import random
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from PIL import Image

from development.preview_grass_types import tile_texture
from horizons.world.grass import PERIOD, add_tree_litter, habitat_set, remove_tree_litter


def test_patterns_are_bounded_repeatable_and_do_not_consume_randomness():
	before = random.getstate()
	sets = {habitat_set(x, y) for x in range(-30, 30) for y in range(-30, 30)}
	assert len(sets) == PERIOD ** 2
	assert habitat_set(-3, 4) == habitat_set(-3 + PERIOD, 4 - PERIOD)
	assert habitat_set(-3, 4, coast=True, rotation=315).endswith('_r315')
	assert random.getstate() == before


@pytest.mark.parametrize('camera,x_step,y_step', (
	(45, (64, -32), (64, 32)), (135, (-64, -32), (64, -32)),
	(225, (-64, 32), (-64, -32)), (315, (64, 32), (-64, 32)),
))
def test_world_material_joins_in_every_camera_rotation(camera, x_step, y_step):
	y = Image.linear_gradient('L').resize((512, 512))
	material = Image.merge('RGB', (y.rotate(90), y, Image.new('L', y.size, 80)))
	a = tile_texture(material, 3, 4, rotation=camera, tint=False)
	for neighbor, (dx, dy) in (((4, 4), x_step), ((3, 5), y_step)):
		b = tile_texture(material, *neighbor, rotation=camera, tint=False)
		pa, pb = (64 + dx // 2, 94 + dy // 2), (64 - dx // 2, 94 - dy // 2)
		assert max(abs(u - v) for u, v in zip(a.getpixel(pa), b.getpixel(pb))) <= 1


def test_litter_does_not_spill_over_missing_land_or_beaches():
	origin = SimpleNamespace(to_tuple=lambda: (0, 0))
	tree = SimpleNamespace(position=SimpleNamespace(origin=origin), island=SimpleNamespace(ground_map={}))
	assert add_tree_litter(tree) is None


def test_removing_a_tree_removes_its_litter_only_once():
	layer = Mock()
	patch = object()
	tree = SimpleNamespace(_litter=patch, session=SimpleNamespace(view=SimpleNamespace(layers=[None, None, layer])))
	remove_tree_litter(tree)
	remove_tree_litter(tree)
	layer.deleteInstance.assert_called_once_with(patch)
	assert tree._litter is None
