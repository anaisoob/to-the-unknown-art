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


"""Seagulls fly over the sea in view, stop with the game and leave no instances behind."""

from horizons.constants import LAYERS
from tests.gui import gui_test


def _flight_path(seagulls):
	for _ in range(30):
		path = seagulls._flight_path()
		if path:
			return path
	return None


def _positions(flock):
	return [(g.instance.getLocation().getExactLayerCoordinates().x,
	         g.instance.getLocation().getExactLayerCoordinates().y) for g in flock.gulls]


@gui_test(use_fixture='plain', timeout=120)
def test_a_flock_crosses_the_sea_and_is_removed(gui):
	session = gui.session
	seagulls = session.seagulls
	layer = session.view.layers[LAYERS.SKY]
	path = _flight_path(seagulls)
	assert path is not None, 'the view of this savegame shows the sea'

	seagulls.spawn_flock(path)
	assert len(seagulls.flocks) == 1
	flock = seagulls.flocks[0]
	assert 2 <= len(flock.gulls) <= 5
	assert all(g.instance.getLocation().getLayer().getId() == layer.getId() for g in flock.gulls)

	gui.run(20)
	before = _positions(flock)
	gui.run(20)
	assert _positions(flock) != before, 'the gulls fly'

	# paused game: the gulls stay where they are
	session.speed_pause()
	gui.run()
	before = _positions(flock)
	for _ in range(50): # game time stands still: run frames, not seconds
		gui.run()
	assert _positions(flock) == before
	session.speed_unpause()

	# fast forward to the end of the path: the flock is removed with its instances
	flock.travelled = flock.length + 10
	gui.run(5)
	assert seagulls.flocks == []
	assert not [i for i in layer.getInstances() if i.getId().startswith('seagull_')]


@gui_test(use_fixture='plain', timeout=120)
def test_seagulls_end_with_the_session(gui):
	seagulls = gui.session.seagulls
	seagulls.spawn_flock(((0, 0), (40, 30)))
	layer = gui.session.view.layers[LAYERS.SKY]
	seagulls.end()
	assert seagulls.flocks == []
	assert not layer.getInstances()
