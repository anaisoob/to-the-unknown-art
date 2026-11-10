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
# Free Software Foundation, Inc., 51 Franklin St, Fifth Floor, Boston, MA  02110-1301  USA
# ###################################################


from unittest import mock

from horizons.util.loaders.sqliteanimationloader import SQLiteAnimationLoader
from horizons.util.loaders.sqliteatlasloader import SQLiteAtlasLoader

# twelve frames: sorting the file names would give 0, 1, 10, 11, 2, ...
FILES = ['ts_water/straight/45/{}.png'.format(i) for i in range(12)]


def _fake_fife(mocker):
	fife = mock.MagicMock()
	fife.animationmanager.exists.return_value = False
	fife.imagemanager.exists.return_value = False
	anim = fife.animationmanager.create.return_value
	fife.imagemanager.load.side_effect = lambda path: mock.MagicMock(path=path, getWidth=lambda: 64, getHeight=lambda: 64)
	fife.imagemanager.create.side_effect = lambda path: mock.MagicMock(path=path, getWidth=lambda: 64, getHeight=lambda: 64)
	mocker.patch('horizons.globals.fife', fife, create=True)
	mocker.patch('horizons.util.loaders.sqliteatlasloader.fife', mock.MagicMock())
	return anim


def _added_frames(anim):
	return [(c.args[0].path, c.args[1]) for c in anim.addFrame.call_args_list]


def test_frames_in_time_order(mocker):
	anim = _fake_fife(mocker)
	sets = {'ts_water': {'straight': {45: {f: (i + 1) * 0.25 for i, f in enumerate(FILES)}}}}
	mocker.patch('horizons.util.loaders.tilesetloader.TileSetLoader.get_sets', return_value=sets)

	SQLiteAnimationLoader().loadResource('ts_water+straight+45')

	assert _added_frames(anim) == [(f, 250) for f in FILES]


def test_atlas_frames_in_time_order(mocker):
	anim = _fake_fife(mocker)
	sets = {'ts_water': {'straight': {45: {f: [(i + 1) * 0.25, 0, 0, 0, 64, 64] for i, f in enumerate(FILES)}}}}
	mocker.patch('horizons.util.loaders.tilesetloader.TileSetLoader.get_sets', return_value=sets)
	mocker.patch('horizons.globals.db', mock.MagicMock(return_value=[]), create=True)

	loader = SQLiteAtlasLoader()
	loader.atlaslib = [mock.MagicMock()]
	loader.inited = True
	loader.loadResource('ts_water+straight+45')

	assert _added_frames(anim) == [(f, 250) for f in FILES]
