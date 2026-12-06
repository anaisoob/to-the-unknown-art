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

"""Deer, rabbits and foxes are species of their own."""

import random
from collections import Counter
from itertools import product
from unittest import mock

from horizons.command.building import Build
from horizons.command.unit import CreateUnit
from horizons.component.storagecomponent import StorageComponent
from horizons.constants import BUILDINGS, RES, UNITS
from horizons.util.worldobject import WorldObject
from horizons.world.production.producer import Producer
from horizons.world.units.collectors.buildingcollector import BuildingCollector
from horizons.world.worldutils import choose_wild_animal
from tests.game import game_test, new_session, saveload, settle

LOOKS = {UNITS.WILD_ANIMAL: {'as_fallowdeer0', 'as_reddeer0', 'as_doe_cdmir_hd', 'as_stag_cdmir_hd'},
         UNITS.RABBIT: {'as_rabbit0'},
         UNITS.FOX: {'as_fox0'}}


def test_new_maps_mix_the_species():
	rng = random.Random(1)
	counts = Counter(choose_wild_animal(rng) for _ in range(2000))
	assert set(counts) == set(UNITS.WILD_ANIMALS)
	# shares 45/40/15 percent
	assert counts[UNITS.WILD_ANIMAL] > counts[UNITS.RABBIT] > counts[UNITS.FOX] > 200


@game_test()
def test_each_species_has_its_look(s, p):
	settlement, island = settle(s)
	for species, looks in LOOKS.items():
		for _ in range(10):
			animal = CreateUnit(island.worldid, species, 30, 30)(None)
			assert animal.id == species
			assert animal._action_set_id in looks


@game_test()
def test_offspring_is_the_same_species(s, p):
	settlement, island = settle(s)
	for species in UNITS.WILD_ANIMALS:
		parent = CreateUnit(island.worldid, species, 30, 30)(None)
		parent.reproduce()
		child = island.wild_animals[-1]
		assert child is not parent
		assert child.id == species
		assert child._action_set_id in LOOKS[species]


@game_test()
def test_species_speed(s, p):
	settlement, island = settle(s)
	speeds = {species: CreateUnit(island.worldid, species, 30, 30)(None).get_unit_velocity()
	          for species in UNITS.WILD_ANIMALS}
	assert speeds[UNITS.WILD_ANIMAL] == (12, 17) # as before the species
	assert speeds[UNITS.RABBIT] == (9, 13)
	assert speeds[UNITS.FOX] == (10, 14)


@game_test()
def test_hunter_takes_rabbits_not_foxes(s, p):
	settlement, island = settle(s)
	hunter = Build(BUILDINGS.HUNTER, 30, 30, island, settlement=settlement)(p)
	assert hunter

	animals = {UNITS.RABBIT: [], UNITS.FOX: []}
	for i, (x_off, y_off) in enumerate(product([-5, -4, 4, 5], repeat=2)):
		species = (UNITS.RABBIT, UNITS.FOX)[i % 2]
		animal = CreateUnit(island.worldid, species, 30 + x_off, 30 + y_off)(None)
		# wild animals are slow eaters, we feed them directly
		animal.get_component(StorageComponent).inventory.alter(RES.WILDANIMALFOOD, 4)
		animal.get_component(Producer).finish_production_now()
		animal.health = 10 ** 6 # no trees here: don't let them starve
		animals[species].append(animal.worldid)

	s.run(seconds=60)

	assert hunter.get_component(StorageComponent).inventory[RES.FOOD]
	alive = {a.worldid for a in island.wild_animals}
	assert not set(animals[UNITS.RABBIT]) <= alive, "no rabbit was hunted"
	assert set(animals[UNITS.FOX]) <= alive, "a fox was hunted"


@game_test(manual_session=True)
def test_species_survive_save_load():
	session, player = new_session()
	settlement, island = settle(session)
	ids = {species: CreateUnit(island.worldid, species, 30, 30)(None).worldid
	       for species in UNITS.WILD_ANIMALS}
	session = saveload(session)
	for species, worldid in ids.items():
		animal = WorldObject.get_object_by_id(worldid)
		assert animal.id == species
		assert animal._action_set_id in LOOKS[species]
	session.end()


@game_test(manual_session=True)
def test_old_deer_with_fox_look_loads_as_deer():
	"""Saves from the test builds where foxes and rabbits were looks of the deer."""
	session, player = new_session()
	settlement, island = settle(session)
	deer = CreateUnit(island.worldid, UNITS.WILD_ANIMAL, 30, 30)(None)
	worldid = deer.worldid
	deer._action_set_id = 'as_fox0'
	session = saveload(session)
	deer = WorldObject.get_object_by_id(worldid)
	assert deer.id == UNITS.WILD_ANIMAL
	assert deer._action_set_id in LOOKS[UNITS.WILD_ANIMAL]
	session.end()


@game_test()
def test_extinct_species_come_back(s, p):
	"""Every two minutes each species missing on an island returns at a tree; this
	also brings rabbits and foxes to games saved when there were only deer."""
	settlement, island = settle(s)
	assert Build(BUILDINGS.TREE, 30, 30, island, settlement=settlement)(p)
	CreateUnit(island.worldid, UNITS.WILD_ANIMAL, 30, 30)(None)

	island.check_wild_animal_population()
	assert {a.id for a in island.wild_animals} == set(UNITS.WILD_ANIMALS)

	before = len(island.wild_animals)
	island.check_wild_animal_population() # nothing missing now
	assert len(island.wild_animals) == before


@game_test()
def test_each_species_has_its_share_of_room(s, p):
	"""A rare species is not crowded out: the room for offspring is split by share."""
	settlement, island = settle(s)
	island.num_trees = 15 * 20 # room for 20 animals, 3 of them foxes (15 %)
	foxes = [CreateUnit(island.worldid, UNITS.FOX, 30, 30)(None) for _ in range(2)]
	for _ in range(10):
		CreateUnit(island.worldid, UNITS.WILD_ANIMAL, 30, 30)(None)
	# deer may fill their own room, foxes still have theirs
	assert foxes[0]._has_room_for_offspring()
	CreateUnit(island.worldid, UNITS.FOX, 30, 30)(None)
	assert not foxes[0]._has_room_for_offspring()


@game_test()
def test_full_animal_does_not_starve(s, p):
	"""Finding no food only hurts a hungry animal, not one that has no room for more."""
	settlement, island = settle(s)
	full = CreateUnit(island.worldid, UNITS.WILD_ANIMAL, 30, 30)(None)
	hungry = CreateUnit(island.worldid, UNITS.WILD_ANIMAL, 31, 30)(None)
	assert hungry.get_needed_resources()

	# (filling its inventory directly starts its production, which eats at once)
	with mock.patch.object(full, 'get_needed_resources', return_value=[]):
		full.handle_no_possible_job()
	hungry.handle_no_possible_job()
	assert full.health == 50
	assert hungry.health == 30


def _old_age_ticks(animal):
	from horizons.scheduler import Scheduler
	return Scheduler().get_remaining_ticks(animal, animal._die_of_old_age)


@game_test()
def test_lifespan(s, p):
	"""Newborns live the whole lifespan of their species, others are of any age."""
	settlement, island = settle(s)
	ticks = s.timer.get_ticks
	spans = {UNITS.WILD_ANIMAL: (30, 45), UNITS.RABBIT: (20, 30), UNITS.FOX: (25, 35)}
	for species, (low, high) in spans.items():
		for _ in range(5):
			newborn = CreateUnit(island.worldid, species, 30, 30, newborn=True)(None)
			assert ticks(low * 60) - 1 <= _old_age_ticks(newborn) <= ticks(high * 60)
			placed = CreateUnit(island.worldid, species, 30, 30)(None)
			assert 0 < _old_age_ticks(placed) <= ticks(high * 60)


@game_test()
def test_dies_of_old_age(s, p):
	settlement, island = settle(s)
	rabbit = CreateUnit(island.worldid, UNITS.RABBIT, 30, 30, newborn=True)(None)
	rabbit.health = 10 ** 6
	s.run(seconds=30 * 60 + 1)
	assert rabbit not in island.wild_animals


@game_test(manual_session=True)
def test_age_survives_save_load():
	session, player = new_session()
	settlement, island = settle(session)
	worldid = CreateUnit(island.worldid, UNITS.FOX, 30, 30)(None).worldid
	left = _old_age_ticks(WorldObject.get_object_by_id(worldid))
	session = saveload(session)
	assert abs(_old_age_ticks(WorldObject.get_object_by_id(worldid)) - left) <= 1
	session.end()


@game_test(use_fixture='savegame-rev-76')
def test_animals_of_old_saves_age(s):
	"""Saves from before animals aged give each animal a random age."""
	animals = [a for island in s.world.islands for a in island.wild_animals]
	assert animals
	for animal in animals:
		assert _old_age_ticks(animal) > 0


@game_test()
def test_appetite(s, p):
	"""With food always at hand, a rabbit eats half of what a deer eats and a fox in
	between, also when they can't carry more meat (they keep digesting)."""
	settlement, island = settle(s)
	eaten = {}
	for species in UNITS.WILD_ANIMALS:
		animal = CreateUnit(island.worldid, species, 30, 30, newborn=True)(None)
		animal.health = 10 ** 6
		inventory = animal.get_component(StorageComponent).inventory
		if species != UNITS.FOX:
			inventory.alter(RES.DEER_MEAT, inventory.get_free_space_for(RES.DEER_MEAT))
		eaten[species] = 0
		for _ in range(10 * 60):
			free = inventory.get_free_space_for(RES.WILDANIMALFOOD)
			inventory.alter(RES.WILDANIMALFOOD, free)
			eaten[species] += free
			s.run(seconds=1)
		eaten[species] -= inventory[RES.WILDANIMALFOOD] # still in its belly
	# 10 minutes: deer 1 food per 45 s, fox per 60 s, rabbit per 90 s
	assert 12 <= eaten[UNITS.WILD_ANIMAL] <= 15
	assert 9 <= eaten[UNITS.FOX] <= 11
	assert 6 <= eaten[UNITS.RABBIT] <= 8


@game_test()
def test_hunter_carries_what_it_hunted(s, p):
	"""Home with a rabbit in the hand (move_full_rabbit), a deer on the shoulders."""
	settlement, island = settle(s)
	assert Build(BUILDINGS.HUNTER, 30, 30, island, settlement=settlement)(p)
	for species, x_off in ((UNITS.RABBIT, -4), (UNITS.WILD_ANIMAL, 4)):
		animal = CreateUnit(island.worldid, species, 30 + x_off, 34)(None)
		animal.get_component(StorageComponent).inventory.alter(RES.WILDANIMALFOOD, 4)
		animal.get_component(Producer).finish_production_now()
		animal.health = 10 ** 6

	original = BuildingCollector.move_home
	carried = []

	def move_home(collector, callback=None, action='move_full'):
		if collector.job is not None and collector.job.object is not None:
			carried.append((collector.job.object.id, action))
		return original(collector, callback=callback, action=action)

	with mock.patch.object(BuildingCollector, 'move_home', move_home):
		s.run(seconds=120)

	assert (UNITS.RABBIT, 'move_full_rabbit') in carried
	assert (UNITS.WILD_ANIMAL, 'move_full') in carried
