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

from horizons.gui.modules.pausemenu import PauseMenu
from tests.gui import gui_test


def _rgba(widget):
	c = widget.background_color
	return (c.r, c.g, c.b, c.a)


def _up_image(button):
	# pychan returns a new GuiImage; the path it was set from is kept here
	return button._prop_upimage['source']


def _frames(gui, n=5):
	# the pause menu pauses the game; gui.run(seconds) would wait forever
	for _ in range(n):
		gui.run()


@gui_test(use_dev_map=True, timeout=60)
def test_entries_highlight_on_hover_and_press(gui):
	normal, hovered, pressed = PauseMenu.ENTRY_BACKGROUND_COLOR
	gui.press_key(gui.Key.ESCAPE)
	_frames(gui)

	label = gui.find('savegame')
	button = gui.find('savegameButton')
	assert _rgba(label) == normal
	normal_image = _up_image(button)

	# hovering the icon highlights the label too, and colors the icon
	gui.trigger('menu/savegameButton', 'mouseEntered')
	assert _rgba(label) == hovered
	assert _up_image(button) == button._prop_hoverimage['source'] != normal_image

	gui.trigger('menu/savegame', 'mousePressed')
	assert _rgba(label) == pressed

	gui.trigger('menu/savegame', 'mouseExited')
	assert _rgba(label) == normal
	assert _up_image(button) == normal_image

	# an entry still highlighted when the menu closes is cleared on reopening
	gui.trigger('menu/help', 'mouseEntered')
	gui.press_key(gui.Key.ESCAPE)
	_frames(gui)
	gui.press_key(gui.Key.ESCAPE)
	_frames(gui)
	assert _rgba(gui.find('help')) == normal
