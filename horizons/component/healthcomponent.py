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

from horizons.component import Component
from horizons.scheduler import Scheduler
from horizons.util.changelistener import metaChangeListenerDecorator


@metaChangeListenerDecorator("damage_dealt") # the unit was hit (it may die of it)
@metaChangeListenerDecorator("health_changed") # by damage or repair: for displays
class HealthComponent(Component):
	"""
	Class that handles the health component
	"""
	log = logging.getLogger("component.health")

	# Store the name of this component
	NAME: str = "health"

	def __init__(self, maxhealth: int | float) -> None:
		super().__init__()
		assert maxhealth is not None, "Can not add HealthComponent without maxhealth!"
		self.max_health = float(maxhealth)

	# tick of the last damage, None: none since the game was started or loaded
	last_damage_tick: int | None = None

	def initialize(self) -> None:
		self.health = float(self.max_health)
		self._add_listeners()

	def _add_listeners(self) -> None:
		self.add_damage_dealt_listener(self.check_if_alive)
		self.add_health_changed_listener(self.redraw_health)

	def save(self, db) -> None:
		db("INSERT INTO unit_health(owner_id, health) VALUES(?, ?)", self.instance.worldid, self.health)

	def load(self, db, worldid: int) -> None:
		self.health = db.get_health(worldid)
		self._add_listeners()
		scheduler = Scheduler()
		if self.health < self.max_health and scheduler is not None:
			# the time of the last hit is not saved: a damaged unit may have been
			# under fire, so it counts as just hit (repairs wait, see Ship)
			self.last_damage_tick = scheduler.cur_tick

	def deal_damage(self, weapon_id: int, damage: int | float) -> None:
		# TODO: retrieve modifiers from database by owner_id/weapon_id
		# Scaling factor multiplies the damage taken by the unit.
		if damage < 0:
			raise ValueError("Damage must be non-negative")
		scaling_factor = 1
		self.health -= scaling_factor * damage
		scheduler = Scheduler()
		if scheduler is not None: # None outside of a game (unit tests)
			self.last_damage_tick = scheduler.cur_tick
		# don't go below 0, nor below the floor of what can not be destroyed (the warehouse)
		self.health = max(self.health, float(getattr(type(self.instance), 'health_floor', 0.0)))
		self.log.debug(
			"dealing damage %s to %s; new health: %s",
			scaling_factor * damage,
			self.instance,
			self.health,
		)
		self.on_health_changed()
		self.on_damage_dealt()
		start_repairs = getattr(self.instance, 'start_repairs', None)
		if start_repairs is not None and self.health > 0:
			start_repairs()

	def repair(self, amount: int | float) -> None:
		"""Give back up to *amount* health (not above the maximum)."""
		self.health = min(self.max_health, self.health + amount)
		self.on_health_changed() # not damage_dealt: that shows the unit as under attack

	def check_if_alive(self, caller=None) -> None:
		if self.health <= 0:
			self.log.debug("Unit %s dies, health: %s", self.instance, self.health)
			# buildings leave rubble (BasicBuilding.shot_down), units just go
			shot_down = getattr(type(self.instance), 'shot_down', None)
			if shot_down is not None:
				shot_down(self.instance)
			else:
				self.instance.remove()

	def redraw_health(self, caller=None) -> None:
		if not self.instance:
			return
		if getattr(type(self.instance), 'is_building', False):
			# a building decides itself whether its bar shows (BasicBuilding.health_bar_shown):
			# also when not selected, e.g. as the target of an attack, while it is mended
			self.instance.draw_health()
			return
		if self.instance in self.session.selected_instances:
			if hasattr(self.instance, "draw_health"):
				self.instance.draw_health()
