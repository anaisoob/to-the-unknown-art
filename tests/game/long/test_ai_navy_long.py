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

"""How the AI players build up their navy, in long games of 2 AI players.

Run with --long-tests -s to see a table of the fleets every few minutes."""

import os
from functools import partial

import pytest

from horizons.command.diplomacy import AddEnemyPair
from horizons.command.unit import CreateUnit
from horizons.component.storagecomponent import StorageComponent
from horizons.constants import BUILDINGS, RES, UNITS
from horizons.util.color import Color
from horizons.util.random_map import generate_map_from_seed
from horizons.util.shapes import Point
from horizons.world.player import Player
from horizons.world.units.fightingship import FightingShip
from horizons.world.units.pirateship import PirateShip
from tests.game import game_test

MINUTES = int(os.environ.get('UH_NAVY_MINUTES', 60))
SAMPLE_MINUTES = 5


def navy_census(session):
	"""{player name: (tier, residences, frigates, wanted, threat, cannons in stock, boat builders, cannon foundries)}"""
	census = {}
	for player in session.world.players:
		if not hasattr(player, 'navy_planner'):
			continue
		frigates = sum(1 for ship in session.world.ships
		               if ship.owner is player and isinstance(ship, FightingShip)
		               and not isinstance(ship, PirateShip))
		residences = cannons = 0
		for settlement in player.settlements:
			residences += len(settlement.buildings_by_id.get(BUILDINGS.RESIDENTIAL, []))
			cannons += settlement.get_component(StorageComponent).inventory[RES.CANNON]
		planner = player.navy_planner
		census[player.name] = (player.settler_level, residences, frigates, planner.wanted,
		                       round(planner.threat(), 2), cannons,
		                       player.count_buildings(BUILDINGS.BOAT_BUILDER),
		                       player.count_buildings(BUILDINGS.CANNON_FOUNDRY))
	return census


@pytest.mark.long
@pytest.mark.parametrize("seed", [1, 2, 3])
def test_ai_builds_a_navy(seed):
	@game_test(mapgen=partial(generate_map_from_seed, seed), human_player=False, ai_players=2,
	           timeout=4 * 60 * 60)
	def test(session, _):
		print(f'\nseed {seed}: minute, then per AI (tier, residences, frigates, wanted, threat, cannons, boat builders, foundries)')
		for minute in range(SAMPLE_MINUTES, MINUTES + 1, SAMPLE_MINUTES):
			session.run(seconds=SAMPLE_MINUTES * 60)
			print(f'{minute:4d}', navy_census(session), flush=True)
		assert session.world.settlements

	test()


def _raid(session, victim, frigates=3):
	"""A raider at war with *victim*: *frigates* warships at sea near its biggest settlement."""
	raider = Player(session, 10000000, 'Raider', Color.get(7))
	raider.initialize(None)
	session.world.players.append(raider)
	AddEnemyPair(raider, victim).execute(session)
	settlement = max(victim.settlements, key=lambda s: len(s.buildings_by_id.get(BUILDINGS.RESIDENTIAL, [])))
	home = settlement.warehouse.position.center
	sea = [(x, y) for (x, y) in session.world.water
	       if session.world.water_body.get((x, y)) == session.world.sea_number
	       and 10 <= home.distance(Point(x, y)) <= 14 and (x, y) not in session.world.ship_map]
	sea.sort()
	ships = [CreateUnit(raider.worldid, UNITS.FRIGATE, *sea[i * len(sea) // frigates])(issuer=raider)
	         for i in range(frigates)]
	return raider, ships


@pytest.mark.long
@pytest.mark.parametrize("seed", [2, 3])
def test_ai_answers_a_raid(seed):
	"""Three hostile frigates appear at the biggest settlement of the AI player with the
	most advanced settlers, and attack what they find there."""
	@game_test(mapgen=partial(generate_map_from_seed, seed), human_player=False, ai_players=2,
	           timeout=4 * 60 * 60)
	def test(session, _):
		session.run(seconds=100 * 60)
		victim = max((p for p in session.world.players if hasattr(p, 'navy_planner')),
		             key=lambda p: (p.settler_level, p.count_buildings(BUILDINGS.CANNON_FOUNDRY)))
		before = navy_census(session)[victim.name]
		raider, ships = _raid(session, victim)
		print(f'\nseed {seed}: raid on {victim.name} at minute 100, before: {before}')
		print('minute, victim (tier, residences, frigates, wanted, threat, cannons, boat builders, foundries), '
		      'raiders left, alarmed')
		for second in range(30, 25 * 60 + 1, 30):
			for ship in ships:
				if ship in session.world.ships and not ship.is_attacking():
					targets = [s for s in session.world.get_ships(ship.position, 25) if s.owner is victim]
					if targets:
						ship.attack(min(targets, key=lambda s: s.position.distance(ship.position)))
			session.run(seconds=30)
			if second % 120 == 0 or second <= 180:
				left = sum(1 for ship in ships if ship in session.world.ships)
				print(f'{100 + second / 60:6.1f}', navy_census(session)[victim.name], left,
				      victim.navy_planner.alarmed, flush=True)
		assert victim.navy_planner.wanted >= before[3]

	test()
