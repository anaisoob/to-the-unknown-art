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

import horizons.globals
from tests.gui import gui_test


def _cursor(gui):
	return horizons.globals.fife.cursor.getImage().getName()


def _image(name):
	return horizons.globals.fife.cursor_images[name].getName()


def _move(gui, over_gui):
	evt = gui._make_mouse_event(500, 400)
	evt.isConsumedByWidgets.return_value = over_gui
	gui.cursor.mouseMoved(evt)


@gui_test(use_dev_map=True, timeout=60)
def test_tool_cursor_only_over_the_map(gui):
	"""Upstream #1291: the cursor of the tearing tool or the pipette stayed
	while the mouse was over gui widgets (resource bar, minimap, ...)."""
	for tool, image in (('tearing', 'tearing'), ('pipette', 'pipette')):
		gui.session.ingame_gui.set_cursor(tool)
		_move(gui, over_gui=False)
		assert _cursor(gui) == _image(image)
		_move(gui, over_gui=True)
		assert _cursor(gui) == _image('default')
		_move(gui, over_gui=False)
		assert _cursor(gui) == _image(image)
		gui.session.ingame_gui.set_cursor()
		assert _cursor(gui) == _image('default')


@gui_test(use_dev_map=True, timeout=60)
def test_rename_cursor_does_not_drop_the_tool_cursor(gui):
	"""Leaving a renamable text reset the cursor even with a tool active."""
	fife = horizons.globals.fife
	gui.session.ingame_gui.set_cursor('tearing')
	_move(gui, over_gui=True)
	fife.set_widget_cursor_image('rename')
	assert _cursor(gui) == _image('rename')
	fife.set_widget_cursor_image(None)
	assert _cursor(gui) == _image('default')
	_move(gui, over_gui=False)
	assert _cursor(gui) == _image('tearing')
