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

"""Ships keep a tile of water between each other instead of sailing through each other.

The test map has open water around an island at (20..40, 20..40)."""

from horizons.command.unit import CreateUnit
from horizons.constants import UNITS
from horizons.util.shapes import Point
from tests.game import game_test


def gap(a, b):
	"""Tiles between two ships (0: next to each other)."""
	return max(abs(a.position.x - b.position.x), abs(a.position.y - b.position.y)) - 1


def sail(s, ships, closest, max_ticks=2000):
	"""Run until no ship moves; return the smallest gap seen between the first two ships."""
	a, b = ships
	for _ in range(max_ticks):
		s.run(ticks=1)
		closest = min(closest, gap(a, b))
		if not any(ship.is_moving() for ship in ships):
			return closest
	raise AssertionError("ships did not arrive")


@game_test()
def test_head_on(s, p):
	a = CreateUnit(p.worldid, UNITS.PLAYER_SHIP, 2, 8)(issuer=p)
	b = CreateUnit(p.worldid, UNITS.PLAYER_SHIP, 16, 8)(issuer=p)
	a.move(Point(17, 8))
	b.move(Point(1, 8))
	closest = sail(s, (a, b), gap(a, b))
	assert closest >= 1
	assert a.position.to_tuple() == (17, 8)
	assert b.position.to_tuple() == (1, 8)


@game_test()
def test_diagonal_crossing(s, p):
	"""Crossing paths: before, each ship moved onto the tile the other one just left."""
	a = CreateUnit(p.worldid, UNITS.PLAYER_SHIP, 2, 2)(issuer=p)
	b = CreateUnit(p.worldid, UNITS.PLAYER_SHIP, 14, 2)(issuer=p)
	a.move(Point(14, 14))
	b.move(Point(2, 14))
	closest = sail(s, (a, b), gap(a, b))
	assert closest >= 1
	assert a.position.to_tuple() == (14, 14)
	assert b.position.to_tuple() == (2, 14)


@game_test()
def test_passing_a_ship_at_anchor(s, p):
	anchored = CreateUnit(p.worldid, UNITS.PLAYER_SHIP, 9, 8)(issuer=p)
	ship = CreateUnit(p.worldid, UNITS.PLAYER_SHIP, 2, 8)(issuer=p)
	ship.move(Point(16, 8))
	closest = sail(s, (ship, anchored), gap(ship, anchored))
	assert closest >= 1
	assert ship.position.to_tuple() == (16, 8)


@game_test()
def test_destination_next_to_another_ship_is_reached(s, p):
	"""Where keeping the gap is impossible, ships still go (e.g. into a crowded harbour)."""
	CreateUnit(p.worldid, UNITS.PLAYER_SHIP, 9, 8)(issuer=p)
	ship = CreateUnit(p.worldid, UNITS.PLAYER_SHIP, 2, 8)(issuer=p)
	ship.move(Point(10, 8))
	for _ in range(2000):
		s.run(ticks=1)
		if not ship.is_moving():
			break
	assert ship.position.to_tuple() == (10, 8)


@game_test()
def test_leaving_a_neighbour(s, p):
	"""A ship lying next to another one can sail off."""
	CreateUnit(p.worldid, UNITS.PLAYER_SHIP, 9, 8)(issuer=p)
	ship = CreateUnit(p.worldid, UNITS.PLAYER_SHIP, 10, 8)(issuer=p)
	ship.move(Point(16, 8))
	for _ in range(2000):
		s.run(ticks=1)
		if not ship.is_moving():
			break
	assert ship.position.to_tuple() == (16, 8)
