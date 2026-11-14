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

from unittest import mock

import pytest

import horizons.globals
from horizons.command.building import Build
from horizons.command.unit import CreateUnit
from horizons.component.storagecomponent import StorageComponent
from horizons.constants import BUILDINGS, RES, UNITS
from horizons.util.shapes import Point
from tests.game import game_test


def _found_settlement(session, issuer_setting, executing_setting):
	"""Found a settlement from a ship with boards on board. The command is created with
	the issuer's AutoUnload setting and executed where the setting is different, like on
	the other computer of a multiplayer game."""
	pos = Point(30, 20)
	island = session.world.get_island(pos)
	player = session.world.player
	ship = CreateUnit(player.worldid, UNITS.PLAYER_SHIP, pos.x, pos.y)(player)
	ship.get_component(StorageComponent).inventory.alter(RES.BOARDS, 30)

	settings = {'AutoUnload': issuer_setting}
	fife = mock.Mock()
	fife.get_uh_setting.side_effect = lambda name: settings[name]
	with mock.patch.object(horizons.globals, 'fife', fife):
		cmd = Build(BUILDINGS.WAREHOUSE, pos.x, pos.y, island, ship=ship)
		settings['AutoUnload'] = executing_setting
		warehouse = cmd(player)
	assert warehouse
	return ship.get_component(StorageComponent).inventory[RES.BOARDS]


@pytest.mark.parametrize('issuer_setting, executing_setting, boards_left', [
	(True, False, 0),
	(False, True, 18),  # 12 boards went into the warehouse
])
def test_auto_unload_follows_the_issuer(issuer_setting, executing_setting, boards_left):
	@game_test()
	def run(session, player):
		assert _found_settlement(session, issuer_setting, executing_setting) == boards_left
	run()
