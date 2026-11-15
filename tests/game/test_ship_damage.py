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

"""Damaged ships sail slower and are repaired at a warehouse of their owner."""

from horizons.command.unit import CreateUnit
from horizons.component.healthcomponent import HealthComponent
from horizons.constants import UNITS, WEAPONS
from horizons.scheduler import Scheduler
from horizons.util.color import Color
from horizons.world.player import Player
from horizons.world.units import ship as ship_module
from tests.game import game_test, settle


@game_test()
def test_a_damaged_ship_is_slower(s, p):
	ship = CreateUnit(p.worldid, UNITS.PLAYER_SHIP, 5, 5)(issuer=p)
	health = ship.get_component(HealthComponent)
	full = ship.get_unit_velocity()

	health.deal_damage(WEAPONS.CANNON, health.max_health / 2)
	half = ship.get_unit_velocity()
	assert half[0] > full[0] and half[1] > full[1]

	health.deal_damage(WEAPONS.CANNON, health.health - 1)
	nearly_sunk = ship.get_unit_velocity()
	assert nearly_sunk[0] > half[0]
	# never slower than SLOWEST_SPEED
	assert nearly_sunk[0] <= round(full[0] / ship_module.SLOWEST_SPEED)


@game_test()
def test_repaired_at_own_warehouse_when_not_under_fire(s, p):
	settle(s) # warehouse at (30, 20), the sea north of it
	ship = CreateUnit(p.worldid, UNITS.PLAYER_SHIP, 30, 17)(issuer=p)
	far = CreateUnit(p.worldid, UNITS.PLAYER_SHIP, 0, 0)(issuer=p)
	health = ship.get_component(HealthComponent)
	far_health = far.get_component(HealthComponent)
	for h in (health, far_health):
		h.deal_damage(WEAPONS.CANNON, 50)

	# just hit: no repair yet
	s.run(seconds=ship_module.REPAIR_AFTER - 2)
	assert health.health == health.max_health - 50

	s.run(seconds=10)
	assert health.health > health.max_health - 50
	assert far_health.health == far_health.max_health - 50 # no warehouse near

	s.run(seconds=120)
	assert health.health == health.max_health
	assert not ship._repairing # the repair loop ends with the repairs


@game_test()
def test_a_ship_repaired_twice(s, p):
	"""Hit, repaired, hit again and repaired again: once ended the repairs left a
	second repair loop behind, and the game crashed in Scheduler.rem_call."""
	settle(s)
	ship = CreateUnit(p.worldid, UNITS.PLAYER_SHIP, 30, 17)(issuer=p)
	health = ship.get_component(HealthComponent)
	for _ in range(3):
		health.deal_damage(WEAPONS.CANNON, 50)
		s.run(seconds=180)
		assert health.health == health.max_health
		assert not ship._repairing
	assert not Scheduler().get_classinst_calls(ship, ship._repair_tick)


@game_test()
def test_pirate_ships_mend_at_sea_when_not_fighting(s, p):
	# game tests run without the pirate AI (it would sail the ship around): a player
	# standing in for it
	pirate = Player(s, 10000000, 'pirate', Color.get(3))
	pirate.initialize(None)
	s.world.players.append(pirate)
	s.world.pirate = pirate
	ship = CreateUnit(pirate.worldid, UNITS.PIRATE_SHIP, 5, 5)(issuer=pirate)
	health = ship.get_component(HealthComponent)
	health.deal_damage(WEAPONS.CANNON, 100)
	s.run(seconds=ship_module.REPAIR_AFTER - 2)
	assert health.health == health.max_health - 100
	s.run(seconds=20)
	assert health.max_health - 100 < health.health < health.max_health


def test_repairs_do_not_count_as_damage():
	"""Repairs update the health displays, but do not show the unit as under attack
	(the floating health bar pops up on damage)."""
	from unittest import mock
	health = HealthComponent(100)
	health.health = 50
	damage, changed = mock.Mock(), mock.Mock()
	health.add_damage_dealt_listener(damage)
	health.add_health_changed_listener(changed)
	health.repair(10)
	assert health.health == 60
	damage.assert_not_called()
	changed.assert_called_once()


@game_test(manual_session=True)
def test_after_loading_a_damaged_ship_waits_before_repairs():
	"""The time of the last hit is not saved: after loading, a damaged ship counts as
	just hit, so it is not mended at once (it may have been under fire)."""
	from horizons.util.worldobject import WorldObject
	from tests.game import new_session, saveload

	session, player = new_session()
	settle(session) # warehouse at (30, 20)
	ship = CreateUnit(player.worldid, UNITS.PLAYER_SHIP, 30, 17)(issuer=player)
	ship.get_component(HealthComponent).deal_damage(WEAPONS.CANNON, 50)
	worldid = ship.worldid
	session.run(seconds=1)

	session = saveload(session)
	health = WorldObject.get_object_by_id(worldid).get_component(HealthComponent)
	assert health.health == health.max_health - 50
	session.run(seconds=ship_module.REPAIR_AFTER - 2)
	assert health.health == health.max_health - 50
	session.run(seconds=10)
	assert health.health > health.max_health - 50
	session.end()
