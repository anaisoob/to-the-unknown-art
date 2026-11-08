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
# MERCHANTABILITY OR FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program; if not, write to the
# Free Software Foundation, Inc.,
# 51 Franklin St, Fifth Floor, Boston, MA  02110-1301  USA
# ###################################################

from horizons.command.building import Build
from horizons.component.storagecomponent import StorageComponent
from horizons.constants import BUILDINGS, RES
from tests.gui import gui_test
from tests.gui.helper import found_settlement


class _RecordingRenderer:
	"""Delegates to the real InstanceRenderer and records the coloring calls."""

	def __init__(self, real):
		self._real = real
		self.calls = []

	def removeAllColored(self):
		self.calls.append('clear')
		return self._real.removeAllColored()

	def addColored(self, instance, *color):
		self.calls.append('color')
		return self._real.addColored(instance, *color)

	def __getattr__(self, name):
		return getattr(self._real, name)


@gui_test(use_dev_map=True, timeout=120)
def test_deselecting_one_building_keeps_other_ranges(gui):
	"""Removing one building from a multi selection must not remove the range
	highlight of the others (upstream #1627)."""
	settlement = found_settlement(gui, (11, 1), (11, 6))
	settlement.get_component(StorageComponent).inventory.alter(RES.BOARDS, 50)
	settlement.get_component(StorageComponent).inventory.alter(RES.TOOLS, 50)
	player = gui.session.world.player
	tents = []
	for x, y in [(6, 10), (16, 10), (6, 14), (16, 14), (10, 16)]:
		tent = Build(BUILDINGS.STORAGE, x, y, settlement.island, settlement=settlement)(player)
		if tent:
			tents.append(tent)
	assert len(tents) >= 2

	cursor = gui.cursor
	cursor.select_old = frozenset()  # set on mouse press: a plain (no ctrl) selection
	cursor._update_selection(tents[:2])
	assert gui.session.selected_instances == set(tents[:2])

	renderers = gui.session.view.renderer
	recorder = _RecordingRenderer(renderers['InstanceRenderer'])
	renderers['InstanceRenderer'] = recorder
	try:
		# ctrl-click on the first one: deselect it among the selection
		cursor.select_old = frozenset(tents[:2])
		cursor._update_selection([tents[0]])
	finally:
		renderers['InstanceRenderer'] = recorder._real

	assert gui.session.selected_instances == {tents[1]}
	assert 'clear' in recorder.calls
	last_clear = len(recorder.calls) - 1 - recorder.calls[::-1].index('clear')
	assert 'color' in recorder.calls[last_clear:], "the remaining building's range was not redrawn"
