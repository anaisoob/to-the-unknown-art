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

"""Seagulls: now and then a small flock flies over the sea in view.

Only decoration of the local view: the birds are not saved, do not use the
session's random generator or ticks and do not take part in the game, so they
cannot desync a multiplayer game. They pause with the game.
"""

import itertools
import logging
import math
import random
import time

from fife import fife

import horizons.globals
from horizons.component.ambientsoundcomponent import AmbientSoundComponent
from horizons.constants import LAYERS
from horizons.extscheduler import ExtScheduler
from horizons.util.loaders.actionsetloader import ActionSetLoader
from horizons.util.shapes import Point

ACTION_SET = 'as_seagull0'
CALL_SOUND = 'content/audio/sounds/warehouse.ogg' # the seagull calls

FIRST_FLOCK_AFTER = (15, 40) # seconds after the game starts
FLOCK_INTERVAL = (40, 100) # seconds between two flocks
# how many gulls fly together and how often: mostly one to three, now and then more
FLOCK_SIZES = (1, 2, 3, 4, 5, 6, 7)
FLOCK_WEIGHTS = (25, 25, 20, 13, 9, 5, 3)
SPEED = 2.5 # tiles per second
UPDATE_INTERVAL = 0.04 # seconds between two position updates
MIN_WATER = 0.6 # share of the flight path over water
OVER_LAND = 0.3 # share of the flocks that may also fly over land
VIEW_MARGIN = 6 # tiles around the view where a flock is still seen (the bird is above its point)
FLAP_MS = 640 # one flap of the fly action
MIN_SPACING = 1.0 # tiles between two gulls of a flock
DRIFT = 0.7 # tiles a gull falls behind and catches up again


def loose_group(number):
	"""(back, side) places of *number* gulls in a loose, irregular group, in tiles.

	Gulls do not fly in a V like geese: a random cluster, a bit longer than wide,
	no two gulls closer than MIN_SPACING.
	"""
	places = [(0.0, 0.0)]
	depth = 0.8 + 0.9 * number # the group gets longer with more gulls
	width = 1.0 + 0.5 * number
	while len(places) < number:
		for _attempt in range(50):
			place = (random.uniform(0, depth), random.uniform(-width / 2, width / 2))
			if all(math.hypot(place[0] - b, place[1] - s) >= MIN_SPACING for b, s in places):
				break
		places.append(place)
	return places

log = logging.getLogger('world.seagulls')
_names = itertools.count()


def _fife_object():
	"""The FIFE object of a seagull with its fly and glide actions (created once)."""
	model = horizons.globals.fife.engine.getModel()
	try:
		obj = model.createObject(ACTION_SET, 'seagull')
	except fife.NameClash:
		return model.getObject(ACTION_SET, 'seagull')
	obj.setBlocking(False)
	obj.setStatic(False)
	action_sets = ActionSetLoader.get_sets()
	for action_id, rotations in action_sets[ACTION_SET].items():
		action = obj.createAction('{}_{}'.format(action_id, ACTION_SET))
		fife.ActionVisual.create(action)
		for rotation in rotations:
			anim = horizons.globals.fife.animationloader.loadResource(
				'{}+{}+{}'.format(ACTION_SET, action_id, rotation))
			action.get2dGfxVisual().addAnimation(int(rotation), anim)
			action.setDuration(anim.getDuration())
	return obj


class _Gull:
	"""One bird: its FIFE instance, place in the flock and flap/glide rhythm."""

	def __init__(self, layer, obj, name, back, side):
		self.back, self.side = back, side
		self.sway = random.uniform(0, 2 * math.pi) # phase of a small sideways drift
		# each gull falls behind and catches up in its own rhythm
		self.drift_phase = random.uniform(0, 2 * math.pi)
		self.drift_speed = random.uniform(0.25, 0.6)
		self.instance = layer.createInstance(obj, fife.ModelCoordinate(0, 0, 0), name)
		fife.InstanceVisual.create(self.instance)
		self.gliding = random.random() < 0.5
		self.switch_at = 0.0
		self.heading = None

	def place(self, layer, x, y, heading, now):
		location = fife.Location(layer)
		location.setExactLayerCoordinates(fife.ExactModelCoordinate(x, y, 0))
		self.instance.setLocation(location)
		ahead = fife.Location(layer)
		ahead.setExactLayerCoordinates(fife.ExactModelCoordinate(
			x + math.cos(heading), y + math.sin(heading), 0))
		if now >= self.switch_at:
			# gulls flap a few times, then glide for a while
			self.gliding = not self.gliding
			if self.gliding:
				self.switch_at = now + random.uniform(1.0, 3.0)
			else:
				self.switch_at = now + random.randint(2, 5) * FLAP_MS / 1000
			action = 'glide' if self.gliding else 'fly'
			self.instance.actRepeat('{}_{}'.format(action, ACTION_SET), ahead)
			self.heading = heading
		elif self.heading is None or abs(heading - self.heading) > math.radians(10):
			self.instance.setFacingLocation(ahead)
			self.heading = heading


class _Flock:
	def __init__(self, layer, obj, start, end, number):
		self.start, self.end = start, end
		dx, dy = end[0] - start[0], end[1] - start[1]
		self.length = math.hypot(dx, dy)
		self.dir = (dx / self.length, dy / self.length)
		# a gentle arc instead of a straight line
		self.bend = random.uniform(-0.12, 0.12) * self.length
		self.travelled = 0.0
		self.called = False
		self.gulls = []
		for back, side in loose_group(number):
			name = 'seagull_{:d}'.format(next(_names))
			self.gulls.append(_Gull(layer, obj, name, back, side))
		self.last_back = max(gull.back for gull in self.gulls) + DRIFT # the gull furthest behind

	def point(self, travelled):
		"""Position and heading of the leader after *travelled* tiles.

		After the end of the path the flock flies on straight ahead (the player may
		have scrolled along with it).
		"""
		if travelled > self.length:
			x, y, heading = self.point(self.length)
			beyond = travelled - self.length
			return x + math.cos(heading) * beyond, y + math.sin(heading) * beyond, heading
		t = max(0.0, travelled) / self.length
		perp = (-self.dir[1], self.dir[0])
		offset = self.bend * math.sin(math.pi * t)
		x = self.start[0] + self.dir[0] * travelled + perp[0] * offset
		y = self.start[1] + self.dir[1] * travelled + perp[1] * offset
		slope = self.bend * math.pi / self.length * math.cos(math.pi * t)
		heading = math.atan2(self.dir[1] + perp[1] * slope, self.dir[0] + perp[0] * slope)
		return x, y, heading

	def move(self, layer, distance, now):
		self.travelled += distance
		for gull in self.gulls:
			back = gull.back + DRIFT * math.sin(now * gull.drift_speed + gull.drift_phase)
			x, y, heading = self.point(max(0.0, self.travelled - back))
			side = gull.side + 0.3 * math.sin(now * 0.8 + gull.sway)
			x += -math.sin(heading) * side
			y += math.cos(heading) * side
			gull.place(layer, x, y, heading, now)

	def finished(self, visible, bounds):
		"""Past the end of its path and out of sight (or far off the map).

		@param visible: function (x, y) -> whether a point is in view
		@param bounds: (min_x, min_y, max_x, max_y) of the map
		"""
		if self.travelled - self.last_back - 1 <= self.length:
			return False
		x, y, _heading = self.point(self.travelled - self.last_back)
		min_x, min_y, max_x, max_y = bounds
		far_off = not (min_x - 30 <= x <= max_x + 30 and min_y - 30 <= y <= max_y + 30)
		# the drift moves a gull at most DRIFT behind its place: check that end of the group
		return far_off or not any(visible(*self.point(self.travelled - gull.back - DRIFT)[:2])
		                          for gull in self.gulls)

	def remove(self, layer):
		for gull in self.gulls:
			layer.deleteInstance(gull.instance)
		self.gulls = []


class Seagulls:
	"""Sends a flock of seagulls over the sea in view every minute or so."""

	def __init__(self, session):
		self.session = session
		self.flocks = []
		self._object = None
		self._last_update = None
		if ACTION_SET not in ActionSetLoader.get_sets():
			log.warning('No %s graphics, no seagulls', ACTION_SET)
			return
		ExtScheduler().add_new_object(self._spawn, self, random.uniform(*FIRST_FLOCK_AFTER))
		ExtScheduler().add_new_object(self._update, self, UPDATE_INTERVAL, -1)

	@property
	def layer(self):
		return self.session.view.layers[LAYERS.SKY]

	def end(self):
		ExtScheduler().rem_all_classinst_calls(self)
		for flock in self.flocks:
			flock.remove(self.layer)
		self.flocks = []

	def _spawn(self):
		ExtScheduler().add_new_object(self._spawn, self, random.uniform(*FLOCK_INTERVAL))
		if self.session.speed_is_paused():
			return
		path = self._flight_path()
		if path is not None: # else no sea in view
			self.spawn_flock(path)

	def spawn_flock(self, path):
		"""Send a flock along *path* (start, end) in map coordinates."""
		if self._object is None:
			self._object = _fife_object()
		number = random.choices(FLOCK_SIZES, FLOCK_WEIGHTS)[0]
		self.flocks.append(_Flock(self.layer, self._object, path[0], path[1], number))

	def _flight_path(self):
		"""(start, end) of a path across the view, mostly over water; None if there is none."""
		corners = self.session.view.get_displayed_area()
		cx = sum(p[0] for p in corners) / 4
		cy = sum(p[1] for p in corners) / 4
		radius = max(math.hypot(p[0] - cx, p[1] - cy) for p in corners) + 4
		world = self.session.world
		min_water = 0 if random.random() < OVER_LAND else MIN_WATER
		for _attempt in range(12):
			angle = random.uniform(0, 2 * math.pi)
			# not always through the middle of the view
			shift = random.uniform(-0.4, 0.4) * radius
			mx, my = cx - math.sin(angle) * shift, cy + math.cos(angle) * shift
			start = (mx - math.cos(angle) * radius, my - math.sin(angle) * radius)
			end = (mx + math.cos(angle) * radius, my + math.sin(angle) * radius)
			on_map = water = 0
			for i in range(25):
				t = i / 24
				x = int(start[0] + (end[0] - start[0]) * t)
				y = int(start[1] + (end[1] - start[1]) * t)
				if world.min_x <= x <= world.max_x and world.min_y <= y <= world.max_y:
					on_map += 1
					water += world.get_island_tuple((x, y)) is None
			if on_map >= 8 and water >= min_water * on_map:
				return start, end
		return None

	def _update(self):
		now = time.monotonic()
		elapsed = 0.0 if self._last_update is None else min(0.5, now - self._last_update)
		self._last_update = now
		if not self.flocks or self.session.speed_is_paused():
			return
		visible = self._visible_test()
		world = self.session.world
		bounds = (world.min_x, world.min_y, world.max_x, world.max_y)
		for flock in self.flocks[:]:
			flock.move(self.layer, SPEED * elapsed, now)
			if not flock.called and flock.travelled > flock.length / 2:
				flock.called = True
				x, y, _heading = flock.point(flock.length / 2)
				AmbientSoundComponent.play_ambient_once(CALL_SOUND, Point(int(x), int(y)))
			if flock.finished(visible, bounds):
				flock.remove(self.layer)
				self.flocks.remove(flock)

	def _visible_test(self):
		"""Function (x, y) -> whether a map point is in view or within VIEW_MARGIN of it."""
		corners = self.session.view.get_displayed_area()
		cx = sum(p[0] for p in corners) / 4
		cy = sum(p[1] for p in corners) / 4
		# the view is a convex quadrilateral on the map; grow it around its centre
		grown = []
		for px, py in corners:
			d = math.hypot(px - cx, py - cy) or 1
			grown.append((px + (px - cx) / d * VIEW_MARGIN, py + (py - cy) / d * VIEW_MARGIN))

		def visible(x, y):
			sign = 0
			for (ax, ay), (bx, by) in zip(grown, grown[1:] + grown[:1]):
				cross = (bx - ax) * (y - ay) - (by - ay) * (x - ax)
				if cross != 0:
					if sign and (cross > 0) != (sign > 0):
						return False
					sign = cross
			return True
		return visible
