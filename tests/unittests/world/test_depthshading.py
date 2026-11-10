# ###################################################
# Copyright (C) 2008-2017 The Unknown Horizons Team
# team@unknown-horizons.org
# This file is part of Unknown Horizons.
#
# Unknown Horizons is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 2 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program; if not, write to the
# Free Software Foundation, Inc., 51 Franklin St, Fifth Floor, Boston, MA  02110-1301  USA
# ###################################################


from horizons.world.depthshading import (
	DEPTH_CELLS, LEVELS, cell_image, corner_levels, distance_to_land, level_of)


def test_distance_grows_away_from_land():
	dist = distance_to_land({(0, 0)}, (-30, 30), (-30, 30))
	assert dist[(0, 0)] == 0
	assert dist[(1, 1)] == 1
	assert dist[(5, -3)] == 5
	assert (DEPTH_CELLS + 5, 0) not in dist  # far away: not computed, the darkest


def test_levels_from_coast_to_open_sea():
	assert level_of(1) == 0          # next to the shallow ring: unchanged
	assert level_of(DEPTH_CELLS) == LEVELS
	assert level_of(None) == LEVELS  # beyond the computed distance
	levels = [level_of(d) for d in range(1, DEPTH_CELLS + 1)]
	assert levels == sorted(levels)


def test_neighbouring_cells_share_their_corner_values():
	"""No steps between cells: a corner has the same value seen from every cell around it."""
	dist = distance_to_land({(0, 0)}, (-30, 30), (-30, 30))
	a = corner_levels(dist, 4, 3)
	right = corner_levels(dist, 5, 3)
	below = corner_levels(dist, 4, 4)
	assert a['B'] == right['A'] and a['C'] == right['D']
	assert a['D'] == below['A'] and a['C'] == below['B']


def test_cell_image_is_a_ground_tile_diamond():
	img = cell_image({'A': LEVELS, 'B': LEVELS, 'C': LEVELS, 'D': LEVELS}, 45)
	assert img.size == (64, 64)
	alpha = img.getchannel('A')
	assert alpha.getpixel((32, 10)) == 0       # upper half is empty
	assert alpha.getpixel((32, 48)) > 0        # centre of the diamond
	assert alpha.getpixel((1, 33)) == 0        # outside the diamond
