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


"""Switching music tracks off: the Music page of the settings and the hotkeys."""

import os
from unittest import mock

import horizons.globals
import horizons.main
from horizons.engine.sound import parse_disabled_music
from tests.gui import gui_test


def _open_music_page(gui):
	gui.trigger('menu/settings_label')
	gui.trigger('settings_window/music_settings_left')
	return horizons.main.gui.settings_dialog


@gui_test(timeout=60)
def test_untick_a_track_in_the_settings(gui):
	sound = horizons.globals.fife.sound
	assert not sound.disabled_music

	dialog = _open_music_page(gui)
	assert gui.find('music_track_list').isVisible()
	names = [name for name, _box in dialog._music_boxes]
	assert sorted(names) == sorted(name for name, _title in sound.all_tracks())
	assert all(box.marked for _name, box in dialog._music_boxes)
	# the hint names the default keys
	assert 'M' in gui.find('music_hotkeys_hint').text and 'N' in gui.find('music_hotkeys_hint').text

	shot = os.environ.get('UH_TEST_SCREENSHOT')
	if shot:
		gui.run(5)
		horizons.globals.fife.engine.getRenderBackend().captureScreen(shot)

	off_name, off_box = dialog._music_boxes[0]
	off_box.marked = False
	gui.trigger('settings_window/okButton')

	assert sound.disabled_music == {off_name}
	assert parse_disabled_music(horizons.globals.fife.get_uh_setting('DisabledMusic')) == {off_name}

	# shown again unticked; cancel keeps it
	dialog = _open_music_page(gui)
	assert [box.marked for _name, box in dialog._music_boxes] == [False] + [True] * (len(names) - 1)
	gui.trigger('settings_window/cancelButton')
	assert sound.disabled_music == {off_name}


def _press(gui, key):
	"""Press *key* as FIFE does: the game's key listener first, then the main one."""
	evt = mock.Mock()
	evt.isConsumed.return_value = False
	evt.getKey.return_value = gui.Key(key)
	evt.isControlPressed.return_value = False
	evt.isShiftPressed.return_value = False
	evt.getType.return_value = 'KEY_PRESSED_' + str(key)
	listeners = [horizons.main.gui.mainlistener]
	if gui.session:
		listeners.insert(0, gui.session.ingame_gui.keylistener)
	for listener in listeners:
		if evt.consume.called:
			break
		listener.keyPressed(evt)
		listener.keyReleased(evt)
	gui.run()


def _messages(gui):
	return [m.message for m in gui.session.ingame_gui.message_widget.active_messages]


@gui_test(use_fixture='plain', timeout=60)
def test_music_hotkeys_in_game(gui):
	sound = horizons.globals.fife.sound
	battle = 'content/audio/music/battle.ogg'
	waves = 'content/audio/music/waves.ogg'
	# GUI tests run without sound: pretend battle.ogg is playing
	sound.current_track = battle

	with mock.patch.object(sound, 'play_next_track', return_value=waves) as play_next:
		_press(gui, gui.Key.M)
		assert play_next.called
		assert any('Now playing: Waves' in m for m in _messages(gui))

		_press(gui, gui.Key.N)
	assert 'battle.ogg' in sound.disabled_music
	assert parse_disabled_music(horizons.globals.fife.get_uh_setting('DisabledMusic')) == {'battle.ogg'}
	assert any('"Battle" will not be played again' in m for m in _messages(gui))
