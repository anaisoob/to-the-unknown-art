# SPDX-License-Identifier: GPL-2.0-or-later
"""Explicit opt-in fixed-camera diagnostics on a disposable copy of a real save."""
import cProfile
import hashlib
import json
import os
import platform
import pstats
import time
from pathlib import Path

from horizons.component.collectingcomponent import CollectingComponent
from horizons.component.healthcomponent import HealthComponent
from horizons.component.storagecomponent import StorageComponent
from horizons.constants import GAME_SPEED
from horizons.scheduler import Scheduler
from horizons.util.movementprofile import MovementProfile
from horizons.util.shapes import Point
from tests.gui import cooperative, gui_test


def logical_snapshot(session):
	"""No native positions, animation clocks, camera state or diagnostic counters."""
	buildings = [b for island in session.world.islands for b in island.buildings]
	units = {s.worldid: s for s in session.world.ships}
	for ref in session.world.ground_unit_map.values():
		unit = ref()
		if unit is not None:
			units[unit.worldid] = unit
	for building in buildings:
		collecting = building.get_component(CollectingComponent)
		if collecting is not None:
			for unit in collecting.get_local_collectors():
				units[unit.worldid] = unit
	rows = []
	for obj in sorted(buildings + list(units.values()) + list(session.world.players) + list(session.world.settlements), key=lambda o:o.worldid):
		storage, health = obj.get_component(StorageComponent), obj.get_component(HealthComponent)
		position = getattr(obj, 'position', None)
		position = position.origin.to_tuple() if hasattr(position, 'origin') else position.to_tuple() if position is not None else None
		job = getattr(obj, 'job', None)
		rows.append((obj.worldid, getattr(type(obj), 'id', None), position,
		             getattr(obj, 'level', None), health.health if health else None,
		             sorted(storage.inventory._storage.items()) if storage else None,
		             getattr(job.object, 'worldid', None) if job else None,
		             list(job.reslist) if job else None,
		             str(getattr(obj, 'state', None)) if obj.worldid in units else None))
	return dict(objects=rows, random=session.random.getstate())


def record_snapshot(session, result, name, output):
	encoded = json.dumps(logical_snapshot(session), sort_keys=True)
	result['logical_'+name+'_sha256'] = hashlib.sha256(encoded.encode()).hexdigest()
	output.with_suffix('.'+name+'.json').write_text(encoded+'\n')


@gui_test(timeout=240)
def test_real_engine_movement_profile(gui):
	if os.environ.get('UH_MOVEMENT_DIAGNOSTICS') != '1':
		raise RuntimeError('diagnostics require UH_MOVEMENT_DIAGNOSTICS=1 and a copied save')
	import horizons.globals

	session = gui.session
	session.speed_set(0)
	speed = int(os.environ.get('UH_MOVEMENT_SPEED', '20'))
	scene = os.environ.get('UH_MOVEMENT_SCENE', 'city')
	mode = os.environ.get('UH_MOVEMENT_MODE', 'baseline')
	seconds = int(os.environ.get('UH_MOVEMENT_SECONDS', '60'))
	output = Path(os.environ['UH_MOVEMENT_OUTPUT'])
	output.parent.mkdir(parents=True, exist_ok=True)
	assert speed in (1, 6, 20) and scene in ('city', 'sea') and seconds > 0
	gui.select([])
	own = sorted((s for s in session.world.ships if s.owner is session.world.player), key=lambda s:s.worldid)
	assert own
	ship = own[0]
	water = [p for p in session.world.water if session.world.water_body[p] == session.world.sea_number]
	target = max(water, key=lambda p:(ship.position.distance(Point(*p)), p))
	order = {'ship':ship.worldid, 'source':ship.position.to_tuple(), 'target':target}
	ship.go(*target)
	city = max((s for s in session.world.settlements if s.warehouse is not None), key=lambda s:(len(s.buildings), s.worldid))
	camera = city.warehouse.position.center if scene == 'city' else ship.position
	session.view.center(camera.x, camera.y)
	session.view.zoom = 1.0
	profile = MovementProfile(session, horizons.globals.fife, mode, allow_experiment=True)
	cpu_profile = cProfile.Profile() if os.environ.get('UH_MOVEMENT_CPROFILE') else None
	result = dict(speed=speed, scene=scene, seconds=seconds, mode=mode, order=order,
	              camera=(camera.x, camera.y), initial_tick=Scheduler().cur_tick,
	              software_rendering=os.environ.get('LIBGL_ALWAYS_SOFTWARE')=='1',
	              python=platform.python_version(), profiling=bool(cpu_profile),
	              frame_limit=horizons.globals.fife.get_fife_setting('FrameLimit'))
	finished = []
	def end():
		profile.stop()
		if cpu_profile:
			cpu_profile.disable()
		session.speed_set(0)
		result['end_tick'] = Scheduler().cur_tick
		record_snapshot(session, result, 'end', output)
		finished.append(True)
	def begin():
		result['start_tick'] = Scheduler().cur_tick
		record_snapshot(session, result, 'start', output)
		profile.start()
		if cpu_profile:
			cpu_profile.enable()
		Scheduler().add_new_object(end, profile, run_in=seconds*GAME_SPEED.TICKS_PER_SECOND)
	warmed = []
	def warmup_done():
		session.speed_set(0)
		warmed.append(True)
	Scheduler().add_new_object(warmup_done, profile, run_in=5*GAME_SPEED.TICKS_PER_SECOND)
	session.speed_set(speed*GAME_SPEED.TICKS_PER_SECOND)
	try:
		while not warmed:
			cooperative.schedule()
		# Let native animations/rendering settle while the logical world is paused.
		for _ in range(10):
			cooperative.schedule()
		begin()
		session.speed_set(speed*GAME_SPEED.TICKS_PER_SECOND)
		session.timer.tick_next_time = time.time()

		while not finished:
			cooperative.schedule()
		result.update(profile.report())
		output.write_text(json.dumps(result, indent=2)+'\n')
		if cpu_profile:
			cpu_profile.dump_stats(str(output.with_suffix('.prof')))
			with output.with_suffix('.calls.txt').open('w') as stream:
				pstats.Stats(cpu_profile, stream=stream).strip_dirs().sort_stats('cumulative').print_stats(60)
		print('Movement profile:',output, 'frames:',result['frame_intervals']['count'], flush=True)
	finally:
		profile.close()
