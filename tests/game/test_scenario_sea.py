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

"""Scenario conditions used by the sea tutorial: ships of a type, trade routes,
pirate ships sunk."""

import os
import tempfile
from unittest import mock

from horizons.command.unit import CreateUnit
from horizons.component.healthcomponent import HealthComponent
from horizons.component.storagecomponent import StorageComponent
from horizons.constants import GROUND, RES, UNITS
from horizons.scenario.actions import ACTIONS
from horizons.scenario.conditions import CONDITIONS
from horizons.scenario.scenarioeventhandler import ScenarioEventHandler
from horizons.util.dbreader import DbReader
from horizons.util.shapes import Point, Rect
from tests.game import game_test
from tests.game.utils import new_settlement


def check(session, name, *args):
	return CONDITIONS.get(name)(session, *args)


def two_islands_map():
	"""Two 20x20 islands at (20, 20) and (60, 20)."""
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


@game_test()
def test_ships_of_type(s, p):
	assert not check(s, 'player_ships_of_type_gt', UNITS.FRIGATE, 0)
	CreateUnit(p.worldid, UNITS.HUKER_SHIP, 5, 5)(p)
	assert not check(s, 'player_ships_of_type_gt', UNITS.FRIGATE, 0)
	assert check(s, 'player_ships_of_type_gt', UNITS.HUKER_SHIP, 0)
	CreateUnit(p.worldid, UNITS.FRIGATE, 8, 5)(p)
	assert check(s, 'player_ships_of_type_gt', UNITS.FRIGATE, 0)
	assert not check(s, 'player_ships_of_type_gt', UNITS.FRIGATE, 1)


@game_test(mapgen=two_islands_map)
def test_trade_route(s, p):
	first, _ = new_settlement(s, Point(30, 20))
	second, _ = new_settlement(s, Point(70, 20))
	ship = CreateUnit(p.worldid, UNITS.HUKER_SHIP, 50, 10)(p)
	assert not check(s, 'player_trade_routes_gt', 0)

	ship.create_route()
	ship.route.append(first.warehouse.worldid)
	assert not check(s, 'player_trade_routes_gt', 0)  # one stop, not enabled
	ship.route.append(second.warehouse.worldid)
	assert not check(s, 'player_trade_routes_gt', 0)  # not enabled yet
	assert ship.route.enable()
	assert check(s, 'player_trade_routes_gt', 0)
	ship.route.disable()
	assert not check(s, 'player_trade_routes_gt', 0)


@game_test()
def test_pirate_ships_sunk(s, p):
	pirate_owner = p  # stands in for the pirate, the test session has none
	old_pirate = getattr(s.world, 'pirate', None)
	s.world.pirate = pirate_owner
	try:
		assert not check(s, 'pirate_ships_sunk_gt', 0)

		# a ship that leaves the game without a fight does not count
		calm = CreateUnit(pirate_owner.worldid, UNITS.PIRATE_SHIP, 5, 5)(pirate_owner)
		calm.remove()
		assert not check(s, 'pirate_ships_sunk_gt', 0)

		sunk = CreateUnit(pirate_owner.worldid, UNITS.PIRATE_SHIP, 8, 5)(pirate_owner)
		health = sunk.get_component(HealthComponent)
		health.deal_damage(None, health.max_health)  # goes under right away
		assert check(s, 'pirate_ships_sunk_gt', 0)
		assert not check(s, 'pirate_ships_sunk_gt', 1)
	finally:
		s.world.pirate = old_pirate


SEA_TUTORIAL = 'content/scenarios/tutorial_at_sea_en.yaml'


@game_test(mapgen=two_islands_map)
def test_sea_tutorial_goes_through_all_tasks(s, p):
	"""The real scenario file, played through its tasks. Only the boat builder's road
	and the pirate are stand-ins; settlements, ships and the trade route are real."""
	won = []
	boat_builder_connected = []
	with mock.patch.dict(CONDITIONS.registry, {'buildings_connected_to_warehouse_gt': lambda session, *a: bool(boat_builder_connected)}), \
	     mock.patch.dict(ACTIONS.registry, {'win': lambda session: won.append(True)}):
		handler = ScenarioEventHandler(s, SEA_TUTORIAL)
	s.scenario_eventhandler = handler
	handler.start()
	progress = lambda: handler._scenario_variables.get('tutorial_progress')

	def advance(expected):
		s.run(seconds=2 * ScenarioEventHandler.CHECK_CONDITIONS_INTERVAL)
		assert progress() == expected

	advance(10)
	first, _ = new_settlement(s, Point(30, 20))
	advance(20)
	assert first.get_component(StorageComponent).inventory[RES.TEXTILE] == 20
	assert p.settler_level == 1  # the Pioneers' buildings are open
	# the test session gives the player a ship and new_settlement another one; a real
	# game starts with one
	own_ships = [ship for ship in s.world.ships if ship.owner is p]
	for extra in own_ships[1:]:
		extra.remove()
	assert sum(1 for ship in s.world.ships if ship.owner is p) == 1
	boat_builder_connected.append(True)
	advance(30)
	CreateUnit(p.worldid, UNITS.HUKER_SHIP, 50, 10)(p)
	advance(40)
	second, _ = new_settlement(s, Point(70, 20))
	advance(50)
	assert second.get_component(StorageComponent).inventory[RES.TEXTILE] == 0  # supplies only once
	ship = CreateUnit(p.worldid, UNITS.HUKER_SHIP, 50, 12)(p)
	ship.create_route()
	ship.route.append(first.warehouse.worldid)
	ship.route.append(second.warehouse.worldid)
	assert ship.route.enable()
	advance(60)
	CreateUnit(p.worldid, UNITS.FRIGATE, 50, 14)(p)
	advance(70)
	old_pirate = getattr(s.world, 'pirate', None)
	s.world.pirate = p
	try:
		pirate_ship = CreateUnit(p.worldid, UNITS.PIRATE_SHIP, 50, 16)(p)
		s.run(ticks=1)  # a ship is not sunk in the tick it is built
		health = pirate_ship.get_component(HealthComponent)
		health.deal_damage(None, health.max_health)
	finally:
		s.world.pirate = old_pirate
	advance(80)
	assert won
	handler.end()


def test_sea_tutorial_logbook_items_are_text():
	"""Every logbook item is a string or a [Widget, ...] list; a stray colon in a
	plain YAML line turns it into a dict that the logbook can't show."""
	import yaml
	with open(SEA_TUTORIAL) as f:
		data = yaml.safe_load(f)
	for entry in data['logbook-data']:
		for item in entry:
			assert isinstance(item, (str, list)), item
