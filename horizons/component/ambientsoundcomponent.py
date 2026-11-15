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

import math
import random
import time
from collections import namedtuple

from fife.fife import AudioSpaceCoordinate

import horizons.globals
from horizons.component import Component
from horizons.engine.sound import LISTENER_HEIGHT
from horizons.extscheduler import ExtScheduler

# How an ambient sound file is played:
# gain: factor on the effects volume (1 = as loud as the effects slider says)
# interval: (min, max) seconds of silence between two plays of one building
# min_gap: seconds in which the file plays only once, whichever building plays it
#          (many warehouses would otherwise fill the air with seagulls)
AmbientSound = namedtuple('AmbientSound', 'gain interval min_gap')
DEFAULT_AMBIENT_SOUND = AmbientSound(gain=1.0, interval=(20, 35), min_gap=0)
AMBIENT_SOUNDS = {
	# seagulls at the warehouse and the fisherman: were loud and very frequent
	'content/audio/sounds/warehouse.ogg': AmbientSound(gain=0.35, interval=(60, 120), min_gap=45),
	# cannon shots (horizons/world/units/weapon.py): a volley must not pile up into one blast
	**{f'content/audio/sounds/cannon{i}.ogg': AmbientSound(gain=0.5, interval=(0, 0), min_gap=0.25)
	   for i in range(3)},
	# a ball hitting a ship or falling into the water (horizons/world/combateffects.py)
	'content/audio/sounds/cannon_hit.ogg': AmbientSound(gain=0.3, interval=(0, 0), min_gap=0.35),
	# a splash per ball made a volley sound like a waterfall: quieter, and at most
	# about two per broadside (its balls arrive within a second)
	'content/audio/sounds/cannon_splash.ogg': AmbientSound(gain=0.25, interval=(0, 0), min_gap=0.6),
	'content/audio/sounds/ship_sinking.ogg': AmbientSound(gain=0.6, interval=(0, 0), min_gap=1),
	# a ball falling on land, a building falling (horizons/world/combateffects.py): like
	# the splash and the sinking, not piling up in a fast game
	'content/audio/sounds/ground_hit.ogg': AmbientSound(gain=0.25, interval=(0, 0), min_gap=0.6),
	'content/audio/sounds/building_collapse.ogg': AmbientSound(gain=0.6, interval=(0, 0), min_gap=1),
	# the horn call of an attack order (horizons/gui/mousetools/attackingtool.py)
	'content/audio/sounds/attack_order.ogg': AmbientSound(gain=0.6, interval=(0, 0), min_gap=3),
	# the alarm when the player is attacked (CombatEffects.alarm): not over and over in a fight
	'content/audio/sounds/alarm_bell.ogg': AmbientSound(gain=0.6, interval=(0, 0), min_gap=20),
}


# How a sound placed on the map fades with its distance (in tiles) from the screen centre:
# full volume up to AUDIBLE_FULL, then linearly quieter until silence at AUDIBLE_MAX.
# The listener hovers LISTENER_HEIGHT above the map, so OpenAL measures the distance
# diagonally; the emitter distances below are converted to that.
# FIFE stops an emitter abruptly once it is further than 50 from the listener (its
# listener max distance); AUDIBLE_MAX must stay well below that, so the cut is never heard.
# Positioned sounds must be mono files: OpenAL does not fade stereo sources with distance.
AUDIBLE_FULL = 4
AUDIBLE_MAX = 25


def ambient_sound(soundfile):
	return AMBIENT_SOUNDS.get(str(soundfile).replace('\\', '/'), DEFAULT_AMBIENT_SOUND)


class AmbientSoundComponent(Component):
	"""Support for playing ambient sounds, such as animal noise or collector sounds.
	"""
	# when an ambient sound file was last played, by any building: {soundfile: time.time()}
	_last_played = {}

	NAME = "ambientsound"

	def __init__(self, soundfiles=None):
		"""
		@param soundfiles: list of paths
		"""
		super().__init__()
		self.soundfiles = soundfiles or []
		self.__init()

	def __init(self):
		self.__emitter = None # only create it when really needed

	def __create_emitter(self, gain):
		if horizons.globals.fife.get_fife_setting("PlaySounds"):
			self.__emitter = horizons.globals.fife.sound.soundmanager.createEmitter()
			# the gain follows the effects volume, also when the player changes it later
			horizons.globals.fife.sound.register_ambient(self.__emitter, gain)

	def _init_playing(self):
		if hasattr(self.instance.owner, "is_local_player") and self.instance.owner.is_local_player:
			# don't use session random, this is player dependent
			for soundfile in self.soundfiles:
				play_every = random.randint(*ambient_sound(soundfile).interval)
				self.play_ambient(str(soundfile), loop_interval=play_every,
				                  position=self.instance.position.center)

	def load(self, db, worldid):
		super().load(db, worldid)
		self.__init()
		# don't start playing all at once

		longest = max([ambient_sound(f).interval[1] for f in self.soundfiles] or [0])
		run_in = random.randint(0, longest)
		ExtScheduler().add_new_object(self._init_playing, self, run_in=run_in)

	def remove(self):
		super().remove()
		self.stop_sound()
		if self.__emitter is not None:
			horizons.globals.fife.sound.unregister_ambient(self.__emitter)
		self.__emitter = None

	def play_ambient(self, soundfile, loop_interval=None, position=None, gain=None):
		"""Starts playing an ambient sound. On looping, it will also play right now.
		Default: play sound once
		@param soundfile: path to audio file
		@param loop_interval: delay between two plays, None means no looping, 0 is no pause between looping
		@param position: Point
		@param gain: float, emitter gain = effects volume * gain (at most 1); None: the gain of
		             the file in AMBIENT_SOUNDS, relative to the effects slider (which shows
		             a volume of 0.5 as 100 %)
		"""
		if horizons.globals.fife.get_fife_setting("PlaySounds"):
			if gain is None:
				gain = 2 * ambient_sound(soundfile).gain
			if self.__emitter is None:
				self.__create_emitter(gain)

			if position is not None:
				self.__emitter.setRelativePositioning(False)
				self.__emitter.setRolloff(1)
				self.__emitter.setReferenceDistance(math.hypot(AUDIBLE_FULL, LISTENER_HEIGHT))
				self.__emitter.setMaxDistance(math.hypot(AUDIBLE_MAX, LISTENER_HEIGHT))
				self.__emitter.setPosition(AudioSpaceCoordinate(position.x, position.y, 0))
			else:
				# not on the map: played at the listener, at full volume
				self.__emitter.setRelativePositioning(True)
				self.__emitter.setRolloff(0)
				self.__emitter.setPosition(AudioSpaceCoordinate(0, 0, 0))

			self.__emitter.setSoundClip(horizons.globals.fife.sound.soundclipmanager.load(str(soundfile)))

			if loop_interval == 0:
				self.__emitter.setLooping(True)
			elif loop_interval is not None:
				duration = loop_interval + (float(self.__emitter.getDuration()) / 1000) # from millisec
				ExtScheduler().add_new_object(lambda: self._play_again(soundfile), self, duration, -1)

			# also the first play waits for its turn: many buildings start together
			# when a game is loaded or several are built at once
			if not self._played_recently(soundfile):
				self.__emitter.play()
				self.__class__._last_played[str(soundfile)] = time.time()

	@classmethod
	def _played_recently(cls, soundfile):
		"""Whether *soundfile* played less than its min_gap ago, by any building."""
		last = cls._last_played.get(str(soundfile))
		return last is not None and time.time() - last < ambient_sound(soundfile).min_gap

	def _play_again(self, soundfile):
		"""Next play of a looping ambient sound, unless sound is off or another
		building played it just now."""
		if self.__emitter is None or not horizons.globals.fife.get_fife_setting("PlaySounds"):
			return
		if self._played_recently(soundfile):
			return
		self.__class__._last_played[str(soundfile)] = time.time()
		self.__emitter.play()

	def stop_sound(self):
		"""Stops playing an ambient sound"""
		if self.__emitter:
			self.__emitter.stop()
		ExtScheduler().rem_all_classinst_calls(self)

	@classmethod
	def play_ambient_once(cls, soundfile, position=None):
		"""Play an ambient sound file once (at the volume of its AMBIENT_SOUNDS entry),
		unless it was played less than its min_gap ago, e.g. by a building."""
		if not horizons.globals.fife.get_fife_setting("PlaySounds"):
			return
		if cls._played_recently(soundfile):
			return
		a = AmbientSoundComponent()
		a.play_ambient(str(soundfile), position=position)
		horizons.globals.fife.sound.unregister_ambient(a.__emitter)

	@classmethod
	def play_special(cls, sound, position=None, gain=10):
		"""Plays a special sound listed in the db table sounds_special
		from anywhere in the code and without an instance of AmbientSound.
		@param sound: string, key in table sounds_special
		@param position: optional, source of sound on map
		@param gain: float, volume of the sound, default is 10
		"""
		if horizons.globals.fife.get_fife_setting("PlaySounds"):
			a = AmbientSoundComponent()
			soundfile = horizons.globals.db.get_sound_file(str(sound))
			a.play_ambient(soundfile, position=position, gain=gain)
			horizons.globals.fife.sound.unregister_ambient(a.__emitter)
