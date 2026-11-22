# SPDX-License-Identifier: GPL-2.0-or-later
from unittest.mock import Mock

from horizons.command.building import Build, Tear
from horizons.constants import BUILDINGS
from horizons.util.pathfinding.pather import RoadPather
from tests.game import game_test, settle


@game_test()
def test_cached_carrier_path_tracks_actual_road_build_and_demolition(s, p):
	settlement, island = settle(s)
	home = settlement.warehouse
	target = Build(BUILDINGS.LUMBERJACK, 30, 25, island, settlement=settlement)(p)
	assert target
	unit = Mock(position=home.position.origin)
	path = RoadPather(unit, session=s)
	assert path._find_path(home, target.loading_area) is None
	assert path._find_path(home, target.loading_area) is None
	roads = [Build(BUILDINGS.TRAIL, 30, y, island, settlement=settlement)(p) for y in (23, 24)]
	assert all(roads)
	first = path._find_path(home, target.loading_area)
	assert first
	assert path._find_path(home, target.loading_area) == first
	Tear(roads[0]).execute(s)
	assert path._find_path(home, target.loading_area) is None
	replacement = Build(BUILDINGS.TRAIL, 30, 23, island, settlement=settlement)(p)
	assert replacement
	assert path._find_path(home, target.loading_area)


@game_test()
def test_routes_are_rebuilt_from_the_loaded_road_network(s, p):
	from horizons.util.worldobject import WorldObject
	from tests.game import saveload

	settlement, island = settle(s)
	home = settlement.warehouse
	target = Build(BUILDINGS.LUMBERJACK, 30, 25, island, settlement=settlement)(p)
	for y in (23, 24):
		assert Build(BUILDINGS.TRAIL, 30, y, island, settlement=settlement)(p)
	unit = Mock(position=home.position.origin)
	path = RoadPather(unit, session=s)
	before = path._find_path(home, target.loading_area)
	assert path._find_path(home, target.loading_area) == before
	assert before and island.path_nodes.road_cache_hits
	home_id, target_id = home.worldid, target.worldid
	s = saveload(s)
	home, target = WorldObject.get_object_by_id(home_id), WorldObject.get_object_by_id(target_id)
	unit = Mock(position=home.position.origin)
	path = RoadPather(unit, session=s)
	assert path._find_path(home, target.loading_area) == before
	Tear(home.island.get_tile_tuple((30, 23)).object).execute(s)
	assert path._find_path(home, target.loading_area) is None
