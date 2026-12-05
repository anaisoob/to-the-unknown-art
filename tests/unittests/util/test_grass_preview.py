# SPDX-License-Identifier: GPL-2.0-or-later

import pytest
from PIL import Image

from development.preview_grass_types import STYLES, mixed_texture, tile_texture


@pytest.fixture(scope='module')
def material():
	y = Image.linear_gradient('L').resize((1024, 1024))
	x = y.rotate(90)
	return Image.merge('RGB', (x, y, Image.new('L', x.size, 80)))


@pytest.mark.parametrize('neighbor,point,other', (
	((4, 4), (96, 78), (32, 110)),
	((3, 5), (96, 110), (32, 78)),
))
def test_adjacent_tiles_sample_the_same_world_point(material, neighbor, point, other):
	# Camera 45: world x advances by (64,-32), world y by (64,32) at 2x.
	# Swapping this for the other isometric convention produces diamond seams.
	a = tile_texture(material, 3, 4).getpixel(point)
	b = tile_texture(material, *neighbor).getpixel(other)
	assert max(abs(u - v) for u, v in zip(a, b)) <= 2


def test_mixed_habitats_join_across_tile_edges():
	palette = ((60, 85, 35), (120, 100, 60), (75, 95, 40), (75, 60, 40))
	materials = {name: Image.new('RGB', (1024, 1024), color) for name, color in zip(STYLES, palette)}
	trees = [(4, 4), (7, 2)]
	a = mixed_texture(materials, 3, 4, trees).getpixel((96, 78))
	b = mixed_texture(materials, 4, 4, trees).getpixel((32, 110))
	assert max(abs(u - v) for u, v in zip(a, b)) <= 2
