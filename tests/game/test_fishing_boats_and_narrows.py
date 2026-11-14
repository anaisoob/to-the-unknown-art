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

"""Fishing boats keep off other ships and the beach; no ship waits for ever in a narrow."""

import os
import tempfile

import pytest

from horizons.command.unit import CreateUnit
from horizons.constants import GROUND, UNITS
from horizons.util.dbreader import DbReader
from horizons.util.pathfinding.pather import FisherShipPather, ShipPather
from horizons.util.shapes import Point
from horizons.world import BEACH_EDGE_COST
from horizons.world.units.unitexeptions import MoveNotPossible
from tests.game import game_test


def _write_map(tiles):
	fd, map_file = tempfile.mkstemp()
	os.close(fd)
	db = DbReader(map_file)
	with open('content/map-template.sql') as map_template:
		db.execute_script(map_template.read())
	db('BEGIN')
	db.execute_many("INSERT INTO ground VALUES(?, ?, ?, ?, ?, ?)", tiles)
	db('COMMIT')
	db.close()
	return map_file


def shore_map():
	"""An island at (20..39, 18..39): two rows of shallow water (y 18, 19), the beach
	edge (y 20), land below."""
	tiles = []
	for x in range(20, 40):
		for y in range(18, 40):
			if y < 20:
				ground = GROUND.SHALLOW_WATER
			elif y == 20:
				ground = GROUND.COAST_NORTH
			else:
				ground = GROUND.DEFAULT_LAND
			tiles.append([0, x, y] + list(ground))
	return _write_map(tiles)


def bay_map():
	"""An island at (20..39, 20..39) with a bay one tile wide at x = 30, from the north
	coast (y 20) to y 34."""
	tiles = [[0, x, y] + list(GROUND.DEFAULT_LAND)
	         for x in range(20, 40) for y in range(20, 40) if not (x == 30 and y <= 34)]
	return _write_map(tiles)


def _fisher_path(s, unit, source, destination):
	pather = FisherShipPather(unit, session=s)
	return pather.calc_path(destination, check_only=True, source=source)


@game_test(mapgen=shore_map)
def test_fishing_boats_keep_off_the_beach(s, p):
	beach = [(x, 20) for x in range(20, 40)]
	assert all(s.world.water_and_coastline[c] == BEACH_EDGE_COST for c in beach)
	unit = CreateUnit(p.worldid, UNITS.PLAYER_SHIP, 5, 5)(issuer=p)
	path = _fisher_path(s, unit, Point(21, 19), Point(38, 19))
	assert path
	assert not set(map(tuple, path)) & set(beach)


@game_test(mapgen=shore_map)
def test_fishing_boats_do_not_sail_through_ships(s, p):
	unit = CreateUnit(p.worldid, UNITS.PLAYER_SHIP, 5, 5)(issuer=p)
	ship = CreateUnit(p.worldid, UNITS.PLAYER_SHIP, 30, 19)(issuer=p)
	path = _fisher_path(s, unit, Point(21, 19), Point(38, 19))
	assert path
	assert ship.position.to_tuple() not in set(map(tuple, path))


@game_test(mapgen=bay_map)
def test_a_ship_does_not_wait_for_ever_in_a_narrow(s, p):
	"""The only way out of the bay is past a ship lying in it: the ship waits for it
	(ShipPather.patience seconds), then sails through instead of waiting for ever."""
	ship = CreateUnit(p.worldid, UNITS.PLAYER_SHIP, 30, 33)(issuer=p)
	blocker = CreateUnit(p.worldid, UNITS.PLAYER_SHIP, 30, 25)(issuer=p) # lies still
	ship.move(Point(30, 5))
	while ship.position.y > 26:
		s.run(ticks=1)
	# it waits in front of the other ship
	s.run(seconds=ShipPather.patience - 2)
	assert ship.position.y == 26
	for _ in range(60):
		s.run(seconds=1)
		if not ship.is_moving():
			break
	assert ship.position.to_tuple() == (30, 5)
	# passing did not take the other ship's place in the ship map
	assert s.world.ship_map[(30, 25)]() is blocker


@game_test()
def test_a_destination_taken_by_another_ship_is_not_reached(s, p):
	"""Sailing onto another ship's tile is refused (the move order then goes next to
	it), also with the fallback through ships."""
	ship = CreateUnit(p.worldid, UNITS.PLAYER_SHIP, 2, 8)(issuer=p)
	CreateUnit(p.worldid, UNITS.PLAYER_SHIP, 12, 8)(issuer=p)
	with pytest.raises(MoveNotPossible):
		ship.move(Point(12, 8))
