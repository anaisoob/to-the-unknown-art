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


"""The pirate hunts lone trading ships away from the ports (PirateCombatManager)."""

import os
from unittest import mock

from horizons.ai.aiplayer.combat.combatmanager import PirateCombatManager as Hunt
from horizons.ai.pirate import Pirate
from horizons.command.unit import CreateUnit
from horizons.component.healthcomponent import HealthComponent
from horizons.component.stancecomponent import NoneStance
from horizons.constants import GAME_SPEED, UNITS
from horizons.scheduler import Scheduler
from horizons.util.color import Color
from horizons.util.shapes import Point
from tests.game import game_test, saveload, settle


def pirate_at(s, x, y):
	"""The pirate, with his ship at (x, y). The test map: an island at 20..40, 20..40.
	The ships there were (the first ship of the player, somewhere) are gone."""
	for ship in list(s.world.ships):
		ship.remove()
	with mock.patch.object(s.world, 'get_random_possible_ship_position', return_value=Point(x, y)):
		pirate = Pirate(s, 99998, "Pirate", Color())
	s.world.pirate = pirate
	pirate.combat_manager.PEACE_SECONDS = 0 # the tests begin at the start of a game
	ship, = pirate.ships
	return pirate, ship


@game_test()
def test_the_pirate_is_at_war_with_everybody(s, p):
	pirate, _ship = pirate_at(s, 0, 0)
	assert s.world.diplomacy.are_enemies(pirate, p)


@game_test()
def test_the_pirate_chases_a_lone_trading_ship(s, p):
	pirate, ship = pirate_at(s, -5, 5)
	huker = CreateUnit(p.worldid, UNITS.PLAYER_SHIP, -5, 15)(issuer=p)
	assert pirate.combat_manager.decide(ship) == (Hunt.CHASE, huker)
	for _ in range(40):
		s.run(seconds=1)
		if huker._flight is not None:
			break
	assert ship.get_attack_target() is huker
	assert huker._flight is not None, 'the huker flees when shot at'


@game_test()
def test_the_pirate_leaves_everybody_alone_at_the_start(s, p):
	pirate, ship = pirate_at(s, -5, 5)
	huker = CreateUnit(p.worldid, UNITS.PLAYER_SHIP, -5, 15)(issuer=p)
	hunt = pirate.combat_manager
	hunt.PEACE_SECONDS = Hunt.PEACE_SECONDS
	assert hunt.in_peace_time()
	assert hunt.decide(ship) == (Hunt.FREE, None)
	with mock.patch.object(hunt, '_now', return_value=Hunt.PEACE_SECONDS * GAME_SPEED.TICKS_PER_SECOND):
		assert hunt.decide(ship) == (Hunt.CHASE, huker)


@game_test()
def test_a_pirate_ship_appears_away_from_the_players(s, p):
	pirate, _ship = pirate_at(s, -5, 5)
	CreateUnit(p.worldid, UNITS.PLAYER_SHIP, -5, 15)(issuer=p)
	near, far = Point(-5, 10), Point(45, 45)
	with mock.patch.object(s.world, 'get_random_possible_ship_position', side_effect=[near, far]):
		assert pirate.get_spawn_position() == far
	# a map without such a spot: the farthest spot it tried
	with mock.patch.object(s.world, 'get_random_possible_ship_position', side_effect=[near, Point(-5, -5)] * 25):
		assert pirate.get_spawn_position() == Point(-5, -5)


@game_test()
def test_ships_near_a_warehouse_are_safe(s, p):
	settle(s) # a warehouse at (30, 20)
	pirate, ship = pirate_at(s, 30, -5)
	huker = CreateUnit(p.worldid, UNITS.PLAYER_SHIP, 30, 8)(issuer=p)
	assert pirate.combat_manager.in_safe_zone(huker.position)
	assert pirate.combat_manager.decide(ship) == (Hunt.FREE, None)
	# a chase that gets there ends
	pirate.combat_manager._chases[ship] = (huker, Scheduler().cur_tick)
	assert pirate.combat_manager.decide(ship) == (Hunt.FREE, None)
	assert huker in pirate.combat_manager._spared


@game_test()
def test_the_pirate_does_not_attack_a_guarded_ship(s, p):
	pirate, ship = pirate_at(s, -5, 5)
	CreateUnit(p.worldid, UNITS.PLAYER_SHIP, -5, 15)(issuer=p)
	frigate = CreateUnit(p.worldid, UNITS.FRIGATE, 0, 20)(issuer=p)
	frigate.stance = NoneStance
	assert pirate.combat_manager.decide(ship) == (Hunt.FREE, None)


@game_test()
def test_the_pirate_gives_up_a_long_chase(s, p):
	pirate, ship = pirate_at(s, -5, 5)
	huker = CreateUnit(p.worldid, UNITS.PLAYER_SHIP, -5, 15)(issuer=p)
	hunt = pirate.combat_manager
	long_ago = Scheduler().cur_tick - (Hunt.CHASE_SECONDS + 1) * GAME_SPEED.TICKS_PER_SECOND
	hunt._chases[ship] = (huker, long_ago)
	assert hunt.decide(ship) == (Hunt.FREE, None)
	# and spares that ship for a while
	assert huker in hunt._spared
	assert hunt.decide(ship) == (Hunt.FREE, None)
	hunt._spared[huker] = Scheduler().cur_tick # SPARE_SECONDS later
	assert hunt.decide(ship) == (Hunt.CHASE, huker)


@game_test()
def test_the_pirate_answers_an_attack_or_flees(s, p):
	pirate, ship = pirate_at(s, -5, 5)
	pirate.combat_manager.PEACE_SECONDS = Hunt.PEACE_SECONDS
	frigate = CreateUnit(p.worldid, UNITS.FRIGATE, -5, 15)(issuer=p)
	frigate.stance = NoneStance
	frigate.attack(ship)
	assert pirate.combat_manager.decide(ship) == (Hunt.FIGHT, frigate)
	health = ship.get_component(HealthComponent)
	health.health = health.max_health * (Hunt.FIGHT_HEALTH - 0.1)
	assert pirate.combat_manager.decide(ship) == (Hunt.FLEE, None)
	# and while he mends, he hunts nobody
	frigate.stop_attack()
	health.health = health.max_health * (Hunt.START_HEALTH - 0.1)
	CreateUnit(p.worldid, UNITS.PLAYER_SHIP, -5, -5)(issuer=p)
	frigate.remove()
	assert pirate.combat_manager.decide(ship) == (Hunt.FREE, None)


def test_an_old_savegame_is_at_war_with_the_pirate():
	"""Before, the pirate was at peace with everybody until attacked."""
	import sqlite3

	from horizons.util.savegameupgrader import SavegameUpgrader
	fixture = os.path.join(os.path.dirname(__file__), '..', 'gui', 'ingame', 'fixtures', 'plain.sqlite')
	upgrader = SavegameUpgrader(fixture)
	path = upgrader.get_path()
	try:
		db = sqlite3.connect(path)
		players = [rowid for (rowid,) in db.execute('SELECT rowid FROM player WHERE is_pirate = 0 AND is_trader = 0')]
		enemies = set(db.execute('SELECT player1, player2 FROM diplomacy_enemies'))
		assert players
		for player in players:
			assert (min(player, 99998), max(player, 99998)) in enemies
		assert db.execute('SELECT * FROM ship_flight').fetchall() == []
		db.close()
	finally:
		upgrader.close()


@game_test()
def test_pirate_grace_remaining_time_survives_save_load(s, p):
	pirate, _ship = pirate_at(s, -5, 5)
	hunt = pirate.combat_manager
	hunt.PEACE_SECONDS = Hunt.PEACE_SECONDS
	# Save partway through grace without simulating unrelated AI decisions.
	hunt._peace_until = hunt._now() + 37 * GAME_SPEED.TICKS_PER_SECOND
	loaded = saveload(s)
	try:
		hunt = loaded.world.pirate.combat_manager
		assert hunt.in_peace_time()
		assert hunt._peace_until - hunt._now() == 37 * GAME_SPEED.TICKS_PER_SECOND
		with mock.patch.object(hunt, '_now', return_value=hunt._peace_until):
			assert not hunt.in_peace_time()
		# Saving an expired grace must not restart it on the next load.
		hunt._peace_until = hunt._now()
		loaded = saveload(loaded)
		assert not loaded.world.pirate.combat_manager.in_peace_time()
	finally:
		loaded.end()


@game_test()
def test_legacy_pirate_save_does_not_grant_another_grace(s, p):
	import sqlite3
	import tempfile

	from tests.game import load_session

	pirate, _ship = pirate_at(s, -5, 5)
	pirate.combat_manager.PEACE_SECONDS = Hunt.PEACE_SECONDS
	with tempfile.TemporaryDirectory() as directory:
		path = os.path.join(directory, 'legacy.sqlite')
		assert s.save(savegamename=path)
		with sqlite3.connect(path) as db:
			db.execute("DELETE FROM metadata WHERE name LIKE 'pirate_peace_remaining_%'")
		s.end(keep_map=True)
		loaded = load_session(path)
		try:
			assert not loaded.world.pirate.combat_manager.in_peace_time()
		finally:
			loaded.end()
