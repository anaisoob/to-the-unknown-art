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
# 51 Franklin Street, Fifth Floor, Boston, MA  02110-1301  USA
# ###################################################

from horizons.constants import BUILDINGS
from horizons.entities import Entities
from tests.gui import gui_test


def _select(gui, building_id):
	gui.session.ingame_gui.set_cursor('building', Entities.buildings[building_id])
	gui.run()
	return gui.cursor.gui


@gui_test(use_dev_map=True, timeout=60)
def test_preview_after_a_wider_building(gui):
	"""The build panel is shared by all buildings: a farm chosen after the
	(wide) main square kept its box size and its headline moved right."""
	_select(gui, BUILDINGS.MAIN_SQUARE)
	gui.press_key(gui.Key.ESCAPE)
	panel = _select(gui, BUILDINGS.FARM)

	icon = panel.findChild(name='building')
	image = icon.image
	assert tuple(icon.size) == (image.getWidth(), image.getHeight())

	headline = panel.findChild(name='headline')
	head_box = panel.findChild(name='head_box')
	text_width = headline.real_font.getWidth(headline.text)
	left = head_box.position[0]
	right = panel.size[0] - (left + text_width)
	assert abs(left - right) <= 1
