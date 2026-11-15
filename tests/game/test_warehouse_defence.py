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

"""The warehouse fires at hostile warships; enemy balls damage buildings, which mend
themselves or are shot down and leave rubble for a while."""

from unittest import mock

from horizons.command.building import Build
from horizons.command.diplomacy import AddEnemyPair, AddNeutralPair
from horizons.command.unit import CreateUnit
from horizons.component.healthcomponent import HealthComponent
from horizons.component.stancecomponent import HoldGroundStance, NoneStance
from horizons.component.storagecomponent import StorageComponent
from horizons.constants import BUILDINGS, RES, UNITS, WEAPONS
from horizons.util.color import Color
from horizons.util.shapes import Point
from horizons.util.worldobject import WorldObject, WorldObjectNotFound
from horizons.world.building.battery import Battery
from horizons.world.building.building import BasicBuilding
from horizons.world.building.rubble import Rubble
from horizons.world.player import Player
from horizons.world.units.weapon import Weapon
from tests.game import game_test, saveload, settle

# settle() puts the warehouse at (30, 20) (3x3, the middle at (31, 21)), the sea north of it
NEAR = Point(31, 12) # 9 tiles from the middle: within the warehouse's range
FAR = Point(31, 5) # 16 tiles: out of range


def enemy(s, p, war=True):
	other = Player(s, 10000000, 'enemy', Color.get(2))
	other.initialize(None)
	s.world.players.append(other)
	if war:
		AddEnemyPair(p, other).execute(s)
	return other


def without_own_ships(s, p):
	"""Remove the ship of settle(): a unit, a hostile frigate would make it its target."""
	for own in [ship for ship in s.world.ships if ship.owner is p]:
		own.remove()


def frigate(owner, point):
	ship = CreateUnit(owner.worldid, UNITS.FRIGATE, point.x, point.y)(issuer=owner)
	ship.stance = NoneStance # it neither moves nor fires back by itself
	return ship


def health(thing):
	return thing.get_component(HealthComponent)


def gone(worldid):
	try:
		WorldObject.get_object_by_id(worldid)
	except WorldObjectNotFound:
		return True
	return False


@game_test()
def test_warehouse_fires_at_hostile_warships_in_range(s, p):
	settle(s)
	other = enemy(s, p)
	near, far = frigate(other, NEAR), frigate(other, FAR)
	s.run(seconds=30)
	assert health(near).health < health(near).max_health
	assert health(far).health == health(far).max_health


@game_test()
def test_warehouse_spares_trading_ships_and_ships_not_at_war(s, p):
	settle(s)
	other = enemy(s, p)
	trader = CreateUnit(other.worldid, UNITS.PLAYER_SHIP, NEAR.x, NEAR.y)(issuer=other)
	neutral = frigate(enemy_player_not_at_war(s), Point(NEAR.x + 3, NEAR.y))
	s.run(seconds=30)
	assert health(trader).health == health(trader).max_health
	assert health(neutral).health == health(neutral).max_health


def enemy_player_not_at_war(s):
	other = Player(s, 10000002, 'neutral', Color.get(3))
	other.initialize(None)
	s.world.players.append(other)
	return other


@game_test()
def test_warehouse_is_damaged_but_not_destroyed_and_falls_silent(s, p):
	settlement, island = settle(s)
	warehouse = settlement.warehouse
	other = enemy(s, p)
	ship = frigate(other, NEAR)
	health(warehouse).deal_damage(WEAPONS.CANNON, 5000)
	assert health(warehouse).health == 1
	assert not gone(warehouse.worldid)
	assert warehouse.battery_silent

	s.run(seconds=BasicBuilding.REPAIR_AFTER - 2)
	assert health(ship).health == health(ship).max_health # silent

	# mended to SILENT_BELOW, it fires again
	share = Battery.SILENT_BELOW / BasicBuilding.REPAIR_SHARE
	s.run(seconds=int(share * BasicBuilding.REPAIR_INTERVAL) + 30)
	assert not warehouse.battery_silent
	assert health(ship).health < health(ship).max_health


@game_test()
def test_balls_damage_buildings_of_enemies_only(s, p):
	settlement, island = settle(s)
	warehouse = settlement.warehouse
	other = enemy(s, p)
	neutral = enemy_player_not_at_war(s)
	whole = health(warehouse).max_health
	centre = warehouse.position.center

	for shooter in (None, p, neutral):
		Weapon.on_impact(s, WEAPONS.CANNON, 10, centre, None if shooter is None else shooter.worldid)
	assert health(warehouse).health == whole

	Weapon.on_impact(s, WEAPONS.CANNON, 10, centre, other.worldid)
	assert health(warehouse).health == whole - 10


@game_test()
def test_a_building_shot_down_leaves_rubble_for_a_while(s, p):
	settlement, island = settle(s)
	jack = Build(BUILDINGS.LUMBERJACK, 30, 25, island, settlement=settlement)(p)
	assert jack
	tiles = sorted(jack.position.tuple_iter())
	other = enemy(s, p)
	health(jack).deal_damage(WEAPONS.CANNON, 300)
	s.run(seconds=1)
	assert not gone(jack.worldid) # damaged only

	Weapon.on_impact(s, WEAPONS.CANNON, 5000, jack.position.center, other.worldid)
	s.run(seconds=1)
	assert gone(jack.worldid)
	rubble = [island.get_tile(Point(x, y)).object for x, y in tiles]
	assert all(isinstance(r, Rubble) and r.owner is p for r in rubble)

	s = saveload(s)
	island = s.world.get_island(Point(30, 20))
	assert all(isinstance(island.get_tile(Point(x, y)).object, Rubble) for x, y in tiles)
	s.run(seconds=Rubble.LIFETIME)
	assert all(island.get_tile(Point(x, y)).object is None for x, y in tiles)


@game_test()
def test_damaged_buildings_mend_themselves(s, p):
	settlement, island = settle(s)
	jack = Build(BUILDINGS.LUMBERJACK, 30, 25, island, settlement=settlement)(p)
	health(jack).deal_damage(WEAPONS.CANNON, 100)
	s.run(seconds=BasicBuilding.REPAIR_AFTER - 2)
	assert health(jack).health == health(jack).max_health - 100

	s = saveload(s) # the repairs go on after loading
	jack = s.world.get_island(Point(30, 20)).get_tile(Point(30, 25)).object
	s.run(seconds=BasicBuilding.REPAIR_AFTER + 60)
	assert health(jack).health == health(jack).max_health


@game_test()
def test_fields_and_deposits_are_not_shot_at(s, p):
	"""Nature would be gone for good at the first hit (10 health)."""
	settlement, island = settle(s)
	other = enemy(s, p)
	field = Build(BUILDINGS.POTATO_FIELD, 30, 25, island, settlement=settlement)(p)
	deposit = Build(BUILDINGS.CLAY_DEPOSIT, 33, 25, island, ownerless=True)(None)
	assert field and deposit
	for building in (field, deposit):
		Weapon.on_impact(s, WEAPONS.CANNON, 5000, building.position.center, other.worldid)
	s.run(seconds=1)
	for building in (field, deposit):
		assert not gone(building.worldid)
		assert health(building).health == health(building).max_health


@game_test()
def test_a_clay_pit_shot_down_gives_its_deposit_back(s, p):
	settlement, island = settle(s)
	other = enemy(s, p)
	assert Build(BUILDINGS.CLAY_DEPOSIT, 30, 30, island, ownerless=True)(None)
	pit = Build(BUILDINGS.CLAY_PIT, 30, 30, island, settlement=settlement)(p)
	assert pit
	Weapon.on_impact(s, WEAPONS.CANNON, 5000, pit.position.center, other.worldid)
	s.run(seconds=1)
	assert gone(pit.worldid)
	assert island.get_tile(Point(31, 31)).object.id == BUILDINGS.CLAY_DEPOSIT


@game_test()
def test_a_damaged_building_shows_its_health_after_a_hit(s, p):
	settlement, island = settle(s)
	jack = Build(BUILDINGS.LUMBERJACK, 30, 25, island, settlement=settlement)(p)
	assert not getattr(jack, '_hit_recently', False)
	health(jack).deal_damage(WEAPONS.CANNON, 100)
	assert jack._hit_recently
	jack._hide_health_after_hit() # what the real-time scheduler calls after HEALTH_SHOWN_AFTER_HIT
	assert not jack._hit_recently


def build_tower(s, p, settlement, island):
	settlement.get_component(StorageComponent).inventory.alter(RES.CANNON, 2)
	home = settlement.warehouse.position.center
	# the free land nearest to 7 tiles east of the warehouse
	for x, y in sorted(settlement.ground_map, key=lambda c: (abs(home.distance(Point(*c)) - 7) + abs(c[1] - 20), c)):
		if x <= home.x + 3:
			continue
		tower = Build(BUILDINGS.WOODEN_TOWER, x, y, island, settlement=settlement)(p)
		if tower:
			return tower
	raise AssertionError('no place for a tower')


@game_test()
def test_a_tower_fires_at_warships_but_not_at_trading_ships(s, p):
	settlement, island = settle(s)
	tower = build_tower(s, p, settlement, island)
	assert health(tower).max_health == 3000
	other = enemy(s, p)
	centre, home = tower.position.center, settlement.warehouse.position.center
	# sea in reach of the tower (15), out of reach of the warehouse (12)
	sea = sorted((x, y) for (x, y) in s.world.water
	             if centre.distance(Point(x, y)) <= 13 and home.distance(Point(x, y)) > 13
	             and s.world.get_island_tuple((x, y)) is None)
	assert len(sea) > 4
	trader = CreateUnit(other.worldid, UNITS.PLAYER_SHIP, *sea[0])(issuer=other)
	s.run(seconds=20)
	assert health(trader).health == health(trader).max_health
	ship = frigate(other, Point(*sea[-1]))
	s.run(seconds=30)
	assert health(ship).health < health(ship).max_health
	assert health(trader).health == health(trader).max_health


@game_test()
def test_a_warship_without_orders_pulls_back_out_of_the_warehouses_reach(s, p):
	settlement, island = settle(s)
	home = settlement.warehouse.position.center
	without_own_ships(s, p)
	other = enemy(s, p)
	idle = frigate(other, NEAR)
	idle.stance = HoldGroundStance
	s.run(seconds=40)
	assert home.distance(idle.position) > Battery.RANGE
	assert idle.get_attack_target() is None # it did not take the warehouse on
	s.run(seconds=60)
	assert home.distance(idle.position) > Battery.RANGE # and stays out


@game_test()
def test_a_warship_ordered_to_attack_the_warehouse_keeps_at_it(s, p):
	settlement, island = settle(s)
	warehouse = settlement.warehouse
	without_own_ships(s, p)
	other = enemy(s, p)
	ship = frigate(other, NEAR)
	ship.stance = HoldGroundStance
	ship.attack(warehouse)
	s.run(seconds=30)
	assert ship.get_attack_target() is warehouse
	assert health(warehouse).health < health(warehouse).max_health


def test_what_takes_cannon_fire():
	from unittest import mock

	from horizons.world.building.nature import NatureBuilding
	from horizons.world.building.storages import MainSquare
	def takes(cls, **attrs):
		building = mock.Mock(spec=cls)
		building.shootable, building.walkable = cls.shootable, cls.walkable
		building.owner = attrs.get('owner', object())
		building.has_component.return_value = True
		return BasicBuilding.takes_cannon_fire(building)
	assert takes(BasicBuilding)
	assert not takes(BasicBuilding, owner=None)
	assert not takes(NatureBuilding) # fields, trees, deposits
	assert not takes(MainSquare) # a square
	assert not takes(Rubble)


@game_test()
def test_health_bars_after_hits_only_for_own_buildings_and_the_target(s, p):
	"""Misses hit the buildings around a target: only the local player's own buildings
	and the building his ship attacks show their health, not every enemy building hit."""
	settlement, island = settle(s)
	without_own_ships(s, p)
	other = enemy(s, p)
	own = Build(BUILDINGS.LUMBERJACK, 30, 25, island, settlement=settlement)(p)
	health(own).deal_damage(WEAPONS.CANNON, 50)
	assert own.health_bar_shown()

	# p attacks the enemy's warehouse: other.settle is not available, so swap the roles
	warehouse = settlement.warehouse
	ship = frigate(other, NEAR)
	health(warehouse).deal_damage(WEAPONS.CANNON, 50) # hit, but p's own: shown
	assert warehouse.health_bar_shown()
	s.world.player = other # now the warehouse is an enemy building of the local player
	assert not warehouse.health_bar_shown() # hit, but not attacked by the local player
	ship.attack(warehouse)
	assert warehouse.health_bar_shown() # the target of a ship of the local player
	ship.stop_attack()
	assert not warehouse.health_bar_shown()
	s.world.player = p


@game_test()
def test_rubble_is_not_left_on_land_that_went_with_the_building(s, p):
	"""A storage tent or lookout shot down takes the land only its range held (island
	.remove_settlement). Rubble there, with the old owner, founded a new settlement
	without a warehouse. The test map's island is covered by the warehouse, so the
	loss of the land is simulated as the building goes."""
	settlement, island = settle(s)
	other = enemy(s, p)
	jack = Build(BUILDINGS.LUMBERJACK, 30, 25, island, settlement=settlement)(p)
	tiles = sorted(jack.position.tuple_iter())
	lost = tiles[:2]
	remove = type(jack).remove

	def remove_with_land(building):
		remove(building)
		for coords in lost:
			del settlement.ground_map[coords]
			island.get_tile(Point(*coords)).settlement = None

	settlements = len(island.settlements)
	with mock.patch.object(type(jack), 'remove', remove_with_land):
		Weapon.on_impact(s, WEAPONS.CANNON, 5000, jack.position.center, other.worldid)
		s.run(seconds=1)
	assert gone(jack.worldid)
	assert len(island.settlements) == settlements
	for coords in tiles:
		obj = island.get_tile(Point(*coords)).object
		if coords in lost:
			assert obj is None
		else:
			assert isinstance(obj, Rubble)


@game_test()
def test_the_bar_of_an_attacked_building_follows_its_repairs(s, p):
	"""Its health bar shows while it is attacked, also when not selected: the repairs
	draw it again, not only hits and selection."""
	settlement, island = settle(s)
	jack = Build(BUILDINGS.LUMBERJACK, 30, 25, island, settlement=settlement)(p)
	health(jack).deal_damage(WEAPONS.CANNON, 100)
	with mock.patch.object(type(jack), 'draw_health') as draw:
		s.run(seconds=BasicBuilding.REPAIR_AFTER + 2 * BasicBuilding.REPAIR_INTERVAL)
	assert health(jack).health > health(jack).max_health - 100 # mended
	assert draw.called


@game_test()
def test_a_warship_does_not_take_on_targets_under_shore_guns_by_itself(s, p):
	settlement, island = settle(s)
	without_own_ships(s, p)
	home = settlement.warehouse.position.center
	other = enemy(s, p)
	guarded = frigate(p, NEAR) # under p's warehouse
	hunter = frigate(other, FAR) # out of its reach
	hunter.stance = HoldGroundStance
	s.run(seconds=30)
	assert hunter.get_attack_target() is None
	assert home.distance(hunter.position) > Battery.RANGE
	assert health(guarded).health == health(guarded).max_health


@game_test()
def test_shelled_while_attacking_by_itself_it_gives_up_and_holds_out_of_reach(s, p):
	"""It attacks a ship out of the guns' reach from a place under them: shot at, it
	pulls back and holds a place out of reach, and does not come back under the guns."""
	settlement, island = settle(s)
	without_own_ships(s, p)
	home = settlement.warehouse.position.center
	other = enemy(s, p)
	target = frigate(p, Point(31, 3)) # 18 tiles from the warehouse's middle
	hunter = frigate(other, Point(31, 10)) # 11: under the warehouse's guns
	hunter.stance = HoldGroundStance
	s.run(seconds=40)
	assert home.distance(hunter.position) > Battery.RANGE
	stance = hunter.get_component(HoldGroundStance)
	assert home.distance(stance.return_position) > Battery.RANGE
	for _ in range(6):
		s.run(seconds=10)
		assert home.distance(hunter.position) > Battery.RANGE - 1


def messages(s, string_id):
	return [c for c in s.ingame_gui.message_widget.add.call_args_list if c.kwargs.get('string_id') == string_id]


@game_test()
def test_an_attacked_ship_of_the_player_raises_the_alarm_once_a_minute(s, p):
	s.combat_effects = mock.Mock()
	s.ingame_gui = mock.Mock() # records the messages (a Dummy in game tests)
	ship = CreateUnit(p.worldid, UNITS.PLAYER_SHIP, 5, 5)(issuer=p)
	health(ship).deal_damage(WEAPONS.CANNON, 5)
	assert len(messages(s, 'SHIP_ATTACKED')) == 1
	assert s.combat_effects.alarm.call_count == 1
	s.run(seconds=30)
	health(ship).deal_damage(WEAPONS.CANNON, 5)
	assert len(messages(s, 'SHIP_ATTACKED')) == 1 # not again within a minute
	s.run(seconds=31)
	health(ship).deal_damage(WEAPONS.CANNON, 5)
	assert len(messages(s, 'SHIP_ATTACKED')) == 2
	# not for the ships of others
	other = enemy(s, p)
	theirs = CreateUnit(other.worldid, UNITS.PLAYER_SHIP, 8, 5)(issuer=other)
	health(theirs).deal_damage(WEAPONS.CANNON, 5)
	assert len(messages(s, 'SHIP_ATTACKED')) == 2


@game_test()
def test_a_shelled_building_of_the_player_raises_the_alarm(s, p):
	settlement, island = settle(s)
	s.combat_effects = mock.Mock()
	s.ingame_gui = mock.Mock() # records the messages (a Dummy in game tests)
	without_own_ships(s, p) # its ship by the warehouse would be hit too
	other = enemy(s, p)
	Weapon.on_impact(s, WEAPONS.CANNON, 10, settlement.warehouse.position.center, other.worldid)
	assert len(messages(s, 'BUILDING_SHELLED')) == 1
	assert s.combat_effects.alarm.call_count == 1


@game_test()
def test_a_tower_fires_again_at_a_ship_that_comes_back(s, p):
	"""A target that left its reach stayed the tower's target; back in reach, the tower
	took it for one it was already firing at and never fired again."""
	settlement, island = settle(s)
	tower = build_tower(s, p, settlement, island)
	other = enemy(s, p)
	centre, home = tower.position.center, settlement.warehouse.position.center
	sea = sorted((x, y) for (x, y) in s.world.water
	             if centre.distance(Point(x, y)) <= 13 and home.distance(Point(x, y)) > 13
	             and s.world.get_island_tuple((x, y)) is None)
	far = sorted((x, y) for (x, y) in s.world.water
	             if centre.distance(Point(x, y)) > 20 and home.distance(Point(x, y)) > 20)
	assert sea and far
	ship = frigate(other, Point(*sea[0]))
	s.run(seconds=30)
	assert health(ship).health < health(ship).max_health
	ship.move(Point(*far[0]))
	s.run(seconds=60)
	assert centre.distance(ship.position) > 15
	health(ship).repair(health(ship).max_health) # whole again, to see new hits
	ship.move(Point(*sea[0]))
	s.run(seconds=60)
	assert centre.distance(ship.position) <= 15
	assert health(ship).health < health(ship).max_health


@game_test()
def test_a_tower_stops_firing_when_peace_is_made(s, p):
	"""Choosing a target looked at the diplomacy, the attack going on did not
	(found by review)."""
	settlement, island = settle(s)
	tower = build_tower(s, p, settlement, island)
	other = enemy(s, p)
	point = next(Point(x, y) for x, y in sorted(s.world.water)
	             if tower.position.center.distance(Point(x, y)) <= 12
	             and settlement.warehouse.position.center.distance(Point(x, y)) > 13
	             and s.world.get_island_tuple((x, y)) is None)
	ship = frigate(other, point)
	s.run(seconds=8)
	assert tower.get_attack_target() is ship
	AddNeutralPair(p, other).execute(s)
	s.run(seconds=3) # balls already flying
	left = health(ship).health
	s.run(seconds=15)
	assert health(ship).health == left


@game_test()
def test_a_loaded_ship_keeps_its_stance_as_a_class(s, p):
	"""Loading kept the stance component instead of its class: a NoneStance ship then
	pulled back when shelled (`stance is NoneStance` failed), found by review."""
	settle(s)
	ship = frigate(p, Point(31, 12))
	ship_id = ship.worldid
	s = saveload(s)
	ship = WorldObject.get_object_by_id(ship_id)
	assert ship.stance is NoneStance
	ship.shelled_from(Point(31, 21), 12)
	assert not ship.is_moving()
