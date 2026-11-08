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

import horizons.globals
from horizons.gui.modules.loadingscreen import LoadingScreen
from tests.gui import gui_test


@gui_test(timeout=60)
def test_loading_screen_is_centered_in_resized_window(gui):
	"""
	The window can differ from the ScreenResolution setting (maximized on Wayland,
	shrunk by desktop panels). The loading box must be centered in the actual window.
	"""
	window = horizons.globals.fife.engine.getWindow()
	old_size = window.getWidthInPoints(), window.getHeightInPoints()
	window.setSize(1200, 700)
	gui.run()
	try:
		width, height = horizons.globals.fife.get_screen_size()
		assert (width, height) == (window.getWidthInPoints(), window.getHeightInPoints())
		assert (width, height) != old_size, "the test window should have been resized"
		screen = LoadingScreen()
		screen.show()
		box = screen._widget.findChild(name='loading_box')
		assert box.position == ((width - box.size[0]) // 2, (height - box.size[1]) // 2)
		quote_area = screen._widget.findChild(name='quote_area')
		assert quote_area.position[1] + quote_area.size[1] == height
		screen.hide()
	finally:
		window.setSize(*old_size)
		gui.run()
