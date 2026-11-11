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
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program; if not, write to the
# Free Software Foundation, Inc.,
# 51 Franklin St, Fifth Floor, Boston, MA 02110-1301 USA
# ###################################################


"""Music: every track is measured and titled, all play equally loud, the player can
skip tracks and switch them off."""

import importlib.util
import math
import os
from unittest import mock

import pytest

from horizons.engine import sound as sound_module
from horizons.engine.sound import (
	MUSIC_DIR,
	MUSIC_TARGET_LUFS,
	format_disabled_music,
	load_music_tracks,
	music_gain,
	parse_disabled_music,
	track_name,
)


def _measure_script():
	spec = importlib.util.spec_from_file_location('measure_music_loudness',
	                                              os.path.join('development', 'measure_music_loudness.py'))
	module = importlib.util.module_from_spec(spec)
	spec.loader.exec_module(module)
	return module


def test_every_track_is_measured_and_titled():
	"""Fails after adding or removing a track: run development/measure_music_loudness.py."""
	tracks = load_music_tracks()
	files = _measure_script().music_files(MUSIC_DIR)
	assert files
	assert sorted(tracks) == files
	for name, data in tracks.items():
		assert data['title'], name
		assert -40 < data['loudness'] < 0, name


def test_tracks_end_up_equally_loud():
	volume = 0.2
	for loudness in (-19.3, -14.0, -7.5):
		gain = music_gain(volume, loudness)
		# loudness after the gain: track loudness + gain in dB
		assert loudness + 20 * math.log10(gain / volume) == pytest.approx(MUSIC_TARGET_LUFS)


def test_gain_without_measurement_and_limit():
	assert music_gain(0.3, None) == 0.3
	assert music_gain(0.3, MUSIC_TARGET_LUFS) == pytest.approx(0.3)
	# a loud track is turned down, a quiet one up, never above what OpenAL plays
	assert music_gain(0.2, -7.5) < 0.2 < music_gain(0.2, -19.3)
	assert music_gain(1.0, -30.0) == 1.0


def test_disabled_music_setting_round_trip():
	assert parse_disabled_music('') == set()
	assert parse_disabled_music(None) == set()
	names = {'battle.ogg', 'menu/main_theme.ogg', 'Peer Gynt Suite No. 1, Op. 46 - I. Morning.ogg'}
	assert parse_disabled_music(format_disabled_music(names)) == names


def _sound(disabled=''):
	"""A Sound on a mock engine; the music volume setting is 0.2."""
	settings = {'VolumeMusic': 0.2, 'VolumeEffects': 0.5, 'DisabledMusic': disabled}
	engine = mock.Mock()
	engine.get_fife_setting.return_value = True # PlaySounds
	engine.get_uh_setting.side_effect = settings.get
	engine.set_uh_setting.side_effect = settings.__setitem__

	def new_emitter():
		emitter = mock.Mock()
		emitter.getCursor.return_value = 0.0 # nothing playing yet
		return emitter
	engine.engine.getSoundManager.return_value.createEmitter.side_effect = new_emitter
	# the clip manager hands back the path, so the tests can see what plays
	engine.engine.getSoundClipManager.return_value.load.side_effect = lambda path: path
	with mock.patch.object(sound_module, 'ExtScheduler'):
		snd = sound_module.Sound(engine)
	return snd, settings


def test_sound_sets_the_gain_of_each_track():
	snd, _settings = _sound()
	bgsound = snd.emitter['bgsound']
	tracks = load_music_tracks()

	# the first track (menu music) was chosen in the constructor
	playing = bgsound.setSoundClip.call_args[0][0]
	assert playing == snd.current_track
	loudness = tracks[track_name(playing)]['loudness']
	assert bgsound.setGain.call_args[0][0] == pytest.approx(music_gain(0.2, loudness))

	# the volume slider keeps the correction of the playing track
	snd.set_volume_bgmusic(0.5)
	assert bgsound.setGain.call_args[0][0] == pytest.approx(music_gain(0.5, loudness))


def test_skip_plays_another_track():
	snd, _settings = _sound()
	snd.check_music(refresh_playlist=True) # in-game playlist
	for _ in range(20):
		before = snd.current_track
		after = snd.play_next_track()
		assert after is not None and after != before
		assert after in snd.ingame_music


def test_switched_off_tracks_are_not_played_and_saved():
	snd, settings = _sound()
	snd.check_music(refresh_playlist=True)
	keep = snd.ingame_music[0]
	off = {track_name(path) for path in snd.ingame_music[1:]}
	snd.set_disabled_music(off)
	assert parse_disabled_music(settings['DisabledMusic']) == off
	snd.engine.save_settings.assert_called()
	# the playing track was switched off and replaced; only the kept one is left
	assert snd.current_track == keep
	for _ in range(5):
		assert snd.play_next_track() == keep

	# switching off the last one stops the music
	assert snd.disable_current_track() == keep
	assert snd.current_track is None
	assert snd.play_next_track() is None


def test_switched_off_tracks_stay_off_after_a_restart():
	off = track_name(sorted(_sound()[0].ingame_music)[0])
	snd, _settings = _sound(disabled=off)
	snd.check_music(refresh_playlist=True)
	for _ in range(30):
		assert track_name(snd.play_next_track()) != off


def test_titles():
	snd, _settings = _sound()
	assert snd.track_title(os.path.join(MUSIC_DIR, 'battle.ogg')) == 'Battle'
	assert snd.track_title('menu/main_theme.ogg') == 'Main Theme'
	names = [name for name, _title in snd.all_tracks()]
	assert sorted(names) == sorted(load_music_tracks())
	# in-game tracks first, the menu theme last
	assert names[-1] == 'menu/main_theme.ogg'
