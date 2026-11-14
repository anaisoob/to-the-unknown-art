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

"""Wakes: ships in view push foam aside at the bow and leave a trail behind them.

The foam is made of small patches (as_foam0) that spread and fade on their own.
A moving ship drops a pair of them at its bow, which drift outwards and backwards
(the V of the bow wave), and one at its stern, which stays where it fell (the trail).
They lie on the WAKE layer, above the open water and below the coast and the ships,
so the hull covers the foam under it and the land the foam that reaches the shore.

Only decoration of the local view, like the seagulls: nothing is saved, the ships
are only looked at, and python random is used, so a multiplayer game cannot desync.
The foam follows the game speed and stands still while the game is paused.
"""

import itertools
import logging
import math
import random
import time

from fife import fife

import horizons.globals
from horizons.constants import GAME_SPEED, LAYERS
from horizons.extscheduler import ExtScheduler
from horizons.util.loaders.actionsetloader import ActionSetLoader

ACTION_SET = 'as_foam0'
LIFETIME = 2.1 # seconds of game time a patch lives (its animation, see development/make_foam.py)
UPDATE_INTERVAL = 0.04 # seconds between two updates
MAX_PATCHES = 400 # no new foam above this (a big fleet in view)
VIEW_MARGIN = 4 # tiles around the view in which ships still leave foam

# How the foam of a ship looks, by action set of the ship.
# length: tiles from the ship's centre to its bow (and stern)
# beam: tiles from the keel to the side, where the bow wave starts
# spacing: tiles a ship sails between two drops of foam
# spread: tiles per second the bow wave drifts outwards
# action: size of the patches
HULLS = {
	'as_fisher0': (0.45, 0.12, 0.3, 0.25, 'foam_small'),
	'as_huker0': (1.2, 0.3, 0.45, 0.5, 'foam'),
	'as_frigate0': (1.45, 0.35, 0.45, 0.55, 'foam'),
	'as_trader0': (1.65, 0.4, 0.45, 0.55, 'foam'),
	'as_pirate0': (1.3, 0.3, 0.45, 0.5, 'foam'),
	'as_pirate1': (1.3, 0.3, 0.45, 0.5, 'foam'),
}
DEFAULT_HULL = (1.2, 0.3, 0.45, 0.5, 'foam')
BACKWARD = 0.35 # share of the spread with which the bow wave also falls behind
MAX_STEP = 2.0 # tiles: a ship that jumped further was put there, it did not sail

log = logging.getLogger('world.wakes')
_names = itertools.count()


def _fife_object():
	"""The FIFE object of a foam patch (created once)."""
	model = horizons.globals.fife.engine.getModel()
	try:
		obj = model.createObject(ACTION_SET, 'foam')
	except fife.NameClash:
		return model.getObject(ACTION_SET, 'foam')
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
	return obj


class _Patch:
	"""One patch of foam: its FIFE instance, age and drift (tiles per second)."""
	__slots__ = ('instance', 'x', 'y', 'vx', 'vy', 'age')

	def __init__(self, layer, obj, action, x, y, vx, vy):
		self.x, self.y, self.vx, self.vy, self.age = x, y, vx, vy, 0.0
		location = self._location(layer)
		self.instance = layer.createInstance(obj, location.getExactLayerCoordinates(),
		                                     f'foam_{next(_names):d}')
		fife.InstanceVisual.create(self.instance)
		self.instance.setLocation(location)
		# the rotations of the action are differently broken up patches: pick one at random
		angle = random.uniform(0, 2 * math.pi)
		facing = fife.Location(layer)
		facing.setExactLayerCoordinates(fife.ExactModelCoordinate(
			x + math.cos(angle), y + math.sin(angle), 0))
		self.instance.actOnce(f'{action}_{ACTION_SET}', facing)

	def _location(self, layer):
		location = fife.Location(layer)
		location.setExactLayerCoordinates(fife.ExactModelCoordinate(self.x, self.y, 0))
		return location

	def drift(self, layer, elapsed):
		self.x += self.vx * elapsed
		self.y += self.vy * elapsed
		self.instance.setLocation(self._location(layer))


class _Track:
	"""Where a ship was at the last update and how far it sailed since its last foam."""
	__slots__ = ('x', 'y', 'sailed')

	def __init__(self, x, y):
		self.x, self.y, self.sailed = x, y, 0.0


class Wakes:
	"""Foam around the ships that sail in view."""

	def __init__(self, session):
		self.session = session
		self.patches = []
		self._tracks = {} # {ship worldid: _Track}
		self._object = None
		self._last_update = None
		if ACTION_SET not in ActionSetLoader.get_sets():
			log.warning('No %s graphics, no foam around ships', ACTION_SET)
			return
		ExtScheduler().add_new_object(self._update, self, UPDATE_INTERVAL, -1)

	@property
	def layer(self):
		return self.session.view.layers[LAYERS.WAKE]

	def end(self):
		ExtScheduler().rem_all_classinst_calls(self)
		for patch in self.patches:
			self.layer.deleteInstance(patch.instance)
		self.patches = []
		self._tracks = {}

	def _update(self):
		now = time.monotonic()
		elapsed = 0.0 if self._last_update is None else min(0.25, now - self._last_update)
		self._last_update = now
		# game time: faster with the game speed, nothing while paused
		elapsed *= self.session.timer.ticks_per_second / GAME_SPEED.TICKS_PER_SECOND
		if elapsed <= 0:
			return
		self._age(elapsed)
		self._follow_ships()

	def _age(self, elapsed):
		layer = self.layer
		alive = []
		for patch in self.patches:
			patch.age += elapsed
			if patch.age >= LIFETIME:
				layer.deleteInstance(patch.instance)
				continue
			if patch.vx or patch.vy:
				patch.drift(layer, elapsed)
			alive.append(patch)
		self.patches = alive

	def _follow_ships(self):
		world = self.session.world
		visible = self.session.view.visible_test(VIEW_MARGIN)
		tracks = {}
		for ship in world.ships:
			instance = getattr(ship, '_instance', None)
			if instance is None or not ship.is_moving():
				continue
			coords = instance.getLocationRef().getExactLayerCoordinates()
			x, y = coords.x, coords.y
			if not visible(x, y):
				continue
			track = self._tracks.get(ship.worldid)
			tracks[ship.worldid] = new = _Track(x, y)
			if track is None:
				continue
			dx, dy = x - track.x, y - track.y
			step = math.hypot(dx, dy)
			if step > MAX_STEP:
				continue
			new.sailed = track.sailed + step
			if step < 1e-4:
				continue
			hull = HULLS.get(getattr(ship, '_action_set_id', None), DEFAULT_HULL)
			spacing = hull[2]
			while new.sailed >= spacing:
				new.sailed -= spacing
				# where the ship was when it sailed that far
				back = new.sailed / step
				self.drop(x - dx * back, y - dy * back, dx / step, dy / step, hull)
		self._tracks = tracks

	def drop(self, x, y, hx, hy, hull):
		"""Foam of a ship at (x, y) heading (hx, hy) (a unit vector)."""
		if len(self.patches) >= MAX_PATCHES:
			return
		if self._object is None:
			self._object = _fife_object()
		length, beam, _spacing, spread, action = hull
		layer = self.layer
		# the bow wave: one patch on each side, drifting outwards and a little backwards
		bx, by = x + hx * length, y + hy * length
		for side in (-1, 1):
			px, py = -hy * side, hx * side # unit vector to this side
			self.patches.append(_Patch(
				layer, self._object, action,
				bx + px * beam, by + py * beam,
				(px - hx * BACKWARD) * spread, (py - hy * BACKWARD) * spread))
		# the trail: a patch behind the stern, staying where it fell
		sx, sy = x - hx * length, y - hy * length
		jitter = random.uniform(-0.5, 0.5) * beam
		self.patches.append(_Patch(layer, self._object, action,
		                           sx - hy * jitter, sy + hx * jitter, 0.0, 0.0))
