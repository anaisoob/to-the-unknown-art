# ###################################################
# Copyright (C) 2008-2017 The Unknown Horizons Team
# team@unknown-horizons.org
# This file is part of Unknown Horizons.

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
import random

from horizons.component.healthcomponent import HealthComponent
from horizons.constants import GAME_SPEED, WEAPONS
from horizons.scheduler import Scheduler
from horizons.util.changelistener import metaChangeListenerDecorator
from horizons.util.python.callback import Callback
from horizons.util.shapes import Circle, Point
from horizons.util.worldobject import WorldObject, WorldObjectNotFound

# the shots of cannons (development/make_cannon_sound.sh), heard when fired in view
CANNON_SOUNDS = tuple(f'content/audio/sounds/cannon{i}.ogg' for i in range(3))
# share of the damage that units near the one hit take (within the attack radius)
SPLASH_SHARE = 0.3
NEAR_MISS = 4 # tiles: a ship this near a ball falling into the water knows it is shot at
# A ball falls somewhere within SPREAD tiles per tile of distance around the point aimed
# at (evenly over that disk). It hits what lies within the attack radius (2 for cannons)
# of where it falls: every ball from 5 tiles, about 3 in 4 from 9 (where warships open
# fire), less than half from 12, under a third from 15 (the longest range).
SPREAD = 0.25


@metaChangeListenerDecorator("attack_ready")
@metaChangeListenerDecorator("weapon_fired")
class Weapon:
	"""
	Generic Weapon class
	it has the modifiers:
		damage - damage dealt in hp
		weapon_range - tuple with minimum and maximum attack range
		cooldown_time - number of seconds until the attack is ready again
		attack_speed - speed that calculates the time until attack reaches target
		attack_radius - radius affected by attack

		attack_ready callbacks are executed when the attack is made ready
	"""
	log = logging.getLogger("world.combat")

	def __init__(self, session, id):
		"""
		@param session: game session
		@param id: weapon id to be initialized
		"""
		data = session.db("SELECT id, type, damage,\
		                          min_range, max_range,\
		                          cooldown_time, attack_speed,\
		                          attack_radius \
		                  FROM weapon WHERE id = ?", id)
		data = data[0]
		self.weapon_id = data[0]
		self.weapon_type = data[1]
		self.damage = data[2]
		self.weapon_range = data[3], data[4]
		self.cooldown_time = data[5]
		self.attack_speed = data[6]
		self.attack_radius = data[7]
		self.attack_ready = True
		self.session = session

	def get_damage_modifier(self):
		return self.damage

	def get_minimum_range(self):
		return self.weapon_range[0]

	def get_maximum_range(self):
		return self.weapon_range[1]

	@classmethod
	def on_impact(cls, session, weapon_id, damage, position, owner_id=None):
		"""
		Classmethod that deals damage to units at position, depending on weapon_id
		Damage is done independent of the weapon instance, which may not exist at the time damage is done
		@param session : UH session
		@param weapon_id : id of the weapon
		@param damage : damage to be done
		@param position : Point with position where damage needs to be done
		@param owner_id : worldid of the player who fired, None if not known (older savegames)
		"""
		cls.log.debug("%s impact", cls)
		# deal damage to units in position callback
		attack_radius = session.db.get_weapon_attack_radius(weapon_id)

		units = session.world.get_health_instances(position, attack_radius)
		units.extend(cls._buildings_hit(session, position, attack_radius, owner_id))
		# the unit that was hit takes the whole damage, the others around it only some:
		# the one nearest to the point of impact (the target, unless it sailed away),
		# by worldid if two are as near (the same in every multiplayer game)
		units.sort(key=lambda unit: (unit.position.distance(position), unit.worldid))
		effects = getattr(session, 'combat_effects', None)
		if effects is not None: # before the damage: a unit may sink from it
			effects.impact(position, units[0] if units else None)

		for i, unit in enumerate(units):
			share = 1 if i == 0 else SPLASH_SHARE
			cls.log.debug("dealing damage to %s", unit)
			unit.get_component(HealthComponent).deal_damage(weapon_id, damage * share)

		# ships hit, or near the point of impact, may flee (Ship.under_fire)
		for ship in session.world.get_ships(position, NEAR_MISS):
			under_fire = getattr(ship, 'under_fire', None)
			if under_fire is not None:
				under_fire()

	@classmethod
	def _buildings_hit(cls, session, position, radius, owner_id):
		"""Buildings within *radius* of *position* that a ball fired by *owner_id* damages:
		those of players at war with the shooter, so that no player's balls hurt his own
		buildings or those of a third. Not roads and ruins (walkable), nor nature: fields,
		trees and deposits (BasicBuilding.shootable)."""
		if owner_id is None:
			return []
		try:
			shooter = WorldObject.get_object_by_id(owner_id)
		except WorldObjectNotFound:
			return []
		diplomacy = session.world.diplomacy
		buildings = {}
		for coords in Circle(position, radius).tuple_iter():
			tile = session.world.get_tile(Point(*coords))
			building = None if tile is None else tile.object
			if (building is None or building.worldid in buildings or building.walkable
			    or not building.shootable or building.owner is None
			    or not building.has_component(HealthComponent)
			    or not diplomacy.are_enemies(shooter, building.owner)):
				continue
			buildings[building.worldid] = building
		return [buildings[worldid] for worldid in sorted(buildings)]

	def make_attack_ready(self):
		self.attack_ready = True
		self.on_attack_ready()

	def fire(self, destination, position, owner=None):
		"""
		Fires the weapon at a certain destination
		@param destination: Point with position where weapon will be fired
		@param position: position where the weapon is fired from
		@param owner: the player who fires (buildings take damage only from their enemies)
		"""
		self.log.debug("%s fire; ready: %s", self, self.attack_ready)
		if not self.attack_ready:
			return

		distance = round(position.distance(destination.center))
		if not self.check_target_in_range(distance):
			self.log.debug("%s target not in range", self)
			return

		if self.weapon_type == 'ranged':
			destination = self._scatter(destination, distance)

		# Calculate the ticks until impact.
		impact_ticks = int(GAME_SPEED.TICKS_PER_SECOND * distance / self.attack_speed)
		# Deal damage when attack reaches target.
		owner_id = None if owner is None else owner.worldid
		Scheduler().add_new_object(Callback(Weapon.on_impact,
			self.session, self.weapon_id, self.get_damage_modifier(), destination, owner_id),
			Weapon, impact_ticks)

		# Calculate the ticks until attack is ready again.
		ready_ticks = int(GAME_SPEED.TICKS_PER_SECOND * self.cooldown_time)
		Scheduler().add_new_object(self.make_attack_ready, self, ready_ticks)

		self.log.debug("fired %s at %s, impact in %s", self, destination, impact_ticks)

		self.attack_ready = False
		self.on_weapon_fired()
		if self.weapon_id == WEAPONS.CANNON:
			self._play_shot(position)

	def _scatter(self, destination, distance):
		"""Where the ball falls; the session random keeps multiplayer games in sync."""
		rand = self.session.random
		radius = SPREAD * distance * math.sqrt(rand.random())
		angle = 2 * math.pi * rand.random()
		center = destination.center
		return Point(int(round(center.x + radius * math.cos(angle))),
		             int(round(center.y + radius * math.sin(angle))))

	def _play_shot(self, position):
		"""The sound of a cannon shot fired in view. Only for the local player's ears:
		python random, nothing of the game depends on it."""
		effects = getattr(self.session, 'combat_effects', None)
		# not in the game tests (no graphics), nor out of earshot (see CombatEffects)
		if effects is None or not effects.active or not effects.near_view(position.x, position.y):
			return
		from horizons.component.ambientsoundcomponent import AmbientSoundComponent
		AmbientSoundComponent.play_ambient_once(random.choice(CANNON_SOUNDS), position)

	def check_target_in_range(self, distance):
		"""
		Checks if the distance between the weapon and target is in weapon range
		@param distance : distance between weapon and target
		"""
		return self.weapon_range[0] <= distance <= self.weapon_range[1]

	def get_ticks_until_ready(self):
		"""
		Returns the number of ticks until the attack is ready
		If attack is ready return 0
		"""
		return 0 if self.attack_ready else Scheduler().get_remaining_ticks(self, self.make_attack_ready)

	@classmethod
	def load_attacks(cls, session, db):
		"""
		Loads ongoing attacks from savegame database
		Creates scheduled calls for on_impact
		"""
		attacks = db("SELECT remaining_ticks, weapon_id, damage, dest_x, dest_y, owner_id FROM attacks")
		for (ticks, weapon_id, damage, dx, dy, owner_id) in attacks:
			Scheduler().add_new_object(Callback(Weapon.on_impact,
				session, weapon_id, damage, Point(dx, dy), owner_id), Weapon, ticks)

	@classmethod
	def save_attacks(cls, db):
		"""
		Saves ongoing attacks
		"""
		calls = Scheduler().get_classinst_calls(Weapon)
		for call in calls:
			callback = call.callback
			weapon_id = callback.args[1]
			damage = callback.args[2]
			dest_x = callback.args[3].x
			dest_y = callback.args[3].y
			owner_id = callback.args[4] if len(callback.args) > 4 else None
			ticks = calls[call]
			db("INSERT INTO attacks(remaining_ticks, weapon_id, damage, dest_x, dest_y, owner_id) VALUES (?, ?, ?, ?, ?, ?)",
				ticks, weapon_id, damage, dest_x, dest_y, owner_id)

	def __str__(self):
		return f"Weapon(id:{self.weapon_id};type:{self.weapon_type};rang:{self.weapon_range})"


class SetStackableWeaponNumberError(Exception):
	"""
	Raised when setting the number of weapons for a stackable weapon fails
	"""
	pass


class StackableWeapon(Weapon):
	"""
	Stackable Weapon class
	A generic Weapon that can have a number of weapons binded per instance
	It deals the number of weapons times weapon's default damage
	This is used for cannons, reducing the number of instances and bullets fired
	"""
	def __init__(self, session, id):
		super().__init__(session, id)
		self.__init()

	def __init(self):
		self.number_of_weapons = 1
		self.max_number_of_weapons = 1

	def set_number_of_weapons(self, number):
		"""
		Sets number of cannons as resource binded to a StackableWeapon object
		the number of cannons increases the damage dealt by one StackableWeapon instance
		@param number : number of cannons
		"""
		if number > self.max_number_of_weapons:
			raise SetStackableWeaponNumberError
		else:
			self.number_of_weapons = number

	def increase_number_of_weapons(self, number):
		"""
		Increases number of cannons as resource binded to a StackableWeapon object
		@param number : number of cannons
		"""
		if number + self.number_of_weapons > self.max_number_of_weapons:
			raise SetStackableWeaponNumberError
		else:
			self.number_of_weapons += number

	def decrease_number_of_weapons(self, number):
		"""
		Decreases number of cannons as resource binded to a StackableWeapon object
		@param number : number of cannons
		"""
		if self.number_of_weapons - number <= 0:
			raise SetStackableWeaponNumberError
		else:
			self.number_of_weapons -= number

	def get_damage_modifier(self):
		return self.number_of_weapons * super().get_damage_modifier()
