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

from horizons.command.diplomacy import AddAllyPair, AddEnemyPair, AddNeutralPair
from horizons.command.uioptions import EquipWeaponFromInventory, UnequipWeaponToInventory
from horizons.command.unit import Act, Attack, CreateUnit
from horizons.component.healthcomponent import HealthComponent
from horizons.component.stancecomponent import NoneStance
from horizons.component.storagecomponent import StorageComponent
from horizons.constants import GAME_SPEED, UNITS, WEAPONS
from horizons.util.color import Color
from horizons.util.shapes import Point
from horizons.util.worldobject import WorldObject, WorldObjectNotFound
from horizons.world.player import Player
from horizons.world.units.weapon import Weapon
from tests.game import game_test, new_session, saveload


def setup_combat(s, ship):
	worldid = 10000000

	p0 = Player(s, worldid, "p1", Color.get(1))
	p1 = Player(s, worldid + 1, "p2", Color.get(2))

	for p in (p0, p1):
		p.initialize(None)
		s.world.players.append(p)

	s0 = CreateUnit(p0.worldid, ship, 0, 0)(issuer=p0)
	s1 = CreateUnit(p1.worldid, ship, 3, 3)(issuer=p1)

	return ((p0, s0), (p1, s1))


def health(thing):
	return thing.get_component(HealthComponent).health


def max_health(thing):
	return thing.get_component(HealthComponent).max_health


def one_dead(wid1, wid2):
	for wid in (wid1, wid2):
		at_least_one_dead = False
		try:
			WorldObject.get_object_by_id(wid)
		except WorldObjectNotFound:
			at_least_one_dead = True
	return at_least_one_dead


@game_test()
def test_noncombat_units(s, p):
	(p0, s0), (p1, s1) = setup_combat(s, UNITS.HUKER_SHIP)

	# healthy before
	assert health(s0) == max_health(s0)
	assert health(s1) == max_health(s1)

	assert len(s.world.ships) == 3 # trader also has a ship
	Attack(s0, s1).execute(s)

	s.run(seconds=60)

	# healthy after
	assert health(s0) == max_health(s0)
	assert health(s1) == max_health(s1)


@game_test()
def test_equip(s, p):
	assert WEAPONS.DEFAULT_FIGHTING_SHIP_WEAPONS_NUM > 0, (
	        "This test only makes sense with default cannons."
	        " Adapt this if you don't want default cannons.")

	(p0, s0), (p1, s1) = setup_combat(s, UNITS.FRIGATE)

	assert s0.get_component(StorageComponent).inventory[WEAPONS.CANNON] == 0
	assert s0.get_weapon_storage()[WEAPONS.CANNON] == WEAPONS.DEFAULT_FIGHTING_SHIP_WEAPONS_NUM

	# we don't have swords
	not_equip = EquipWeaponFromInventory(s0, WEAPONS.SWORD, 1).execute(s)
	assert not_equip == 1
	assert s0.get_component(StorageComponent).inventory[WEAPONS.SWORD] == 0
	assert s0.get_weapon_storage()[WEAPONS.SWORD] == 0

	# test equip
	s0.get_component(StorageComponent).inventory.alter(WEAPONS.CANNON, 2)

	# this has to work
	not_equip = EquipWeaponFromInventory(s0, WEAPONS.CANNON, 1).execute(s)
	assert not_equip == 0

	assert s0.get_component(StorageComponent).inventory[WEAPONS.CANNON] == 1
	assert s0.get_weapon_storage()[WEAPONS.CANNON] == WEAPONS.DEFAULT_FIGHTING_SHIP_WEAPONS_NUM + 1

	# too many
	not_equip = EquipWeaponFromInventory(s0, WEAPONS.CANNON, 2).execute(s)

	assert not_equip == 1
	assert s0.get_component(StorageComponent).inventory[WEAPONS.CANNON] == 0
	assert s0.get_weapon_storage()[WEAPONS.CANNON] == WEAPONS.DEFAULT_FIGHTING_SHIP_WEAPONS_NUM + 2

	# no swords
	not_equip = UnequipWeaponToInventory(s0, WEAPONS.SWORD, 2).execute(s)
	assert not_equip == 2

	not_equip = UnequipWeaponToInventory(s0, WEAPONS.CANNON, 2).execute(s)
	assert not_equip == 0
	assert s0.get_component(StorageComponent).inventory[WEAPONS.CANNON] == 2
	assert s0.get_weapon_storage()[WEAPONS.CANNON] == WEAPONS.DEFAULT_FIGHTING_SHIP_WEAPONS_NUM

	not_equip = UnequipWeaponToInventory(s0, WEAPONS.CANNON, WEAPONS.DEFAULT_FIGHTING_SHIP_WEAPONS_NUM).execute(s)
	assert not_equip == 0

	assert s0.get_component(StorageComponent).inventory[WEAPONS.CANNON] == 2 + WEAPONS.DEFAULT_FIGHTING_SHIP_WEAPONS_NUM
	assert s0.get_weapon_storage()[WEAPONS.CANNON] == 0


@game_test()
def test_diplo0(s, p):

	(p0, s0), (p1, s1) = setup_combat(s, UNITS.FRIGATE)

	Attack(s0, s1).execute(s)
	# attack without war

	s.run(seconds=60)

	assert health(s0) == max_health(s0)
	assert health(s1) == max_health(s1)

	# declare war
	AddEnemyPair(p0, p1).execute(s)

	s.run(seconds=60)

	assert health(s0) < max_health(s0)
	assert health(s1) < max_health(s1)

	# it's not specified which one should lose
	assert health(s0) == 0 or health(s1) == 0


@game_test()
def test_dying(s, p):
	"""
	Check if units actually are gone when they have died
	"""
	(p0, s0), (p1, s1) = setup_combat(s, UNITS.FRIGATE)

	AddEnemyPair(p0, p1).execute(s)
	Attack(s0, s1).execute(s)

	s.run(seconds=60)

	assert health(s0) < max_health(s0)
	assert health(s1) < max_health(s1)

	# it's not specified which one should lose
	assert one_dead(s0.worldid, s1.worldid)


@game_test()
def test_diplo1(s, p):

	(p0, s0), (p1, s1) = setup_combat(s, UNITS.FRIGATE)

	assert health(s0) == max_health(s0)
	assert health(s1) == max_health(s1)

	# declare war
	AddEnemyPair(p0, p1).execute(s)
	# declare peace
	AddAllyPair(p0, p1).execute(s)

	s.run(seconds=60)

	assert health(s0) == max_health(s0)
	assert health(s1) == max_health(s1)

	# declare war
	AddEnemyPair(p0, p1).execute(s)
	# declare peace
	AddNeutralPair(p0, p1).execute(s)

	s.run(seconds=60)

	assert health(s0) == max_health(s0)
	assert health(s1) == max_health(s1)

	# declare war
	AddEnemyPair(p0, p1).execute(s)
	s.run(seconds=60)

	assert health(s0) != max_health(s0)
	assert health(s1) != max_health(s1)


@game_test()
def test_unfair(s, p):
	(p0, s0), (p1, s1) = setup_combat(s, UNITS.FRIGATE)

	# two against one

	s0_1 = CreateUnit(p0.worldid, UNITS.FRIGATE, 5, 5)(issuer=p0)

	AddEnemyPair(p0, p1).execute(s)

	Attack(s0, s1).execute(s)
	Attack(s0_1, s1).execute(s)

	s.run(seconds=60)

	assert health(s1) == 0
	assert health(s0) > 0
	assert health(s0_1) > 0

# TODO: stances


@game_test(manual_session=True)
def test_combat_save_load():
	"""
	create a savegame with combat units and actual combat, then save/load it
	"""

	session, player = new_session()
	(p0, s0), (p1, s1) = setup_combat(session, UNITS.FRIGATE)

	s0_worldid, s1_worldid = s0.worldid, s1.worldid

	session.run(seconds=1)

	# saveload
	session = saveload(session)

	s0 = WorldObject.get_object_by_id(s0_worldid)
	s1 = WorldObject.get_object_by_id(s1_worldid)

	# fight

	AddEnemyPair(p0, p1).execute(session)

	Attack(s0, s1).execute(session)
	Attack(s1, s0).execute(session)

	session.run(seconds=60) # 200 health, 7 cannons x 2 damage every 3 s

	# saveload
	session = saveload(session)

	assert one_dead(s0_worldid, s1_worldid)

	session.end()


@game_test()
def test_chasing_a_ship_that_sails_away(s, p):
	"""The attacker sets a new course when its target sails off, instead of first sailing
	to where the target was when the attack was ordered."""
	worldid = 10000000
	p0 = Player(s, worldid, "p1", Color.get(1))
	p1 = Player(s, worldid + 1, "p2", Color.get(2))
	for player in (p0, p1):
		player.initialize(None)
		s.world.players.append(player)
	# open water: the test map has an island at (20..40, 20..40) only
	frigate = CreateUnit(p0.worldid, UNITS.FRIGATE, -8, 45)(issuer=p0)
	frigate.add_weapon_to_storage(WEAPONS.CANNON)
	trader = CreateUnit(p1.worldid, UNITS.PLAYER_SHIP, -8, 10)(issuer=p1)
	AddEnemyPair(p0, p1).execute(s)

	start = trader.position
	Attack(frigate, trader)(issuer=p0)
	s.run(ticks=2)
	first_course = frigate.get_move_target()
	trader.move(Point(45, -8))
	s.run(seconds=10)
	assert frigate.is_moving()
	assert frigate.get_move_target() != first_course
	# the course leads to where the trader is now, not where it was
	chased = frigate._chased_from
	assert chased.distance(trader.position) < start.distance(trader.position)
	assert chased.distance(trader.position) <= frigate.PURSUIT_DRIFT + 2


@game_test()
def test_the_ship_hit_takes_more_damage_than_its_neighbour(s, p):
	(p0, s0), (p1, s1) = setup_combat(s, UNITS.FRIGATE)
	neighbour = CreateUnit(p1.worldid, UNITS.FRIGATE, 5, 3)(issuer=p1)
	Weapon.on_impact(s, WEAPONS.CANNON, 10, s1.position)
	assert max_health(s1) - health(s1) == 10
	assert 0 < max_health(neighbour) - health(neighbour) < 10
	assert health(s0) == max_health(s0) # out of the attack radius


@game_test()
def test_a_move_order_ends_the_attack(s, p):
	"""A warship told to sail away while fighting goes there; before, its stance
	turned it back to the enemy as soon as the attack had stopped."""
	(p0, s0), (p1, s1) = setup_combat(s, UNITS.FRIGATE)
	AddEnemyPair(p0, p1).execute(s)
	Attack(s0, s1)(issuer=p0)
	s.run(seconds=3)
	assert s0.is_attacking()

	Act(s0, -8, 45)(issuer=p0) # far out of the reach of its stance
	s.run(seconds=60)
	assert not s0.is_attacking()
	assert s0.position.distance(Point(-8, 45)) <= 1
	# the enemy held its ground: it chased a little and went back
	assert s1.position.distance(Point(3, 3)) <= 15 + 1


@game_test()
def test_the_attacker_sails_closer_before_the_first_shot(s, p):
	"""A frigate does not open fire at the edge of the cannon range (15 tiles), but
	sails up to ENGAGE_RANGE first."""
	worldid = 10000000
	p0 = Player(s, worldid, "p1", Color.get(1))
	p1 = Player(s, worldid + 1, "p2", Color.get(2))
	for player in (p0, p1):
		player.initialize(None)
		s.world.players.append(player)
	# open water, west of the island of the test map
	frigate = CreateUnit(p0.worldid, UNITS.FRIGATE, -8, 45)(issuer=p0)
	target = CreateUnit(p1.worldid, UNITS.FRIGATE, -8, 25)(issuer=p1)
	target.stance = NoneStance # it must not sail off or fire back
	AddEnemyPair(p0, p1).execute(s)

	Attack(frigate, target)(issuer=p0)
	for _ in range(60 * GAME_SPEED.TICKS_PER_SECOND):
		s.run(ticks=1)
		if frigate._engaged:
			break
	assert frigate._engaged, 'the frigate never fired'
	# well inside the 5..15 tiles of the cannons, not at their edge
	assert frigate.position.distance(target.position.center) <= 10
	s.run(seconds=10)
	assert health(target) < max_health(target)


@game_test()
def test_balls_fired_from_further_away_miss_more_often(s, p):
	cannon = Weapon(s, WEAPONS.CANNON)
	target = Point(20, 20)

	def hits(distance):
		landed = [cannon._scatter(target, distance) for _ in range(400)]
		return sum(1 for point in landed if point.distance(target) <= cannon.attack_radius) / len(landed)

	assert hits(5) == 1
	assert 0.6 < hits(9) < 0.9
	assert hits(15) < 0.45
