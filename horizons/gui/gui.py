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

import glob
import logging
import os
from collections import deque

from fife.extensions.pychan.widgets import Container, Icon

import horizons.globals
from horizons.component.ambientsoundcomponent import AmbientSoundComponent
from horizons.gui.keylisteners import MainListener
from horizons.gui.modules import (
	HelpDialog,
	LoadingScreen,
	MultiplayerMenu,
	SelectSavegameDialog,
	SettingsDialog,
	SingleplayerMenu,
)
from horizons.gui.modules.editorstartmenu import EditorStartMenu
from horizons.gui.util import load_uh_widget
from horizons.gui.widgets.fpsdisplay import FPSDisplay
from horizons.gui.widgets.pickbeltwidget import CreditsPickbeltWidget
from horizons.gui.windows import Window, WindowManager
from horizons.i18n import gettext as T
from horizons.messaging import GuiAction, GuiCancelAction, GuiHover, WindowResized
from horizons.savegamemanager import SavegameManager
from horizons.util.python.callback import Callback
from horizons.util.startgameoptions import StartGameOptions


class MainMenu(Window):
	"""Main menu: a column of entries on a dark panel at the left edge of the window."""

	# (entry name, translatable action) in display order
	ENTRIES = ('continue_label', 'single_label', 'load_label', 'multi_label', 'editor_label',
	           'settings_label', 'help_label', 'credits_label', 'quit_label')

	PANEL_WIDTH = 620
	LEFT = 48           # left edge of the entries
	ENTRY_SIZE = (320, 48)
	ENTRY_SPACING = 4
	ENTRY_MARGINS = (6, 20)  # (top/bottom, left/right)
	LOGO_MAX_HEIGHT = 230
	# normal and hover
	ENTRY_BACKGROUND_COLOR = [(0, 0, 0, 0), (198, 160, 92, 90)]
	CHANGE_BACKGROUND_LABEL_BACKGROUND_COLOR = [(0, 0, 0, 0), (255, 255, 255, 40)]

	# Multiplayer is untested in this fork; its menu entry is only shown when the
	# game is started with this environment variable set, e.g. INCLUDE_MULTIPLAYER=true.
	MULTIPLAYER_ENV = 'INCLUDE_MULTIPLAYER'

	@classmethod
	def multiplayer_enabled(cls):
		return os.environ.get(cls.MULTIPLAYER_ENV, '').strip().lower() in ('1', 'true', 'yes', 'on')

	def _visible_entries(self):
		hidden = set()
		if not self._can_continue:
			hidden.add('continue_label')
		if not self.multiplayer_enabled():
			hidden.add('multi_label')
		return [name for name in self.ENTRIES if name not in hidden], hidden

	def __init__(self, gui, windows):
		super().__init__(windows)

		self._gui = load_uh_widget('mainmenu.xml', 'menu')
		self._background = gui._background
		self._can_continue = False
		self._shown = False
		events = {
			'continue_label': self.continue_game,
			'single_label': lambda: self._windows.open(gui.singleplayermenu),
			'load_label': gui.load_game,
			'multi_label': lambda: self._windows.open(gui.multiplayermenu),
			'editor_label': gui.show_editor_start_menu,
			'settings_label': lambda: self._windows.open(gui.settings_dialog),
			'help_label': gui.on_help,
			'credits_label': gui.show_credits,
			'quit_label': self.on_escape,
			'changeBackground': gui._background.rotate_image,
		}
		for name in self.ENTRIES:
			events[name + '/mouseEntered'] = Callback(self._highlight, name, True)
			events[name + '/mouseExited'] = Callback(self._highlight, name, False)
		events['changeBackground/mouseEntered'] = self.mouse_entered_changebackground
		events['changeBackground/mouseExited'] = self.mouse_exited_changebackground
		self._gui.mapEvents(events)

		for name in self.ENTRIES:
			entry = self._gui.findChildByName(name)
			entry.fixed_size = self.ENTRY_SIZE
			entry.padding = self.ENTRY_MARGINS
			entry.background_color = self.ENTRY_BACKGROUND_COLOR[0]
		for name in ('changeBackground', 'version_label'):
			self._gui.findChildByName(name).font = 'mainmenu_small'
		w = self._gui.findChildByName('changeBackground')
		w.background_color = self.CHANGE_BACKGROUND_LABEL_BACKGROUND_COLOR[0]
		w.padding = (2, 6)

		logo = horizons.globals.fife.imagemanager.load(self._gui.findChildByName('menu_logo').image.source)
		self._logo_size = logo.getWidth(), logo.getHeight()

	def _layout(self):
		"""Place everything for the current window size."""
		width, height = horizons.globals.fife.get_screen_size()
		self._gui.position = 0, 0
		self._gui.size = width, height

		panel = self._gui.findChildByName('menu_panel')
		panel.position = 0, 0
		panel.size = min(self.PANEL_WIDTH, width), height

		entries, hidden = self._visible_entries()
		for name in hidden:
			self._gui.findChildByName(name).hide()
		entries_height = len(entries) * (self.ENTRY_SIZE[1] + self.ENTRY_SPACING)

		# logo above the entries, shrunk on small windows
		logo_w, logo_h = self._logo_size
		top = max(16, height // 16)
		logo_height = max(0, min(self.LOGO_MAX_HEIGHT, logo_h, height - entries_height - 140 - top))
		logo = self._gui.findChildByName('menu_logo')
		logo.size = logo_w * logo_height // logo_h, logo_height
		logo.position = self.LEFT - self.ENTRY_MARGINS[1] + (self.ENTRY_SIZE[0] - logo.size[0]) // 2, top
		if logo_height >= 60:
			logo.show()
		else:
			logo.hide()

		y = top + logo_height + 32
		for name in entries:
			# the highlight bar starts left of the text by the margin
			self._gui.findChildByName(name).position = self.LEFT - self.ENTRY_MARGINS[1], y
			y += self.ENTRY_SIZE[1] + self.ENTRY_SPACING

		version = self._gui.findChildByName('version_label')
		version.adaptLayout()
		version.position = self.LEFT, height - version.size[1] - 18
		change = self._gui.findChildByName('changeBackground')
		change.adaptLayout()
		# its margins make the hover highlight; shift it so the text lines up
		change.position = self.LEFT - change.padding[3], version.position[1] - change.size[1] - 4
		self._gui.adaptLayout(recurse=False)

	def continue_game(self):
		"""Load the most recently saved game."""
		savegame = SavegameManager.get_newest_save()
		if savegame is None:
			return
		self._highlight('continue_label', False)
		import horizons.main
		horizons.main.start_singleplayer(StartGameOptions(savegame))

	def _clear_highlights(self):
		for name in self.ENTRIES:
			self._highlight(name, False)

	def _highlight(self, name, hovered):
		self._gui.findChildByName(name).background_color = self.ENTRY_BACKGROUND_COLOR[int(hovered)]

	def show(self):
		self._shown = True
		self._background.set_dimmed(False)
		self._clear_highlights()
		# "Continue" only when there is something to continue
		self._can_continue = SavegameManager.get_newest_save() is not None
		for name in self._visible_entries()[0]:
			self._gui.findChildByName(name).show()
		self._layout()
		self._gui.show()

	def hide(self):
		self._shown = False
		# the entry under the mouse gets no mouseExited once the menu is hidden
		self._clear_highlights()
		self._gui.hide()
		# a dialog opens in front of the background
		self._background.set_dimmed(True)

	@property
	def visible(self):
		# pychan's isVisible() is also True for a never shown widget
		return self._shown

	def on_escape(self):
		"""Shows the quit dialog. Closes the game unless the dialog is cancelled."""
		message = T("Are you sure you want to quit To The Unknown?")
		if self._windows.open_popup(T("Quit Game"), message, show_cancel_button=True):
			import horizons.main
			horizons.main.quit()

	def mouse_entered_changebackground(self):
		w = self._gui.findChildByName('changeBackground')
		w.background_color = self.CHANGE_BACKGROUND_LABEL_BACKGROUND_COLOR[1]

	def mouse_exited_changebackground(self):
		w = self._gui.findChildByName('changeBackground')
		w.background_color = self.CHANGE_BACKGROUND_LABEL_BACKGROUND_COLOR[0]


class Background:
	"""
	Display a background image covering the window on top of a black screen.
	"""
	DIM_COLOR = (0, 0, 0, 120)
	NO_DIM_COLOR = (0, 0, 0, 0)
	# shown on the first start, until the player changes the background
	DEFAULT_IMAGE = 'content/gui/images/background/mainmenu/bg_2.png'

	def __init__(self):
		available_images = sorted(glob.glob('content/gui/images/background/mainmenu/bg_*.png'))
		self.bg_images = deque(available_images)

		latest_bg = horizons.globals.fife.get_uh_setting("LatestBackground")
		if latest_bg not in self.bg_images:
			latest_bg = self.DEFAULT_IMAGE
		if latest_bg in self.bg_images:
			# Show the background of the last session again (rotate_image picks
			# the last entry); "Change background" then goes on with the others.
			self.bg_images.remove(latest_bg)
			self.bg_images.append(latest_bg)

		self._black_box = Container()
		self._black_box.base_color = (0, 0, 0, 255)
		# darkens the picture behind dialogs (everything but the main menu). It is
		# shown together with the picture, so it always stays below every window;
		# dimming only changes its color (showing it later would put it on top).
		self._dim = Container()
		self._dim.base_color = self.NO_DIM_COLOR
		self._dim.background_color = self.NO_DIM_COLOR
		self._dimmed = False

		self._image = Icon(scale=True)
		self.rotate_image()

	def rotate_image(self):
		"""Select next background image to use in the game menu.

		Triggered by the "Change background" main menu button.
		"""
		self.bg_images.rotate(1)
		self._image.image = self.bg_images[0]
		if self._image.isVisible():
			self._cover_window()
		# Save current background choice to settings.
		# This keeps the background image consistent between sessions.
		horizons.globals.fife.set_uh_setting("LatestBackground", self.bg_images[0])
		horizons.globals.fife.save_settings()

	def _cover_window(self):
		"""Scale the image (keeping its aspect ratio) so that it covers the whole
		window, centered; the parts that do not fit are cut off."""
		width, height = horizons.globals.fife.get_screen_size()
		image = horizons.globals.fife.imagemanager.load(self.bg_images[0])
		img_w, img_h = image.getWidth(), image.getHeight()
		scale = max(width / img_w, height / img_h)
		size = int(img_w * scale + 0.5), int(img_h * scale + 0.5)
		self._image.position_technique = 'explicit'
		self._image.size = size
		self._image.position = (width - size[0]) // 2, (height - size[1]) // 2

	def show(self):
		self._black_box.size = horizons.globals.fife.get_screen_size()
		self._dim.size = self._black_box.size
		self._cover_window()
		self._black_box.show()
		self._image.show()
		self._dim.show()

	def hide(self):
		self._dim.hide()
		self._image.hide()
		self._black_box.hide()

	def set_dimmed(self, dimmed):
		"""Darken the picture, e.g. while a dialog is shown in front of it."""
		self._dimmed = dimmed
		color = self.DIM_COLOR if dimmed else self.NO_DIM_COLOR
		self._dim.base_color = color
		self._dim.background_color = color

	@property
	def dimmed(self):
		return self._dimmed

	@property
	def visible(self):
		return self._image.isVisible()


class Gui:
	"""This class handles all the out of game menu, like the main and pause menu, etc.
	"""
	log = logging.getLogger("gui")

	def __init__(self):
		self.mainlistener = MainListener(self)

		self.windows = WindowManager()
		# temporary aliases for compatibility with rest of the code
		self.open_popup = self.windows.open_popup
		self.open_error_popup = self.windows.open_error_popup

		self._background = Background()
		self._background.show()

		# Initialize menu dialogs and widgets that are accessed from `gui`.
		self.singleplayermenu = SingleplayerMenu(self.windows)
		self.multiplayermenu = MultiplayerMenu(self, self.windows)
		self.help_dialog = HelpDialog(self.windows)
		self.loadingscreen = LoadingScreen()
		self.settings_dialog = SettingsDialog(self.windows)
		self.mainmenu = MainMenu(self, self.windows)
		self.fps_display = FPSDisplay()

	def show_main(self):
		"""Shows the main menu"""
		GuiAction.subscribe(self._on_gui_click_action)
		GuiHover.subscribe(self._on_gui_hover_action)
		GuiCancelAction.subscribe(self._on_gui_cancel_action)
		WindowResized.subscribe(self._on_window_resized)

		if not self._background.visible:
			self._background.show()

		self.windows.open(self.mainmenu)

	def show_select_savegame(self, mode):
		window = SelectSavegameDialog(mode, self.windows)
		return self.windows.open(window)

	def load_game(self):
		saved_game = self.show_select_savegame(mode='load')
		if saved_game is None:
			return False # user aborted dialog

		options = StartGameOptions(saved_game)
		import horizons.main
		horizons.main.start_singleplayer(options)
		return True

	def on_help(self):
		self.windows.toggle(self.help_dialog)

	def show_credits(self):
		"""Shows the credits dialog. """
		window = CreditsPickbeltWidget(self.windows)
		self.windows.open(window)

	def _on_window_resized(self, message):
		if self._background.visible:
			self._background.show()  # covers the new window size
		if self.mainmenu.visible:
			self.mainmenu.show()  # lays out for the new window size

	def on_escape(self):
		self.windows.on_escape()

	def on_return(self):
		self.windows.on_return()

	def close_all(self):
		GuiAction.discard(self._on_gui_click_action)
		GuiHover.discard(self._on_gui_hover_action)
		GuiCancelAction.discard(self._on_gui_cancel_action)
		WindowResized.discard(self._on_window_resized)
		self.windows.close_all()
		self._background.hide()

	def show_loading_screen(self):
		if not self._background.visible:
			self._background.show()
		self.windows.open(self.loadingscreen)

	def _on_gui_click_action(self, msg):
		"""Make a sound when a button is clicked"""
		if not horizons.globals.fife.get_uh_setting("MuteUISounds"):
			AmbientSoundComponent.play_special('click', gain=10)

	def _on_gui_cancel_action(self, msg):
		"""Make a sound when a cancelButton is clicked"""
		if not horizons.globals.fife.get_uh_setting("MuteUISounds"):
			AmbientSoundComponent.play_special('success', gain=10)

	def _on_gui_hover_action(self, msg):
		"""Make a sound when the mouse hovers over a button"""
		if not horizons.globals.fife.get_uh_setting("MuteUISounds"):
			AmbientSoundComponent.play_special('refresh', position=None, gain=1)

	def show_editor_start_menu(self):
		editor_start_menu = EditorStartMenu(self.windows)
		self.windows.open(editor_start_menu)
