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
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program; if not, write to the
# Free Software Foundation, Inc.,
# 51 Franklin St, Fifth Floor, Boston, MA  02110-1301  USA
# ###################################################

"""The box behind tooltips and message texts, sized to its text.

Same look as the dialog cards: a light body, a thin gold line inside a dark
edge, and a soft shadow, built from plain colored containers.
"""

from fife.extensions.pychan.widgets import Container

# (position, shrink on each side, color); drawn in this order
_LAYERS = (
	((3, 3), 0, (0, 0, 0, 55)),           # shadow, offset down right
	((0, 0), 0, (70, 54, 34, 255)),       # dark edge
	((1, 1), 1, (198, 160, 92, 255)),     # gold line
	((2, 2), 2, (240, 235, 223, 252)),    # body
)

BORDER = 2   # edge + gold line
SHADOW = 3   # extra space for the shadow to the right and below


def create_box_layers():
	"""Containers making up the box; add them before the text."""
	layers = []
	for position, _shrink, color in _LAYERS:
		layer = Container(position=position)
		layer.base_color = layer.background_color = color
		layers.append(layer)
	return layers


def size_box_layers(layers, width, height):
	"""Size the box to `width` x `height` (including the border).
	@return: the space needed including the shadow"""
	for layer, (_position, shrink, _color) in zip(layers, _LAYERS):
		layer.size = width - 2 * shrink, height - 2 * shrink
	return width + SHADOW, height + SHADOW
