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

import horizons.main
from horizons.gui.keylisteners.mainlistener import MainListener
from horizons.savegamemanager import SavegameManager
from tests.gui import gui_test


def _quit_via_pause_menu(gui, button):
	gui.trigger('mainhud/gameMenuButton')

	def dialog():
		assert gui.find('quit_session_window')
		gui.trigger('quit_session_window/' + button)

	with gui.handler(dialog):
		gui.trigger('menu/quit')


@gui_test(use_dev_map=True, timeout=120, cleanup_userdir=True)
def test_quit_save(gui):
	"""Save and quit: back in the main menu, the game can be continued."""
	assert SavegameManager.get_newest_save() is None
	_quit_via_pause_menu(gui, 'okButton')

	assert horizons.main.session is None
	assert gui.find('menu') and gui.find('continue_label')
	assert SavegameManager.get_newest_save() is not None
	assert gui.find('continue_label').isVisible()


@gui_test(use_dev_map=True, timeout=120, cleanup_userdir=True)
def test_quit_without_saving(gui):
	_quit_via_pause_menu(gui, 'deleteButton')

	assert horizons.main.session is None
	assert SavegameManager.get_newest_save() is None


@gui_test(use_dev_map=True, timeout=120, cleanup_userdir=True)
def test_quit_cancel(gui):
	"""Cancel keeps playing, nothing saved."""
	session = horizons.main.session
	_quit_via_pause_menu(gui, 'cancelButton')

	assert horizons.main.session is session and session.is_alive
	assert SavegameManager.get_newest_save() is None


@gui_test(use_dev_map=True, timeout=120, cleanup_userdir=True)
def test_window_close_asks_in_game(gui):
	"""Closing the window during a game asks too (it used to quit at once)."""
	answers = []

	def dialog():
		assert gui.find('quit_session_window')
		gui.trigger('quit_session_window/cancelButton')

	with gui.handler(dialog):
		answers.append(MainListener._may_quit())

	assert answers == [False]
	assert horizons.main.session.is_alive
