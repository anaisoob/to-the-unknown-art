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
from horizons.util.loaders.actionsetloader import ActionSetLoader
from horizons.util.pathfinding import PathBlockedError
from horizons.util.pathfinding.pather import FisherShipPather, ShipPather
from horizons.util.python.weakmethodlist import WeakMethodList
from horizons.util.shapes import Annulus, Circle, Point
from horizons.world.healthbar import unit_health_bar_y
from horizons.world.traderoute import TradeRoute
from horizons.world.units.collectors import FisherShipCollector
from horizons.world.units.unit import Unit
from horizons.world.units.unitexeptions import MoveNotPossible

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
# A ship that does not fight (flees_when_attacked) flees when a ball hits it or falls
# near it (horizons/world/units/weapon.py), from the nearest hostile warship within
# FLEE_SIGHT tiles: to a warehouse of its owner that lies away from the attacker, else
# FLEE_DISTANCE tiles further straight away from it. Every FLEE_CHECK seconds it looks again;
# FLEE_CALM seconds after the last shot, if no hostile warship is nearer than FLEE_SAFE
# or chases it, or with no hostile warship within FLEE_SIGHT at all, it takes up what it
# was doing (its trade route, a move order, an AI mission), but only once no hostile
# warship lies within FLEE_SAFE of where that leads (its home warehouse under attack: it
# waits where it is). Being faster than a warship,
# a trading ship gets away from a chase. A flight is saved: after loading, the ship
# flees on, and takes up its way afterwards (table ship_flight).
FLEE_SIGHT = 25
FLEE_DISTANCE = 25
FLEE_CHECK = 2
FLEE_CALM = 30
FLEE_SAFE = 25 # tiles: calm again only with no hostile warship nearer, or chasing it
FLEE_WAREHOUSE_RANGE = 40
# ship_flight.resume: what the ship takes up after its flight
FLIGHT_RESUME_NONE = 0
FLIGHT_RESUME_ROUTE = 1
FLIGHT_RESUME_MOVE = 2


class Ship(Unit):
	"""Class representing a ship
	@param x: int x position
	@param y: int y position
	"""
	pather_class = ShipPather
	health_bar_y = -150
	is_ship = True

	in_ship_map = True # (#1023)
	flees_when_attacked = True # warships and fishing boats do not

	def __init__(self, x, y, **kwargs):
		super().__init__(x=x, y=y, **kwargs)
		self.__init()

	def _health_bar_y(self):
		if self._action_set_id != 'as_huker0':
			return self.health_bar_y
		actions = ActionSetLoader.get_set(self._action_set_id) or {}
		paths = tuple(path for action in ('idle', 'color_idle')
		              for frames in actions.get(action, {}).values() for path in frames)
		return unit_health_bar_y(paths, self.health_bar_y)

	def save(self, db):
		super().save(db)
		if hasattr(self, 'route'):
			self.route.save(db)
		if self._flight is not None:
			resume = self._flight['resume']
			x = y = None
			if resume == 'route':
				kind = FLIGHT_RESUME_ROUTE
			elif resume is not None:
				kind = FLIGHT_RESUME_MOVE
				x, y = resume[0].x, resume[0].y
			else:
				kind = FLIGHT_RESUME_NONE
			db("INSERT INTO ship_flight(ship_id, shot_ago, resume, resume_x, resume_y) VALUES(?, ?, ?, ?, ?)",
			   self.worldid, Scheduler().cur_tick - self._flight['shot'], kind, x, y)

	def load(self, db, worldid):
		super().load(db, worldid)
		self.__init()
		health = self.get_component(HealthComponent)
		if health is not None and health.health < health.max_health:
			self.start_repairs()
		self._load_flight(db, worldid) # before the route, which waits for the flight to end

		# if ship did not have route configured, do not add attribute
		if TradeRoute.has_route(db, worldid):
			self.create_route()
			self.route.load(db)

	def __init(self):
		# register ship in world
		self.session.world.ships.append(self)
		self._repairing = False
		# while fleeing: {'resume': 'route', (target, callbacks, blocked) or None, 'shot': tick}
		self._flight = None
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
		tile = self.session.world.get_tile(self.position)
		straight = getattr(self.__class__, 'velocity', None)
		if straight and not (tile is not None and self.id in tile.velocity):
			# ticks per straight tile from the yaml file; the diagonal is sqrt(2) as long
			straight, diagonal = int(straight), int(round(straight * 17 / 12))
		else:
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

	# fleeing, see FLEE_SIGHT

	def _load_flight(self, db, worldid):
		rows = db("SELECT shot_ago, resume, resume_x, resume_y FROM ship_flight WHERE ship_id = ?", worldid)
		if not rows:
			return
		shot_ago, kind, x, y = rows[0]
		resume = None
		if kind == FLIGHT_RESUME_ROUTE:
			resume = 'route'
		elif kind == FLIGHT_RESUME_MOVE:
			# the callbacks of that move are not saved; who gave the order (an AI mission)
			# adds them again while the game is loaded, see add_move_callback
			resume = (Point(x, y), WeakMethodList(), WeakMethodList())
		# the path of the flight itself was loaded with the unit (MovingObject.load)
		self._flight = {'resume': resume, 'shot': Scheduler().cur_tick - shot_ago, 'loading': True}
		Scheduler().add_new_object(self._flight_check, self, run_in=GAME_SPEED.TICKS_PER_SECOND * FLEE_CHECK)

	def _loading_resume(self):
		"""The move to take up after a flight, while the game is loaded: who gave the
		order adds its callbacks again then, and they belong to that move."""
		if self._flight is not None and self._flight.get('loading') and isinstance(self._flight['resume'], tuple):
			return self._flight['resume']
		return None

	def add_move_callback(self, callback):
		resume = self._loading_resume()
		if resume is not None:
			resume[1].append(callback)
			return
		super().add_move_callback(callback)

	def add_blocked_callback(self, blocked_callback):
		resume = self._loading_resume()
		if resume is not None:
			resume[2].append(blocked_callback)
			return
		super().add_blocked_callback(blocked_callback)

	def _hostile_warships(self, radius):
		world = self.session.world
		return [ship for ship in world.get_ships(self.position, radius)
		        if ship.owner is not None and ship.owner is not self.owner
		        and getattr(ship, '_max_range', 0) > 0
		        and world.diplomacy.are_enemies(ship.owner, self.owner)]

	def _attacker(self):
		warships = self._hostile_warships(FLEE_SIGHT)
		if not warships:
			return None
		return min(warships, key=lambda ship: (ship.position.distance(self.position), ship.worldid))

	def under_fire(self):
		"""A ball hit this ship or fell near it."""
		if not self.flees_when_attacked or self.owner is None or self not in self.session.world.ships:
			return
		if self._flight is not None:
			self._flight['shot'] = Scheduler().cur_tick
			if not self.is_moving():
				self._flee()
			return
		if self._attacker() is None:
			return
		resume = None
		route = getattr(self, 'route', None)
		if route is not None and route.enabled:
			# the route goes on from where it was: to the warehouse it was sailing to, or
			# back to the one it was loading at (its waiting and retries stop meanwhile)
			resume = 'route'
			Scheduler().rem_all_classinst_calls(route)
		elif self.is_moving():
			resume = (self.get_move_target(), self.move_callbacks, self.blocked_callbacks)
		self._flight = {'resume': resume, 'shot': Scheduler().cur_tick}
		self._flee()
		Scheduler().add_new_object(self._flight_check, self, run_in=GAME_SPEED.TICKS_PER_SECOND * FLEE_CHECK)

	def _flee(self):
		attacker = self._attacker()
		if attacker is None:
			return
		here, there = self.position, attacker.position
		for warehouse in sorted(self.session.world.get_warehouses(here, FLEE_WAREHOUSE_RANGE, self.owner),
		                        key=lambda w: (w.position.distance(here), w.worldid)):
			if warehouse.position.distance(there) > here.distance(there) + 3: # not towards the attacker
				try:
					self._flee_move(Circle(warehouse.position.center, self.radius))
					return
				except MoveNotPossible:
					pass
		dx, dy = here.x - there.x, here.y - there.y
		length = (dx * dx + dy * dy) ** 0.5 or 1
		away = Point(int(round(here.x + dx / length * FLEE_DISTANCE)), int(round(here.y + dy / length * FLEE_DISTANCE)))
		for destination in (Circle(away, 3), Annulus(there, FLEE_DISTANCE - 2, FLEE_DISTANCE + 2)):
			try:
				self._flee_move(destination)
				return
			except MoveNotPossible:
				pass

	def _flee_move(self, destination):
		self._flight['fleeing'] = True # Ship.move: this move does not end the flight
		try:
			self.move(destination)
		finally:
			self._flight['fleeing'] = False

	def _flight_check(self):
		if self._flight is None or self not in self.session.world.ships:
			return
		self._flight['loading'] = False
		calm = Scheduler().cur_tick - self._flight['shot'] > GAME_SPEED.TICKS_PER_SECOND * FLEE_CALM
		chased = any(ship.position.distance(self.position) <= FLEE_SAFE
		             or getattr(ship, 'get_attack_target', lambda: None)() is self
		             for ship in self._hostile_warships(FLEE_SIGHT))
		if ((calm and not chased) or self._attacker() is None) and self._way_back_is_safe():
			self._end_flight(resume=True)
			return
		if not self.is_moving():
			self._flee() # the attacker followed it
		Scheduler().add_new_object(self._flight_check, self, run_in=GAME_SPEED.TICKS_PER_SECOND * FLEE_CHECK)

	def _way_back_is_safe(self):
		"""No hostile warship waits where the ship would sail after its flight."""
		resume = self._flight['resume']
		if resume == 'route':
			route = getattr(self, 'route', None)
			destination = route.get_next_destination(advance_waypoint=False) if route is not None else None
			if destination is None:
				return True
			target = destination['warehouse'].position.center
		elif isinstance(resume, tuple):
			target = resume[0]
			target = getattr(target, 'center', target)
		else:
			return True
		world = self.session.world
		return not any(ship.owner is not None and ship.owner is not self.owner
		               and getattr(ship, '_max_range', 0) > 0
		               and world.diplomacy.are_enemies(ship.owner, self.owner)
		               for ship in world.get_ships(target, FLEE_SAFE))

	def _end_flight(self, resume):
		flight, self._flight = self._flight, None
		Scheduler().rem_call(self, self._flight_check)
		if not resume or flight is None or flight['resume'] is None:
			return
		if flight['resume'] == 'route':
			route = getattr(self, 'route', None)
			if route is not None and route.enabled:
				route.move_to_next_route_warehouse(advance_waypoint=False)
			return
		target, callbacks, blocked = flight['resume']
		try:
			self.move(target)
		except MoveNotPossible:
			blocked.execute()
			return
		self.move_callbacks = callbacks
		self.blocked_callbacks = blocked

	# the owner hears of an attack on a ship at most once per ATTACK_MESSAGE_INTERVAL seconds
	ATTACK_MESSAGE_INTERVAL = 60

	def _on_damage(self, caller=None):
		super()._on_damage(caller)
		if self._instance is not None: # not sunk by this hit
			self._tell_owner_attacked()

	def _tell_owner_attacked(self):
		"""A message with an alarm bell for the local player: his ship is under attack.
		A click on it looks at where the ship was hit."""
		if self.owner is None or not self.owner.is_local_player:
			return
		now = Scheduler().cur_tick
		last = getattr(self, '_last_attack_message', None)
		if last is not None and now - last < GAME_SPEED.TICKS_PER_SECOND * self.ATTACK_MESSAGE_INTERVAL:
			return
		self._last_attack_message = now
		self.session.ingame_gui.message_widget.add(
			string_id='SHIP_ATTACKED', point=self.position,
			message_dict={'name': self.get_component(ShipNameComponent).name})
		effects = getattr(self.session, 'combat_effects', None)
		if effects is not None:
			effects.alarm()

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
		self._end_flight(resume=False) # the player knows better
		# Disable trade route, direct commands overwrite automated ones.
		if hasattr(self, 'route'):
			self.route.disable()
		if self.get_component(CommandableComponent).go(x, y) is None:
			self._update_buoy()

	def move(self, *args, **kwargs):
		if self._flight is not None and not self._flight.get('fleeing'):
			# a new order (an AI mission, the trade route changed): it knows better than
			# the way the ship was on before it fled
			self._end_flight(resume=False)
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
	flees_when_attacked = False # a collector: its job would not go on
	"""Represents a fisher ship."""
	pather_class = FisherShipPather
	health_bar_y = -50
	# in the ship map like every ship, so that ships do not sail through fishing boats
	# (left out since #1023 against deadlocks: see ShipPather.patience)

	def _update_buoy(self):
		pass # no buoy for the fisher
