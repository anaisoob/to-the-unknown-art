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

from fife import fife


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
