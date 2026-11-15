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


import logging
import math

from horizons.component.healthcomponent import HealthComponent
from horizons.constants import BUILDINGS, GAME_SPEED, WEAPONS
from horizons.scheduler import Scheduler
from horizons.util.shapes import Point
from horizons.world.units.weapon import Weapon


class Battery:
	"""Cannons built into a building (the warehouse): they need no cannons in stock and
	fire at the warships (pirate ships too) of players at war with the owner that come
	within RANGE tiles of the building's middle, the nearest first, and keep firing at
	one while it stays in range. Below SILENT_BELOW of its health the building falls
	silent, until it is mended (BasicBuilding.start_repairs).

	The cannons are not saved: after loading they are ready at once (a cooldown is 3 s).
	"""
	log = logging.getLogger("world.combat")

	BATTERY_CANNONS = 2
	RANGE = 12
	SILENT_BELOW = 0.3

	def init_battery(self):
		self._battery = []
		for _ in range(self.BATTERY_CANNONS):
			weapon = Weapon(self.session, WEAPONS.CANNON)
			weapon.weapon_range = (0, self.RANGE) # ships right at the quay too
			self._battery.append(weapon)
		self._battery_target = None
		self._battery_was_silent = self.battery_silent
		Scheduler().add_new_object(self._battery_tick, self, run_in=GAME_SPEED.TICKS_PER_SECOND,
		                           loops=-1, loop_interval=GAME_SPEED.TICKS_PER_SECOND)

	def remove_battery(self):
		for weapon in self._battery:
			Scheduler().rem_all_classinst_calls(weapon)
		self._battery = []
		self._battery_target = None

	@property
	def battery_silent(self):
		return self.health_share() < self.SILENT_BELOW

	def _is_battery_target(self, ship):
		from horizons.world.units.weaponholder import WeaponHolder
		return (isinstance(ship, WeaponHolder) and ship.has_component(HealthComponent)
		        and self.session.world.diplomacy.are_enemies(self.owner, ship.owner))

	def _in_battery_range(self, ship):
		return self.position.center.distance(ship.position) <= self.RANGE

	def _find_battery_target(self):
		centre = self.position.center
		ships = [ship for ship in self.session.world.get_ships(centre, self.RANGE)
		         if self._is_battery_target(ship)]
		if not ships:
			return None
		return min(ships, key=lambda ship: (centre.distance(ship.position), ship.worldid))

	def _battery_tick(self):
		silent = self.battery_silent
		if silent and not self._battery_was_silent:
			self._tell_owner('WAREHOUSE_SILENCED', force=True)
		self._battery_was_silent = silent
		if self.owner is None or silent:
			self._battery_target = None
			return
		ready = [weapon for weapon in self._battery if weapon.attack_ready]
		if not ready:
			return
		target = self._battery_target
		if (target is None or target not in self.session.world.ships
		    or not self._in_battery_range(target) or not self._is_battery_target(target)):
			target = self._battery_target = self._find_battery_target()
		if target is None:
			return
		dest = target.position.center
		if target.is_moving():
			dest = target._next_target # where it will be, as WeaponHolder.try_attack_target
		origin = self.position.center
		for weapon in ready:
			weapon.fire(dest, origin, self.owner)
		shelled_from = getattr(target, 'shelled_from', None)
		if shelled_from is not None:
			shelled_from(origin, self.RANGE)
		self.log.debug("%s fired at %s", self, target)
		effects = getattr(self.session, 'combat_effects', None)
		if effects is not None:
			effects.battery(self, dest)


def shore_guns(session, player):
	"""[(middle, reach)] of the guns that fire at warships of *player* now: the warehouses
	(not silent) and wooden towers (with cannons) of the players at war with him."""
	diplomacy = session.world.diplomacy
	guns = []
	for settlement in session.world.settlements:
		if settlement.owner is None or not diplomacy.are_enemies(settlement.owner, player):
			continue
		for warehouse in settlement.buildings_by_id.get(BUILDINGS.WAREHOUSE, []):
			if not warehouse.battery_silent:
				guns.append((warehouse.position.center, Battery.RANGE))
		for tower in settlement.buildings_by_id.get(BUILDINGS.WOODEN_TOWER, []):
			if tower._weapon_storage:
				guns.append((tower.position.center, tower._max_range))
	return guns


def gun_covering(guns, point):
	"""The first of *guns* (see shore_guns) that reaches *point*, or None."""
	for centre, reach in guns:
		if centre.distance(point) <= reach:
			return centre, reach
	return None


def out_of_reach(session, guns, point, margin=2):
	"""A sea tile near *point* beyond the reach of all *guns*, *margin* tiles or a few more
	past the edge, away from the gun that reaches *point*; *point* if none does; None if
	no such tile is found."""
	water = session.world.water
	for _ in range(len(guns) + 1):
		gun = gun_covering(guns, point)
		if gun is None:
			return point
		centre, reach = gun
		dx, dy = point.x - centre.x, point.y - centre.y
		length = math.hypot(dx, dy) or 1.0
		base = math.atan2(dy, dx) if (dx or dy) else 0.0
		found = None
		for extra in range(margin, margin + 6):
			for turn in (0.0, 0.25, -0.25, 0.5, -0.5, 0.8, -0.8):
				angle = base + turn
				candidate = Point(int(round(centre.x + (reach + extra) * math.cos(angle))),
				                  int(round(centre.y + (reach + extra) * math.sin(angle))))
				if candidate.to_tuple() in water:
					found = candidate
					break
			if found is not None:
				break
		if found is None:
			return None
		point = found
	return point if gun_covering(guns, point) is None else None
