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

import os
import tempfile

from horizons.command.unit import CreateRoute, CreateUnit
from horizons.component.storagecomponent import StorageComponent
from horizons.constants import GROUND, RES, UNITS
from horizons.scheduler import Scheduler
from horizons.util.dbreader import DbReader
from horizons.util.shapes import Point, Rect
from horizons.util.worldobject import WorldObject
from tests.game import game_test, new_session, new_settlement, saveload


def _create_two_island_map():
	"""Two 20x20 islands at (20, 20) and (60, 20), separated by open water."""
	tiles = []
	for island_id, left in enumerate((20, 60)):
		for x, y in Rect.init_from_topleft_and_size(0, 0, 20, 20).tuple_iter():
			ground = GROUND.DEFAULT_LAND if (0 < x < 20) and (0 < y < 20) else GROUND.SHALLOW_WATER
			tiles.append([island_id, left + x, 20 + y] + list(ground))

	fd, map_file = tempfile.mkstemp()
	os.close(fd)
	db = DbReader(map_file)
	with open('content/map-template.sql') as map_template:
		db.execute_script(map_template.read())
	db('BEGIN')
	db.execute_many("INSERT INTO ground VALUES(?, ?, ?, ?, ?, ?)", tiles)
	db('COMMIT')
	db.close()
	return map_file


def _run_until(s, condition, max_seconds):
	for _ in range(max_seconds):
		if condition():
			return True
		s.run(seconds=1)
	return condition()


@game_test(mapgen=_create_two_island_map)
def test_traderoute_basic(s, p):
	"""
	Check if traderoutes do anything.

	One settlement has food, the other one boards; a ship's trade route exchanges
	them in both directions until the warehouses are full.
	"""
	has_food, _ = new_settlement(s, Point(30, 20))
	has_wood, _ = new_settlement(s, Point(70, 20))

	food_inv = has_food.get_component(StorageComponent).inventory
	wood_inv = has_wood.get_component(StorageComponent).inventory
	# new_settlement unloads the start resources, start from a clean slate
	for inv in (food_inv, wood_inv):
		for res in (RES.FOOD, RES.BOARDS):
			inv.alter(res, -inv[res])
	stock = 30  # the warehouse holds 30 of each resource in this test setup
	assert food_inv.alter(RES.FOOD, stock) == 0
	assert wood_inv.alter(RES.BOARDS, stock) == 0

	ship = CreateUnit(p.worldid, UNITS.PLAYER_SHIP, 50, 15)(p)
	ship_inv = ship.get_component(StorageComponent).inventory
	CreateRoute(ship)(p)
	route = ship.route
	route.append(has_food.warehouse.worldid)
	route.append(has_wood.warehouse.worldid)
	route.add_to_resource_list(0, RES.FOOD, stock)     # load food
	route.add_to_resource_list(0, RES.BOARDS, -stock)  # unload boards
	route.add_to_resource_list(1, RES.BOARDS, stock)
	route.add_to_resource_list(1, RES.FOOD, -stock)
	assert route.can_enable()
	route.enable()

	def swapped():
		return food_inv[RES.BOARDS] == stock and wood_inv[RES.FOOD] == stock

	assert _run_until(s, swapped, 1200), "the route did not exchange food and boards"
	assert food_inv[RES.FOOD] == wood_inv[RES.BOARDS] == 0
	assert ship_inv[RES.FOOD] == ship_inv[RES.BOARDS] == 0

	# the route keeps running: new food is picked up again
	food_inv.alter(RES.FOOD, 10)
	wood_inv.alter(RES.FOOD, -10)
	assert _run_until(s, swapped, 1200), "the route stopped after the first round trip"
	assert route.enabled


def _route_between_two_settlements(s, p):
	first, _ = new_settlement(s, Point(30, 20))
	second, _ = new_settlement(s, Point(70, 20))
	ship = CreateUnit(p.worldid, UNITS.PLAYER_SHIP, 50, 15)(p)
	CreateRoute(ship)(p)
	route = ship.route
	route.append(first.warehouse.worldid)
	route.append(second.warehouse.worldid)
	return first, second, ship, route


@game_test(mapgen=_create_two_island_map)
def test_ship_with_more_than_the_route_asks_for_gives_nothing_away(s, p):
	"""Loading when the ship already carries more than the target: nothing moves
	(a negative amount used to put goods into the warehouse without taking them
	from the ship)."""
	first, _, ship, route = _route_between_two_settlements(s, p)
	ship_inv = ship.get_component(StorageComponent).inventory
	warehouse_inv = first.get_component(StorageComponent).inventory
	ship_inv.alter(RES.FOOD, 20 - ship_inv[RES.FOOD])
	warehouse_inv.alter(RES.FOOD, 25 - warehouse_inv[RES.FOOD])
	route.add_to_resource_list(0, RES.FOOD, 10)
	route.current_waypoint = 0

	route._transfer_resources(first, {RES.FOOD: 10})
	assert ship_inv[RES.FOOD] == 20
	assert warehouse_inv[RES.FOOD] == 25


@game_test(mapgen=_create_two_island_map, manual_session=True)
def test_route_waiting_at_a_warehouse_goes_on_after_loading():
	"""Saved while waiting for goods: after loading the route is enabled and tries
	the transfer again once (not once per resource)."""
	s, p = new_session(mapgen=_create_two_island_map)
	first, second, ship, route = _route_between_two_settlements(s, p)
	route.add_to_resource_list(0, RES.FOOD, 10)
	route.add_to_resource_list(0, RES.BOARDS, 10)
	route.enabled = True
	route.current_waypoint = 0
	route.current_transfer = {RES.FOOD: 10, RES.BOARDS: 10}

	ship_id = ship.worldid
	s = saveload(s)
	route = WorldObject.get_object_by_id(ship_id).route
	assert route.enabled
	assert route.current_transfer == {RES.FOOD: 10, RES.BOARDS: 10}
	assert len(Scheduler().get_classinst_calls(route, route.on_route_warehouse_reached)) == 1
	s.end()
