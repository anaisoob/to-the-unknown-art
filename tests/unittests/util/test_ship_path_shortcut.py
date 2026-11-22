# SPDX-License-Identifier: GPL-2.0-or-later
import random
from types import SimpleNamespace
from unittest.mock import Mock

from horizons.util.pathfinding.pather import FisherShipPather, ShipPather
from horizons.util.pathfinding.pathfinding import FindPath
from horizons.util.shapes import Circle, Point


def setup_pather(nodes):
	unit = Mock(position=Point(0, 0))
	session = SimpleNamespace(world=SimpleNamespace(water=nodes, ship_map={}))
	return ShipPather(unit, session=session), unit


def test_clear_open_sea_does_not_build_an_astar_frontier(monkeypatch):
	nodes = {(x, y): 1.0 for x in range(80) for y in range(80)}
	pather, _unit = setup_pather(nodes)
	expected = FindPath()(Point(0, 0), Point(79, 51), nodes, diagonal=True, make_target_walkable=False)
	def forbidden(*args, **kwargs):
		raise AssertionError('open water should not require A*')
	monkeypatch.setattr(FindPath, '__call__', forbidden)
	assert pather._find_water_path(Point(0, 0), Point(79, 51), set()) == expected


def test_coast_and_other_ships_use_a_normal_detour():
	nodes = {(x, y): 1.0 for x in range(12) for y in range(12)}
	del nodes[(5, 5)]
	pather, _unit = setup_pather(nodes)
	blocked = {(4, 5), (6, 5)}
	assert pather._find_water_path(Point(0, 0), Point(11, 11), blocked) == FindPath()(
		Point(0, 0), Point(11, 11), nodes, blocked, diagonal=True, make_target_walkable=False)


def test_occupied_destination_is_not_made_reachable():
	nodes = {(x, 0): 1.0 for x in range(12)}
	pather, _unit = setup_pather(nodes)
	assert pather._find_water_path(Point(0, 0), Point(11, 0), {(11, 0)}) is None


def test_area_destinations_keep_the_original_search():
	nodes = {(x, y): 1.0 for x in range(12) for y in range(12)}
	pather, _unit = setup_pather(nodes)
	target = Circle(Point(10, 10), 2)
	assert pather._find_water_path(Point(0, 0), target, set()) == FindPath()(
		Point(0, 0), target, nodes, diagonal=True, make_target_walkable=False)


def test_shortcut_and_astar_choose_identical_routes_on_obstructed_seas():
	rng = random.Random(91)
	for _ in range(500):
		nodes = {(x, y): 1.0 for x in range(9) for y in range(9) if rng.random() > .1}
		start, end = Point(rng.randrange(9), rng.randrange(9)), Point(rng.randrange(9), rng.randrange(9))
		blocked = {(rng.randrange(9), rng.randrange(9)) for _ in range(3)}
		pather, _unit = setup_pather(nodes)
		assert pather._find_water_path(start, end, blocked) == FindPath()(
			start, end, nodes, blocked, diagonal=True, make_target_walkable=False)


def test_fishing_boats_keep_the_weighted_route_around_slow_beach_edges():
	water = {(x, y): 1.0 for x in range(12) for y in range(3) if (x, y) != (5, 1)}
	shallows = dict(water)
	shallows[(5, 1)] = 100.0
	unit = Mock(position=Point(0, 1))
	session = SimpleNamespace(world=SimpleNamespace(water=water, water_and_coastline=shallows, ship_map={}))
	pather = FisherShipPather(unit, session=session)
	path = pather._find_water_path(Point(0, 1), Point(11, 1), set())
	assert (5, 1) not in path
	assert path == FindPath()(Point(0, 1), Point(11, 1), shallows,
	                          diagonal=True, make_target_walkable=False)
