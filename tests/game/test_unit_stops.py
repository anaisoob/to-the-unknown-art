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

"""A unit that arrives stops its walk animation."""

from horizons.command.unit import CreateUnit
from horizons.constants import UNITS
from horizons.util.shapes import Point
from tests.game import game_test


@game_test()
def test_unit_idles_after_arriving(s, p):
	ship = CreateUnit(p.worldid, UNITS.PLAYER_SHIP, 5, 5)(issuer=p)
	ship.move(Point(9, 5))
	s.run(ticks=1)
	assert ship.is_moving()
	assert ship._action == 'move'

	while ship.is_moving():
		s.run(ticks=1)
	assert ship.position.to_tuple() == (9, 5)
	assert ship._action == 'idle'


@game_test()
def test_callback_may_start_next_move(s, p):
	"""A move callback that sends the unit on gets the move animation, not idle."""
	ship = CreateUnit(p.worldid, UNITS.PLAYER_SHIP, 5, 5)(issuer=p)
	ship.move(Point(7, 5), callback=lambda: ship.move(Point(7, 8)))
	while ship.position.to_tuple() != (7, 5):
		s.run(ticks=1)
	s.run(ticks=1)
	assert ship.is_moving()
	assert ship._action == 'move'
