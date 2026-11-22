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

from horizons.util.shapes import Point

"""
This file contains only the pathfinding algorithm. It is implemented in a callable class
called FindPath. You should never ever use this class directly, just through the Pather
interface.
"""


class FindPath:
	""" Finds best path from source to destination via a*-algo
	"best path" means path with shortest travel time, which
	is not necessarily the shortest path (cause roads have different speeds)
	"""
	log = logging.getLogger("world.pathfinding")

	def __call__(self, source, destination, path_nodes, blocked_coords=None,
		        diagonal=False, make_target_walkable=True):
		"""
		@param source: Rect, Point or BasicBuilding
		@param destination: Rect, Point or BasicBuilding
		@param path_nodes: dict { (x, y) = speed_on_coords }  or list [(x, y), ..]
		@param blocked_coords: temporarily blocked coords (e.g. by a unit) as list or dict of tuples
		@param diagonal: whether the unit is able to move diagonally
		@param make_target_walkable: whether we force the tiles of the target to be walkable,
		       even if they actually aren't (used e.g. when walking to a building)
		@return: list of coords as tuples that are part of the best path
		         (from first coord after source to first coord in destination)
						 or None if no path is found
		"""
		# assure correct call
		# commented out checks since BasicBuilding can't be imported here
		#assert isinstance(source, (Rect, Point, BasicBuilding))
		#assert isinstance(destination, (Rect, Point, BasicBuilding))
		blocked_coords = blocked_coords or []
		assert isinstance(path_nodes, (dict, list, set))
		assert isinstance(blocked_coords, (dict, list, set))

		# save args
		self.source = source
		self.destination = destination
		self.path_nodes = path_nodes
		self.blocked_coords = blocked_coords
		self.diagonal = diagonal
		self.make_target_walkable = make_target_walkable

		#self.log.debug('searching path from %s to %s. blocked: %s',
		#							 source, destination, blocked_coords)

		# prepare args
		if not self.setup():
			return None

		# execute algorithm on the args
		path = self.execute()
		self.log.debug('found path: %s', path)
		return path

	def setup(self):
		"""Sets up variables for execution of algorithm
		@return: bool, whether setup was successful"""
		# support for building
		if hasattr(self.source, 'position'):
			self.source = self.source.position
		if hasattr(self.destination, 'position'):
			self.destination = self.destination.position

		if isinstance(self.path_nodes, (list, set)):
			self.path_nodes = dict.fromkeys(self.path_nodes, 1.0)

		# check if target is blocked
		target_is_blocked = True
		for coord in self.destination.tuple_iter():
			if coord not in self.blocked_coords:
				target_is_blocked = False
		if target_is_blocked:
			#self.log.debug("FindPath: target is blocked")
			return False

		# check if target is walkable
		if not self.make_target_walkable:
			target_is_walkable = False
			for coord in self.destination:
				if coord.to_tuple() in self.path_nodes:
					target_is_walkable = True
					break
			if not target_is_walkable:
				#self.log.debug("FindPath: target is not walkable")
				return False

		return True

	def execute(self):
		"""A*: preserve heap tie-breaking and costs, without per-node generators.

		Open nodes store (parent, distance, estimate); closed nodes only need their
		parent for reconstruction. Check the goal before expanding its neighbours.
		"""
		from heapq import heappop, heappush

		destination = self.destination
		distance = destination.get_distance_function((0, 0))
		point_target = (type(destination) is Point and type(destination.x) is int
		                and type(destination.y) is int)
		if point_target:
			target_x, target_y = destination.x, destination.y
		source_coords = self.source.get_coordinates()
		source_set = set(source_coords)
		path_nodes = self.path_nodes
		blocked = self.blocked_coords
		targets = set(destination.get_coordinates())
		if not self.make_target_walkable:
			targets = {coords for coords in targets if coords in path_nodes}
		if not targets:
			return None
		pending = {coords: (None, 0, distance(destination, coords)) for coords in source_coords}
		closed = {}
		heap = []
		for coords, data in pending.items():
			heappush(heap, (data[2], coords))
		while pending:
			rating, current = heappop(heap)
			data = pending.get(current)
			if data is None or data[2] != rating:
				continue
			if current in targets:
				path = [current]
				previous = data[0]
				while previous is not None:
					path.append(previous)
					previous = closed[previous]
				path.reverse()
				return path
			closed[current] = data[0]
			del pending[current]
			x, y = current
			if self.diagonal:
				left, right, top, bottom = x - 1, x + 1, y - 1, y + 1
				neighbours = ((left, top), (left, y), (left, bottom), (x, top),
				              (x, bottom), (right, top), (right, y), (right, bottom))
			else:
				neighbours = ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))
			cost = data[1] + path_nodes.get(current, 0)
			for neighbour in neighbours:
				if neighbour in closed or neighbour in blocked:
					continue
				if neighbour not in path_nodes and neighbour not in source_set and neighbour not in targets:
					continue
				old = pending.get(neighbour)
				if old is None:
					if point_target:
						dx, dy = target_x - neighbour[0], target_y - neighbour[1]
						estimate = (dx * dx + dy * dy) ** 0.5 + cost
					else:
						estimate = distance(destination, neighbour) + cost
				elif old[1] > cost:
					# Keep the original arithmetic order, including rounding of ties.
					estimate = cost + (old[2] - old[1])
				else:
					continue
				pending[neighbour] = (current, cost, estimate)
				heappush(heap, (estimate, neighbour))
		return None
