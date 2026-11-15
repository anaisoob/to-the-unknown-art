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

import os

import horizons.globals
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
	normal, hovered, pressed = PauseMenu.entry_colors()
	gui.press_key(gui.Key.ESCAPE)
	_frames(gui)

	label = gui.find('savegame')
	button = gui.find('savegameButton')
	assert _rgba(label) == normal
	normal_image = _up_image(button)
	shot = os.environ.get('UH_TEST_SCREENSHOT')
	if shot:
		_frames(gui)
		horizons.globals.fife.engine.getRenderBackend().captureScreen(shot + '-normal.png')

	# hovering the icon highlights the label too, and colors the icon
	gui.trigger('menu/savegameButton', 'mouseEntered')
	assert _rgba(label) == hovered
	if shot:
		_frames(gui)
		horizons.globals.fife.engine.getRenderBackend().captureScreen(shot + '-hover.png')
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


@gui_test(use_dev_map=True, timeout=60)
def test_full_row_mouse_hover(gui):
	"""Move the real SDL pointer over the icon, text and empty row space."""
	from horizons.gui.style import refresh_menu_theme

	theme = os.environ.get('UH_PAUSE_THEME')
	if theme in ('light', 'dark'):
		horizons.globals.fife.set_uh_setting('MenuTheme', theme)
		refresh_menu_theme()
	import ctypes

	lib = ctypes.CDLL('libfifengine.so')
	lib.SDL_WarpMouseInWindow.argtypes = [ctypes.c_void_p, ctypes.c_float, ctypes.c_float]
	lib.SDL_WarpMouseInWindow.restype = None

	def move(x, y):
		lib.SDL_WarpMouseInWindow(None, x, y)
		_frames(gui, 10)

	gui.press_key(gui.Key.ESCAPE)
	_frames(gui)
	move(20, 500)
	normal, hovered, _pressed = PauseMenu.entry_colors()
	label = gui.find('savegame')
	button = gui.find('savegameButton')
	x, y = label.getAbsolutePos()
	shot = os.environ.get('UH_TEST_SCREENSHOT')
	backend = horizons.globals.fife.engine.getRenderBackend()
	if shot:
		backend.captureScreen(shot + '-normal.png')

	for dx in (28, 100, 290):
		move(x + dx, y + 25)
		assert _rgba(label) == hovered, (dx, _rgba(label), label.getAbsolutePos(), label.size)
		assert _up_image(button) == button._prop_hoverimage['source']
		assert _rgba(gui.find('savegame_accent')) == (198, 160, 92, 255)
	if shot:
		backend.captureScreen(shot + '-hover.png')

	# Move directly to the next row: only that row should stay highlighted.
	load = gui.find('loadgame')
	lx, ly = load.getAbsolutePos()
	move(lx + 290, ly + 25)
	assert _rgba(label) == normal
	assert _rgba(load) == hovered
	move(20, 500)
	assert _rgba(load) == normal
	gui.press_key(gui.Key.ESCAPE)
	_frames(gui)
