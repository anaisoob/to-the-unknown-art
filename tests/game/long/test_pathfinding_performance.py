# SPDX-License-Identifier: GPL-2.0-or-later
"""Opt-in repeatable 20-minute AI-war benchmark, without timing thresholds.

Set UH_PERF_DIR and UH_PERF_LABEL to retain JSON; UH_PERF_CPROFILE=1 adds CPU stats.
Run this file with --long-tests -s, on each revision using the same Python/runtime.
"""
import cProfile
import hashlib
import json
import os
import pstats
import random
import subprocess
from contextlib import ExitStack
from functools import partial
from pathlib import Path
from time import perf_counter, process_time
from unittest.mock import Mock, patch

import pytest

from horizons.command.diplomacy import AddEnemyPair
from horizons.util.pathfinding.pather import AbstractPather, RoadPather, ShipPather
from horizons.util.pathfinding.pathfinding import FindPath
from horizons.util.random_map import generate_map_from_seed
from horizons.util.shapes import Point
from tests.game import game_test


@pytest.mark.long
@pytest.mark.parametrize('seed', [6])
def test_pathfinding_ai_war(seed):
	output = Path(os.environ.get('UH_PERF_DIR', '/tmp/ttu-pathfinding-benchmark'))
	output.mkdir(parents=True, exist_ok=True)
	label = os.environ.get('UH_PERF_LABEL', 'run')
	timings = {}
	original = AbstractPather.calc_path
	def measured(pather, *args, **kwargs):
		start = perf_counter()
		try:
			return original(pather, *args, **kwargs)
		finally:
			timings.setdefault(type(pather).__name__, []).append(perf_counter() - start)
	profile = cProfile.Profile() if os.environ.get('UH_PERF_CPROFILE') else None
	result = {'seed': seed, 'game_seconds': 1200, 'war_from_minute': 5}
	@game_test(mapgen=partial(generate_map_from_seed, seed), human_player=False,
	           ai_players=2, timeout=10 * 60)
	def play(session, _):
		for minute in range(1, 21):
			if minute == 6:
				ais = [p for p in session.world.players if hasattr(p, 'navy_planner')]
				AddEnemyPair(*ais).execute(session)
			session.run(seconds=60)
			if minute % 5 == 0:
				print(f'{label}: simulated {minute} minutes', flush=True)
		state = [(b.id, b.position.origin.to_tuple(), b.owner.worldid if b.owner else None)
		         for island in session.world.islands for b in island.buildings]
		state += [('ship', s.id, s.position.to_tuple(), s.owner.worldid if s.owner else None)
		          for s in session.world.ships]
		result['state_sha256'] = hashlib.sha256(repr(state).encode()).hexdigest()
		result['rng_sha256'] = hashlib.sha256(repr(session.random.getstate()).encode()).hexdigest()
		result['buildings'] = sum(len(i.buildings) for i in session.world.islands)
		result['ships'] = len(session.world.ships)
		result['road_cache'] = {'hits': sum(i.path_nodes.road_cache_hits for i in session.world.islands),
		                        'misses': sum(i.path_nodes.road_cache_misses for i in session.world.islands)}
	wall, cpu = perf_counter(), process_time()
	if profile:
		profile.enable()
	try:
		with ExitStack() as patches:
			patches.enter_context(patch.object(AbstractPather, 'calc_path', measured))
			if os.environ.get('UH_PERF_REFERENCE'):
				patches.enter_context(patch.object(FindPath, 'execute', reference_finder().execute))
				patches.enter_context(patch.object(RoadPather, '_find_path', AbstractPather._find_path))
				def original_water_path(pather, source, destination, blocked):
					return FindPath()(source, destination, pather._get_path_nodes(), blocked,
					                  pather.move_diagonal, pather.make_target_walkable)
				patches.enter_context(patch.object(ShipPather, '_find_water_path', original_water_path))
			play()
	finally:
		if profile:
			profile.disable()
			profile.dump_stats(str(output / f'{label}.prof'))
			with (output / f'{label}-calls.txt').open('w') as stream:
				pstats.Stats(profile, stream=stream).strip_dirs().sort_stats('cumulative').print_stats(45)
		result.update(cpu_seconds=process_time()-cpu, wall_seconds=perf_counter()-wall)
		result['path_queries'] = {}
		for name, values in timings.items():
			values.sort()
			result['path_queries'][name] = {'calls': len(values), 'seconds': sum(values),
			    'max_ms': values[-1]*1000, 'p95_ms': values[min(len(values)-1, int(len(values)*.95))]*1000,
			    'p99_ms': values[min(len(values)-1, int(len(values)*.99))]*1000}
		(output / f'{label}.json').write_text(json.dumps(result, indent=2)+'\n')
		print(result, flush=True)


def reference_finder():
	"""Compare against the exact branch base, independent of a moving local/main."""
	source = subprocess.check_output(['git', 'show', '178d2806a:horizons/util/pathfinding/pathfinding.py'], text=True)
	namespace = {}
	exec(compile(source, '<reference-pathfinding-178d2806a>', 'exec'), namespace)
	return namespace['FindPath']


@pytest.mark.long
def test_long_ship_searches():
	output = Path(os.environ.get('UH_PERF_DIR', '/tmp/ttu-pathfinding-benchmark'))
	output.mkdir(parents=True, exist_ok=True)
	reference = reference_finder()
	measurements = {'reference': [], 'optimized': []}
	@game_test(mapgen=partial(generate_map_from_seed, 6), human_player=False, ai_players=2)
	def play(session, _):
		water = sorted(p for p in session.world.water if session.world.water_body[p] == session.world.sea_number)
		rng = random.Random(91)
		unit = Mock(position=Point(0, 0))
		pather = ShipPather(unit, session=session)
		for sample in range(40):
			start, end = rng.sample(water, 2)
			paths = {}
			# Alternate ordering to avoid giving one implementation every warm run.
			order = [('reference', reference), ('optimized', FindPath)]
			if sample % 2:
				order.reverse()
			for name, finder in order:
				before = process_time()
				if name == 'reference':
					paths[name] = finder()(Point(*start), Point(*end), session.world.water,
					                       diagonal=True, make_target_walkable=False)
				else:
					paths[name] = pather._find_water_path(Point(*start), Point(*end), set())
				measurements[name].append((process_time() - before) * 1000)
			assert paths['reference'] == paths['optimized'], (start, end)
	play()
	report = {}
	for name, values in measurements.items():
		values.sort()
		report[name] = {'calls': len(values), 'total_ms': sum(values), 'max_ms': max(values),
		                    'p95_ms': values[int(len(values)*.95)]}
	(output/'long-ship-searches.json').write_text(json.dumps(report, indent=2)+'\n')
	print(report, flush=True)


@pytest.mark.long
def test_weighted_routes_match_reference():
	"""Different footprints, fractional costs, blockers and unreachable destinations."""
	from horizons.util.shapes import Circle, Rect

	reference = reference_finder()
	rng = random.Random(57)
	for sample in range(2000):
		nodes = {(x, y): rng.choice((1.0, 1.25, 3.5)) for x in range(10) for y in range(10)
		         if rng.random() > .23}
		start = Point(rng.randrange(10), rng.randrange(10))
		end = Point(rng.randrange(10), rng.randrange(10))
		if sample % 3 == 0:
			start = Rect(start, 1, 1)
		if sample % 4 == 0:
			end = Circle(end, 1)
		elif sample % 4 == 1:
			end = Rect(end, 1, 1)
		blocked = {(rng.randrange(10), rng.randrange(10)) for _ in range(6)}
		kwargs = {'diagonal': bool(sample % 2), 'make_target_walkable': bool(sample % 3)}
		assert reference()(start, end, nodes, blocked, **kwargs) == FindPath()(start, end, nodes, blocked, **kwargs), sample
