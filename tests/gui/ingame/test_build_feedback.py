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

import os

import horizons.globals
from horizons.constants import BUILDINGS
from horizons.entities import Entities
from horizons.util.shapes import Point
from tests.gui import gui_test
from tests.gui.helper import found_settlement


@gui_test(use_dev_map=True, timeout=120)
def test_mine_off_deposit_names_the_deposit(gui):
	"""Placing a clay pit on plain ground says that it needs a clay deposit."""
	session = gui.session
	settlement = found_settlement(gui, (11, 1), (11, 6))
	clay_pit = Entities.buildings[BUILDINGS.CLAY_PIT]
	# a free spot on the island inside the settlement, away from any deposit
	island = session.world.get_island(Point(11, 6))

	def free(x, y):
		tile = settlement.ground_map.get((x, y))
		return tile is not None and tile.object is None and (x, y) in island.ground_map
	point = next(Point(x, y) for (x, y) in sorted(settlement.ground_map)
	             # the tool takes the point as the centre, so keep a margin around it
	             if all(free(x + dx, y + dy)
	                    for dx in range(-2, clay_pit.size[0] + 2)
	                    for dy in range(-2, clay_pit.size[1] + 2)))

	session.ingame_gui.set_cursor('building', clay_pit)
	gui.run()
	tool = gui.cursor
	session.view.center(point.x, point.y)
	tool.preview_build(point, point)
	tool.do_build()
	gui.run(30)

	label = session.ingame_gui.message_widget.text_widget.findChild(name='text')
	# the label wraps long texts
	assert ' '.join(label.text.split()) == 'This building needs a resource source: Clay Deposit'

	shot = os.environ.get('UH_TEST_SCREENSHOT')
	if shot:
		horizons.globals.fife.engine.getRenderBackend().captureScreen(shot)
