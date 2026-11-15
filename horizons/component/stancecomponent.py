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

from collections.abc import Callable

from horizons.component import Component
from horizons.constants import BUILDINGS
from horizons.scheduler import Scheduler
from horizons.util.python.callback import Callback
from horizons.util.shapes import Annulus, Circle
from horizons.world.units.unitexeptions import MoveNotPossible


class StanceComponent(Component):
	"""
	Class to be inherited for all unit stances
	It has methods defined for specific instance states
	The default methods are defined that the instance only listens to user commands
	If a state different from user_attack or user_move is passed, it stops any action
	and switches to idle.

	NOTE:
	This does not use stance inheritance as intended, but multiple stance
	components are present at the same time, while only one is used at a time.
	"""

	# Store the name of this component
	NAME: str = "stance"

	def __init__(self) -> None:
		super().__init__()
		self.state: str = "idle"
		self.action: dict[str, Callable[[], None]] = {
			"idle": self.act_idle,
			"user_attack": self.act_user_attack,
			"user_move": self.act_user_move,
			"move_back": self.act_move_back,
			"auto_attack": self.act_auto_attack,
			"flee": self.act_flee,
		}

	def initialize(self) -> None:
		# change state to 'user_attack' when the user issues attack via right click
		self.instance.add_user_attack_issued_listener(Callback(self.set_state, "user_attack"))
		# change state to 'user_move' when the user issues movement via right click
		try:
			self.instance.add_user_move_issued_listener(Callback(self.set_state, "user_move"))
		except AttributeError:
			pass # temporary workaround to make it work for towers

	def remove(self) -> None:
		self.instance.remove_user_attack_issued_listener(Callback(self.set_state, "user_attack"))
		try:
			self.instance.remove_user_move_issued_listener(Callback(self.set_state, "user_move"))
		except AttributeError:
			pass # temporary workaround to make it work for towers
		super().remove()

	def set_state(self, state: str) -> None:
		self.state = state

	def get_state(self) -> str:
		return self.state

	def act(self) -> None:
		"""
		Act according to current state
		This is called every few second in the instance code
		"""
		self.action[self.state]()

	def act_idle(self) -> None:
		"""
		Method executed when the instance is idle
		"""
		pass

	def act_user_attack(self) -> None:
		"""
		Method executed when the instance is trying to attack a target selected by the user
		"""
		if not self.instance.is_attacking():
			self.state = "idle"

	def act_user_move(self) -> None:
		"""
		Method executed when the instance is moving to a location selected by the user
		"""
		if not self.instance.is_moving():
			self.state = "idle"

	def act_move_back(self) -> None:
		"""
		Method executed when the instance is moving back to it's default location
		"""
		self.instance.stop()
		self.state = "idle"

	def act_auto_attack(self) -> None:
		"""
		Method executed when the instance has auto acquired target
		"""
		self.instance.stop_attack()
		self.state = "idle"

	def act_flee(self) -> None:
		"""
		Method executed when the instance is trying to evade an attack
		"""
		self.instance.stop()
		self.state = "idle"


class LimitedMoveStance(StanceComponent):
	"""
	Stance that attacks any unit in stance range and follows it with limited move space
	This is inherited by Aggressive and Hold Ground stances
	In adition to StanceComponent it has the following attributes:
		stance_radius - int with the radius in which instance shold look for target
		move_range - int with the radius in which instance shold move when attacking it
	It also keeps track of the return position in which the unit should return when stopped attacking
	"""

	def __init__(self) -> None:
		super().__init__()
		#TODO get range from db
		self.stance_radius: int = 0
		self.move_range: int = 0
		# get instance data after it was inited
		Scheduler().add_new_object(self.get_instance_data, self, run_in=0)

	def get_instance_data(self) -> None:
		# get a copy of the center Point object
		self.return_position = self.instance.position.center.copy()

	def act_idle(self) -> None:
		"""
		Find target in range then attack it
		"""
		target = self.get_target(self.stance_radius + self.instance._max_range)
		if target:
			self.instance.attack(target)
			self.state = "auto_attack"

	def act_user_move(self) -> None:
		"""
		At the end of user move change the returning position
		"""
		if not self.instance.is_moving():
			self.state = "idle"
			self.return_position = self.instance.position.center.copy()

	def act_user_attack(self) -> None:
		"""
		If attack ends, update the returning position
		"""
		if not self.instance.is_attacking():
			self.state = "idle"
			self.return_position = self.instance.position.center.copy()

	def act_move_back(self) -> None:
		"""
		When moving back try to find target. If found, attack it and drop movement
		"""
		# only targets in the area the unit holds: searching around the unit itself, it
		# turned to the target it had just given up, and chased it across the map
		target = self.get_target(self.stance_radius + self.instance._max_range,
		                         getattr(self, "return_position", None))
		if target:
			self.instance.attack(target)
			self.state = "auto_attack"
		elif self.instance.position.center == self.return_position:
			self.state = "idle"

	def act_auto_attack(self) -> None:
		"""
		Check if target still exists or if unit exited the hold ground area
		"""
		target = self.instance.get_attack_target()
		silenced = target is not None and getattr(target, 'is_building', False) and \
			not self._fires_at_ships(target) # a building that no longer fires is left alone
		if not Circle(self.return_position, self.move_range).contains(self.instance.position.center) or \
			not self.instance.is_attacking() or silenced:
			# give the target up, or the chase (MovingWeaponHolder._check_pursuit) goes on
			self.instance.stop_attack()
			try:
				self.instance.move(self.return_position)
			except MoveNotPossible:
				self.instance.move(Circle(self.return_position, self.stance_radius))
			self.state = "move_back"

	def get_target(self, radius: int | float, centre=None):
		"""
		Returns closest attackable unit in radius (around centre, default: the unit)
		"""
		if centre is None:
			centre = self.instance.position.center
		enemies = [u for u in self.session.world.get_health_instances(centre, radius)
		           if self.session.world.diplomacy.are_enemies(u.owner, self.instance.owner)]
		if not enemies:
			# no units: answer the fire of buildings (a warehouse's cannons, a tower)
			enemies = self._firing_buildings(centre, radius)

		if not enemies:
			return None

		return min(enemies, key=lambda e: (self.instance.position.distance(e.position), e.worldid))

	FIRING_BUILDINGS = (BUILDINGS.WAREHOUSE, BUILDINGS.WOODEN_TOWER)

	def _firing_buildings(self, centre, radius: int | float) -> list:
		"""Buildings of enemies within *radius* of *centre* that shoot at ships now."""
		diplomacy = self.session.world.diplomacy
		found = []
		for settlement in self.session.world.settlements:
			if not diplomacy.are_enemies(settlement.owner, self.instance.owner):
				continue
			for building_id in self.FIRING_BUILDINGS:
				for building in settlement.buildings_by_id.get(building_id, []):
					if building.position.distance(centre) <= radius and self._fires_at_ships(building):
						found.append(building)
		return found

	@staticmethod
	def _fires_at_ships(building) -> bool:
		fires = getattr(building, 'fires_at_ships', None)
		return fires is not None and fires()


class AggressiveStance(LimitedMoveStance):
	"""
	Stance that attacks units in close range when doing movement
	"""

	NAME: str = "aggressive_stance"

	def __init__(self) -> None:
		super().__init__()
		#TODO get range from db
		self.stance_radius: int = 15
		self.move_range: int = 25

	def act_user_move(self) -> None:
		"""
		Check if it can attack while moving
		"""
		super().act_user_move()
		target = self.get_target(self.instance._max_range)
		if target:
			self.instance.fire_all_weapons(target.position.center)

	def act_user_attack(self) -> None:
		"""
		Check if can attack while moving to another attack
		"""
		super().act_user_attack()
		target = self.get_target(self.instance._max_range)
		if target:
			self.instance.fire_all_weapons(target.position.center)


class HoldGroundStance(LimitedMoveStance):
	"""Stance in radius and not attacks units in close range
	"""

	NAME: str = "hold_ground_stance"

	def __init__(self) -> None:
		super().__init__()
		self.stance_radius: int = 5
		self.move_range: int = 15


class NoneStance(StanceComponent):
	"""No settings for stance
	"""
	NAME: str = "none_stance"


class FleeStance(StanceComponent):
	"""
	Move away from any approaching units
	"""

	NAME: str = "flee_stance"

	def __init__(self) -> None:
		super().__init__()
		self.lookout_distance: int = 20

	def act_idle(self) -> None:
		"""
		If an enemy unit approaches move away from it
		"""
		unit = self.get_approaching_unit()
		if unit:
			try:
				distance = unit._max_range + self.lookout_distance
				self.instance.move(Annulus(unit.position.center, distance, distance + 2))
				self.state = "flee"
			except MoveNotPossible:
				pass

	def act_flee(self) -> None:
		"""
		If movemen stops, switch to idle
		"""
		if not self.instance.is_moving():
			self.state = "idle"
			# check again for target and move
			self.act_idle()

	def get_approaching_unit(self):
		"""
		Gets the closest unit that can fire to instance
		"""
		enemies = [u for u in self.session.world.get_health_instances(self.instance.position.center, self.lookout_distance)
		           if self.session.world.diplomacy.are_enemies(u.owner, self.instance.owner) and hasattr(u, "_max_range")]

		if not enemies:
			return None

		sort_order = lambda e: self.instance.position.distance(e.position) + e._max_range
		return min(enemies, key=sort_order)


DEFAULT_STANCES = [HoldGroundStance, AggressiveStance, NoneStance, FleeStance]
