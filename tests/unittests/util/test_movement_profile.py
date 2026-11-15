# SPDX-License-Identifier: GPL-2.0-or-later
from types import SimpleNamespace

import pytest

from horizons.scheduler import Scheduler
from horizons.util.movementprofile import MovementProfile, distribution
from horizons.util.shapes import Point
from horizons.world.units import UnitClass
from horizons.world.units.movingobject import MovingObject


def setup(visible=False):
	session = SimpleNamespace(timer=SimpleNamespace(tick_func_call=[lambda tick:None]), view=SimpleNamespace(visible_test=lambda margin: lambda x,y:visible))
	engine = SimpleNamespace(pump=[lambda:None])
	return session, engine


def test_counterfactual_requires_explicit_opt_in():
	session, engine = setup()
	with pytest.raises(ValueError, match='explicit opt-in'):
		MovementProfile(session, engine, mode='offscreen')


def test_closing_restores_hooks_and_preserves_new_callbacks():
	session, engine = setup()
	original_tick = Scheduler.tick
	original = list(engine.pump)
	original_callbacks = list(session.timer.tick_func_call)
	profile = MovementProfile(session, engine, mode='frames-only')
	profile.start()
	extra = lambda:None
	engine.pump.append(extra)
	session.timer.tick_func_call[0](42)
	session.timer.tick_func_call.append(extra)
	profile.stop()
	assert profile.report()['frame_intervals']['count'] == 0
	assert profile.report()['groups'][0]['calls'] == 1
	profile.close(restore=False)
	assert engine.pump == original+[extra]
	assert session.timer.tick_func_call == original_callbacks+[extra]
	assert Scheduler.tick is original_tick


class Actor:
	id = -1
	is_ship = False
	def __init__(self):
		self.position, self._next_target = Point(0,0), Point(1,1)


@pytest.mark.parametrize('mode', ['offscreen','offscreen-light'])
def test_offscreen_experiment_does_not_change_logical_movement_state(mode):
	session, engine = setup()
	actor = Actor()
	before = dict(vars(actor))
	profile = MovementProfile(session, engine, mode=mode, allow_experiment=True)
	profile.start()
	try:
		assert MovingObject._update_graphics_movement(actor,(12,17)) is True
		assert vars(actor) == before
		profile.stop()
		rows = profile.report()['groups']
		assert len(rows) == 1 and rows[0]['skipped'] == 1
	finally:
		profile.close(restore=False)


def test_visible_actor_preserves_visual_operation_order(monkeypatch):
	session, engine = setup(visible=True)
	actor = Actor()
	actor._action_set_id, actor._move_action = 'test', 'move'
	trace = []
	monkeypatch.setattr(UnitClass,'ensure_action_loaded',lambda *args:trace.append('load'))
	actor._create_graphics_route = lambda:trace.append('route')
	actor.act = lambda action:trace.append('animation')
	actor._follow_graphics_route = lambda velocity:trace.append(('follow',velocity))
	profile = MovementProfile(session, engine, mode='offscreen', allow_experiment=True)
	profile.start()
	try:
		assert MovingObject._update_graphics_movement(actor,(12,17)) is True
		assert trace == ['load','route','animation',('follow',(12,17))]
	finally:
		profile.close(restore=False)


def test_frame_percentiles_are_reported_in_milliseconds():
	assert distribution([1_000_000,3_000_000,2_000_000]) == {
		'count':3,'mean_ms':2,'p95_ms':3,'p99_ms':3,'max_ms':3}


def test_tick_cprofile_captures_bound_callbacks():
	import cProfile
	import pstats
	session, engine = setup()
	seen = []
	def callback(tick):
		seen.append(tick)
	session.timer.tick_func_call = [callback]
	cpu = cProfile.Profile()
	profile = MovementProfile(session, engine, mode='frames-only', cpu_profile=cpu)
	profile.start()
	try:
		for tick in range(3):
			session.timer.tick_func_call[0](tick)
	finally:
		profile.close(restore=False)
	assert seen == [0,1,2]
	stats = pstats.Stats(cpu).stats
	assert next(v[1] for k,v in stats.items() if k[2]=='callback') == 3
