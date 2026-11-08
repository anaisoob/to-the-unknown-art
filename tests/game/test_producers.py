# ###################################################
# Copyright (C) 2008-2026 The Unknown Horizons Team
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


from horizons.command.building import Build
from horizons.constants import BUILDINGS, RES
from horizons.entities import Entities
from horizons.world.production.producers import (
	find_own_producers,
	get_buildable_producer,
	get_producer_building_ids,
)
from tests.game import game_test, settle


@game_test()
def test_producer_building_ids(s, p):
	assert get_producer_building_ids(RES.IRON_INGOTS) == [BUILDINGS.SMELTERY]
	assert get_producer_building_ids(RES.TOOLS) == [BUILDINGS.TOOLMAKER]
	food = get_producer_building_ids(RES.FOOD)
	assert {BUILDINGS.HUNTER, BUILDINGS.FISHER} <= set(food)
	tiers = [Entities.buildings[b].settler_level for b in food]
	assert tiers == sorted(tiers), "lowest tier first"
	# fish deposits produce fish but cannot be built
	assert BUILDINGS.FISH_DEPOSIT not in get_producer_building_ids(RES.FISH)


@game_test()
def test_buildable_producer_depends_on_tier(s, p):
	p.settler_level = 0
	assert get_buildable_producer(RES.IRON_INGOTS, p) is None
	assert get_buildable_producer(RES.FOOD, p) == get_producer_building_ids(RES.FOOD)[0]
	p.settler_level = Entities.buildings[BUILDINGS.SMELTERY].settler_level
	assert get_buildable_producer(RES.IRON_INGOTS, p) == BUILDINGS.SMELTERY


@game_test()
def test_find_own_producers_nearest_first(s, p):
	settlement, island = settle(s)
	toolmaker = Build(BUILDINGS.TOOLMAKER, 30, 30, island, settlement=settlement)(p)
	assert toolmaker
	assert find_own_producers(RES.IRON_INGOTS, toolmaker) == []

	far = Build(BUILDINGS.SMELTERY, 24, 24, island, settlement=settlement)(p)
	near = Build(BUILDINGS.SMELTERY, 33, 30, island, settlement=settlement)(p)
	assert far and near
	assert find_own_producers(RES.IRON_INGOTS, toolmaker) == [near, far]


@game_test()
def test_find_own_producers_skips_trees(s, p):
	settlement, island = settle(s)
	lumberjack = Build(BUILDINGS.LUMBERJACK, 30, 30, island, settlement=settlement)(p)
	tree = Build(BUILDINGS.TREE, 33, 33, island, settlement=settlement)(p)
	assert lumberjack and tree
	assert BUILDINGS.TREE in get_producer_building_ids(RES.TREES)
	assert find_own_producers(RES.TREES, lumberjack) == []
