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

"""What an AI player's NavyPlanner sees and when it is alarmed."""

from unittest import mock

from horizons.ai.aiplayer.navyplanner import NavyPlanner
from horizons.ai.aiplayer.personality.default import DefaultPersonality
from horizons.command.diplomacy import AddEnemyPair
from horizons.command.unit import CreateUnit
from horizons.component.healthcomponent import HealthComponent
from horizons.component.stancecomponent import NoneStance
from horizons.constants import UNITS, WEAPONS
from horizons.util.color import Color
from horizons.util.shapes import Point
from horizons.world.player import Player
from tests.game import game_test


class AIOwner(Player):
	"""What the NavyPlanner needs of an AIPlayer."""

	@property
	def ships(self):
		return [ship for ship in self.session.world.ships if ship.owner is self]

	def remove_unit(self, unit):
		self.navy_planner.ship_removed(unit)


def setup(s):
	"""An AI-like owner with a huker at sea, and an enemy."""
	ai = AIOwner(s, 10000000, "ai", Color.get(1))
	enemy = Player(s, 10000001, "enemy", Color.get(2))
	for player in (ai, enemy):
		player.initialize(None)
		s.world.players.append(player)
	AddEnemyPair(ai, enemy).execute(s)
	huker = CreateUnit(ai.worldid, UNITS.PLAYER_SHIP, -8, 30)(issuer=ai)
	ai.personality_manager = mock.Mock(get=lambda name: DefaultPersonality.NavyPlanner)
	ai.settlement_managers = []
	ai.unit_builder = mock.Mock(num_combat_ships_being_built=0)
	ai._enabled = False # no ticks of its own; the test calls update()
	ai.navy_planner = NavyPlanner(ai)
	return ai, enemy, huker, ai.navy_planner


def frigate(s, owner, x, y):
	ship = CreateUnit(owner.worldid, UNITS.FRIGATE, x, y)(issuer=owner)
	ship.stance = NoneStance
	s.run(ticks=5) # its components start before it can be removed
	return ship


@game_test()
def test_a_fleet_seen_once_is_forgotten_ship_by_ship(s, p):
	"""Three frigates seen, then only one stays near: after forget_minutes it counts one."""
	ai, enemy, huker, planner = setup(s)
	frigates = [frigate(s, enemy, -8, 40 + 2 * i) for i in range(3)]
	planner.update()
	assert planner.threat() == 3
	for ship in frigates[1:]:
		ship.remove()
	minutes = DefaultPersonality.NavyPlanner.forget_minutes
	for _ in range(minutes + 2):
		s.run(seconds=60)
		planner.update()
	assert planner.threat() == 1


@game_test()
def test_a_sunk_warship_no_longer_counts(s, p):
	ai, enemy, huker, planner = setup(s)
	frigates = [frigate(s, enemy, -8, 40 + 2 * i) for i in range(2)]
	planner.update()
	assert planner.threat() == 2
	frigates[0].remove()
	planner.update()
	assert planner.threat() == 1


@game_test()
def test_a_ship_sunk_between_two_looks_alarms(s, p):
	ai, enemy, huker, planner = setup(s)
	frigate(s, enemy, -8, 40)
	planner.update()
	assert not planner.alarmed
	huker.get_component(HealthComponent).deal_damage(WEAPONS.CANNON, 10000) # sunk at once
	assert huker not in ai.ships
	planner.update()
	assert planner.alarmed


@game_test()
def test_a_ship_that_sailed_off_and_sank_alarms(s, p):
	"""Seen far from any warship, then it sails 30 tiles and sinks next to one."""
	ai, enemy, huker, planner = setup(s)
	planner.update()
	frigate(s, enemy, 40, 0)
	huker.teleport((38, 0))
	s.run(seconds=1)
	assert huker.position.distance(Point(38, 0)) <= 1
	huker.get_component(HealthComponent).deal_damage(WEAPONS.CANNON, 10000)
	planner.update()
	assert planner.alarmed
