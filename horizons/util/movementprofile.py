# SPDX-License-Identifier: GPL-2.0-or-later
"""Opt-in real-engine diagnostics. Never installed by normal game startup.

The offscreen mode is a fixed-camera counterfactual, not a gameplay optimization.
Frame intervals include rendering, input and frame limiting; they are not GPU time.
All movement/scheduler group timings are inclusive and must not be added together.
"""
from collections import defaultdict
from time import perf_counter_ns, process_time_ns, thread_time_ns
from unittest.mock import patch
import weakref

from horizons.constants import UNITS
from horizons.world.concreteobject import ConcreteObject
from horizons.world.units.movingobject import MovingObject


def distribution(values):
	if not values:
		return {'count': 0}
	ordered = sorted(values)
	return {'count': len(values), 'mean_ms': sum(values)/len(values)/1e6,
	        'p95_ms': ordered[min(len(values)-1, int(len(values)*.95))]/1e6,
	        'p99_ms': ordered[min(len(values)-1, int(len(values)*.99))]/1e6,
	        'max_ms': ordered[-1]/1e6}


class MovementProfile:
	MODES = ('baseline', 'offscreen', 'offscreen-light', 'frames-only')

	def __init__(self, session, fife_wrapper, mode='baseline', allow_experiment=False, cpu_profile=None):
		if mode not in self.MODES:
			raise ValueError(mode)
		if mode.startswith('offscreen') and not allow_experiment:
			raise ValueError('offscreen counterfactual requires explicit opt-in')
		self.session, self.fife, self.mode = session, fife_wrapper, mode
		self.active = False
		self.cpu_profile = cpu_profile
		self._patches = []
		self._tick_hooks = {}
		self._contexts = {}
		self._skipped = weakref.WeakSet()
		self.groups = defaultdict(lambda: [0, 0, 0, 0]) # calls, wall ns, thread CPU ns, skipped
		self.frames, self.engine_intervals, self.python_intervals = [], [], []
		self._head = self._tail = None
		self._visible = session.view.visible_test(3)
		self._end_wall = self._end_thread = None

	def _context(self, unit):
		cached = self._contexts.get(id(unit))
		if cached is not None:
			return cached
		kind = 'ship' if getattr(type(unit), 'is_ship', False) else 'ground'
		if getattr(type(unit), 'id', None) in UNITS.WILD_ANIMALS:
			kind = 'wild_animal'
		elif kind == 'ground' and hasattr(unit, 'home_building'):
			kind = 'collector'
		pos, target = unit.position, unit._next_target
		visible = self._visible(pos.x, pos.y) or (target is not None and self._visible(target.x, target.y))
		return kind, bool(visible)

	def _record(self, key, wall, cpu):
		end_wall = self._end_wall or perf_counter_ns()
		end_cpu = self._end_thread or thread_time_ns()
		entry = self.groups[key]
		entry[0] += 1
		entry[1] += max(0, end_wall-wall)
		entry[2] += max(0, end_cpu-cpu)

	def _watch(self, cls, method, name, graphical=False):
		original = getattr(cls, method)
		profiler = self
		def measured(unit, *args, **kwargs):
			if not profiler.active or (cls is ConcreteObject and not isinstance(unit, MovingObject)):
				return original(unit, *args, **kwargs)
			kind, visible = profiler._context(unit)
			key = (name, kind, 'visible' if visible else 'offscreen')
			if graphical and profiler.mode.startswith('offscreen') and not visible:
				profiler._skipped.add(unit)
				profiler.groups[key][0] += 1
				profiler.groups[key][3] += 1
				if method == '_update_graphics_movement':
					return unit._next_target.x != unit.position.x and unit._next_target.y != unit.position.y
				return None
			if profiler.mode == 'offscreen-light':
				return original(unit, *args, **kwargs)
			wall, cpu = perf_counter_ns(), thread_time_ns()
			previous = profiler._contexts.get(id(unit))
			if method == '_move_tick':
				profiler._contexts[id(unit)] = kind, visible
			try:
				return original(unit, *args, **kwargs)
			finally:
				profiler._record(key, wall, cpu)
				if method == '_move_tick':
					if previous is None:
						profiler._contexts.pop(id(unit), None)
					else:
						profiler._contexts[id(unit)] = previous
		p = patch.object(cls, method, measured)
		p.start()
		self._patches.append(p)

	def start(self):
		if self.active or self._patches:
			raise RuntimeError('profile already installed')
		self.active = True
		self.start_wall, self.start_cpu = perf_counter_ns(), process_time_ns()
		# Replace rather than mutate the list currently being iterated by Fife.loop.
		self.fife.pump = [self._frame_head, *self.fife.pump, self._frame_tail]
		# Timer retains bound callbacks from session construction. Patching the
		# Scheduler class afterwards would miss those existing callbacks.
		def measured_tick(original):
			def tick(tick_id):
				if not self.active:
					return original(tick_id)
				wall, cpu = perf_counter_ns(), thread_time_ns()
				try:
					if self.cpu_profile is not None:
						return self.cpu_profile.runcall(original, tick_id)
					return original(tick_id)
				finally:
					self._record(('simulation_tick', 'all', 'all'), wall, cpu)
			return tick
		for original in self.session.timer.tick_func_call:
			self._tick_hooks[measured_tick(original)] = original
		self.session.timer.tick_func_call = list(self._tick_hooks)
		if self.mode != 'frames-only':
			for method, name, graphical in (
				('_move_tick', 'movement_inclusive', False),
				('_sync_graphics_position', 'position_sync', True),
				('_update_graphics_movement', 'graphics_update_inclusive', True),
				('_create_graphics_route', 'route_creation', False),
				('_follow_graphics_route', 'follow', False),
				('_stand_still', 'stand_still', True)):
				if self.mode != 'offscreen-light' or graphical:
					self._watch(MovingObject, method, name, graphical)
			if self.mode != 'offscreen-light':
				self._watch(ConcreteObject, 'act', 'animation', False)

	def _frame_head(self):
		if not self.active:
			return
		now = perf_counter_ns()
		if self._head is not None:
			self.frames.append(now-self._head)
		if self._tail is not None:
			self.engine_intervals.append(now-self._tail)
		self._head = now
		self._visible = self.session.view.visible_test(3)

	def _frame_tail(self):
		if not self.active or self._head is None:
			return
		self._tail = perf_counter_ns()
		self.python_intervals.append(self._tail-self._head)

	def stop(self):
		if not self.active:
			raise RuntimeError('profile is not active')
		self._end_wall, self._end_thread = perf_counter_ns(), thread_time_ns()
		self.end_cpu = process_time_ns()
		self.active = False

	def report(self):
		if self.active or self._end_wall is None:
			raise RuntimeError('stop before reporting')
		rows = []
		for (name, kind, visibility), (calls, wall, cpu, skipped) in sorted(self.groups.items()):
			rows.append(dict(group=name, unit=kind, visibility=visibility, calls=calls,
			                 wall_ms=wall/1e6, main_thread_cpu_ms=cpu/1e6, skipped=skipped))
		return dict(mode=self.mode, wall_seconds=(self._end_wall-self.start_wall)/1e9,
		            process_cpu_seconds=(self.end_cpu-self.start_cpu)/1e9,
		            frame_intervals=distribution(self.frames),
		            engine_intervals=distribution(self.engine_intervals),
		            python_callbacks=distribution(self.python_intervals),
		            observed_fps=(len(self.frames)*1e9/sum(self.frames) if self.frames else None),
		            groups=rows, skipped_units=len(self._skipped))

	def close(self, restore=True):
		if self.active:
			self.stop()
		for p in reversed(self._patches):
			p.stop()
		self._patches.clear()
		self.session.timer.tick_func_call = [self._tick_hooks.get(f, f)
		                                    for f in self.session.timer.tick_func_call]
		self._tick_hooks.clear()
		self.fife.pump = [f for f in self.fife.pump if f not in (self._frame_head, self._frame_tail)]
		if restore:
			# Counterfactual windows use fixed cameras and end paused. Restore visuals
			# before returning control; never leave stale model positions in a session.
			from fife import fife
			for unit in list(self._skipped):
				if getattr(unit, 'session', None) is not self.session or unit._instance is None:
					continue
				pos = fife.ExactModelCoordinate(unit.position.x, unit.position.y, 0)
				unit._instance.getLocationRef().setExactLayerCoordinates(pos)
				if unit.is_moving() and unit._next_target is not None:
					unit._update_graphics_movement(unit.get_unit_velocity())
				else:
					unit._stand_still()
		self._skipped.clear()
