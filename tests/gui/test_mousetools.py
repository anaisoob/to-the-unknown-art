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

from horizons.constants import BUILDINGS
from tests.gui import gui_test
from tests.gui.helper import found_settlement


@gui_test(use_dev_map=True)
def test_tearing(gui):
	found_settlement(gui, (11, 1), (11, 6))

	# remove some trees
	gui.trigger('mainhud/destroy_tool')
	gui.cursor_drag((5, 7), (11, 16), 'left')

	# build 4 tents
	gui.trigger('mainhud/build')
	gui.trigger('tab/button_01')
	gui.cursor_drag((7, 9), (10, 12), 'left')

	# try to remove an area that includes the tents, some trees and
	# the warehouse
	gui.trigger('mainhud/destroy_tool')
	gui.cursor_drag((5, 15), (15, 3), 'left')


def _storage_with_outlying_trail(gui):
	"""
	Found a settlement, build a storage tent at the edge of the warehouse range and a
	trail on land that only the storage tent brought into the settlement.
	Tearing the storage tent would abandon the trail. Returns (storage, trail).
	"""
	settlement = found_settlement(gui, (68, 10), (64, 12))
	ground_map = gui.session.world.islands[0].ground_map

	before = set(settlement.ground_map)
	gui.trigger('mainhud/build')
	gui.trigger('tab/button_11')  # storage tent
	gui.cursor_click(55, 15, 'left')
	storage = ground_map[(55, 15)].object
	assert storage.id == BUILDINGS.STORAGE
	gained = set(settlement.ground_map) - before
	assert gained, "the storage tent should extend the settlement"

	gui.trigger('tab/button_21')  # trail
	for coords in sorted(gained, key=lambda c: (c[0] - 55) ** 2 + (c[1] - 15) ** 2):
		if ground_map[coords].object is None:
			gui.cursor_click(coords[0], coords[1], 'left')
			trail = ground_map[coords].object
			if trail is not None and trail.id == BUILDINGS.TRAIL:
				break
	else:
		raise AssertionError("no free tile for a trail outside the warehouse range")
	gui.cursor_click(*coords, 'right')
	return storage, trail


def _tear_with_popup(gui, building, button):
	def answer_popup():
		assert gui.find('popup_window') is not None, "Confirmation popup should appear"
		gui.trigger('popup_window/' + button)

	x, y = building.position.origin.to_tuple()
	gui.trigger('mainhud/destroy_tool')
	gui.cursor_move(x, y)
	gui.cursor_press_button(x, y, 'left')
	# only the action that opens the dialog (the release) goes inside the handler block
	with gui.handler(answer_popup):
		gui.cursor_release_button(x, y, 'left')
	gui.run()


@gui_test(use_fixture='plain', timeout=120)
def test_tearing_confirmation_accept(gui):
	"""
	Tearing a range-extending building that would abandon others asks first;
	accepting tears it and abandons the outlying buildings.
	"""
	storage, trail = _storage_with_outlying_trail(gui)
	storage_pos, trail_pos = storage.position.origin.to_tuple(), trail.position.origin.to_tuple()
	ground_map = gui.session.world.islands[0].ground_map

	_tear_with_popup(gui, storage, 'okButton')

	assert ground_map[storage_pos].object is None, "the storage tent should be torn"
	assert ground_map[trail_pos].object is None, "the outlying trail should be abandoned"


@gui_test(use_fixture='plain', timeout=120)
def test_tearing_confirmation_cancel(gui):
	"""
	Cancelling the confirmation tears nothing: the storage tent, the outlying
	trail and the settlement range stay as they were.
	"""
	storage, trail = _storage_with_outlying_trail(gui)
	settlement = storage.settlement
	range_before = set(settlement.ground_map)

	_tear_with_popup(gui, storage, 'cancelButton')

	ground_map = gui.session.world.islands[0].ground_map
	assert ground_map[storage.position.origin.to_tuple()].object is storage
	assert ground_map[trail.position.origin.to_tuple()].object is trail
	assert set(settlement.ground_map) == range_before


@gui_test(use_dev_map=True)
def test_pipette(gui):
	found_settlement(gui, (11, 1), (11, 6))

	# select mountain, can not be build
	gui.press_key(gui.Key.O)
	gui.cursor_click(6, 18, 'left')
	assert not gui.find('place_building')

	# build signal fire
	gui.trigger('mainhud/build')
	gui.trigger('tab/button_22')
	gui.cursor_click(7, 7, 'left')

	# activate pipette, select signal fire, place it next to the other
	gui.press_key(gui.Key.O)
	gui.cursor_click(7, 7, 'left')
	gui.cursor_click(6, 7, 'left')

	# select signal fire, check if it's actually there
	gui.cursor_click(6, 7, 'left')
	assert gui.find('overview_signalfire')