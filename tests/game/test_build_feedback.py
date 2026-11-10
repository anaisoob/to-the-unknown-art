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

"""The player is told why a building can't be built, and when a build is dropped."""

from unittest import mock

from horizons.command.building import Build
from horizons.component.storagecomponent import StorageComponent
from horizons.constants import BUILDINGS, RES
from horizons.entities import Entities
from horizons.util.shapes import Point
from horizons.world.building.buildable import BuildableErrorTypes
from tests.game import game_test, settle


def _watch_messages(session):
	# the test session's gui is a Dummy, which forgets attributes set on it
	session.ingame_gui = mock.Mock()
	widget = session.ingame_gui.message_widget
	Build._last_abort_message_tick = None
	return widget


@game_test()
def test_mine_names_missing_deposit(s, p):
	"""A clay pit away from clay says that it needs a clay deposit."""
	settlement, island = settle(s)

	position = Entities.buildings[BUILDINGS.CLAY_PIT].check_build(s, Point(30, 30))
	assert not position
	assert position.problem[0] == BuildableErrorTypes.NEED_RES_SOURCE
	assert 'Clay Deposit' in str(position.problem[1])


@game_test()
def test_mine_on_deposit_has_no_problem(s, p):
	settlement, island = settle(s)
	assert Build(BUILDINGS.CLAY_DEPOSIT, 30, 30, island, ownerless=True)(None)

	position = Entities.buildings[BUILDINGS.CLAY_PIT].check_build(s, Point(30, 30))
	assert position
	assert position.problem is None


@game_test()
def test_aborted_build_tells_why(s, p):
	"""A build that is no longer possible when it runs says why, once."""
	settlement, island = settle(s)
	widget = _watch_messages(s)

	assert Build(BUILDINGS.CLAY_PIT, 30, 30, island, settlement=settlement)(p) is None
	widget.add_custom.assert_called_once()
	assert 'Clay Deposit' in str(widget.add_custom.call_args.kwargs['messagetext'])

	# a second abort in the same tick (e.g. a dragged line of builds) is not repeated
	assert Build(BUILDINGS.CLAY_PIT, 32, 30, island, settlement=settlement)(p) is None
	widget.add_custom.assert_called_once()


@game_test()
def test_aborted_build_names_missing_resource(s, p):
	settlement, island = settle(s)
	widget = _watch_messages(s)
	for holder in (p, settlement):
		inventory = holder.get_component(StorageComponent).inventory
		for res in (RES.GOLD, RES.BOARDS, RES.TOOLS):
			inventory.alter(res, -inventory[res])

	assert Build(BUILDINGS.LUMBERJACK, 30, 30, island, settlement=settlement)(p) is None
	widget.add.assert_called_once()
	assert widget.add.call_args.kwargs['string_id'] == 'NEED_MORE_RES'


@game_test()
def test_aborted_build_of_other_players_is_quiet(s, p):
	"""World setup (no issuer) and other players don't get messages."""
	settlement, island = settle(s)
	widget = _watch_messages(s)

	assert Build(BUILDINGS.CLAY_PIT, 30, 30, island, settlement=settlement)(None) is None
	with mock.patch.object(type(p), 'is_local_player', new_callable=mock.PropertyMock,
	                       return_value=False):
		assert Build(BUILDINGS.CLAY_PIT, 30, 30, island, settlement=settlement)(p) is None
	widget.add_custom.assert_not_called()
	widget.add.assert_not_called()
