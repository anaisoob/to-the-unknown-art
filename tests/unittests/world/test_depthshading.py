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
	DEPTH_CELLS,
	MAX_ALPHA,
	corner_alphas,
	darkness,
	distance_to_land,
)


def test_distance_grows_away_from_land():
	dist = distance_to_land({(0, 0)}, (-30, 30), (-30, 30))
	assert dist[(0, 0)] == 0
	assert dist[(1, 1)] == 1
	assert dist[(5, -3)] == 5
	assert (DEPTH_CELLS + 5, 0) not in dist  # far away: not computed, the darkest


def test_darkness_from_coast_to_open_sea():
	assert darkness(1) == 0          # next to the shallow ring: unchanged
	assert darkness(DEPTH_CELLS) == 1
	assert darkness(None) == 1       # beyond the computed distance
	values = [darkness(d) for d in range(1, DEPTH_CELLS + 1)]
	assert values == sorted(values)


def test_corner_grid():
	"""(w + 1) x (h + 1) corners; far from land the full darkness, at the land none."""
	dist = distance_to_land({(0, 0)}, (-40, 40), (-40, 40))
	alphas = corner_alphas(dist, -30, -30, 60, 60)
	assert len(alphas) == 61 * 61
	assert alphas[0] == round(MAX_ALPHA * 255)        # corner far away
	centre = 30 * 61 + 30                              # corner at (-0.5, -0.5), next to the land cell
	assert alphas[centre] == 0
	assert max(alphas) == round(MAX_ALPHA * 255)
