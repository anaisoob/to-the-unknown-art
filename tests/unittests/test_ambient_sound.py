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


"""Ambient sounds of buildings follow the effects volume; seagulls are quieter and rarer."""

import collections
import glob
import math
import re
from unittest import mock

import pytest

import horizons.globals
from horizons.component import ambientsoundcomponent as asc
from horizons.component.ambientsoundcomponent import AmbientSoundComponent, ambient_sound
from horizons.engine import sound as sound_module

GULLS = 'content/audio/sounds/warehouse.ogg'
TAVERN = 'content/audio/sounds/tavern.ogg'


@pytest.fixture
def fife():
	"""horizons.globals.fife with a real Sound on a mock engine; effects volume 0.5."""
	settings = {'VolumeMusic': 0.2, 'VolumeEffects': 0.5, 'DisabledMusic': ''}
	engine = mock.Mock()
	engine.get_fife_setting.return_value = True # PlaySounds
	engine.get_uh_setting.side_effect = settings.get

	def new_emitter():
		emitter = mock.Mock()
		emitter.getCursor.return_value = 0.0
		emitter.getDuration.return_value = 1000
		return emitter
	engine.engine.getSoundManager.return_value.createEmitter.side_effect = new_emitter
	with mock.patch.object(sound_module, 'ExtScheduler'):
		snd = sound_module.Sound(engine)
	fife = mock.Mock()
	fife.get_fife_setting.return_value = True
	fife.get_uh_setting.side_effect = settings.get
	fife.sound = snd
	with mock.patch.object(horizons.globals, 'fife', fife), \
	     mock.patch.object(asc, 'ExtScheduler') as scheduler, \
	     mock.patch.dict(AmbientSoundComponent._last_played, clear=True):
		fife.scheduler = scheduler
		yield fife


def _gain(emitter):
	return emitter.setGain.call_args[0][0]


def test_ambient_gain_follows_the_effects_volume(fife):
	tavern = AmbientSoundComponent([TAVERN])
	tavern.play_ambient(TAVERN, loop_interval=20)
	emitter = fife.sound.emitter['ambient'][-1]
	# 0.5 is shown as 100 % on the slider: full gain, as before
	assert _gain(emitter) == pytest.approx(1.0)
	fife.sound.set_volume_effects(0.25)
	assert _gain(emitter) == pytest.approx(0.5)


def test_seagulls_are_quieter_and_rarer(fife):
	assert ambient_sound(GULLS).interval[0] >= 60
	gulls = AmbientSoundComponent([GULLS])
	gulls.play_ambient(GULLS, loop_interval=60)
	emitter = fife.sound.emitter['ambient'][-1]
	assert _gain(emitter) == pytest.approx(0.35)
	fife.sound.set_volume_effects(0.25)
	assert _gain(emitter) == pytest.approx(0.175)


def test_one_seagull_call_at_a_time(fife):
	"""Two warehouses: the second one stays quiet while the first one called recently."""
	first, second = AmbientSoundComponent([GULLS]), AmbientSoundComponent([GULLS])
	first.play_ambient(GULLS, loop_interval=60)
	second.play_ambient(GULLS, loop_interval=60)
	emitter = fife.sound.emitter['ambient'][-1]
	plays = emitter.play.call_count
	with mock.patch.object(asc.time, 'time', return_value=asc.time.time() + 10):
		second._play_again(GULLS)
	assert emitter.play.call_count == plays
	with mock.patch.object(asc.time, 'time', return_value=asc.time.time() + 50):
		second._play_again(GULLS)
	assert emitter.play.call_count == plays + 1


def test_other_sounds_have_no_gap(fife):
	first, second = AmbientSoundComponent([TAVERN]), AmbientSoundComponent([TAVERN])
	first.play_ambient(TAVERN, loop_interval=20)
	second.play_ambient(TAVERN, loop_interval=20)
	emitter = fife.sound.emitter['ambient'][-1]
	plays = emitter.play.call_count
	second._play_again(TAVERN)
	assert emitter.play.call_count == plays + 1


def test_removed_building_leaves_the_volume_list(fife):
	tavern = AmbientSoundComponent([TAVERN])
	tavern.instance = mock.Mock()
	tavern.play_ambient(TAVERN, loop_interval=20)
	assert len(fife.sound.emitter['ambient']) == 1
	tavern.remove()
	assert fife.sound.emitter['ambient'] == []


def test_special_sounds_keep_their_volume(fife):
	db = mock.Mock()
	db.get_sound_file.return_value = 'content/audio/sounds/click.ogg'
	with mock.patch.object(horizons.globals, 'db', db, create=True):
		AmbientSoundComponent.play_special('click', gain=10)
	# played at effects volume * 10 (capped), not kept in the ambient list
	assert fife.sound.emitter['ambient'] == []


def test_first_calls_keep_the_gap(fife):
	"""Buildings that start together (loading a game) do not all call at once."""
	first, second = AmbientSoundComponent([GULLS]), AmbientSoundComponent([GULLS])
	first.play_ambient(GULLS, loop_interval=60)
	second.play_ambient(GULLS, loop_interval=60)
	first_emitter, second_emitter = fife.sound.emitter['ambient']
	assert first_emitter.play.call_count == 1
	assert second_emitter.play.call_count == 0


def test_switching_sound_off_silences_ambient_sounds(fife):
	tavern = AmbientSoundComponent([TAVERN])
	tavern.play_ambient(TAVERN, loop_interval=20)
	emitter = fife.sound.emitter['ambient'][-1]
	plays = emitter.play.call_count

	fife.get_fife_setting.return_value = False
	with mock.patch.object(sound_module, 'ExtScheduler'):
		fife.sound.disable_sound()
	assert emitter.stop.called
	tavern._play_again(TAVERN)
	assert emitter.play.call_count == plays

	# on again: the building plays on its next turn
	fife.get_fife_setting.return_value = True
	tavern._play_again(TAVERN)
	assert emitter.play.call_count == plays + 1


def test_building_removed_while_sound_is_off_leaves_the_list(fife):
	tavern = AmbientSoundComponent([TAVERN])
	tavern.instance = mock.Mock()
	tavern.play_ambient(TAVERN, loop_interval=20)
	fife.get_fife_setting.return_value = False
	tavern.remove()
	assert fife.sound.emitter['ambient'] == []


def test_sounds_on_the_map_fade_out_before_fife_cuts_them(fife):
	"""Linear fade to silence at AUDIBLE_MAX tiles, well inside FIFE's hard cut-off at 50
	(measured from the listener, which hovers above the map)."""
	fife.sound.soundmanager.setDistanceModel.assert_called_with(sound_module.fife.SD_DISTANCE_LINEAR_CLAMPED)
	tavern = AmbientSoundComponent([TAVERN])
	tavern.play_ambient(TAVERN, loop_interval=20, position=mock.Mock(x=10, y=10))
	emitter = fife.sound.emitter['ambient'][-1]
	height = sound_module.LISTENER_HEIGHT
	emitter.setReferenceDistance.assert_called_with(pytest.approx(math.hypot(asc.AUDIBLE_FULL, height)))
	emitter.setMaxDistance.assert_called_with(pytest.approx(math.hypot(asc.AUDIBLE_MAX, height)))
	emitter.setRelativePositioning.assert_called_with(False)
	assert asc.AUDIBLE_FULL < asc.AUDIBLE_MAX
	assert math.hypot(asc.AUDIBLE_MAX, height) < 0.8 * 50


def test_sounds_off_the_map_play_at_the_listener(fife):
	sounds = [AmbientSoundComponent()]
	sounds[0].play_ambient(TAVERN)
	emitter = sounds[0]._AmbientSoundComponent__emitter
	emitter.setRelativePositioning.assert_called_with(True)
	emitter.setRolloff.assert_called_with(0)


def test_listener_has_a_usable_orientation(fife):
	"""FIFE starts with a zero facing vector, with which OpenAL neither pans nor fades."""
	sm = fife.sound.soundmanager
	coordinate = collections.namedtuple('AudioSpaceCoordinate', 'x y z')
	for rotation in (0, 45, 135, 225, 315):
		with mock.patch.object(sound_module, 'AudioSpaceCoordinate', coordinate):
			fife.sound.set_listener(30, 40, rotation)
		pos = sm.setListenerPosition.call_args[0][0]
		at = sm.setListenerOrientation.call_args[0][0]
		assert (pos.x, pos.y, pos.z) == (30, 40, sound_module.LISTENER_HEIGHT)
		assert math.hypot(at.x, at.y) == pytest.approx(1)
		assert at.z == 0
		# right ear (at x up, up = +z) points to the screen's right on the map, see View.scroll
		angle = math.radians(rotation)
		assert (at.y, -at.x) == (pytest.approx(math.cos(angle)), pytest.approx(math.sin(angle)))


def test_ambient_sound_files_are_mono():
	"""OpenAL only fades mono sources with distance; a stereo file plays at full volume
	anywhere and is then cut off."""
	files = set()
	for path in glob.glob('content/objects/**/*.yaml', recursive=True):
		with open(path) as f:
			text = f.read()
		for line in text.splitlines():
			if not line.lstrip().startswith('#'):
				files.update(re.findall(r'content/audio/sounds/[\w/]+\.ogg', line))
	files.add('content/audio/sounds/warehouse.ogg') # seagulls
	from horizons.world.units.weapon import CANNON_SOUNDS
	files.update(CANNON_SOUNDS)
	files.add('content/audio/sounds/attack_order.ogg')
	from horizons.world.combateffects import SOUNDS
	files.update(SOUNDS.values())
	assert files
	for name in sorted(files):
		with open(name, 'rb') as f:
			header = f.read(64)
		# Vorbis identification header: "\x01vorbis", version (4 bytes), channels (1 byte)
		start = header.index(b'\x01vorbis') + 7 + 4
		assert header[start] == 1, f"{name} is not mono"
