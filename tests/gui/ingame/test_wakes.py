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

"""Sailing ships leave foam on the water; it fades, stops with the game and is removed."""

import math
import os

import horizons.globals
from horizons.command.unit import CreateUnit
from horizons.constants import GAME_SPEED, LAYERS, UNITS
from horizons.util.shapes import Point
from horizons.world import wakes
from tests.gui import gui_test


def _open_water(session, length):
	"""(start, end) of a straight course over open water in view, *length* tiles long."""
	world = session.world
	visible = session.view.visible_test(-3)
	def ship_ok(x, y):
		return all((x + dx, y + dy) in world.water
		           and world.get_island_tuple((x + dx, y + dy)) is None
		           for dx in range(-2, 3) for dy in range(-2, 3))

	for (x, y) in sorted(world.water):
		if visible(x, y) and ship_ok(x, y):
			for dx, dy in ((1, 0), (0, 1), (1, 1), (-1, 1)):
				end = (x + dx * length, y + dy * length)
				if visible(*end) and all(ship_ok(x + dx * i, y + dy * i) for i in range(length + 1)):
					return (x, y), end
	return None


def _patches(layer):
	return [i for i in layer.getInstances() if i.getName().startswith('foam_')]


@gui_test(use_fixture='plain', timeout=120)
def test_a_sailing_ship_leaves_foam(gui):
	session = gui.session
	# Exercise rendering and the real-time emitter at normal playing speed.
	session.speed_set(GAME_SPEED.TICKS_PER_SECOND)
	layer = session.view.layers[LAYERS.WAKE]
	player = session.world.player
	course = _open_water(session, 8)
	assert course is not None, 'the view of this savegame shows the sea'
	(x, y), end = course
	ship = CreateUnit(player.worldid, UNITS.PLAYER_SHIP, x, y)(player)
	gui.run(1)
	assert not _patches(layer), 'a ship lying still leaves no foam'

	ship.move(Point(*end))
	gui.run(3)
	assert ship.is_moving()
	foam = session.wakes.patches
	assert len(foam) >= 6
	assert len(_patches(layer)) == len(foam) + 2 * len(session.wakes._bows)
	# Stern patches stay on the course; bow crests stay against the current hull.
	(sx, sy), (hx, hy) = course[0], (end[0] - x, end[1] - y)
	off_course = [abs((p.x - sx) * hy - (p.y - sy) * hx) / math.hypot(hx, hy) for p in foam]
	beam = wakes.HULLS[ship._action_set_id][1]
	assert max(off_course) < beam / 2 + 0.05
	crests = session.wakes._bows[ship.worldid]
	coords = ship._instance.getLocationRef().getExactLayerCoordinates()
	length = wakes.HULLS[ship._action_set_id][0]
	distance = math.hypot(hx, hy)
	for crest in crests:
		forward = ((crest.x - coords.x) * hx + (crest.y - coords.y) * hy) / distance
		assert abs(forward - length * 0.85) < 0.2
		across = abs((crest.x - coords.x) * hy - (crest.y - coords.y) * hx) / distance
		assert abs(across - beam) < 0.05
	assert all(p.age < wakes.LIFETIME for p in foam)
	assert min(off_course) < 0.3

	shot = os.environ.get('UH_TEST_SCREENSHOT')
	if shot:
		session.view.center(*ship.position.to_tuple())
		gui.run(0.3)
		horizons.globals.fife.engine.getRenderBackend().captureScreen(shot)

	# paused game: the foam stays as it is
	session.speed_pause()
	gui.run()
	ages = [p.age for p in session.wakes.patches]
	for _ in range(50): # game time stands still: run frames, not seconds
		gui.run()
	assert [p.age for p in session.wakes.patches] == ages
	session.speed_unpause()

	# once the ship has arrived, the foam fades away and is removed
	for _ in range(30):
		if not ship.is_moving():
			break
		gui.run(1)
	assert not ship.is_moving()
	gui.run(0.1)
	assert ship.worldid not in session.wakes._bows
	# other ships of the savegame may sail in view too
	ours = {p.instance.getName() for p in session.wakes.patches}
	gui.run(wakes.LIFETIME + 0.5)
	assert not ours & {p.instance.getName() for p in session.wakes.patches}
	assert not ours & {i.getName() for i in _patches(layer)}
	if shot:
		session.view.center(*ship.position.to_tuple())
		gui.run(0.1)
		root, ext = os.path.splitext(shot)
		horizons.globals.fife.engine.getRenderBackend().captureScreen(root + '-stopped' + ext)


@gui_test(use_fixture='plain', timeout=60)
def test_foam_is_removed_with_the_session(gui):
	session = gui.session
	session.speed_set(GAME_SPEED.TICKS_PER_SECOND)
	course = _open_water(session, 6)
	(x, y), end = course
	player = session.world.player
	ship = CreateUnit(player.worldid, UNITS.PLAYER_SHIP, x, y)(player)
	ship.move(Point(*end))
	gui.run(2)
	layer = session.view.layers[LAYERS.WAKE]
	assert _patches(layer)
	wakes_ = session.wakes
	wakes_.end()
	assert not _patches(layer)
	assert wakes_.patches == []


@gui_test(use_fixture='plain', timeout=60)
def test_finished_stern_foam_does_not_flash_before_cleanup(gui):
	"""Let the engine finish a patch while Python cleanup deliberately runs late."""
	import tempfile
	from pathlib import Path

	from PIL import Image

	session = gui.session
	session.speed_set(GAME_SPEED.TICKS_PER_SECOND)
	manager = session.wakes
	manager.end() # stop the regular cleanup, so the engine must keep ended foam invisible
	start, _end = _open_water(session, 6)
	manager.drop(*start, 1, 0, wakes.DEFAULT_HULL)
	patch = manager.patches[0]
	session.view.center(patch.x, patch.y)
	backend = horizons.globals.fife.engine.getRenderBackend()
	width, height = horizons.globals.fife.get_screen_size()
	box = (width // 2 - 40, height // 2 - 20, width // 2 + 40, height // 2 + 20)
	with tempfile.TemporaryDirectory(prefix='uh-foam-finish-') as temp:
		def pixels(name):
			for _ in range(3):
				gui.run()
			path = str(Path(temp) / name)
			backend.captureScreen(path)
			with Image.open(path) as image:
				return image.convert('RGB').crop(box).tobytes()

		patch.instance.get2dGfxVisual().setVisible(False)
		gui.run(0.1)
		water = pixels('water.png')
		patch.instance.get2dGfxVisual().setVisible(True)
		gui.run(wakes.LIFETIME + 0.2)
		assert patch.instance.getCurrentAction() is None
		assert pixels('finished.png') == water, 'ended foam reappeared before its instance was removed'
	manager.end()
