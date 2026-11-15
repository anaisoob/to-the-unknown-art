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

import weakref

from fife import fife

import horizons.globals
from horizons.component.commandablecomponent import CommandableComponent
from horizons.component.healthcomponent import HealthComponent
from horizons.component.namedcomponent import NamedComponent, ShipNameComponent
from horizons.component.selectablecomponent import SelectableComponent
from horizons.constants import GAME_SPEED, LAYERS
from horizons.i18n import gettext as T
from horizons.messaging import ShipDestroyed
from horizons.scheduler import Scheduler
from horizons.util.pathfinding import PathBlockedError
from horizons.util.pathfinding.pather import FisherShipPather, ShipPather
from horizons.world.traderoute import TradeRoute
from horizons.world.units.collectors import FisherShipCollector
from horizons.world.units.unit import Unit

# A damaged ship sails slower: with no health left at SLOWEST_SPEED of its normal speed,
# in proportion in between.
SLOWEST_SPEED = 0.5
# Near a warehouse of its owner a damaged ship is repaired, unless it was hit in the last
# REPAIR_AFTER seconds: REPAIR_SHARE of its maximum health every REPAIR_INTERVAL seconds.
REPAIR_INTERVAL = 2
REPAIR_SHARE = 0.02
REPAIR_AFTER = 10
# Pirates have no warehouse: their ships mend themselves at sea, slower, while they do
# not fight (no target and not hit for REPAIR_AFTER seconds).
PIRATE_REPAIR_SHARE = 0.01


class Ship(Unit):
	"""Class representing a ship
	@param x: int x position
	@param y: int y position
	"""
	pather_class = ShipPather
	health_bar_y = -150
	is_ship = True

	in_ship_map = True # (#1023)

	def __init__(self, x, y, **kwargs):
		super().__init__(x=x, y=y, **kwargs)
		self.__init()

	def save(self, db):
		super().save(db)
		if hasattr(self, 'route'):
			self.route.save(db)

	def load(self, db, worldid):
		super().load(db, worldid)
		self.__init()
		health = self.get_component(HealthComponent)
		if health is not None and health.health < health.max_health:
			self.start_repairs()

		# if ship did not have route configured, do not add attribute
		if TradeRoute.has_route(db, worldid):
			self.create_route()
			self.route.load(db)

	def __init(self):
		# register ship in world
		self.session.world.ships.append(self)
		self._repairing = False
		if self.in_ship_map:
			self._claim(self.position)

	def _claim(self, point):
		"""Register the ship on a tile of the ship map, unless another ship is there:
		a ship passing through one that lies still (ShipPather.patience) must not take
		its tile, or the others would no longer see that ship."""
		ship_map = self.session.world.ship_map
		ref = ship_map.get(point.to_tuple())
		if ref is None or ref() is None or ref() is self:
			ship_map[point.to_tuple()] = weakref.ref(self)

	def _release(self, point):
		"""Remove the ship from a tile of the ship map, if it is registered there."""
		ship_map = self.session.world.ship_map
		ref = ship_map.get(point.to_tuple())
		if ref is not None and ref() in (self, None):
			del ship_map[point.to_tuple()]

	def start_repairs(self):
		"""Mend the ship every REPAIR_INTERVAL seconds until it is whole again."""
		if not self._repairing:
			self._repairing = True
			self._schedule_repair()

	def _schedule_repair(self):
		# one call at a time, each scheduling the next: a looping call that removed
		# itself (rem_call) while it ran was added again by the scheduler, and the
		# next damage started a second loop; when that ended, rem_call failed its
		# assertion and the game crashed
		Scheduler().add_new_object(self._repair_tick, self,
		                           run_in=GAME_SPEED.TICKS_PER_SECOND * REPAIR_INTERVAL)

	def _health_share(self):
		"""Health left, from 0 to 1 (1 for ships without health)."""
		if not self.has_component(HealthComponent):
			return 1.0
		health = self.get_component(HealthComponent)
		return health.health / health.max_health

	def get_unit_velocity(self):
		straight, diagonal = super().get_unit_velocity()
		share = self._health_share()
		if share >= 1:
			return straight, diagonal
		speed = SLOWEST_SPEED + (1 - SLOWEST_SPEED) * share
		return int(round(straight / speed)), int(round(diagonal / speed))

	def _repair_tick(self):
		health = self.get_component(HealthComponent)
		if health is None or health.health >= health.max_health:
			self._repairing = False
			return
		self._schedule_repair()
		self._repair_step(health)

	def _repair_step(self, health):
		hit = health.last_damage_tick
		if hit is not None and Scheduler().cur_tick - hit < GAME_SPEED.TICKS_PER_SECOND * REPAIR_AFTER:
			return # still under fire
		if self.owner is None:
			return
		if self.owner is self.session.world.pirate:
			if getattr(self, 'is_attacking', lambda: False)():
				return
			health.repair(PIRATE_REPAIR_SHARE * health.max_health)
			return
		if not self.session.world.get_warehouses(self.position, self.radius, self.owner):
			return
		health.repair(REPAIR_SHARE * health.max_health)

	def set_name(self, name):
		self.get_component(ShipNameComponent).set_name(name)

	def remove(self):
		health = self.get_component(HealthComponent)
		if health is not None and health.health <= 0:
			# destroyed: seen going under, not just vanishing
			effects = getattr(self.session, 'combat_effects', None)
			if effects is not None:
				effects.sink(self)
		self.session.world.ships.remove(self)
		self.session.view.discard_change_listener(self.draw_health)
		if self.in_ship_map:
			self._release(self.position)
			self._release(self._next_target)
			self.in_ship_map = False
		ShipDestroyed.broadcast(self)
		super().remove()

	def create_route(self):
		self.route = TradeRoute(self)

	def _move_tick(self, resume=False):
		"""Keeps track of the ship's position in the global ship_map"""

		if self.in_ship_map:
			self._release(self.position)

		try:
			super()._move_tick(resume)
		except PathBlockedError:
			# if we fail to resume movement then the ship should still be on the map
			# but the exception has to be raised again.
			if resume:
				if self.in_ship_map:
					self._claim(self.position)
				raise

		if self.in_ship_map:
			# save current and next position for ship, since it will be between them
			self._claim(self.position)
			self._claim(self._next_target)

	def _movement_finished(self):
		if self.in_ship_map:
			# if the movement somehow stops, the position sticks, and the unit isn't at next_target any more
			if self._next_target is not None:
				self._release(self._next_target)
		super()._movement_finished()

	def go(self, x, y):
		# Disable trade route, direct commands overwrite automated ones.
		if hasattr(self, 'route'):
			self.route.disable()
		if self.get_component(CommandableComponent).go(x, y) is None:
			self._update_buoy()

	def move(self, *args, **kwargs):
		super().move(*args, **kwargs)
		if self.has_component(SelectableComponent) and \
		   self.get_component(SelectableComponent).selected and \
		   self.owner.is_local_player: # handle buoy
			# if move() is called as move_callback, tmp() from above might
			# be executed after this, so draw the new buoy after move_callbacks have finished.
			Scheduler().add_new_object(self._update_buoy, self, run_in=0)

	def _update_buoy(self, remove_only=False):
		"""Draw a buoy at the move target if the ship is moving."""
		if self.owner is None or not self.owner.is_local_player:
			return
		move_target = self.get_move_target()

		ship_id = self.worldid
		session = self.session # this has to happen here,
		# cause a reference to self in a temporary function is implemented
		# as a hard reference, which causes a memory leak
		def tmp():
			session.view.renderer['GenericRenderer'].removeAll("buoy_" + str(ship_id))
		tmp() # also remove now

		if remove_only:
			return

		if move_target is not None:
			# set remove buoy callback
			self.add_move_callback(tmp)

			loc = fife.Location(self.session.view.layers[LAYERS.OBJECTS])
			loc.thisown = 0  # thisown = 0 because the genericrenderernode might delete it
			coords = fife.ModelCoordinate(move_target.x, move_target.y)
			coords.thisown = 1 # thisown = 1 because setLayerCoordinates will create a copy
			loc.setLayerCoordinates(coords)
			self.session.view.renderer['GenericRenderer'].addAnimation(
				"buoy_" + str(self.worldid), fife.RendererNode(loc),
				horizons.globals.fife.animationloader.loadResource("as_buoy0+idle+45")
			)

	def find_nearby_ships(self, radius=15):
		# TODO: Replace 15 with a distance dependent on the ship type and any
		# other conditions.
		ships = self.session.world.get_ships(self.position, radius)
		if self in ships:
			ships.remove(self)
		return ships

	def get_tradeable_warehouses(self, position=None):
		"""Returns warehouses this ship can trade with w.r.t. position, which defaults to the ships ones."""
		if position is None:
			position = self.position
		return self.session.world.get_warehouses(position, self.radius, self.owner,
		                                         include_tradeable=True)

	def get_location_based_status(self, position):
		warehouses = self.get_tradeable_warehouses(position)
		if warehouses:
			warehouse = warehouses[0] # TODO: don't ignore the other possibilities
			player_suffix = ''
			if warehouse.owner is not self.owner:
				player_suffix = f' ({warehouse.owner.name})'
			return f'{warehouse.settlement.get_component(NamedComponent).name}{player_suffix}'
		return None

	def get_status(self):
		"""Return the current status of the ship."""
		if hasattr(self, 'route') and self.route.enabled:
			return self.route.get_ship_status()
		elif self.is_moving():
			target = self.get_move_target()
			location_based_status = self.get_location_based_status(target)
			if location_based_status is not None:
				return (T('Going to {location}').format(location=location_based_status), target)
			return (T('Going to {x}, {y}').format(x=target.x, y=target.y), target)
		else:
			location_based_status = self.get_location_based_status(self.position)
			if location_based_status is not None:
				return (T('Idle at {location}').format(location=location_based_status), self.position)
			return (T('Idle at {x}, {y}').format(x=self.position.x, y=self.position.y), self.position)


class TradeShip(Ship):
	"""Represents a trade ship."""
	health_bar_y = -220

	def __init__(self, x, y, **kwargs):
		super().__init__(x, y, **kwargs)

	def _possible_names(self):
		return [T('Trader')]


class FisherShip(FisherShipCollector, Ship):
	"""Represents a fisher ship."""
	pather_class = FisherShipPather
	health_bar_y = -50
	# in the ship map like every ship, so that ships do not sail through fishing boats
	# (left out since #1023 against deadlocks: see ShipPather.patience)

	def _update_buoy(self):
		pass # no buoy for the fisher
