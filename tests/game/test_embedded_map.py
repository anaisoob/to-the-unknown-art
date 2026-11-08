# ###################################################
# Copyright (C) 2008-2026 The Unknown Horizons Team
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


import os
import sqlite3
import tempfile

import pytest

from horizons.util.savegameaccessor import MapFileNotFound
from tests.game import game_test, load_session, new_session, settle
from tests.game.utils import create_map


def _save(session):
	fd, savegame = tempfile.mkstemp()
	os.close(fd)
	assert session.save(savegamename=savegame)
	return savegame


@game_test(manual_session=True)
def test_savegame_loads_without_map_file():
	"""Savegames carry their map, so they load after the map file was deleted (#2263)."""
	map_file = create_map()
	s, p = new_session(mapgen=lambda: map_file)
	settle(s)
	map_name = s.world.map_name
	savegame = _save(s)
	s.end(keep_map=True, remove_savegame=False)
	os.remove(map_file)

	loaded = load_session(savegame)
	assert len(loaded.world.player.settlements) == 1
	assert loaded.world.map_name == map_name  # not the temporary copy
	# saving again keeps the map, so it loads a second time too
	savegame2 = _save(loaded)
	loaded.end(remove_savegame=True)

	again = load_session(savegame2)
	assert len(again.world.player.settlements) == 1
	again.end(remove_savegame=True)


@game_test(manual_session=True)
def test_old_savegame_without_embedded_map_still_reports_missing_map():
	map_file = create_map()
	s, p = new_session(mapgen=lambda: map_file)
	savegame = _save(s)
	s.end(keep_map=True, remove_savegame=False)
	db = sqlite3.connect(savegame)
	db.execute("DELETE FROM metadata_blob WHERE name = 'map'")
	db.commit()
	db.close()
	os.remove(map_file)

	with pytest.raises(MapFileNotFound):
		load_session(savegame)
	os.remove(savegame)
