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

from fife.extensions.pychan.widgets import Container

import horizons.globals
from horizons.command.game import PauseCommand, UnPauseCommand
from horizons.gui.modules.editorstartmenu import EditorStartMenu
from horizons.gui.modules.quitsession import confirm_quit_session
from horizons.gui.modules.select_savegame import SelectSavegameDialog
from horizons.gui.modules.settings import SettingsDialog
from horizons.gui.style import apply_menu_theme, current_menu_theme
from horizons.gui.util import load_uh_widget
from horizons.gui.windows import Window
from horizons.i18n import gettext as T
from horizons.spsession import SPSession
from horizons.util.python.callback import Callback
from horizons.util.startgameoptions import StartGameOptions


def _get_horizons_main():
    """Lazy import to avoid circular dependency."""
    import horizons.main
    return horizons.main


class PauseMenu(Window):

	# (label, icon) of each entry; hovering either highlights the whole entry
	ENTRIES = (
		('start', 'startGame'),
		('savegame', 'savegameButton'),
		('loadgame', 'loadgameButton'),
		('settings', 'settingsLink'),
		('help', 'helpLink'),
		('quit', 'closeButton'),
	)
	# Normal, hover and press cover the entire action, including its icon.
	ENTRY_BACKGROUND_COLOR = [(0, 0, 0, 0), (198, 160, 92, 90), (198, 160, 92, 170)]
	DARK_ENTRY_BACKGROUND_COLOR = [(0, 0, 0, 0), (198, 160, 92, 34), (198, 160, 92, 65)]
	ENTRY_PADDING = (11, 14, 11, 58)

	def __init__(self, session, ingame_gui, windows, in_editor_mode=False):
		super().__init__(windows)

		self._session = session
		self._ingame_gui = ingame_gui
		self._in_editor_mode = in_editor_mode

		self.settings_dialog = SettingsDialog(self._windows)

		name = 'editor_pause_menu.xml' if in_editor_mode else 'ingamemenu.xml'
		self._gui = load_uh_widget(name)
		self._gui.position_technique = 'center:center'
		self._shade = Container(base_color=(5, 10, 15, 125), background_color=(5, 10, 15, 125))

		events = {
			'load': self._load_game,
			'save': self._save_game,
			'sett': lambda: self._windows.open(self.settings_dialog),
			'help': ingame_gui.toggle_help,
			'start': self._windows.close,
			'quit': self._do_quit,
		}

		self._gui.mapEvents({
			# icons
			'loadgameButton': events['load'],
			'savegameButton': events['save'],
			'settingsLink': events['sett'],
			'helpLink': events['help'],
			'startGame': events['start'],
			'closeButton': events['quit'],
			# labels
			'loadgame': events['load'],
			'savegame': events['save'],
			'settings': events['sett'],
			'help': events['help'],
			'start': events['start'],
			'quit': events['quit'],
		})

		highlight_events = {}
		for label, icon in self.ENTRIES:
			entry = self._gui.findChildByName(label)
			entry.background_color = self.ENTRY_BACKGROUND_COLOR[0]
			entry.padding = self.ENTRY_PADDING
			button = self._gui.findChildByName(icon)
			button.normal_up_image = button.up_image
			for name in (label, icon, label + '_accent'):
				if name.endswith('_accent'):
					highlight_events[name] = events[{'savegame': 'save', 'loadgame': 'load', 'settings': 'sett'}.get(label, label)]
				highlight_events[name + '/mouseEntered'] = Callback(self._highlight, label, 1)
				highlight_events[name + '/mouseExited'] = Callback(self._highlight, label, 0)
				highlight_events[name + '/mousePressed'] = Callback(self._highlight, label, 2)
				highlight_events[name + '/mouseReleased'] = Callback(self._highlight, label, 1)
		self._gui.mapEvents(highlight_events)

		self._gui._menu_theme_callback = self._apply_theme
		apply_menu_theme(self._gui)

	@classmethod
	def entry_colors(cls):
		return cls.DARK_ENTRY_BACKGROUND_COLOR if current_menu_theme() == 'dark' else cls.ENTRY_BACKGROUND_COLOR

	def _apply_theme(self):
		dark = current_menu_theme() == 'dark'
		for name, color in (
			('pause_frame', (123, 104, 70, 255) if dark else (198, 160, 92, 255)),
			('pause_surface', (17, 24, 29, 255) if dark else (238, 233, 221, 255)),
		):
			child = self._gui.findChildByName(name)
			child.base_color = child.background_color = color
		self._clear_highlights()

	def _highlight(self, label, state):
		"""state: 0 normal, 1 hovered, 2 pressed."""
		if state:
			for other, _icon in self.ENTRIES:
				if other != label:
					self._highlight(other, 0)
		self._gui.findChildByName(label).background_color = self.entry_colors()[state]
		button = self._gui.findChildByName(dict(self.ENTRIES)[label])
		button.up_image = button.hover_image if state else button.normal_up_image
		accent = self._gui.findChildByName(label + '_accent')
		accent.base_color = accent.background_color = (198, 160, 92, 255) if state else (0, 0, 0, 0)

	def _clear_highlights(self):
		for label, _icon in self.ENTRIES:
			self._highlight(label, 0)

	def open(self):
		super().open()
		PauseCommand(suggestion=True).execute(self._session)

	def show(self):
		apply_menu_theme(self._gui)
		self._clear_highlights()
		self._shade.size = horizons.globals.fife.get_screen_size()
		self._shade.show()
		self._gui.show()

	def hide(self):
		# the entry under the mouse gets no mouseExited once the menu is hidden
		self._clear_highlights()
		self._gui.hide()
		self._shade.hide()

	def close(self):
		super().close()
		UnPauseCommand(suggestion=True).execute(self._session)

	def _do_quit(self):
		if isinstance(self._session, SPSession):
			if confirm_quit_session(self._session, T("Quit Session")):
				self._session.quit()
			return
		message = T("Are you sure you want to abort the running session?")
		if self._windows.open_popup(T("Quit Session"), message, show_cancel_button=True):
			self._session.quit()

	def _save_game(self):
		if self._in_editor_mode:
			self._ingame_gui.show_save_map_dialog()
		else:
			success = self._session.save()
			if not success:
				# There was a problem during the 'save game' procedure.
				self._windows.open_popup(T('Error'), T('Failed to save.'))

	def _load_game(self):
		if self._in_editor_mode:
			editor_start_menu = EditorStartMenu(self._windows)
			self._windows.open(editor_start_menu)
		else:
			window = SelectSavegameDialog('load', self._windows)
			saved_game = self._windows.open(window)
			if saved_game is None:
				return

			options = StartGameOptions(saved_game)
			_get_horizons_main().start_singleplayer(options)
			return True
