# SPDX-License-Identifier: GPL-2.0-or-later

"""A road plan can be stale after shelling, or occupied by a walking collector."""
from types import SimpleNamespace

from horizons.ai.aiplayer.areabuilder import AreaBuilder
from horizons.ai.aiplayer.constants import BUILDING_PURPOSE
from horizons.command.building import Build
from horizons.constants import BUILDINGS
from horizons.entities import Entities
from horizons.util.shapes import Point
from tests.game import game_test, settle


def area_for(session, player):
	settlement, island = settle(session)
	land = SimpleNamespace(session=session, owner=player, island=island, settlement=settlement,
	                       roads=set(), coastline=set(), production=set(), village=set())
	area = AreaBuilder(SimpleNamespace(land_manager=land))
	coords = [c for c in sorted(settlement.ground_map)
	          if Entities.buildings[BUILDINGS.TRAIL].check_build(session, Point(*c), issuer=player).buildable]
	area.plan = dict.fromkeys(coords, (BUILDING_PURPOSE.NONE, None))
	return area, coords


@game_test()
def test_road_blocked_by_unit_is_retried_without_partial_plan(s, p):
	area, coords = area_for(s, p)
	first, blocked = coords[:2]
	s.world.ground_unit_map[blocked] = object()
	try:
		assert not area.build_road([first, blocked])
		assert area.plan[first][0] == BUILDING_PURPOSE.NONE
		assert area.island.get_tile_tuple(first).object is None
		assert not area.land_manager.roads
	finally:
		del s.world.ground_unit_map[blocked]
	assert area.build_road([first, blocked]) # collector moved away; retry works
	assert all(area.island.get_tile_tuple(c).object.id == BUILDINGS.TRAIL for c in (first, blocked))


@game_test()
def test_stale_road_plan_cannot_build_over_a_replacement_building(s, p):
	area, coords = area_for(s, p)
	hut = Build(BUILDINGS.LUMBERJACK, 30, 25, area.island, settlement=area.settlement)(p)
	assert hut
	blocked = hut.position.origin.to_tuple()
	area.plan[blocked] = (BUILDING_PURPOSE.NONE, None)
	assert not area.build_road([blocked])
	assert area.island.get_tile_tuple(blocked).object is hut
	assert area.plan[blocked][0] == BUILDING_PURPOSE.NONE


@game_test()
def test_existing_road_with_a_collector_is_still_connected(s, p):
	area, coords = area_for(s, p)
	first, second = coords[:2]
	assert area.build_road([first])
	s.world.ground_unit_map[first] = object()
	try:
		assert area.build_road([first, second])
	finally:
		del s.world.ground_unit_map[first]


@game_test()
def test_planner_skips_occupied_tiles_but_keeps_existing_roads(s, p):
	from horizons.ai.aiplayer.personality.default import DefaultPersonality

	area, coords = area_for(s, p)
	area.personality = DefaultPersonality.AreaBuilder
	occupied, road = coords[:2]
	assert area.build_road([road])
	s.world.ground_unit_map[occupied] = object()
	s.world.ground_unit_map[road] = object()
	try:
		nodes = area.get_path_nodes()
		assert occupied not in nodes
		assert road in nodes
	finally:
		del s.world.ground_unit_map[occupied]
		del s.world.ground_unit_map[road]


def test_failed_road_connection_skips_the_evaluator():
	from unittest.mock import Mock

	from horizons.ai.aiplayer.buildingevaluator import BuildingEvaluator
	from horizons.ai.aiplayer.constants import BUILD_RESULT

	evaluator = Mock()
	evaluator.have_resources.return_value = True
	evaluator.need_collector_connection = True
	evaluator.area_builder.build_road_connection.return_value = False
	assert BuildingEvaluator.execute(evaluator) == (BUILD_RESULT.IMPOSSIBLE, None)
	evaluator.builder.execute.assert_not_called()


@game_test()
def test_expanding_range_registers_newly_claimed_building_only_once(s, p):
	area, free = area_for(s, p)
	settlement, island = area.settlement, area.island
	coords = free[0]
	# Reclaim a tile that lost coverage when a storage building was destroyed.
	island.ground_map[coords].settlement = None
	del settlement.ground_map[coords]
	settlement.buildability_cache.modify_area([coords])
	# A new building whose footprint is part of the land being reclaimed. The
	# range assignment registers it before Island.add_building finishes.
	lookout = Entities.buildings[BUILDINGS.LOOKOUT](session=s, x=coords[0], y=coords[1],
	          rotation=45, owner=None, island=island, action_set_id=None, instance=None)
	lookout.owner, lookout.settlement = p, settlement
	lookout.initialize()
	island.add_building(lookout, p)
	assert settlement.buildings.count(lookout) == 1
	assert settlement.buildings_by_id[BUILDINGS.LOOKOUT].count(lookout) == 1
	lookout.remove()
	assert lookout not in settlement.buildings


@game_test()
def test_lost_territory_is_removed_from_cached_building_sites(s, p):
	area, coords = area_for(s, p)
	coords = coords[0]
	cache = area.settlement.buildability_cache
	assert coords in cache.coords_set
	tile = area.settlement.ground_map.pop(coords)
	tile.settlement = None
	cache.modify_area([coords])
	assert coords not in cache.coords_set
	assert coords not in cache.cache[(1, 1)]
	# Reclaiming it makes the tile available again.
	tile.settlement = area.settlement
	area.settlement.ground_map[coords] = tile
	cache.modify_area([coords])
	assert coords in cache.coords_set
