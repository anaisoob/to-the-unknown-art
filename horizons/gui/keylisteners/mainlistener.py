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

import datetime
import logging
import os
import os.path
import shutil
import tempfile

from fife import fife

import horizons.globals
from horizons.constants import PATHS
from horizons.extscheduler import ExtScheduler
from horizons.i18n import gettext as T
from horizons.util.living import LivingObject
from horizons.util.python.callback import Callback

from .keyconfig import KeyConfig


def _get_horizons_main():
    """Lazy import to avoid circular dependency."""
    import horizons.main
    return horizons.main


class MainListener(fife.IKeyListener, fife.ICommandListener, LivingObject):
	"""MainListener Class to process events of main window"""

	def __init__(self, gui):
		super().__init__()
		self.gui = gui
		fife.IKeyListener.__init__(self)
		horizons.globals.fife.eventmanager.addKeyListener(self)
		fife.ICommandListener.__init__(self)
		horizons.globals.fife.eventmanager.addCommandListener(self)

	def end(self):
		horizons.globals.fife.eventmanager.removeKeyListener(self)
		super().end()

	def keyPressed(self, evt):
		if evt.isConsumed():
			return

		action = KeyConfig().translate(evt)
		_Actions = KeyConfig._Actions
		keyval = evt.getKey().getValue()

		key_event_handled = True

		if action == _Actions.ESCAPE:
			self.gui.on_escape()
		elif keyval == fife.Key.RETURN:
			self.gui.on_return()
		elif action == _Actions.CONSOLE:
			self.gui.fps_display.toggle()
		elif action == _Actions.HELP:
			self.gui.on_help()
		elif action == _Actions.SCREENSHOT:
			# save the screenshot into a temporary file because fife doesn't support unicode paths
			temp_handle, temp_path = tempfile.mkstemp()
			os.close(temp_handle)
			filename = datetime.datetime.now().isoformat('.').replace(":", "-") + ".png"
			final_path = os.path.join(PATHS.SCREENSHOT_DIR, filename)
			backend = horizons.globals.fife.engine.getRenderBackend()
			if hasattr(backend, 'requestScreenshot'):
				# Key events run before the scene is drawn. Capture the completed
				# frame before presentation, then move the file after the pump.
				backend.requestScreenshot(temp_path)
				ExtScheduler().add_new_object(Callback(self._finish_screenshot, temp_path, final_path),
				                              self, run_in=0)
			else: # compatibility with an engine built without the queued capture API
				backend.captureScreen(temp_path)
				self._finish_screenshot(temp_path, final_path)
		elif action == _Actions.QUICKLOAD:
			_get_horizons_main()._load_last_quicksave()
		elif action == _Actions.NEXT_TRACK:
			self._next_music_track()
		elif action == _Actions.MUTE_TRACK:
			self._mute_music_track()
		else:
			key_event_handled = False # nope, nothing triggered

		if key_event_handled:
			evt.consume() # prevent other listeners from being called

	def _finish_screenshot(self, temp_path, final_path):
		if not os.path.getsize(temp_path):
			os.unlink(temp_path)
			logging.getLogger('gui.screenshot').warning('Could not capture screenshot')
			return
		shutil.move(temp_path, final_path)
		# The loading screen may have a session without an ingame GUI yet.
		session = _get_horizons_main().session
		if session is not None and session.ingame_gui is not None:
			session.ingame_gui.message_widget.add('SCREENSHOT', message_dict={'file': final_path})

	def keyReleased(self, evt):
		pass

	@staticmethod
	def _show_music_message(text):
		"""Show *text* in the message widget of a running game (the menu shows nothing)."""
		session = _get_horizons_main().session
		if session is not None and session.ingame_gui is not None:
			session.ingame_gui.message_widget.add_custom(text, visible_for=8)

	def _next_music_track(self):
		sound = horizons.globals.fife.sound
		track = sound.play_next_track()
		if track is not None:
			self._show_music_message(T("Now playing: {title}").format(title=sound.track_title(track)))

	def _mute_music_track(self):
		sound = horizons.globals.fife.sound
		track = sound.disable_current_track()
		if track is None:
			return
		text = T("\"{title}\" will not be played again. Settings, Music brings it back.").format(
			title=sound.track_title(track))
		if sound.current_track is None:
			text += " " + T("All music tracks are switched off.")
		self._show_music_message(text)

	@staticmethod
	def _may_quit():
		"""Closing the window during a singleplayer game asks whether to save first."""
		from horizons.gui.modules.quitsession import confirm_quit_session
		from horizons.spsession import SPSession
		session = _get_horizons_main().session
		if isinstance(session, SPSession) and session.is_alive and session.ingame_gui is not None:
			return confirm_quit_session(session, T("Quit Game"))
		return True

	def onCommand(self, command):
		if command.getCommandType() == fife.CMD_QUIT_GAME:
			# NOTE Sometimes we get two quit events from FIFE, ignore the second
			#      if we are already shutting down the game
			if not horizons.globals.fife.quit_requested and self._may_quit():
				_get_horizons_main().quit()
			command.consume()
