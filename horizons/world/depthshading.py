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

The open sea is one repeated tile. To show depth, a translucent dark blue layer
is drawn over the water: nothing next to the islands (their shallow ring stays
as it is), growing darker over DEPTH_CELLS cells towards the open sea.

Near the islands every sea cell gets its own small overlay whose darkness is
interpolated between the values at its four corners; neighbouring cells share
corner values, so the shading is smooth without steps. Blocks of 10x10 cells that
are dark everywhere get one uniform overlay of the size of the big sea tile.
The overlay images are made with Pillow and cached in the user's cache directory.

Pure view decoration: nothing of it is saved or used by the game logic.
UH_DEPTH_SHADING=0 switches it off.
"""

import logging
import os
from collections import deque

from fife import fife
from PIL import Image

import horizons.globals
from horizons.constants import LAYERS, MAP, PATHS

log = logging.getLogger('world.depthshading')

DEPTH_CELLS = 14        # cells from the coast to the darkest water
MAX_ALPHA = 0.42        # darkness of the open sea
COLOUR = (6, 28, 58)    # deep navy laid over the water
LEVELS = 12             # quantisation of the corner values (keeps the number of images small)
BLOCK = 10              # size of the big sea tiles (see World.load_raw_map)

# Which corner of a cell (A=(-,-), B=(+,-), C=(+,+), D=(-,+) around its centre) is the
# top, right, bottom and left vertex of its diamond, per camera rotation.
CORNERS_BY_ROTATION = {
	45: ('B', 'C', 'D', 'A'),
	135: ('C', 'D', 'A', 'B'),
	225: ('D', 'A', 'B', 'C'),
	315: ('A', 'B', 'C', 'D'),
}


def enabled():
	return os.environ.get('UH_DEPTH_SHADING', '1') != '0'


def distance_to_land(land, x_range, y_range):
	"""Chebyshev distance (in cells) of every cell in the ranges to the nearest land cell."""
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


def level_of(distance):
	"""Darkness level 0..LEVELS of a cell at this distance from land (None: far away)."""
	if distance is None:
		return LEVELS
	t = min(max((distance - 1) / (DEPTH_CELLS - 1), 0.0), 1.0)
	t = t * t * (3 - 2 * t)  # smoothstep
	return round(t * LEVELS)


def corner_levels(dist, x, y):
	"""Levels at the corners A, B, C, D of cell (x, y): mean of the four cells around each corner."""
	def at(cx, cy):
		return level_of(dist.get((cx, cy)))

	def corner(dx, dy):
		cells = [(x, y), (x + dx, y), (x, y + dy), (x + dx, y + dy)]
		return round(sum(at(*c) for c in cells) / 4)

	return {'A': corner(-1, -1), 'B': corner(1, -1), 'C': corner(1, 1), 'D': corner(-1, 1)}


def cell_image(corners, rotation):
	"""A 64x64 ground-tile sized image (diamond in the lower half) shading between the corners."""
	top, right, bottom, left = (corners[c] * MAX_ALPHA / LEVELS for c in CORNERS_BY_ROTATION[rotation])
	alpha = []
	for py in range(64):
		for px in range(64):
			# position in the diamond: u along top->right, v along top->left
			fx = (px + 0.5 - 32) / 32
			fy = (py + 0.5 - 32) / 16
			u = (fx + fy) / 2
			v = (fy - fx) / 2
			if not (0 <= u <= 1 and 0 <= v <= 1):
				alpha.append(0)
				continue
			a = (top * (1 - u) * (1 - v) + right * u * (1 - v) + bottom * u * v + left * (1 - u) * v)
			alpha.append(round(a * 255))
	img = Image.new('RGBA', (64, 64), COLOUR + (0,))
	img.putalpha(Image.frombytes('L', (64, 64), bytes(alpha)))
	return img


def block_image():
	"""Uniform darkness over one big sea tile (640x320 diamond)."""
	w, h = 640, 320
	alpha = []
	full = round(MAX_ALPHA * 255)
	for py in range(h):
		half = (py + 0.5) / h * 2 if py < h / 2 else (h - py - 0.5) / h * 2
		for px in range(w):
			alpha.append(full if abs(px + 0.5 - w / 2) <= half * w / 2 else 0)
	img = Image.new('RGBA', (w, h), COLOUR + (0,))
	img.putalpha(Image.frombytes('L', (w, h), bytes(alpha)))
	return img


class DepthShading:
	"""Creates the overlay instances for a world."""

	def __init__(self, world):
		self.world = world
		self.view = world.session.view
		self.layer = self.view.layers[LAYERS.GROUND]
		self.model = horizons.globals.fife.engine.getModel()
		self.cache_dir = os.path.join(PATHS.CACHE_DIR, 'depth-shading')
		os.makedirs(self.cache_dir, exist_ok=True)
		self._objects = {}

	def _image(self, name, make):
		path = os.path.join(self.cache_dir, name + '.png')
		if not os.path.exists(path):
			make().save(path)
		img = horizons.globals.fife.imagemanager.load(path)
		img.setYShift(img.getWidth() // 4 - img.getHeight() // 2)
		return img

	def _object(self, key, images):
		"""A FIFE object showing the given image per camera rotation."""
		if key not in self._objects:
			try:
				obj = self.model.createObject(key, 'depth_shading')
			except fife.NameClash:
				obj = self.model.getObject(key, 'depth_shading')
			else:
				fife.ObjectVisual.create(obj)
				visual = obj.get2dGfxVisual()
				for rotation, img in images().items():
					visual.addStaticImage(rotation, img.getHandle())
			self._objects[key] = obj
		return self._objects[key]

	def _cell_object(self, corners):
		key = 'depth_{A}_{B}_{C}_{D}'.format(**corners)
		return self._object(key, lambda: {
			rot: self._image('{}_{}'.format(key, rot), lambda rot=rot: cell_image(corners, rot))
			for rot in CORNERS_BY_ROTATION})

	def _block_object(self):
		img = None

		def images():
			nonlocal img
			img = img or self._image('depth_block', block_image)
			return {rot: img for rot in CORNERS_BY_ROTATION}
		return self._object('depth_block', images)

	def _place(self, obj, x, y):
		instance = self.layer.createInstance(obj, fife.ExactModelCoordinate(x, y, 0), '')
		fife.InstanceVisual.create(instance)

	def create(self):
		world = self.world
		land = set()
		for island in world.islands:
			land.update(island.ground_map)
		# the area of the big sea tiles: World.load_raw_map puts the tile of the block
		# starting at (bx, by) at (bx - 1, by + 9), and a tile covers 10x10 cells around
		# its position
		bx0, by0 = world.min_x - MAP.BORDER, world.min_y - MAP.BORDER
		bx_last = bx0 + (world.max_x + MAP.BORDER - 1 - bx0) // BLOCK * BLOCK
		by_last = by0 + (world.max_y + MAP.BORDER - 1 - by0) // BLOCK * BLOCK
		x0, x1 = bx0 - 1 - BLOCK // 2, bx_last - 1 + BLOCK // 2 + 1
		y0, y1 = by0 + BLOCK - 1 - BLOCK // 2, by_last + BLOCK - 1 + BLOCK // 2 + 1
		dist = distance_to_land(land, (x0 - 1, x1 + 1), (y0 - 1, y1 + 1))

		cells = blocks = 0
		for bx in range(x0, x1, BLOCK):
			for by in range(y0, y1, BLOCK):
				block_cells = [(x, y) for x in range(bx, min(bx + BLOCK, x1))
				               for y in range(by, min(by + BLOCK, y1))]
				if len(block_cells) == BLOCK * BLOCK and all(level_of(dist.get((x + dx, y + dy))) == LEVELS
				       for x, y in block_cells for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
					# a 10x10 cell diamond centred on the block (cells are centred on
					# their coordinates, so the block spans bx - 0.5 .. bx + 9.5)
					self._place(self._block_object(), bx + (BLOCK - 1) / 2, by + (BLOCK - 1) / 2)
					blocks += 1
					continue
				for x, y in block_cells:
					if (x, y) in land:
						continue
					corners = corner_levels(dist, x, y)
					if not any(corners.values()):
						continue
					self._place(self._cell_object(corners), x, y)
					cells += 1
		log.debug('depth shading: %d cell overlays, %d block overlays, %d images',
		          cells, blocks, len(self._objects))
