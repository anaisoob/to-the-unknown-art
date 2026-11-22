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
# Free Software Foundation, Inc.,
# 51 Franklin St, Fifth Floor, Boston, MA  02110-1301  USA
# ###################################################

import os

import horizons.globals
from horizons.util.loaders.actionsetloader import ActionSetLoader
from horizons.util.loaders.tilesetloader import TileSetLoader

HD_MARK = '@2x' # 0@2x.png: made at twice the resolution of the others
ACTION_SET_SCALES = {f'as_mushroom{index}': 0.7 for index in range(6)}


def image_scale(path):
	"""Native pixel scale, including the visual size of small ambient props."""
	path = os.fspath(path)
	scale = 0.5 if HD_MARK in os.path.basename(path) else 1.0
	for component in path.replace('\\', '/').split('/'):
		if component in ACTION_SET_SCALES:
			return scale * ACTION_SET_SCALES[component]
	return scale


def place_image(img, path):
	"""Size factor and position of an action set image. An HD image (HD_MARK in its file
	name) is drawn at half its pixels, so it covers the same area as the others and is
	sharp when zoomed in (FIFE Image.setScale). The image is shifted by width / 4 -
	height / 2 of its size on the map, so the map position is the middle of its footprint."""
	scale = image_scale(path)
	img.setScale(scale)
	width, height = round(img.getWidth() * scale), round(img.getHeight() * scale)
	img.setYShift(width // 4 - height // 2)


class SQLiteAnimationLoader:
	"""Loads animations from a SQLite database.
	"""
	def __init__(self):
		pass

	def loadResource(self, anim_id):
		"""
		@param anim_id: String identifier for the image, eg "as_hunter0+idle+135"
		"""

		actionset, action, rotation = anim_id.split('+')

		animationmanager = horizons.globals.fife.animationmanager

		# if we've loaded that animation before, we can finish early
		if animationmanager.exists(anim_id):
			return animationmanager.getPtr(anim_id)

		# Set the correct loader based on the actionset
		loader = self._get_loader(actionset)

		ani = animationmanager.create(anim_id)
		frame_start, frame_end = 0.0, 0.0
		frames = loader.get_sets()[actionset][action][int(rotation)]
		# in the order of the frame end times: sorting the file names would put 10.png before 2.png
		for f, frame_end in sorted(frames.items(), key=lambda item: float(item[1])):
			img = horizons.globals.fife.imagemanager.load(f)
			place_image(img, f)
			ani.addFrame(img, max(1, int((float(frame_end) - frame_start) * 1000)))
			frame_start = float(frame_end)
		# currently unused. would trigger onInstanceActionFrame of
		# fife.InstanceActionListener instance
		ani.setActionFrame(-1)
		return ani

	def _get_loader(self, actionset):
			if actionset.startswith("ts_"):
				loader = TileSetLoader
			elif actionset.startswith("as_"):
				loader = ActionSetLoader
			else:
				assert False, "Invalid set being loaded: " + actionset
			return loader

	def load_image(self, f, actionset, action, rotation):
		loader = self._get_loader(actionset)
		entry = loader.get_sets()[actionset][action][int(rotation)][f]

		# Load the surface before callers compute offsets. A merely created resource
		# can have zero dimensions until its first render, especially off-screen tiles.
		return horizons.globals.fife.imagemanager.load(f)
