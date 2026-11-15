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

"""Ships that do not fight flee when they are shot at, and then take up their way again."""

from unittest import mock

from horizons.command.diplomacy import AddEnemyPair, AddNeutralPair
from horizons.command.unit import Attack, CreateUnit
from horizons.component.healthcomponent import HealthComponent
from horizons.component.stancecomponent import NoneStance
from horizons.constants import UNITS
from horizons.scheduler import Scheduler
from horizons.util.color import Color
from horizons.util.shapes import Point
from horizons.util.worldobject import WorldObject
from horizons.world.player import Player
from horizons.world.units import ship as ship_module
from tests.game import game_test, new_session, saveload


def two_players(s):
	worldid = 10000000
	p0 = Player(s, worldid, "p1", Color.get(1))
	p1 = Player(s, worldid + 1, "p2", Color.get(2))
	for player in (p0, p1):
		player.initialize(None)
		s.world.players.append(player)
	AddEnemyPair(p0, p1).execute(s)
	return p0, p1


def hit(ship):
	health = ship.get_component(HealthComponent)
	return health.health < health.max_health


@game_test()
def test_a_trading_ship_is_faster_than_a_warship(s, p):
	p0, p1 = two_players(s)
	frigate = CreateUnit(p0.worldid, UNITS.FRIGATE, -8, 45)(issuer=p0)
	huker = CreateUnit(p1.worldid, UNITS.PLAYER_SHIP, -8, 30)(issuer=p1)
	assert huker.get_unit_velocity()[0] < frigate.get_unit_velocity()[0]


@game_test()
def test_a_trading_ship_shot_at_flees_and_then_stays(s, p):
	"""The open water west of the island of the test map (20..40, 20..40); the map
	ends at -10, so the flight is short."""
	p0, p1 = two_players(s)
	frigate = CreateUnit(p0.worldid, UNITS.FRIGATE, -8, 45)(issuer=p0)
	huker = CreateUnit(p1.worldid, UNITS.PLAYER_SHIP, -8, 32)(issuer=p1)
	Attack(frigate, huker)(issuer=p0)
	for _ in range(60):
		s.run(seconds=1)
		if huker._flight is not None:
			break
	assert huker._flight is not None, 'the huker did not notice the shots'
	assert hit(huker)
	distance = huker.position.distance(frigate.position)
	s.run(seconds=8)
	assert huker.position.distance(frigate.position) > distance + 3 # it is faster
	# still chased: it keeps fleeing, even after FLEE_CALM seconds without a hit
	frigate.stance = NoneStance
	s.run(seconds=ship_module.FLEE_CALM)
	assert huker._flight is not None
	# the frigate gives up and sails off: calm again, and as it was idle before, it stays
	frigate.stop_attack()
	frigate.move(Point(45, 45))
	s.run(seconds=ship_module.FLEE_CALM + 2 * ship_module.FLEE_CHECK)
	assert huker._flight is None
	s.run(seconds=10)
	assert not huker.is_moving()
	assert huker in s.world.ships


@game_test()
def test_a_fleeing_ship_takes_up_its_way_again(s, p):
	p0, p1 = two_players(s)
	frigate = CreateUnit(p0.worldid, UNITS.FRIGATE, -8, 45)(issuer=p0)
	huker = CreateUnit(p1.worldid, UNITS.PLAYER_SHIP, -8, 30)(issuer=p1)
	arrived = []
	destination = Point(-8, 0)
	huker.move(destination, callback=lambda: arrived.append(True))
	s.run(seconds=1)
	huker.under_fire() # a ball fell near it
	assert huker._flight is not None
	AddNeutralPair(p0, p1).execute(s) # peace: no hostile warship near any more
	s.run(seconds=2 * ship_module.FLEE_CHECK)
	assert huker._flight is None
	assert huker.get_move_target() == destination
	s.run(seconds=60)
	assert arrived, 'the callback of the move it had been on was not called'


@game_test()
def test_a_move_order_ends_the_flight(s, p):
	p0, p1 = two_players(s)
	frigate = CreateUnit(p0.worldid, UNITS.FRIGATE, -8, 45)(issuer=p0)
	frigate.stance = NoneStance # it would attack the huker
	huker = CreateUnit(p1.worldid, UNITS.PLAYER_SHIP, -8, 30)(issuer=p1)
	huker.under_fire()
	assert huker._flight is not None
	huker.go(0, 0)
	assert huker._flight is None
	s.run(seconds=60)
	assert huker.position.distance(Point(0, 0)) <= 1


@game_test()
def test_warships_do_not_flee(s, p):
	p0, p1 = two_players(s)
	CreateUnit(p0.worldid, UNITS.FRIGATE, -8, 45)(issuer=p0)
	frigate = CreateUnit(p1.worldid, UNITS.FRIGATE, -8, 32)(issuer=p1)
	frigate.under_fire()
	assert frigate._flight is None
	# and without a hostile warship near, a trading ship does not either
	huker = CreateUnit(p1.worldid, UNITS.PLAYER_SHIP, -8, 0)(issuer=p1)
	huker.under_fire()
	assert huker._flight is None


@game_test()
def test_a_fleeing_ship_takes_up_its_trade_route_again(s, p):
	p0, p1 = two_players(s)
	frigate = CreateUnit(p0.worldid, UNITS.FRIGATE, -8, 45)(issuer=p0)
	frigate.stance = NoneStance
	huker = CreateUnit(p1.worldid, UNITS.PLAYER_SHIP, -8, 30)(issuer=p1)
	huker.route = mock.Mock(enabled=True)
	huker.route.get_next_destination.return_value = {'warehouse': mock.Mock(position=Point(-8, 0))}
	huker.under_fire()
	assert huker._flight['resume'] == 'route'
	AddNeutralPair(p0, p1).execute(s)
	s.run(seconds=2 * ship_module.FLEE_CHECK)
	assert huker._flight is None
	huker.route.move_to_next_route_warehouse.assert_called_once_with(advance_waypoint=False)


@game_test()
def test_a_fleeing_ship_waits_while_its_warehouse_is_attacked(s, p):
	"""Shot at near its warehouse: it does not sail back while the warship lies there."""
	p0, p1 = two_players(s)
	frigate = CreateUnit(p0.worldid, UNITS.FRIGATE, -8, 45)(issuer=p0)
	frigate.stance = NoneStance
	huker = CreateUnit(p1.worldid, UNITS.PLAYER_SHIP, -8, 25)(issuer=p1)
	huker.route = mock.Mock(enabled=True)
	huker.route.get_next_destination.return_value = {'warehouse': mock.Mock(position=Point(-8, 40))}
	huker.under_fire()
	assert huker._flight is not None
	s.run(seconds=ship_module.FLEE_CALM + 2 * ship_module.FLEE_CHECK)
	assert huker.position.distance(frigate.position) > ship_module.FLEE_SAFE
	assert huker._flight is not None, 'it sailed back to the warship'
	huker.route.move_to_next_route_warehouse.assert_not_called()
	frigate.move(Point(45, 0)) # the warship sails off
	s.run(seconds=30)
	assert huker._flight is None
	huker.route.move_to_next_route_warehouse.assert_called_once_with(advance_waypoint=False)


@game_test()
def test_a_new_order_ends_the_flight(s, p):
	"""An AI mission or a changed trade route moves the ship: it does not go back to
	the old way after the flight."""
	p0, p1 = two_players(s)
	frigate = CreateUnit(p0.worldid, UNITS.FRIGATE, -8, 45)(issuer=p0)
	frigate.stance = NoneStance
	huker = CreateUnit(p1.worldid, UNITS.PLAYER_SHIP, -8, 30)(issuer=p1)
	huker.move(Point(-8, 0))
	huker.under_fire()
	assert huker._flight is not None
	huker.move(Point(0, 0))
	assert huker._flight is None
	assert huker.get_move_target() == Point(0, 0)


@game_test(manual_session=True)
def test_a_flight_is_saved():
	session, human = new_session()
	enemy = Player(session, 10000000, "enemy", Color.get(2))
	enemy.initialize(None)
	session.world.players.append(enemy)
	AddEnemyPair(enemy, human).execute(session)
	frigate = CreateUnit(enemy.worldid, UNITS.FRIGATE, -8, 45)(issuer=enemy)
	frigate.stance = NoneStance
	huker = CreateUnit(human.worldid, UNITS.PLAYER_SHIP, -8, 30)(issuer=human)
	destination = Point(-8, 0)
	huker.move(destination)
	session.run(seconds=1)
	huker.under_fire()
	flee_target = huker.get_move_target()
	session.run(seconds=1)
	worldid, shot_ago = huker.worldid, Scheduler().cur_tick - huker._flight['shot']

	session = saveload(session)
	huker = WorldObject.get_object_by_id(worldid)
	assert huker._flight is not None
	assert huker._flight['resume'][0] == destination
	assert Scheduler().cur_tick - huker._flight['shot'] == shot_ago
	assert huker.get_move_target() == flee_target # it flees on
	arrived, blocked = [], []
	# an AI mission, loading
	huker.add_move_callback(lambda: arrived.append(True))
	huker.add_blocked_callback(lambda: blocked.append(True))
	session.run(seconds=1)

	enemy = WorldObject.get_object_by_id(enemy.worldid)
	human = huker.owner
	AddNeutralPair(enemy, human).execute(session)
	session.run(seconds=2 * ship_module.FLEE_CHECK)
	assert huker._flight is None
	assert huker.get_move_target() == destination
	huker.blocked_callbacks.execute() # what the ship does when that way is blocked
	assert blocked, 'the blocked callback added while loading belongs to the move after the flight'
	session.run(seconds=60)
	assert arrived, 'the callback added while loading belongs to the move after the flight'
	session.end()
