# SPDX-License-Identifier: GPL-2.0-or-later
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

import pytest

from horizons.util.pathfinding.pather import RoadPather
from horizons.util.pathfinding.pathfinding import FindPath
from horizons.util.pathfinding.pathnodes import IslandPathNodes
from horizons.util.shapes import Point, Rect


@pytest.fixture
def road_pather(monkeypatch):
	island = MagicMock()
	island.__iter__.return_value = []
	island.path_nodes = IslandPathNodes(island)
	unit = Mock(position=Point(0, 0))
	session = SimpleNamespace(world=SimpleNamespace(get_island=lambda point: island))
	pather = RoadPather(unit, session=session)
	original = FindPath.__call__
	calls = []
	def counted(*args, **kwargs):
		calls.append(1)
		return original(*args, **kwargs)
	monkeypatch.setattr(FindPath, '__call__', counted)
	return pather, island.path_nodes, calls, unit


def road(x, length=1):
	return SimpleNamespace(position=Rect(Point(x, 0), length - 1, 0))


def test_collectors_share_paths_without_sharing_mutable_lists(road_pather):
	pather, nodes, calls, unit = road_pather
	nodes.register_road(road(0, 8))
	path = pather._find_path(Point(0, 0), Point(7, 0))
	assert path == [(x, 0) for x in range(8)]
	path.clear()
	other = RoadPather(unit, session=pather.session)
	assert other._find_path(Point(0, 0), Point(7, 0)) == [(x, 0) for x in range(8)]
	assert len(calls) == 1


def test_failed_search_is_retried_after_road_construction(road_pather):
	pather, nodes, calls, _ = road_pather
	nodes.register_road(road(0, 3))
	nodes.register_road(road(4, 4))
	assert pather._find_path(Point(0, 0), Point(7, 0)) is None
	assert pather._find_path(Point(0, 0), Point(7, 0)) is None
	assert len(calls) == 1
	nodes.register_road(road(3))
	assert pather._find_path(Point(0, 0), Point(7, 0))
	assert len(calls) == 2


def test_demolished_road_invalidates_a_cached_route(road_pather):
	pather, nodes, calls, _ = road_pather
	nodes.register_road(road(0, 8))
	assert pather._find_path(Point(0, 0), Point(7, 0))
	nodes.unregister_road(road(3))
	assert pather._find_path(Point(0, 0), Point(7, 0)) is None
	assert len(calls) == 2


def test_cache_is_bounded_and_a_moved_destination_is_a_new_query(road_pather):
	pather, nodes, calls, _ = road_pather
	pather.ROAD_CACHE_SIZE = 2
	nodes.register_road(road(0, 8))
	for x in (3, 4, 5):
		assert pather._find_path(Point(0, 0), Point(x, 0))
	assert len(nodes.road_paths) == 2
	assert pather._find_path(Point(0, 0), Point(3, 0))
	assert len(calls) == 4


def test_temporary_blockers_do_not_use_the_static_cache(road_pather, monkeypatch):
	pather, nodes, calls, _ = road_pather
	nodes.register_road(road(0, 8))
	assert pather._find_path(Point(0, 0), Point(7, 0))
	monkeypatch.setattr(pather, '_get_blocked_coords', lambda: {(3, 0)})
	assert pather._find_path(Point(0, 0), Point(7, 0)) is None
	monkeypatch.setattr(pather, '_get_blocked_coords', lambda: set())
	assert pather._find_path(Point(0, 0), Point(7, 0))
	assert len(calls) == 2
