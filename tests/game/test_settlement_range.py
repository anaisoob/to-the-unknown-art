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


from unittest import mock

from horizons.command.building import Tear
from horizons.constants import BUILDINGS
from tests.game import game_test


# FIXTURE is settlement with a lookout, some tents and some trees
@game_test(use_fixture='settlement-range')
def test_settlement_decrease(s):
	"""
	Check if destroying a lookout destroys surrounding buildings but not trees.
	"""
	settlement = s.world.player.settlements[0]
	lo = settlement.buildings_by_id[BUILDINGS.LOOKOUT][0]
	owner = lo.owner
	island = lo.island

	starting_tents = settlement.buildings_by_id[BUILDINGS.RESIDENTIAL]
	old_tents = len(starting_tents)

	old_trees = island.num_trees

	Tear(lo)(owner)

	cur_tents = settlement.buildings_by_id[BUILDINGS.RESIDENTIAL]
	new_tents = len(cur_tents)

	new_trees_owned = len(settlement.buildings_by_id[BUILDINGS.TREE])
	new_trees = island.num_trees

	assert new_trees == old_trees
	# Trees are not torn down (filtered in additional_removals_after_tear)
	# but they ARE removed from settlement when range shrinks
	assert new_trees_owned == 0
	# Tents within lookout range but not warehouse range should be abandoned (torn down)
	assert new_tents < old_tents


@game_test(use_fixture='settlement-range')
def test_tear_command_never_asks(s):
	"""
	The Tear command runs on every client and for AI players, so it must not open a
	dialog: the confirmation belongs to the tearing tool, before the command is sent.
	"""
	settlement = s.world.player.settlements[0]
	lo = settlement.buildings_by_id[BUILDINGS.LOOKOUT][0]
	old_tents = len(settlement.buildings_by_id[BUILDINGS.RESIDENTIAL])

	with mock.patch.object(s, 'ingame_gui') as ingame_gui:
		Tear(lo)(lo.owner)
		ingame_gui.open_popup.assert_not_called()

	assert not settlement.buildings_by_id[BUILDINGS.LOOKOUT]
	assert len(settlement.buildings_by_id[BUILDINGS.RESIDENTIAL]) < old_tents
