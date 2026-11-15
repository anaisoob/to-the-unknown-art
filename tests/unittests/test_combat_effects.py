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

"""The animations of combateffects are removed while they still show nothing.

An effect is removed when it has been shown for its duration. As an animation played
once comes to its end, the engine may show its first frame again for a moment (a
sunk ship came back for a moment). So every animation goes on with empty frames
for a while after its duration, and the effect is gone before that runs out.
"""

import glob
import os

import pytest
from PIL import Image

from horizons.util.loaders.loader import GeneralLoader
from horizons.world import combateffects

TAIL = 0.5 # seconds of empty frames at least (an update every 0.05 s, at up to 10x speed)

ANIMATIONS = [(f'content/gfx/units/effects/as_combatfx0/{action}', duration)
              for action, duration in combateffects.DURATIONS.items()]
ANIMATIONS += [(folder, combateffects.SINK_DURATION)
               for folder in sorted(glob.glob('content/gfx/units/ships/*/as_*/sink'))]


def test_every_ship_can_sink():
	ships = sorted(glob.glob('content/gfx/units/ships/*/as_*'))
	assert ships
	assert [os.path.dirname(folder) for folder, _ in ANIMATIONS if '/ships/' in folder] == ships


@pytest.mark.parametrize('folder', sorted(glob.glob('content/gfx/units/ships/*/as_*/sink')))
def test_sinking_keeps_the_initial_silhouette_and_leaves_ripples(folder):
	"""Replacing a ship must not cut its hull immediately; water remains after it sinks."""
	for rotation, frames in GeneralLoader._load_rotation(folder).items():
		ordered = sorted(frames.items(), key=lambda item: item[1])
		idle_path = glob.glob(os.path.join(os.path.dirname(folder), 'idle', str(rotation), '*.png'))[0]
		with Image.open(idle_path) as idle, Image.open(ordered[0][0]) as first:
			assert first.getchannel('A').tobytes() == idle.getchannel('A').tobytes()
			# Ignore the faint shadow extending beyond the actual hull.
			bottom = idle.getchannel('A').point(lambda alpha: 255 if alpha > 128 else 0).getbbox()[3]
			width = idle.width
		late_path = next(path for path, end in ordered if end > 3.5)
		with Image.open(late_path) as late:
			bounds = late.getchannel('A').getbbox()
			assert bounds is not None # the wake outlives the ship
			assert bounds[1] >= bottom - width * 0.25 # only water-level foam, no mast or sails
			assert 0 < bounds[0] < bounds[2] < late.width
			assert 0 < bounds[1] < bounds[3] < late.height # the expanding rings are not cropped


@pytest.mark.parametrize('folder,duration', ANIMATIONS)
def test_empty_frames_follow_the_effect(folder, duration):
	rotations = GeneralLoader._load_rotation(folder)
	assert set(rotations) == set(range(0, 360, 45))
	for frames in rotations.values():
		ends = sorted(frames.items(), key=lambda item: item[1])
		total = ends[-1][1]
		assert total >= duration + TAIL - 1e-6
		step = total / len(ends)
		for path, end in ends:
			if end - step >= duration - 1e-6: # starts once the effect is over
				with Image.open(path) as image:
					assert image.getchannel('A').getbbox() is None, path


def test_decoration_is_no_world_object():
	"""Clicking or dragging over an effect or a sinking ship finds no game object
	(their FIFE instances are named e.g. 'combatfx_wreck_3', not by a world id)."""
	from unittest import mock

	from horizons.util.worldobject import WorldObject
	for name in ('combatfx_wreck_3', 'combatfx_7', 'foam_12', ''):
		instance = mock.Mock()
		instance.getName.return_value = name
		assert WorldObject.of_fife_instance(instance) is None


def test_collapse_fades_in_real_time_and_is_removed_on_exit(monkeypatch):
	from types import SimpleNamespace
	from unittest.mock import Mock

	effects = object.__new__(combateffects.CombatEffects)
	effects.session = SimpleNamespace(timer=SimpleNamespace(ticks_per_second=0))
	effects.effects = []
	instance, layer = Mock(), Mock()
	effects.collapses = [[instance, 0.0, 0.75, layer]]
	effects._last_update = 10.0
	monkeypatch.setattr(combateffects.time, 'monotonic', lambda: 10.25)
	effects._update()
	assert effects.collapses[0][1] == 0 # paused, no fade or disappearance
	instance.get2dGfxVisual.assert_not_called()
	# at 20x it still takes real seconds (a fast game must not swallow the collapse)
	effects.session.timer.ticks_per_second = 20 * combateffects.GAME_SPEED.TICKS_PER_SECOND
	monkeypatch.setattr(combateffects.time, 'monotonic', lambda: 10.5)
	effects._update()
	assert effects.collapses and effects.collapses[0][1] == 0.25
	effects.session.timer.ticks_per_second = combateffects.GAME_SPEED.TICKS_PER_SECOND
	for instant in (10.75, 11.0, 11.25):
		monkeypatch.setattr(combateffects.time, 'monotonic', lambda instant=instant: instant)
		effects._update()
	assert not effects.collapses
	layer.deleteInstance.assert_called_once_with(instance)
	# Leaving a game during a collapse must also release the decorative copy.
	effects.collapses = [[instance, 0.0, 0.75, layer]]
	monkeypatch.setattr(combateffects, 'ExtScheduler', Mock())
	effects.end()
	assert not effects.collapses
	assert layer.deleteInstance.call_count == 2


@pytest.mark.parametrize('building,water,expected', [
	(True, False, 'building_hit'), (False, False, 'ground_hit'), (False, True, 'splash'),
])
def test_land_hits_are_distinct_from_sea_hits(building, water, expected, monkeypatch):
	from unittest.mock import Mock

	from horizons.util.shapes import Point, Rect

	effects = object.__new__(combateffects.CombatEffects)
	effects.active = True
	effects.near_view = lambda x, y: True
	effects._over_water = lambda position: water
	effects.show = Mock()
	monkeypatch.setattr(combateffects.AmbientSoundComponent, 'play_ambient_once', Mock())
	target = Mock(is_building=True, position=Rect(Point(10, 10), 2, 2)) if building else None
	point = Point(10, 11)
	effects.impact(point, target)
	assert effects.show.call_args.args[0] == expected
	if building:
		assert effects.show.call_args.args[1:] == (10.5, 11) # near the wall hit, not snapped to the centre


def test_sinking_respects_the_effect_limit(monkeypatch):
	"""Found by review: a wreck was added beyond MAX_EFFECTS."""
	from types import SimpleNamespace
	from unittest.mock import Mock

	from horizons.util.shapes import Point
	from horizons.world.units import UnitClass

	layer = Mock()
	layer.createInstance.side_effect = lambda *args: Mock()
	location = Mock()
	location.getExactLayerCoordinates.return_value = SimpleNamespace(x=0, y=0)
	location.getLayer.return_value = layer

	class Ship:
		_fife_object = object()
		_action_set_id = 'as_test'
		_instance = Mock()
		position = Point(0, 0)
	Ship._instance.getLocation.return_value = location
	effects = object.__new__(combateffects.CombatEffects)
	effects.active = True
	effects.near_view = lambda x, y: True
	effects.session = SimpleNamespace(timer=SimpleNamespace(ticks_per_second=16))
	effects.effects = [[Mock(), 0, 4, layer, True] for _ in range(combateffects.MAX_EFFECTS)]
	effects.collapses = []
	effects.show = Mock()
	monkeypatch.setattr(combateffects.ActionSetLoader, 'get_set', lambda action: {'sink': {}})
	monkeypatch.setattr(UnitClass, 'ensure_action_loaded', Mock())
	monkeypatch.setattr(combateffects.AmbientSoundComponent, 'play_ambient_once', Mock())
	effects.sink(Ship())
	assert len(effects.effects) <= combateffects.MAX_EFFECTS
