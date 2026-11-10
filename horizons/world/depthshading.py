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
# MERCHANTABILITY OR FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program; if not, write to the
# Free Software Foundation, Inc.,
# 51 Franklin St, Fifth Floor, Boston, MA  02110-1301  USA
# ###################################################

"""Deeper water away from the islands.

The open sea is one repeated tile. To show depth, a translucent dark blue is laid
over the water: nothing next to the islands (their shallow ring stays as it is),
growing darker over DEPTH_CELLS cells towards the open sea.

FIFE's ShadeRenderer (a patch of this fork) draws it as one mesh over the water
layer, with an alpha value at every cell corner that the graphics card blends
smoothly across the cells. Neighbouring cells share their corners, so there are
no seams at any zoom or display scale.

Pure view decoration: nothing of it is saved or used by the game logic.
UH_DEPTH_SHADING=0 switches it off.
"""

import logging
import os
import shutil
from collections import deque

from fife import fife

from horizons.constants import LAYERS, MAP, PATHS

log = logging.getLogger('world.depthshading')

DEPTH_CELLS = 14        # cells from the coast to the darkest water
MAX_ALPHA = 0.42        # darkness of the open sea
COLOUR = (6, 28, 58)    # deep navy laid over the water
BLOCK = 10              # size of the big sea tiles (see World.load_raw_map)


def enabled():
	return os.environ.get('UH_DEPTH_SHADING', '1') != '0'


def distance_to_land(land, x_range, y_range):
	"""Chebyshev distance (in cells) of the cells in the ranges to the nearest land cell,
	up to DEPTH_CELLS + 1; cells further away are left out."""
	dist = {}
	queue = deque()
	for coords in land:
		dist[coords] = 0
		queue.append(coords)
	x0, x1 = x_range
	y0, y1 = y_range
	while queue:
		x, y = queue.popleft()
		d = dist[(x, y)] + 1
		if d > DEPTH_CELLS + 1:
			continue
		for dx in (-1, 0, 1):
			for dy in (-1, 0, 1):
				n = (x + dx, y + dy)
				if n not in dist and x0 <= n[0] < x1 and y0 <= n[1] < y1:
					dist[n] = d
					queue.append(n)
	return dist


def darkness(distance):
	"""Darkness 0..1 of a cell at this distance from land (None: far away)."""
	if distance is None:
		return 1.0
	t = min(max((distance - 1) / (DEPTH_CELLS - 1), 0.0), 1.0)
	return t * t * (3 - 2 * t)  # smoothstep


def corner_alphas(dist, x0, y0, width, height):
	"""Alpha 0..255 of the (width + 1) x (height + 1) corners of the cells from (x0, y0),
	row by row. A corner is the mean of the four cells around it, so the cells around
	a corner all see the same value."""
	cell = {}

	def at(x, y):
		if (x, y) not in cell:
			cell[(x, y)] = darkness(dist.get((x, y)))
		return cell[(x, y)]

	alphas = []
	scale = MAX_ALPHA * 255
	for j in range(height + 1):
		cy = y0 + j
		for i in range(width + 1):
			cx = x0 + i
			# corner (i, j) lies between the cells (cx - 1, cy - 1) and (cx, cy)
			mean = (at(cx - 1, cy - 1) + at(cx, cy - 1) + at(cx - 1, cy) + at(cx, cy)) / 4
			alphas.append(round(mean * scale))
	return alphas


def sea_area(world):
	"""Cells covered by the big sea tiles: World.load_raw_map puts the tile of the block
	starting at (bx, by) at (bx - 1, by + 9); a tile covers 10x10 cells around it.
	Returns (x0, y0, width, height)."""
	bx0, by0 = world.min_x - MAP.BORDER, world.min_y - MAP.BORDER
	bx_last = bx0 + (world.max_x + MAP.BORDER - 1 - bx0) // BLOCK * BLOCK
	by_last = by0 + (world.max_y + MAP.BORDER - 1 - by0) // BLOCK * BLOCK
	x0, x1 = bx0 - 1 - BLOCK // 2, bx_last - 1 + BLOCK // 2 + 1
	y0, y1 = by0 + BLOCK - 1 - BLOCK // 2, by_last + BLOCK - 1 + BLOCK // 2 + 1
	return x0, y0, x1 - x0, y1 - y0


def create(world):
	"""Hand the depth of the sea to FIFE's ShadeRenderer of the world's camera."""
	if not hasattr(fife, 'ShadeRenderer'):
		log.warning('FIFE without ShadeRenderer: no depth shading')
		return
	# images of the first version, drawn as tiles (seams when scaled); no longer needed
	shutil.rmtree(os.path.join(PATHS.CACHE_DIR, 'depth-shading'), ignore_errors=True)
	view = world.session.view
	renderer = fife.ShadeRenderer.getInstance(view.cam)
	land = set()
	for island in world.islands:
		land.update(island.ground_map)
	x0, y0, width, height = sea_area(world)
	dist = distance_to_land(land, (x0 - 1, x0 + width + 1), (y0 - 1, y0 + height + 1))
	renderer.setColor(*COLOUR)
	renderer.setGrid(x0, y0, width, height, corner_alphas(dist, x0, y0, width, height))
	renderer.clearActiveLayers()
	renderer.addActiveLayer(view.layers[LAYERS.WATER])
	renderer.setEnabled(True)
	log.debug('depth shading: %dx%d cells from (%d, %d)', width, height, x0, y0)
