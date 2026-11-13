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
import math
import os
import random
from collections import deque

import yaml
from fife import fife
from fife.fife import AudioSpaceCoordinate

from horizons.extscheduler import ExtScheduler

# Height (in tiles) of the listener above the screen centre. Sounds on the map lie below
# it, so one beside the screen centre is panned only partly to that side, not into one ear.
LISTENER_HEIGHT = 20

MUSIC_DIR = 'content/audio/music'
# titles and loudness, written by development/measure_music_loudness.py
MUSIC_TRACKS_FILE = os.path.join(MUSIC_DIR, 'tracks.yaml')
# every track is played at this loudness; about the middle of the shipped tracks,
# so the overall music level stays roughly where it was
MUSIC_TARGET_LUFS = -14.0

log = logging.getLogger('engine.sound')


def load_music_tracks(path=MUSIC_TRACKS_FILE):
	"""{track name: {'title': str, 'loudness': LUFS}}, empty if the file is missing.

	A track name is its path relative to MUSIC_DIR with '/' ("menu/main_theme.ogg").
	"""
	try:
		with open(path, encoding='utf-8') as f:
			return yaml.safe_load(f) or {}
	except OSError:
		log.warning("No music track file %s, tracks play unequally loud", path)
		return {}


def track_name(path):
	"""Name of the track at *path* (a path below MUSIC_DIR), as used in tracks.yaml."""
	return os.path.relpath(path, MUSIC_DIR).replace(os.sep, '/')


def music_track_paths():
	"""Paths of all music tracks: (in-game tracks, menu tracks)."""
	return (sorted(glob.glob(os.path.join(MUSIC_DIR, '*.ogg'))),
	        sorted(glob.glob(os.path.join(MUSIC_DIR, 'menu', '*.ogg'))))


def parse_disabled_music(value):
	"""The DisabledMusic setting ("a.ogg;menu/b.ogg") as a set of track names."""
	return {name.strip() for name in (value or '').split(';') if name.strip()}


def format_disabled_music(names):
	return ';'.join(sorted(names))


def music_gain(volume, loudness, target=MUSIC_TARGET_LUFS):
	"""Emitter gain that plays a track of *loudness* LUFS at *target* loudness.

	*volume* is the music volume setting (0..1). A track without a measurement plays at
	*volume*. OpenAL does not amplify beyond 1, so very quiet tracks at a high volume
	setting stay a little quieter than the others.
	"""
	if loudness is None:
		return volume
	return min(1.0, volume * 10 ** ((target - loudness) / 20))


class Sound:
	"""Stuff related to engine & sound"""

	def __init__(self, engine):
		"""
		@param engine: Fife from horizons.engine.engine
		"""
		self.engine = engine
		self.emitter = {}
		self.emitter['bgsound'] = None
		self.emitter['effects'] = None
		self.emitter['speech'] = None
		self.emitter['ambient'] = []
		# gain of an ambient emitter = effects volume * its multiplier (see register_ambient)
		self._effects_volume = self.engine.get_uh_setting("VolumeEffects")
		self._ambient_multiplier = {} # id(emitter): multiplier

		self._music_tracks = load_music_tracks()
		self._music_volume = self.engine.get_uh_setting("VolumeMusic")
		self._track_loudness = None # of the track playing on 'bgsound'
		self.current_track = None # path of the track playing on 'bgsound'
		# tracks the player switched off (settings, "never play this track again")
		self.disabled_music = parse_disabled_music(self.engine.get_uh_setting("DisabledMusic"))

		# Temporarily select a random music file to play.
		# TODO: Replace with proper playlist.
		self.ingame_music, self.menu_music = music_track_paths()

		# Store the three most recently played files to avoid repetition.
		# If we don't have three files available, reduce accordingly:
		# At least one track not in last_tracks always needs to exist.
		available = max(0, len(self.ingame_music) - 1)
		sample_size = min(3, available)
		self.last_tracks = deque(maxlen=sample_size)
		if len(self.menu_music) <= 1:
			# Sad stuff: we only have few menu tracks available right now.
			# Also play some ingame_tracks after the dedicated menu music
			# is exhausted, but make sure to start with these menu tracks.
			ingame_tracks = random.sample(self.ingame_music, sample_size)
			self.menu_music.extend(ingame_tracks)
			self.last_tracks.extend(ingame_tracks)

		self.setup_sound()

	def end(self):
		for emitter in self.emitter['ambient'][:]:
			emitter.stop()
			self.unregister_ambient(emitter)
		if self.engine.get_fife_setting("PlaySounds"):
			self.emitter['effects'].stop()
			self.emitter['speech'].stop()

	def setup_sound(self):
		if self.engine.get_fife_setting("PlaySounds"):
			self.enable_sound()
		else:
			self.disable_sound()

	def enable_sound(self):
		"""Enable all sound and start playing music."""
		# Set up sound if it is enabled
		self.soundmanager = self.engine.engine.getSoundManager()
		self.soundmanager.init()
		# sounds on the map fade out linearly and are silent at their max distance
		# (see AmbientSoundComponent), before FIFE cuts them off further away
		self.soundmanager.setDistanceModel(fife.SD_DISTANCE_LINEAR_CLAMPED)

		self.soundclipmanager = self.engine.engine.getSoundClipManager()
		self.emitter['bgsound'] = self.soundmanager.createEmitter()
		self.emitter['bgsound'].setGain(music_gain(self._music_volume, self._track_loudness))
		self.emitter['bgsound'].setLooping(False)
		self.emitter['effects'] = self.soundmanager.createEmitter()
		self.emitter['effects'].setGain(self.engine.get_uh_setting("VolumeEffects"))
		self.emitter['effects'].setLooping(False)
		self.emitter['speech'] = self.soundmanager.createEmitter()
		self.emitter['speech'].setGain(self.engine.get_uh_setting("VolumeEffects"))
		self.emitter['speech'].setLooping(False)
		# interface sounds and messages play at the listener, wherever the camera is
		for name in ('effects', 'speech'):
			self.emitter[name].setRelativePositioning(True)

		# Start background music:
		self._old_byte_pos = 0.0
		self._old_smpl_pos = 0.0
		self.check_music(refresh_playlist=True, play_menu_tracks=True)
		ExtScheduler().add_new_object(self.check_music, self, loops=-1)

	def set_listener(self, x, y, rotation):
		"""Hear the map from above the map point (x, y) at the screen centre.

		@param rotation: camera rotation in degrees, so that a sound right of the screen
		                 centre is heard on the right
		"""
		if not self.engine.get_fife_setting("PlaySounds"):
			return
		self.soundmanager.setListenerPosition(AudioSpaceCoordinate(x, y, LISTENER_HEIGHT))
		# FIFE fixes the listener's up vector to +z and initialises its facing direction
		# to (0, 0, 0), which OpenAL cannot use: sounds were then neither panned nor faded.
		# The facing direction is chosen so that the listener's right (facing x up) is the
		# screen's right on the map, (cos, sin) of the rotation as in View.scroll.
		angle = math.radians(rotation)
		self.soundmanager.setListenerOrientation(AudioSpaceCoordinate(-math.sin(angle), math.cos(angle), 0))

	def disable_sound(self):
		"""Disable all sound outputs."""
		if self.emitter['bgsound'] is not None:
			self.emitter['bgsound'].reset()
		if self.emitter['effects'] is not None:
			self.emitter['effects'].reset()
		if self.emitter['speech'] is not None:
			self.emitter['speech'].reset()
		# ambient sounds of buildings: they stay registered and play again on their
		# next turn once sound is enabled (see AmbientSoundComponent._play_again)
		for emitter in self.emitter['ambient']:
			emitter.stop()
		ExtScheduler().rem_call(self, self.check_music)

	def check_music(self, refresh_playlist=False, play_menu_tracks=False):
		"""Used as callback to check if music is still running or if we have
		to load the next song.
		@param refresh_playlist: Whether to update the playlist type (menu, ingame).
		refresh_playlist should e.g. be set when loading happens, after which we no longer want to play menu music.
		The current track, however, will still finish playing before choosing a new track.
		@param play_menu_tracks: Whether to start the playlist with menu music. Only works with refresh_playlist=True.
		"""
		if refresh_playlist:
			if play_menu_tracks and self.menu_music:
				self.music = self.menu_music
			elif self.ingame_music:
				self.music = self.ingame_music
			else:
				self.music = None  # Cannot play any tracks if there are none

		self._new_byte_pos = self.emitter['bgsound'].getCursor(fife.SD_BYTE_POS)
		self._new_smpl_pos = self.emitter['bgsound'].getCursor(fife.SD_SAMPLE_POS)
		#TODO find cleaner way to check for this:
		# check whether last track has finished:
		if (self.music is not None
		    and self._new_byte_pos == self._old_byte_pos
		    and self._new_smpl_pos == self._old_smpl_pos):
			self.play_next_track()

		self._old_byte_pos = self.emitter['bgsound'].getCursor(fife.SD_BYTE_POS)
		self._old_smpl_pos = self.emitter['bgsound'].getCursor(fife.SD_SAMPLE_POS)

	def _next_track(self):
		"""A random enabled track of the playlist, not one played very recently; None if none."""
		enabled = [m for m in (self.music or []) if track_name(m) not in self.disabled_music]
		fresh = [m for m in enabled if m not in self.last_tracks and m != self.current_track]
		candidates = fresh or [m for m in enabled if m != self.current_track] or enabled
		return random.choice(candidates) if candidates else None

	def play_next_track(self):
		"""Start the next track now (also used to skip the playing one).

		@return: the path of the new track, None if every track is switched off
		"""
		if self.emitter['bgsound'] is None:
			return None
		track = self._next_track()
		if track is None:
			self.emitter['bgsound'].reset()
			self.current_track = None
			return None
		self.play_sound('bgsound', track)
		self.current_track = track
		self.last_tracks.append(track)
		self._set_track_loudness(track)
		return track

	def track_title(self, track):
		"""Title shown to the player for the track at path or name *track*."""
		name = track_name(track) if track.startswith(MUSIC_DIR) else track
		title = (self._music_tracks.get(name) or {}).get('title')
		return title or os.path.splitext(os.path.basename(name))[0]

	def all_tracks(self):
		"""(name, title) of every track, in-game tracks first, each group sorted by title."""
		ingame, menu = music_track_paths()
		return [(track_name(path), self.track_title(path))
		        for paths in (ingame, menu)
		        for path in sorted(paths, key=self.track_title)]

	def set_disabled_music(self, names):
		"""Switch off the tracks *names* (and on all others), saved in the settings.

		Skips the playing track if it is switched off now.
		"""
		self.disabled_music = set(names)
		self.engine.set_uh_setting("DisabledMusic", format_disabled_music(self.disabled_music))
		self.engine.save_settings()
		if self.current_track is not None and track_name(self.current_track) in self.disabled_music:
			self.play_next_track()

	def disable_current_track(self):
		"""Never play the playing track again and start the next one.

		@return: path of the switched off track, None if nothing was playing
		"""
		track = self.current_track
		if track is None:
			return None
		self.set_disabled_music(self.disabled_music | {track_name(track)})
		return track

	def play_sound(self, emitter, soundfile):
		"""Plays a soundfile on the given emitter.
		@param emitter: string: name of emitter that is to play the sound
		@param soundfile: string: path to the sound file we want to play
		"""
		if not self.engine.get_fife_setting("PlaySounds"):
			return
		emitter = self.emitter[emitter]
		#TODO what do we need those two asserts for...
		assert emitter is not None, "You need to supply an initialized emitter"
		assert soundfile is not None, "You need to supply a soundfile"
		emitter.reset()
		emitter.setSoundClip(self.soundclipmanager.load(str(soundfile)))
		emitter.play()

	def _set_track_loudness(self, track):
		"""Adapt the music gain to the loudness of *track* (a path below MUSIC_DIR)."""
		name = track_name(track)
		self._track_loudness = (self._music_tracks.get(name) or {}).get('loudness')
		if self._track_loudness is None:
			log.warning("Loudness of %s not measured, run development/measure_music_loudness.py", name)
		self.set_volume_emitter('bgsound', music_gain(self._music_volume, self._track_loudness))

	def set_volume_emitter(self, emitter, volume):
		"""Sets the volume on the emitter specified by emitter_name.
		@param emitter: string with the emitters name, used as key for the self.emitter dict
		@param volume: double which volume the emitter is to be set to range[0, 1]
		"""
		if self.engine.get_fife_setting("PlaySounds"):
			self.emitter[emitter].setGain(volume)

	def set_volume_bgmusic(self, volume):
		"""Sets the volume for the backgroundmusic.
		@param volume: double which volume the emitter is to be set to range[0, 1]
		"""
		self._music_volume = volume
		self.set_volume_emitter('bgsound', music_gain(volume, self._track_loudness))

	def set_volume_effects(self, volume):
		"""Sets the volume for the effects, speech and ambient sounds.
		@param volume: double which volume the emitter is to be set to range[0, 1]
		"""
		self._effects_volume = volume
		self.set_volume_emitter('effects', volume)
		self.set_volume_emitter('speech', volume)
		for emitter in self.emitter['ambient']:
			emitter.setGain(self.ambient_gain(self._ambient_multiplier.get(id(emitter), 2)))

	def ambient_gain(self, multiplier):
		"""Emitter gain for an ambient sound: effects volume * *multiplier*, at most 1."""
		return min(1.0, self._effects_volume * multiplier)

	def register_ambient(self, emitter, multiplier):
		"""Let *emitter* follow the effects volume, scaled by *multiplier*."""
		self.emitter['ambient'].append(emitter)
		self._ambient_multiplier[id(emitter)] = multiplier
		emitter.setGain(self.ambient_gain(multiplier))

	def unregister_ambient(self, emitter):
		if emitter in self.emitter['ambient']:
			self.emitter['ambient'].remove(emitter)
		self._ambient_multiplier.pop(id(emitter), None)
