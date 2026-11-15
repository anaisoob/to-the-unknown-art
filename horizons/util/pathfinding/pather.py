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
import weakref

from horizons.constants import GAME_SPEED
from horizons.scheduler import Scheduler
from horizons.util.pathfinding import PathBlockedError
from horizons.util.pathfinding.pathfinding import FindPath
from horizons.util.shapes import Point

"""
In this file, you will find an interface to the pathfinding algorithm.
We just call this interface Pather. It is used by unit to hide implementation details
of the pathfinding algorithm.
"""


class AbstractPather:
	"""Abstract Interface for pathfinding for use by Unit.
	Use only subclasses!"""
	log = logging.getLogger("world.pathfinding")

	def __init__(self, unit, move_diagonal, session, make_target_walkable=True):
		"""
		@param unit: instance of unit, to which the pather belongs
		@param move_diagonal: whether the unit may walk diagonally
		@param make_target_walkable: whether we should assume, that we can walk on
		                             the tiles that make up the target
		"""
		self.session = session
		self.move_diagonal = move_diagonal
		self.make_target_walkable = make_target_walkable

		self._unit = weakref.ref(unit)

		self.destination_in_building = False
		self.source_in_building = False

		self.path = None # type: list[tuple[int, int]]
		self.cur = None # type: int

	@property
	def unit(self):
		return self._unit()

	def _get_path_nodes(self):
		"""Returns nodes, where unit can walk on.
		Return value type must be supported by FindPath"""
		raise NotImplementedError

	def _get_blocked_coords(self):
		"""Returns blocked coordinates
		Return value type must be supported by FindPath"""
		return []

	def _check_for_obstacles(self, point):
		"""Check if the path is unexpectedly blocked by e.g. a unit
		@param point: tuple: (x, y)
		@return: bool, True if path is blocked"""
		return (point in self._get_blocked_coords())

	def _find_path(self, source, destination):
		"""Path from source to destination around the blocked coordinates, None if none."""
		return FindPath()(source, destination, self._get_path_nodes(),
		                  self._get_blocked_coords(), self.move_diagonal,
		                  self.make_target_walkable)

	def _get_position(self):
		"""Returns current position considering movement status and being in a building"""
		source = self.unit.position
		if self.unit.is_moving() and self.path:
			# we are moving, use next step as source
			source = Point(*self.path[self.cur])
		else:
			# check if we are in a building
			building = self.session.world.get_building(self.unit.position)
			if building is not None:
				source = building
		return source

	def calc_path(self, destination, destination_in_building=False, check_only=False,
	              source=None):
		"""Calculates a path to destination
		@param destination: a destination supported by pathfinding
		@param destination_in_building: bool, whether destination is in a building.
		                                this makes the unit "enter the building"
		@param check_only: if True the path isn't saved
		@param source: use this as source of movement instead of self.unit.position
		@return: True iff movement is possible or the path if check_only==True"""
		# calculate our source
		if source is None:
			source = self._get_position()

		path = self._find_path(source, destination)

		if path is None:
			return False

		if not check_only:
			# prepare movement
			self.move_on_path(path, source, destination_in_building)
		else:
			return path

		return True

	def move_on_path(self, path, source=None, destination_in_building=False):
		"""Start moving on a precalculated path.
		@param path: return value of FindPath()()
		"""
		if source is None:
			source = self._get_position()
		self.path = path
		if self.unit.is_moving():
			self.cur = 0
			self.unit.show() # make sure unit is displayed
		else:
			self.cur = -1
		self.source_in_building = hasattr(source, 'is_building') and source.is_building
		self.destination_in_building = destination_in_building

	def get_next_step(self):
		"""Returns the next step in the current movement
		@return: Point"""
		if self.cur is None:
			return None

		self.cur += 1
		if not self.path or self.cur == len(self.path):
			# movement finished
			self.cur = None
			self.path = None
			return None

		if self._check_for_obstacles(self.path[self.cur]):
			# path is suddenly blocked, find another path
			self.cur -= 1 # reset, since move is not possible
			# try to calculate another path
			if not self.calc_path(Point(*self.path[-1]), self.destination_in_building):
				self.log.info("tile suddenly %s %s blocked for %s %s",
				               self.path[self.cur][0], self.path[self.cur][1], self.unit, self.unit.worldid)
				# no other path can be found. since the problem cannot be fixed here,
				# we raise an exception
				raise PathBlockedError

		# check if we have to change visibility because of entering or leaving a building
		if self.destination_in_building and self.cur == len(self.path) - 1:
			self.destination_in_building = False
			self.unit.hide()
		elif self.source_in_building and self.cur == 2:
			self.source_in_building = False
			self.unit.show()

		return Point(*self.path[self.cur])

	def get_move_source(self):
		"""Returns the source Point of the current movement.
		@return: Point or None if no path has been calculated"""
		return None if not self.path else Point(*self.path[0])

	def get_move_target(self):
		"""Returns the point where the path leads
		@return: Point or None if no path has been calculated"""
		return None if not self.path else Point(*self.path[-1])

	def end_move(self):
		"""Pretends that the path is finished in order to make the unit stop"""
		del self.path[self.cur + 1:]

	def save(self, db, unitid):
		# just save each step of the path
		# current position is calculated on loading through unit position
		if self.path:
			for step in range(len(self.path)):
				db("INSERT INTO unit_path(`unit`, `index`, `x`, `y`) VALUES(?, ?, ?, ?)",
				    unitid, step, self.path[step][0], self.path[step][1])

	def load(self, db, worldid):
		"""
		@return: Bool, whether a path was loaded
		"""
		path_steps = db.get_unit_path(worldid)
		if path_steps is None:
			return False
		else:
			self.path = path_steps
			cur_position = self.unit.position.to_tuple()
			if cur_position in self.path:
				self.cur = self.path.index(cur_position)
			else:
				self.cur = -1
			return True


class ShipPather(AbstractPather):
	"""Pather for ships (units that move on water tiles)"""
	def __init__(self, unit, *args, **kwargs):
		super().__init__(unit, move_diagonal=True, make_target_walkable=False,
		                                 *args, **kwargs)

	def _get_path_nodes(self):
		return self.session.world.water

	# Tiles kept free between this ship and others. A ship is registered on one or two
	# tiles (where it is and where it moves to), but its picture covers about three, so
	# without this gap ships sail through each other, e.g. when crossing diagonally.
	clearance = 1

	def _other_ships_coords(self):
		"""Tiles taken by other ships (this ship is in the ship map as well)."""
		return {coords for coords, ship in self.session.world.ship_map.items()
		        if ship() is not self.unit}

	def _get_blocked_coords(self):
		return self._other_ships_coords()

	def _crowded_coords(self):
		"""Tiles within the clearance of another ship."""
		taken = self._other_ships_coords()
		reach = range(-self.clearance, self.clearance + 1)
		return {(x + dx, y + dy) for (x, y) in taken for dx in reach for dy in reach}

	def _find_water_path(self, source, destination, blocked):
		"""Open sea needs no A* frontier: its uniform-cost greedy route is the
		same diagonal-first route A* selects. Any obstruction uses normal A*.
		"""
		nodes = self._get_path_nodes()
		start = getattr(source, 'position', source)
		target = getattr(destination, 'position', destination)
		# Fishing boats also use slow beach-edge tiles: they must use weighted A*.
		if (nodes is self.session.world.water and self.move_diagonal
		    and type(start) is Point and type(target) is Point):
			x, y = start.to_tuple()
			tx, ty = target.to_tuple()
			if all(type(value) is int for value in (x, y, tx, ty)):
				path = []
				while (x, y) in nodes and (x, y) not in blocked:
					path.append((x, y))
					if x == tx and y == ty:
						return path
					x += (tx > x) - (tx < x)
					y += (ty > y) - (ty < y)
		return FindPath()(source, destination, nodes, blocked,
		                  self.move_diagonal, self.make_target_walkable)

	def _find_path(self, source, destination):
		"""Prefer a path that keeps clear of other ships. Where there is none (a narrow
		channel, a crowded harbour, a destination next to another ship), only the tiles
		of other ships are avoided, as before, so that no ship gets stuck."""
		if self.clearance:
			crowded = self._crowded_coords()
			start = getattr(source, 'position', source)
			for x, y in start.tuple_iter():
				if (x, y) in crowded:
					# lying next to another ship: the first step away is allowed
					crowded.difference_update((x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1))
			# a destination next to another ship can still be reached on such a path
			target = getattr(destination, 'position', destination)
			crowded.difference_update(target.tuple_iter())
			crowded |= self._other_ships_coords()
			path = self._find_water_path(source, destination, crowded)
			if path is not None:
				self._clear_path = path
				return path
		path = self._find_water_path(source, destination, self._get_blocked_coords())
		if path is None and not self.unit.is_moving():
			# e.g. a ship lies in the only way out of a bay: set out through it anyway;
			# there, the ship waits for it to move away (see patience), then passes.
			# A destination taken by another ship stays out of reach (the caller may
			# then try the tiles around it).
			target = getattr(destination, 'position', destination)
			taken = self._other_ships_coords().intersection(target.tuple_iter())
			path = self._find_water_path(source, destination, taken)
		return path

	def move_on_path(self, path, source=None, destination_in_building=False):
		# also called with paths from elsewhere (and calc_path may only check a path)
		self._keeps_clearance = path is getattr(self, '_clear_path', None)
		self._clear_path = None
		super().move_on_path(path, source, destination_in_building)

	# A ship that finds the same next tile taken for this many seconds of game time (and
	# no way around) sails through: two ships meeting in a channel one tile wide would
	# else wait for each other for ever.
	patience = 6
	_blocked_since = (None, None) # (the tile, the tick it was first found taken)

	def _check_for_obstacles(self, point):
		"""The next step is blocked by another ship, or would come too close to one while
		the path was meant to keep clear; then a new path is searched (see
		AbstractPather.get_next_step). Only entering the gap around a ship counts: a ship
		already next to another one (leaving it, or on a path that could not keep clear)
		is only stopped by ships in the way, else every step would search again."""
		if point in self._get_blocked_coords():
			now = Scheduler().cur_tick
			tile, since = self._blocked_since
			if tile != tuple(point):
				self._blocked_since = (tuple(point), now)
			elif now - since >= self.patience * GAME_SPEED.TICKS_PER_SECOND:
				self._blocked_since = (None, None)
				return False
			return True
		self._blocked_since = (None, None)
		if not (self.clearance and getattr(self, '_keeps_clearance', False)) or self.cur < 1:
			return False
		if self.cur == len(self.path) - 1:
			return False # the destination may lie next to another ship, see _find_path
		crowded = self._crowded_coords()
		return point in crowded and tuple(self.path[self.cur - 1]) not in crowded


class FisherShipPather(ShipPather):
	"""Can also drive through shallow water"""
	# The small fishing boats do not sail through other ships, but keep no gap to them:
	# they work in the shallows near the coast, where there is little room. (They were
	# not blocked at all against deadlocks, #1023: ShipPather.patience handles those.)
	clearance = 0

	def _get_path_nodes(self):
		return self.session.world.water_and_coastline


class BuildingCollectorPather(AbstractPather):
	"""Pather for collectors, that move freely (without depending on roads)
	within the radius of their home building such as farm animals."""
	def __init__(self, unit, *args, **kwargs):
		super().__init__(unit, move_diagonal=True, *args, **kwargs)

	def _get_path_nodes(self):
		from horizons.component.collectingcomponent import CollectingComponent
		return self.unit.home_building.get_component(CollectingComponent).path_nodes.nodes


class RoadPather(AbstractPather):
	"""Pather for collectors, that depend on roads (e.g. the one used for the warehouse)"""
	def __init__(self, unit, *args, **kwargs):
		super().__init__(unit, move_diagonal=False, *args, **kwargs)
		self.island = self.session.world.get_island(unit.position)

	def _get_path_nodes(self):
		return self.island.path_nodes.road_nodes


	ROAD_CACHE_SIZE = 256

	def _find_path(self, source, destination):
		# Road collectors ignore units. A subclass with transient blockers must
		# bypass the static cache, including cached failures.
		if self._get_blocked_coords():
			return super()._find_path(source, destination)
		source_shape = getattr(source, 'position', source)
		target_shape = getattr(destination, 'position', destination)
		key = (type(source_shape), tuple(source_shape.tuple_iter()),
		       type(target_shape), tuple(target_shape.tuple_iter()),
		       self.move_diagonal, self.make_target_walkable)
		nodes = self.island.path_nodes
		cache = nodes.road_paths
		if key in cache:
			nodes.road_cache_hits += 1
			cache.move_to_end(key)
			path = cache[key]
			if path is None:
				return None
			# Even a reused path must still belong to the current road graph.
			if all(c in nodes.road_nodes or c in key[1] or c in key[3] for c in path):
				return list(path)
			del cache[key]
		nodes.road_cache_misses += 1
		path = super()._find_path(source, destination)
		cache[key] = None if path is None else tuple(path)
		if len(cache) > self.ROAD_CACHE_SIZE:
			cache.popitem(last=False)
		return path


class SoldierPather(AbstractPather):
	"""Pather for units, that move absolutely freely (such as soldiers)
	Their path list is maintained by IslandPathNodes"""
	def __init__(self, unit, *args, **kwargs):
		super().__init__(unit, move_diagonal=True,
		                                    make_target_walkable=False, *args, **kwargs)

	def _get_path_nodes(self):
		# island might change (e.g. when transported via ship), so reload every time
		island = self.session.world.get_island(self.unit.position)
		return island.path_nodes.nodes

	def _get_blocked_coords(self):
		return self.session.world.ground_unit_map

	def _check_for_obstacles(self, point):
		# retrieve island, island of soldier may change at any time
		island = self.session.world.get_island(self.unit.position)
		path_blocked = not island.path_nodes.is_walkable(self.path[self.cur])
		if path_blocked:
			# update list in island, so that new path calculations consider this obstacle
			island.path_nodes.reset_tile_walkability(point)
			self.log.debug("tile %s %s blocked for %s %s on island", point[0], point[1],
			                self.unit, self.unit.worldid)
			return path_blocked
		else:
			# also check in super class
			return super()._check_for_obstacles(point)


class StaticPather:
	"""Misc pathing routines not depending on units.
	Does not use AbstractPather Interface"""
	@classmethod
	def get_path_on_roads(cls, island, source, destination):
		"""Returns a path that runs only on roads.
		@param island: island to search path on
		@param source, destination: Point or anything supported by FindPath
		@return: list of tuples or None in case no path is found"""
		return FindPath()(source, destination, island.path_nodes.road_nodes)
