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

"""Ask whether to save a running singleplayer game before leaving it."""

from horizons.command.game import PauseCommand, UnPauseCommand
from horizons.gui.util import load_uh_widget
from horizons.gui.widgets.imagebutton import CancelButton, DeleteButton, OkButton
from horizons.gui.windows import Dialog
from horizons.i18n import gettext as T

SAVE = 'save'
DISCARD = 'discard'


class QuitSessionDialog(Dialog):
	"""Save and quit (ok, also ENTER) / quit without saving / back to the game
	(cancel, also ESC). Returns SAVE, DISCARD or None."""
	modal = True
	return_events = {
		OkButton.DEFAULT_NAME: SAVE,
		DeleteButton.DEFAULT_NAME: DISCARD,
		CancelButton.DEFAULT_NAME: None,
	}

	def __init__(self, windows, title):
		self._title = title
		super().__init__(windows)

	def prepare(self):
		self._gui = load_uh_widget('quit_session.xml')
		self._gui.findChild(name='headline').text = self._title
		self._gui.findChild(name='popup_message').text = T(
			"Save the game before quitting? You can continue it later from the main menu.")
		self._gui.findChild(name=OkButton.DEFAULT_NAME).helptext = T("Save and quit")
		self._gui.findChild(name=DeleteButton.DEFAULT_NAME).helptext = T("Quit without saving")
		self._gui.findChild(name=CancelButton.DEFAULT_NAME).helptext = T("Return to game")
		self._gui.adaptLayout()


def confirm_quit_session(session, title):
	"""Ask before a singleplayer game ends and save it if wanted.

	@return: True if the game may end (it was saved, or the player chose not to
	         save), False to keep playing.
	"""
	windows = session.ingame_gui.windows
	PauseCommand(suggestion=True).execute(session)
	try:
		choice = windows.open(QuitSessionDialog(windows, title))
		if choice == SAVE:
			if session.save_on_quit():
				return True
			windows.open_popup(T('Error'), T('Failed to save.'))
			return False
		return choice == DISCARD
	finally:
		UnPauseCommand(suggestion=True).execute(session)
