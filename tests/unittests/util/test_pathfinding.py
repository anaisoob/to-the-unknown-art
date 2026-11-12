# ###################################################
# Copyright (C) 2008-2026 The Unknown Horizons Team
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
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program; if not, write to the
# Free Software Foundation, Inc.,
# 51 Franklin St, Fifth Floor, Boston, MA 02110-1301 USA
# ###################################################

from horizons.util.pathfinding.pathfinding import FindPath
from horizons.util.shapes import Point

# '#' is not walkable; the unit walks from A to B, diagonal steps allowed
GRID = """
....B
#.##.
.#.#.
A....
..#..
"""


def _nodes_and_ends(grid):
	nodes, ends = set(), {}
	for y, row in enumerate(grid.strip().splitlines()):
		for x, cell in enumerate(row):
			if cell != '#':
				nodes.add((x, y))
			if cell in 'AB':
				ends[cell] = (x, y)
	return nodes, ends['A'], ends['B']


def test_a_better_way_to_a_node_is_kept():
	"""A node first reached by a detour and then by a shorter way keeps the shorter
	one (before, the update was lost and the unit zigzagged: 6 steps instead of 5)."""
	nodes, start, end = _nodes_and_ends(GRID)
	path = FindPath()(Point(*start), Point(*end), nodes, diagonal=True)
	assert path == [(0, 3), (0, 2), (1, 1), (2, 0), (3, 0), (4, 0)]


def test_unreachable_destination():
	nodes, start, end = _nodes_and_ends(GRID)
	nodes -= {(3, 0), (4, 1)}
	assert FindPath()(Point(*start), Point(*end), nodes | {end}, diagonal=False) is None


DETOUR_GRID = """
#.B##.
......
..#...
...##.
.....#
.###.A
"""


def test_diagonal_paths_are_shortest():
	"""With diagonal steps the estimate counts steps; the euclidean distance
	overestimated diagonals and the path went round the left: 6 steps instead of 5."""
	nodes, start, end = _nodes_and_ends(DETOUR_GRID)
	path = FindPath()(Point(*start), Point(*end), nodes, diagonal=True)
	assert len(path) - 1 == 5


def test_diagonal_estimate_to_a_building():
	from horizons.util.pathfinding.pathfinding import diagonal_estimate_function
	from horizons.util.shapes import Rect
	rect = Rect.init_from_topleft_and_size(10, 10, 2, 2)   # tiles 10..12
	estimate = diagonal_estimate_function(rect)
	assert estimate(rect, (11, 11)) == 0
	assert estimate(rect, (7, 11)) == 3
	assert estimate(rect, (15, 4)) == 6
