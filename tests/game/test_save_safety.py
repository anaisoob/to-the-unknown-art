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
from unittest import mock

import pytest

from horizons.util.savegameaccessor import MapFileNotFound
from tests.game import game_test, load_session, new_session, settle
from tests.game.utils import create_map


def _savegame_path():
	directory = tempfile.mkdtemp()
	return os.path.join(directory, 'game.sqlite')


@game_test(manual_session=True)
def test_failed_save_keeps_previous_savegame():
	"""A save that fails halfway leaves the previous savegame untouched."""
	s, p = new_session()
	settle(s)
	savegame = _savegame_path()
	assert s.save(savegamename=savegame)
	with open(savegame, 'rb') as f:
		before = f.read()

	with mock.patch.object(s.world, 'save', side_effect=RuntimeError('disk full')):
		assert not s.save(savegamename=savegame)

	with open(savegame, 'rb') as f:
		assert f.read() == before
	assert os.listdir(os.path.dirname(savegame)) == ['game.sqlite']  # no leftover
	s.end(remove_savegame=True)

	loaded = load_session(savegame)
	assert len(loaded.world.player.settlements) == 1
	loaded.end(remove_savegame=True)


@game_test(manual_session=True)
def test_failed_replace_keeps_previous_savegame():
	"""Writing worked but replacing the old file failed (e.g. locked on Windows):
	the old savegame stays, the unfinished file is removed, the save reports failure."""
	s, p = new_session()
	settle(s)
	savegame = _savegame_path()
	assert s.save(savegamename=savegame)
	with open(savegame, 'rb') as f:
		before = f.read()

	with mock.patch('horizons.session.os.replace', side_effect=PermissionError('locked')):
		assert not s.save(savegamename=savegame)

	with open(savegame, 'rb') as f:
		assert f.read() == before
	assert os.listdir(os.path.dirname(savegame)) == ['game.sqlite']
	s.end(remove_savegame=True)


def _savegame_of_vanished_named_map(keep_embedded):
	map_file = create_map()
	s, p = new_session(mapgen=lambda: map_file)
	settle(s)
	savegame = _savegame_path()
	assert s.save(savegamename=savegame)
	s.end(keep_map=True, remove_savegame=False)
	os.remove(map_file)
	db = sqlite3.connect(savegame)
	# a map from the game's map directory that no longer exists
	db.execute("UPDATE metadata SET value = 'no-such-map' WHERE name = 'map_name'")
	if not keep_embedded:
		db.execute("DELETE FROM metadata_blob WHERE name = 'map'")
	db.commit()
	db.close()
	return savegame


@game_test(manual_session=True)
def test_savegame_of_missing_named_map_uses_embedded_copy():
	savegame = _savegame_of_vanished_named_map(keep_embedded=True)
	loaded = load_session(savegame)
	assert len(loaded.world.player.settlements) == 1
	assert loaded.world.map_name == 'no-such-map'
	loaded.end(remove_savegame=True)


@game_test(manual_session=True)
def test_savegame_of_missing_named_map_without_copy_reports_missing_map():
	savegame = _savegame_of_vanished_named_map(keep_embedded=False)
	with pytest.raises(MapFileNotFound):
		load_session(savegame)
	os.remove(savegame)
