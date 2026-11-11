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


"""The minimap, the tab panel below it and the city name stay inside the window."""

import os

import horizons.globals
from horizons.constants import GUI, RES
from horizons.gui.tabs.buyselltab import BuySellTab
from tests.gui import gui_test
from tests.gui.helper import found_settlement


def _right(widget):
	return widget.position[0] + widget.size[0]


@gui_test(use_fixture='plain', timeout=120)
def test_hud_keeps_a_margin_and_text_fits(gui):
	# fonts are scaled with the window only; FIFE's extra font scaling for the display
	# scale made the text too large for the fixed-size widgets (cut headlines)
	assert not horizons.globals.fife.engine_settings.isGUIScalingEnabled()

	found_settlement(gui, (59, 1), (56, 3))
	gui.cursor_click(56, 3, 'left')
	gui.run()
	ingame_gui = gui.session.ingame_gui
	width = horizons.globals.fife.get_screen_size()[0]

	mainhud = ingame_gui.mainhud
	assert _right(mainhud) == width - GUI.HUD_MARGIN_RIGHT
	assert mainhud.position[1] == GUI.HUD_MARGIN_TOP

	# the city name ends left of the minimap ring
	cityinfo = ingame_gui.cityinfo._widget
	assert cityinfo.size[0] > 0
	assert _right(cityinfo) <= mainhud.position[0]

	# the trade tab: a sell offer and a trade history entry
	menu = ingame_gui.get_cur_menu()
	menu.show_tab(next(i for i, tab in enumerate(menu._tabs) if isinstance(tab, BuySellTab)))
	gui.run()
	tab = menu.current_tab
	tab.slot_widgets[0].action = 'sell'
	tab.add_resource(RES.FOOD, 0, 40)
	tab.trade_post.trade_history.append((1, gui.session.world.player.worldid, RES.FOOD, -6, 12))
	tab.refresh()
	gui.run(10)

	# the panel background (251 px) ends inside the window
	assert tab.widget.position[0] + 251 <= width

	shot = os.environ.get('UH_TEST_SCREENSHOT')
	if shot:
		horizons.globals.fife.engine.getRenderBackend().captureScreen(shot)
