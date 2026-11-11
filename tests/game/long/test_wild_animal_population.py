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

"""An hour of wild life on a random map: deer, rabbits and foxes live side by side.

Run with: pytest --long-tests tests/game/long/test_wild_animal_population.py -s
(-s prints the population every few minutes)."""

from collections import Counter, defaultdict
from functools import partial
from unittest import mock

import pytest

from horizons.component.storagecomponent import StorageComponent
from horizons.constants import RES, UNITS, WILD_ANIMAL
from horizons.util.random_map import generate_map_from_seed
from horizons.world.units.animal import WildAnimal
from horizons.world.worldutils import add_nature_objects
from tests.game import game_test

NAMES = {UNITS.WILD_ANIMAL: 'deer', UNITS.RABBIT: 'rabbit', UNITS.FOX: 'fox'}
MINUTES = 60
SAMPLE_MINUTES = 2.5


class Census:
	"""Counts births, meals and deaths (by cause) per species while the game runs."""

	def __init__(self):
		self.births = Counter()
		self.food = Counter() # food taken from trees
		self.deaths = defaultdict(Counter) # cause -> species -> count
		self.full_and_starved = 0
		self._cause = []

	def patches(self):
		census = self
		original = {name: getattr(WildAnimal, name) for name in
		            ('reproduce', 'transfer_res_from_target', 'die', '_die_of_old_age',
		             'handle_no_possible_job')}

		def reproduce(animal):
			before = len(animal.home_island.wild_animals)
			original['reproduce'](animal)
			census.births[animal.id] += len(animal.home_island.wild_animals) - before

		def transfer_res_from_target(animal):
			inventory = animal.get_component(StorageComponent).inventory
			before = inventory[RES.WILDANIMALFOOD]
			original['transfer_res_from_target'](animal)
			census.food[animal.id] += inventory[RES.WILDANIMALFOOD] - before

		def die(animal):
			cause = census._cause[-1] if census._cause else 'hunted or other'
			census.deaths[cause][animal.id] += 1
			original['die'](animal)

		def die_of_old_age(animal):
			census._cause.append('old age')
			try:
				original['_die_of_old_age'](animal)
			finally:
				census._cause.pop()

		def handle_no_possible_job(animal):
			full = not animal.get_needed_resources()
			census._cause.append('hunger')
			try:
				deaths_before = sum(census.deaths['hunger'].values())
				original['handle_no_possible_job'](animal)
				if full and sum(census.deaths['hunger'].values()) > deaths_before:
					census.full_and_starved += 1
			finally:
				census._cause.pop()

		replacements = {'reproduce': reproduce, 'transfer_res_from_target': transfer_res_from_target,
		                'die': die,
		                '_die_of_old_age': die_of_old_age,
		                'handle_no_possible_job': handle_no_possible_job}
		return [mock.patch.object(WildAnimal, name, function)
		        for name, function in replacements.items()]


def _count(world):
	return Counter(animal.id for island in world.islands for animal in island.wild_animals)


@pytest.mark.long
@pytest.mark.parametrize('seed', [2, 7, 11, 23])
def test_an_hour_of_wild_life(seed):
	@game_test(mapgen=partial(generate_map_from_seed, seed), timeout=10 * 60)
	def run(session, _):
		census = Census()
		patches = census.patches()
		for patch in patches:
			patch.start()
		try:
			_run(session, census)
		finally:
			for patch in patches:
				patch.stop()

	run()


def _run(session, census):
	world = session.world
	add_nature_objects(world, 1)
	room = sum(island.num_trees // WILD_ANIMAL.POPULATION_LIMIT for island in world.islands)

	samples = []
	animal_minutes = Counter() # for food per animal and minute
	for step in range(int(MINUTES / SAMPLE_MINUTES) + 1):
		counts = _count(world)
		samples.append(counts)
		for species in UNITS.WILD_ANIMALS:
			animal_minutes[species] += counts[species] * SAMPLE_MINUTES
		print('{:5.1f} min  {}  total {} (room {})'.format(
			step * SAMPLE_MINUTES,
			'  '.join(f'{NAMES[s]} {counts[s]:3d}' for s in UNITS.WILD_ANIMALS),
			sum(counts.values()), room))
		session.run(seconds=SAMPLE_MINUTES * 60)

	food_per_minute = {s: census.food[s] / animal_minutes[s] for s in UNITS.WILD_ANIMALS}
	print('births', {NAMES[s]: n for s, n in census.births.items()})
	for cause, deaths in census.deaths.items():
		print('deaths of', cause, {NAMES[s]: n for s, n in deaths.items()})
	print('food per animal and minute', {NAMES[s]: round(v, 2) for s, v in food_per_minute.items()})

	# Nobody dies out, and no species is pushed down to a handful.
	lowest = {s: min(sample[s] for sample in samples) for s in UNITS.WILD_ANIMALS}
	print('lowest', {NAMES[s]: n for s, n in lowest.items()})
	for species in UNITS.WILD_ANIMALS:
		assert lowest[species] >= MIN_ALIVE[species], (NAMES[species], lowest[species])
	# The room on the islands limits them (revived ones may briefly add a few).
	assert max(sum(sample.values()) for sample in samples) <= room + 3 * len(world.islands)
	# A new generation grows up and the old one dies of old age.
	for species in UNITS.WILD_ANIMALS:
		assert census.births[species] > 0, NAMES[species]
		assert census.deaths['old age'][species] > 0, NAMES[species]
	# A full animal never starves.
	assert census.full_and_starved == 0
	# Out in the wild, too, the deer eats most and the rabbit least.
	assert food_per_minute[UNITS.RABBIT] < food_per_minute[UNITS.FOX] < food_per_minute[UNITS.WILD_ANIMAL]


# On seeds 2, 7, 11 and 23 the lowest counts were deer 40-61, rabbits 31-50 and
# foxes 14-20; these leave room for small changes in balance.
MIN_ALIVE = {UNITS.WILD_ANIMAL: 25, UNITS.RABBIT: 20, UNITS.FOX: 8}
