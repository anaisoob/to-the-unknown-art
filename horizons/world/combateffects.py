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

"""What sea combat looks and sounds like near the view: powder smoke at the side of a
ship that fires (if its graphics have no fire animation), a flash and splinters where
a ball hits a ship, a column of water where it falls into the sea, earth dust
on land and debris at walls. A collapsing building fades beneath a dust cloud.

Only decoration of the local view: the game is only looked at (the damage is dealt in
Weapon.on_impact either way), python random, nothing saved, so a multiplayer game
cannot desync. The effects follow the game speed and stand still while paused.
"""

import itertools
import logging
import math
import random
import time

from fife import fife

import horizons.globals
from horizons.component.ambientsoundcomponent import AUDIBLE_MAX, AmbientSoundComponent
from horizons.constants import GAME_SPEED, LAYERS
from horizons.extscheduler import ExtScheduler
from horizons.util.loaders.actionsetloader import ActionSetLoader

ACTION_SET = 'as_combatfx0'
# seconds of game time an effect is shown (its animation, see development/make_combat_fx.py)
DURATIONS = {'smoke': 1.6, 'splash': 1.2, 'hit': 0.9,
             'ground_hit': 0.8, 'building_hit': 1.0, 'collapse': 1.8}
SOUNDS = {
	'hit': 'content/audio/sounds/cannon_hit.ogg', # development/make_impact_sounds.sh
	'splash': 'content/audio/sounds/cannon_splash.ogg',
	'sink': 'content/audio/sounds/ship_sinking.ogg',
	'ground_hit': 'content/audio/sounds/ground_hit.ogg',
	'building_hit': 'content/audio/sounds/cannon_hit.ogg', # as a ship: the buildings are wooden
	'collapse': 'content/audio/sounds/building_collapse.ogg',
}
# seconds a destroyed ship takes to sink, in real time whatever the game speed: the 'sink' action of the ship
# graphics (made by development/make_sink_frames.py) shows the sinking for 4 s, then
# nothing for 1 s, in which the wreck is removed
SINK_DURATION = 4.0
ALARM_SOUND = 'content/audio/sounds/alarm_bell.ogg' # development/make_alarm_sound.py
UPDATE_INTERVAL = 0.05 # seconds between two updates
MAX_EFFECTS = 150
HIT_DISTANCE = 1.0 # tiles: a ball arriving further from the ship it damaged is shown as a splash
SPLASH_SPREAD = 1.6 # tiles around the point of impact where its splash may rise
# tiles from the middle of the screen beyond which nothing is shown or heard: where
# map sounds have faded out (horizons/component/ambientsoundcomponent.py)
NEAR_VIEW = AUDIBLE_MAX

log = logging.getLogger('world.combateffects')
_names = itertools.count()


def _fife_object():
	"""The FIFE object of the effects (created once)."""
	model = horizons.globals.fife.engine.getModel()
	try:
		obj = model.createObject(ACTION_SET, 'combatfx')
	except fife.NameClash:
		return model.getObject(ACTION_SET, 'combatfx')
	obj.setBlocking(False)
	obj.setStatic(False)
	for action_id, rotations in ActionSetLoader.get_sets()[ACTION_SET].items():
		action = obj.createAction(f'{action_id}_{ACTION_SET}')
		fife.ActionVisual.create(action)
		for rotation in rotations:
			anim = horizons.globals.fife.animationloader.loadResource(
				f'{ACTION_SET}+{action_id}+{rotation}')
			action.get2dGfxVisual().addAnimation(int(rotation), anim)
			action.setDuration(anim.getDuration())
	# when an effect's animation has ended before it is removed, the engine would draw
	# the object's default action again (a flash): a transparent static image instead
	fife.ObjectVisual.create(obj)
	for rotation in ActionSetLoader.get_sets()[ACTION_SET]['splash']:
		splash = horizons.globals.fife.animationloader.loadResource(f'{ACTION_SET}+splash+{rotation}')
		empty = splash.getFrame(int(splash.getFrameCount()) - 1)
		obj.get2dGfxVisual().addStaticImage(int(rotation), empty.getHandle())
	return obj


class CombatEffects:
	"""Smoke, hits and splashes of the cannon fire near the view."""

	def __init__(self, session):
		self.session = session
		# [fife instance, age, lifetime, layer, real time]: a destruction (real time) plays
		# at the normal speed also when the game runs faster, the rest with the game speed
		self.effects = []
		# [fife instance, age, lifetime, layer]: decorative copies of buildings shot down,
		# fading under the dust, in real time as well
		self.collapses = []
		self._object = None
		self._last_update = None
		from horizons.view import View
		self.active = isinstance(getattr(session, 'view', None), View) # not in the game tests
		if not self.active:
			return
		if ACTION_SET not in ActionSetLoader.get_sets():
			log.warning('No %s graphics, no combat effects', ACTION_SET)
			self.active = False
			return
		ExtScheduler().add_new_object(self._update, self, UPDATE_INTERVAL, -1)

	# a splash stands in the water: drawn below the ships (and above the coast), so a
	# hull covers it; smoke and a hit (on the hull) are drawn above the ships. Not on
	# the objects layer: adding and removing an instance there made the ships flicker.
	LAYER_OF = {'splash': LAYERS.FIELDS}

	def _layer(self, action):
		return self.session.view.layers[self.LAYER_OF.get(action, LAYERS.SKY)]

	def end(self):
		ExtScheduler().rem_all_classinst_calls(self)
		for instance, _age, _lifetime, layer, *_real in self.effects + self.collapses:
			layer.deleteInstance(instance)
		self.effects = []
		self.collapses = []

	def near_view(self, x, y):
		centre = self.session.view.cam.getLocation().getExactLayerCoordinates()
		return math.hypot(x - centre.x, y - centre.y) < NEAR_VIEW

	def broadside(self, ship, target):
		"""Powder smoke on the side of *ship* that faces *target* (a Point)."""
		if not self.active:
			return
		pos = ship._instance.getLocationRef().getExactLayerCoordinates()
		if not self.near_view(pos.x, pos.y):
			return
		dx, dy = target.x - pos.x, target.y - pos.y
		length = math.hypot(dx, dy) or 1
		dx, dy = dx / length, dy / length
		# along the hull (it is turned broadside to the target), out on the side of the target
		for along in (-0.7, 0.0, 0.7):
			jitter = random.uniform(-0.15, 0.15)
			self.show('smoke', pos.x + dx * 1.0 - dy * (along + jitter),
			          pos.y + dy * 1.0 + dx * (along + jitter))

	def alarm(self):
		"""A ship's bell: a building or ship of the local player is attacked (not on the
		map: heard wherever the player looks; at most every 20 s, see AMBIENT_SOUNDS)."""
		if self.active:
			AmbientSoundComponent.play_ambient_once(ALARM_SOUND)

	def battery(self, building, target):
		"""Powder smoke on the side of *building* (its built-in cannons, see Battery) that
		faces *target* (a Point)."""
		if not self.active:
			return
		centre = building.position.center
		if not self.near_view(centre.x, centre.y):
			return
		dx, dy = target.x - centre.x, target.y - centre.y
		length = math.hypot(dx, dy) or 1
		dx, dy = dx / length, dy / length
		edge = max(building.position.width, building.position.height) / 2.0
		for along in (-0.6, 0.6):
			jitter = random.uniform(-0.15, 0.15)
			self.show('smoke', centre.x + dx * edge - dy * (along + jitter),
			          centre.y + dy * edge + dx * (along + jitter))

	def impact(self, position, unit_hit):
		"""A ball arrived at *position* (a Point); *unit_hit* took its whole damage, or None."""
		if not self.active or not self.near_view(position.x, position.y):
			return
		if unit_hit is not None and unit_hit.position.distance(position) <= HIT_DISTANCE:
			if getattr(unit_hit, 'is_building', False):
				# Keep the side hit, drawing slightly inward onto the visible wall.
				# Unlike Rect.center, the sprite centre includes half tiles.
				kind = 'building_hit'
				x = min(max(position.x, unit_hit.position.left), unit_hit.position.right)
				y = min(max(position.y, unit_hit.position.top), unit_hit.position.bottom)
				x = (x + (unit_hit.position.left + unit_hit.position.right) / 2) / 2
				y = (y + (unit_hit.position.top + unit_hit.position.bottom) / 2) / 2
			else:
				centre = unit_hit.position.center
				kind = 'hit'
				x = centre.x + random.uniform(-0.4, 0.4)
				y = centre.y + random.uniform(-0.4, 0.4)
		elif not self._over_water(position):
			# a ball falling on land throws up earth, not a column of water
			kind = 'ground_hit'
			x, y = position.x, position.y
		else:
			# the balls of a broadside are aimed at the same points every time: scatter
			# the splashes, so they do not rise at the same places again and again
			kind = 'splash'
			angle = random.uniform(0, 2 * math.pi)
			spread = random.uniform(0.3, SPLASH_SPREAD)
			x = position.x + math.cos(angle) * spread
			y = position.y + math.sin(angle) * spread
		self.show(kind, x, y)
		AmbientSoundComponent.play_ambient_once(SOUNDS[kind], position)

	def _over_water(self, position):
		tile = self.session.world.get_tile(position)
		return tile is None or tile.is_water

	def collapse(self, building):
		"""Only scenery: the real building and its gameplay disappear immediately.

		A model-owned copy of its current appearance fades under dust, revealing
		the rubble. It has no world id, callbacks or saved state.
		"""
		centre = building.position.center
		if not self.active or not self.near_view(centre.x, centre.y):
			return
		if len(self.effects) + len(self.collapses) >= MAX_EFFECTS:
			return
		instance, _ = building.__class__.getInstance(
			self.session, building.position.origin.x, building.position.origin.y,
			action=building._action, rotation=building.rotation,
			action_set_id=building._action_set_id,
			world_id=f'combatfx_building_{next(_names):d}')
		layer = self.session.view.layers[building.layer]
		self.collapses.append([instance, 0.0, 0.75, layer])
		position = instance.getLocationRef().getExactLayerCoordinates()
		# at the normal speed whatever the game speed, as a ship sinking
		self.show('collapse', position.x, position.y, real_time=True)
		# Larger footprints need a cloud at the edges too; at most four extras.
		if max(building.position.width, building.position.height) > 2:
			for dx, dy in ((-0.8, 0), (0.8, 0), (0, -0.8), (0, 0.8)):
				self.show('collapse', position.x + dx, position.y + dy, real_time=True)
		AmbientSoundComponent.play_ambient_once(SOUNDS['collapse'], centre)

	def sink(self, ship):
		"""*ship* was destroyed (and is removed right after this): let it go under where
		it was, with splashes around it."""
		if not self.active:
			return
		instance = getattr(ship, '_instance', None)
		action_set = getattr(ship, '_action_set_id', None)
		if instance is None or 'sink' not in (ActionSetLoader.get_set(action_set) or {}):
			return
		if len(self.effects) + len(self.collapses) >= MAX_EFFECTS:
			return # as every effect: many sinking at once in a fast game must not pile up
		location = instance.getLocation()
		pos = location.getExactLayerCoordinates()
		if not self.near_view(pos.x, pos.y):
			return
		from horizons.world.units import UnitClass
		UnitClass.ensure_action_loaded(action_set, 'sink')
		layer = location.getLayer()
		# The source instance can own a private Object (e.g. after an overlay). It
		# dies with the ship, so borrowing instance.getObject() leaves the wreck with
		# a dangling C++ pointer. Use the model-owned prototype, as a new ship does.
		wreck = layer.createInstance(ship.__class__._fife_object, pos, f'combatfx_wreck_{next(_names):d}')
		fife.InstanceVisual.create(wreck)
		wreck.setLocation(location)
		wreck.actOnce(f'sink_{action_set}', instance.getFacingLocation())
		self._play_in_real_time(wreck)
		self.effects.append([wreck, 0.0, SINK_DURATION, layer, True])
		for _ in range(4):
			angle = random.uniform(0, 2 * math.pi)
			spread = random.uniform(0.4, 1.4)
			self.show('splash', pos.x + math.cos(angle) * spread, pos.y + math.sin(angle) * spread,
			          real_time=True)
		AmbientSoundComponent.play_ambient_once(SOUNDS['sink'], ship.position.center)

	def _real_time_multiplier(self):
		"""Time multiplier that undoes the game speed for an instance (1 while paused:
		the map stands still then anyway)."""
		ticks = self.session.timer.ticks_per_second
		return GAME_SPEED.TICKS_PER_SECOND / ticks if ticks > 0 else 1.0

	def _play_in_real_time(self, instance):
		instance.setTimeMultiplier(self._real_time_multiplier())

	def show(self, action, x, y, real_time=False):
		"""Play the effect *action* once at map position (x, y); with *real_time* at the
		normal speed whatever the game speed (see collapse)."""
		if len(self.effects) + len(self.collapses) >= MAX_EFFECTS:
			return
		if self._object is None:
			self._object = _fife_object()
		layer = self._layer(action)
		location = fife.Location(layer)
		location.setExactLayerCoordinates(fife.ExactModelCoordinate(x, y, 0))
		instance = layer.createInstance(self._object, location.getExactLayerCoordinates(),
		                                f'combatfx_{next(_names):d}')
		fife.InstanceVisual.create(instance)
		instance.setLocation(location)
		# the rotations of an action are differently shaped variants: pick one at random
		angle = random.uniform(0, 2 * math.pi)
		facing = fife.Location(layer)
		facing.setExactLayerCoordinates(fife.ExactModelCoordinate(
			x + math.cos(angle), y + math.sin(angle), 0))
		instance.actOnce(f'{action}_{ACTION_SET}', facing)
		if real_time:
			self._play_in_real_time(instance)
		self.effects.append([instance, 0.0, DURATIONS[action], layer, real_time])

	def _update(self):
		now = time.monotonic()
		real = 0.0 if self._last_update is None else min(0.25, now - self._last_update)
		self._last_update = now
		speed = self.session.timer.ticks_per_second / GAME_SPEED.TICKS_PER_SECOND
		# game time: faster with the game speed; nothing passes while paused, for the
		# real-time effects (destruction) neither
		elapsed = real * speed
		if speed <= 0 or not (self.effects or self.collapses):
			return
		multiplier = self._real_time_multiplier()
		alive = []
		for effect in self.effects:
			if effect[4]:
				effect[0].setTimeMultiplier(multiplier) # the speed may have changed
			effect[1] += real if effect[4] else elapsed
			if effect[1] >= effect[2]:
				effect[3].deleteInstance(effect[0])
			else:
				alive.append(effect)
		self.effects = alive
		alive = []
		for effect in self.collapses:
			effect[1] += real
			if effect[1] >= effect[2]:
				effect[3].deleteInstance(effect[0])
			else:
				# Let the dust build first, then fade the silhouette inside it.
				fade = max(0.0, min(1.0, (effect[1] - 0.15) / 0.5))
				effect[0].get2dGfxVisual().setTransparency(round(255 * fade))
				alive.append(effect)
		self.collapses = alive
