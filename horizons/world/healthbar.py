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


"""The health bar drawn over a unit or a building (green: health left, red: lost)."""

from functools import lru_cache

from fife import fife
from PIL import Image

from horizons.util.loaders.sqliteanimationloader import image_scale


@lru_cache(maxsize=128)
def unit_health_bar_y(paths, fallback):
	"""Keep a stable bar above every view, including owner-colour pennants.

	Use logical pixels, so source images and atlas regions have the same position.
	The caller chooses which units use visible bounds instead of class offsets.
	"""
	heights = []
	for path in paths:
		scale = image_scale(path)
		with Image.open(path) as image:
			bounds = image.getchannel('A').point(lambda alpha: 255 if alpha > 32 else 0).getbbox()
			if bounds:
				heights.append(round(image.width * scale) // 4 - round(image.height * scale)
				               + round(bounds[1] * scale) - 4)
	return min(heights) if heights else fallback


def building_health_bar_y(path, width, height):
	"""Place HD bars above the visible building, ignoring faint shadow-catcher pixels.

	HD renders have transparent headroom; the full canvas would put the bar far
	above the roof. Ordinary sprites retain their existing placement.
	"""
	scale = image_scale(path)
	y = round(width * scale) // 4 - round(height * scale)
	if scale == 1.0:
		return y + 12
	with Image.open(path) as image:
		bounds = image.getchannel('A').point(lambda alpha: 255 if alpha > 32 else 0).getbbox()
	return y + round(bounds[1] * scale) - 4 if bounds else y + 12


def draw_health_bar(renderer, name, instance, health, max_health, y, zoom):
	"""Draw the bar *name* with the GenericRenderer *renderer*, *y* pixels (at zoom 1)
	from the map position of the FIFE *instance* (negative: above it)."""
	height = int(5 * zoom)
	width = int(50 * zoom)
	y_pos = int(y * zoom)
	relative_x = int((width * health) // max_health - (width // 2))
	# mid_node is the coord separating healthy (green) and damaged (red) quads
	mid_node_top = fife.RendererNode(instance, fife.Point(relative_x, y_pos - height))
	mid_node_btm = fife.RendererNode(instance, fife.Point(relative_x, y_pos))

	left_upper = fife.RendererNode(instance, fife.Point(-width // 2, y_pos - height))
	right_upper = fife.RendererNode(instance, fife.Point(width // 2, y_pos - height))
	left_lower = fife.RendererNode(instance, fife.Point(-width // 2, y_pos))
	right_lower = fife.RendererNode(instance, fife.Point(width // 2, y_pos))

	if health > 0: # draw healthy part of health bar
		renderer.addQuad(name, left_upper, left_lower, mid_node_btm, mid_node_top, 0, 255, 0)
	if health < max_health: # draw damaged part
		renderer.addQuad(name, mid_node_top, mid_node_btm, right_lower, right_upper, 255, 0, 0)
