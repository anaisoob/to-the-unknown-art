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

from unittest import mock

import horizons.globals
import horizons.main
from horizons.gui.gui import MainMenu
from tests.gui import gui_test


@gui_test(timeout=60)
def test_credits(gui):
	"""Test that the credits page shows up."""

	gui.trigger('menu/credits_label')
	gui.trigger('credits_window/okButton')
	assert not gui.find('credits_window')


@gui_test(timeout=60)
def test_help(gui):
	"""Test that the help page shows up."""

	gui.trigger('menu/help_label')
	gui.trigger('help_window/okButton')
	assert not gui.find('help_window')


@gui_test(timeout=60)
def test_settings(gui):
	gui.trigger('menu/settings_label')
	gui.trigger('settings_window/cancelButton')


def _main_menu_layout_fits(gui):
	width, height = horizons.globals.fife.get_screen_size()
	menu = gui.find('menu')
	assert menu.size == (width, height)

	bottoms = []
	for name in MainMenu.ENTRIES:
		entry = gui.find(name)
		if not entry.isVisible():
			continue
		x, y = entry.position
		assert x >= 0 and x + entry.size[0] <= width, name
		bottoms.append(y + entry.size[1])
	# entries are in a column, above the footer
	assert bottoms == sorted(bottoms)
	assert bottoms[-1] <= gui.find('changeBackground').position[1]

	background = horizons.main.gui._background._image
	bx, by = background.position
	bw, bh = background.size
	assert bx <= 0 and by <= 0 and bx + bw >= width and by + bh >= height


@gui_test(timeout=60)
def test_main_menu_layout(gui):
	"""All entries are visible in a column and the background covers the window."""
	_main_menu_layout_fits(gui)


def _visible_entries(gui):
	return [name for name in MainMenu.ENTRIES if gui.find(name).isVisible()]


@gui_test(timeout=60, env={'INCLUDE_MULTIPLAYER': ''})
def test_multiplayer_hidden_by_default(gui):
	"""Multiplayer is untested in the fork: no menu entry, no gap in the column."""
	entries = _visible_entries(gui)
	assert 'multi_label' not in entries
	assert gui.find('editor_label').position[1] - gui.find('load_label').position[1] == \
	       MainMenu.ENTRY_SIZE[1] + MainMenu.ENTRY_SPACING
	_main_menu_layout_fits(gui)

	# a dialog in between does not bring it back
	gui.trigger('menu/credits_label')
	gui.trigger('credits_window/okButton')
	assert 'multi_label' not in _visible_entries(gui)


@gui_test(timeout=60, env={'INCLUDE_MULTIPLAYER': 'true'})
def test_multiplayer_shown_with_env(gui):
	entries = _visible_entries(gui)
	assert 'multi_label' in entries
	assert entries.index('multi_label') == entries.index('load_label') + 1
	_main_menu_layout_fits(gui)


@gui_test(timeout=60)
def test_main_menu_follows_window_size(gui):
	window = horizons.globals.fife.engine.getWindow()
	old_size = window.getWidthInPoints(), window.getHeightInPoints()
	window.setSize(1280, 720)
	gui.run()
	try:
		assert horizons.globals.fife.get_screen_size() == (1280, 720)
		_main_menu_layout_fits(gui)
	finally:
		window.setSize(*old_size)
		gui.run()


@gui_test(timeout=60)
def test_main_menu_hover(gui):
	entry = gui.find('load_label')
	normal = entry.background_color
	gui.trigger(entry, 'mouseEntered')
	assert entry.background_color != normal
	gui.trigger(entry, 'mouseExited')
	assert entry.background_color == normal


@gui_test(timeout=60)
def test_main_menu_after_dialog(gui):
	"""Closing a dialog leaves no stale hover highlight, no dimmed background and
	the same layout (the entry got no mouseExited while the menu was hidden)."""
	background = horizons.main.gui._background
	logo_size = gui.find('menu_logo').size
	positions = {name: gui.find(name).position for name in MainMenu.ENTRIES}
	normal = gui.find('help_label').background_color
	assert not background.dimmed

	gui.trigger('menu/help_label', 'mouseEntered')
	gui.trigger('menu/help_label')
	assert background.dimmed
	gui.trigger('help_window/okButton')

	assert not background.dimmed
	assert gui.find('help_label').background_color == normal
	assert gui.find('menu_logo').size == logo_size
	assert {name: gui.find(name).position for name in MainMenu.ENTRIES} == positions


@gui_test(timeout=60)
def test_editor_start_menu_on_top_of_background(gui):
	"""The editor start menu was shown from its constructor, before the main menu
	hid; it must only be shown by the window manager (else the dim covered it)."""
	shown = []
	from horizons.gui.modules.editorstartmenu import EditorStartMenu
	original = EditorStartMenu.show

	def record_show(self):
		shown.append(self._gui._top_added)  # already on screen?
		return original(self)

	with mock.patch.object(EditorStartMenu, 'show', record_show):
		gui.trigger('menu/editor_label')
	assert shown == [False], "the editor start menu was already visible before it was opened"
	gui.trigger('editor_start_menu/load_existing_map')
	assert gui.find('editor_start_menu').isVisible()
	gui.trigger('editor_start_menu/cancel')


def _change_pause_key_in_settings(gui):
	"""Open the settings and bind PAUSE to Q, as the hotkey page does."""
	gui.trigger('menu/settings_label')
	horizons.globals.fife.set_key_for_action('PAUSE', ['Q'])
	horizons.main.gui.settings_dialog.hotkey_interface.update_buttons_text()


@gui_test(timeout=60)
def test_hotkey_change_discarded_on_cancel(gui):
	"""Hotkey changes are undone when the settings are closed without OK (#2306)."""
	original = list(horizons.globals.fife.get_keys_for_action('PAUSE'))
	assert original != ['Q']

	_change_pause_key_in_settings(gui)
	gui.trigger('settings_window/cancelButton')
	assert horizons.globals.fife.get_keys_for_action('PAUSE') == original

	# a popup on top of the settings (e.g. 'overwrite this key?') re-shows them
	_change_pause_key_in_settings(gui)

	def popup():
		gui.trigger('popup_window/okButton')

	with gui.handler(popup):
		horizons.main.gui.open_popup("Confirmation for overwriting", "?", show_cancel_button=True)
	assert gui.find('settings_window')
	gui.trigger('settings_window/cancelButton')
	assert horizons.globals.fife.get_keys_for_action('PAUSE') == original

	_change_pause_key_in_settings(gui)
	gui.press_key(gui.Key.ESCAPE)
	assert not gui.find('settings_window')
	assert horizons.globals.fife.get_keys_for_action('PAUSE') == original

	_change_pause_key_in_settings(gui)
	gui.trigger('settings_window/okButton')
	assert horizons.globals.fife.get_keys_for_action('PAUSE') == ['Q']
	horizons.globals.fife.set_key_for_action('PAUSE', original)
	horizons.globals.fife.save_settings()


@gui_test(timeout=60)
def test_first_start_shows_default_background(gui):
	"""A new player sees the harbour painting; "Change background" goes on from there."""
	background = horizons.main.gui._background
	assert background.bg_images[0] == background.DEFAULT_IMAGE
	assert horizons.globals.fife.get_uh_setting('LatestBackground') == background.DEFAULT_IMAGE

	gui.trigger('menu/changeBackground')
	assert background.bg_images[0] != background.DEFAULT_IMAGE
	assert horizons.globals.fife.get_uh_setting('LatestBackground') == background.bg_images[0]
