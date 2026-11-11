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


"""Every music track is measured, and the game plays all of them equally loud."""

import importlib.util
import math
import os

import pytest

from horizons.engine.sound import MUSIC_DIR, MUSIC_TARGET_LUFS, load_music_loudness, music_gain


def _measure_script():
	spec = importlib.util.spec_from_file_location('measure_music_loudness',
	                                              os.path.join('development', 'measure_music_loudness.py'))
	module = importlib.util.module_from_spec(spec)
	spec.loader.exec_module(module)
	return module


def test_every_track_is_measured():
	"""Fails after adding or removing a track: run development/measure_music_loudness.py."""
	loudness = load_music_loudness()
	tracks = _measure_script().music_files(MUSIC_DIR)
	assert tracks
	assert sorted(loudness) == tracks
	assert all(-40 < value < 0 for value in loudness.values())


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


def test_sound_sets_the_gain_of_each_track():
	from unittest import mock

	from horizons.engine import sound as sound_module

	engine = mock.Mock()
	engine.get_fife_setting.return_value = True # PlaySounds
	engine.get_uh_setting.return_value = 0.2 # VolumeMusic / VolumeEffects

	def new_emitter():
		emitter = mock.Mock()
		emitter.getCursor.return_value = 0.0 # nothing playing yet
		return emitter
	engine.engine.getSoundManager.return_value.createEmitter.side_effect = new_emitter
	with mock.patch.object(sound_module, 'ExtScheduler'):
		snd = sound_module.Sound(engine)
	bgsound = snd.emitter['bgsound']
	loudness = load_music_loudness()

	# the first track (menu music) was chosen in the constructor
	track = bgsound.setSoundClip.call_args[0][0]
	name = os.path.relpath(engine.engine.getSoundClipManager.return_value.load.call_args[0][0],
	                       MUSIC_DIR).replace(os.sep, '/')
	assert track is engine.engine.getSoundClipManager.return_value.load.return_value
	assert bgsound.setGain.call_args[0][0] == pytest.approx(music_gain(0.2, loudness[name]))

	# the volume slider keeps the correction of the playing track
	snd.set_volume_bgmusic(0.5)
	assert bgsound.setGain.call_args[0][0] == pytest.approx(music_gain(0.5, loudness[name]))
