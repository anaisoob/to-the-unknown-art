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

import os

from horizons.util.platform import get_user_game_directories


def test_get_user_game_directory_windows(tmpdir, mocker):
	tmpdir = str(tmpdir)
	mocker.patch('platform.system', return_value='Windows')
	_config_dir, _data_dir, _cache_dir = get_user_game_directories(
		home_directory=tmpdir, env={})

	assert _config_dir == os.path.join(tmpdir, 'My Games', 'to-the-unknown')
	assert _data_dir == os.path.join(tmpdir, 'My Games', 'to-the-unknown')
	assert _cache_dir == os.path.join(tmpdir, 'My Games',
									  'to-the-unknown', 'cache')


def test_get_user_game_directory_unix(tmpdir):
	tmpdir = str(tmpdir)
	_config_dir, _data_dir, _cache_dir = get_user_game_directories(
		home_directory=tmpdir, env={})

	assert _config_dir == os.path.join(tmpdir, '.config', 'to-the-unknown')
	assert _data_dir == os.path.join(tmpdir, '.local', 'share',
									 'to-the-unknown')
	assert _cache_dir == os.path.join(tmpdir, '.cache', 'to-the-unknown')


def test_xdg_config_home_overrides_config_dir(tmpdir):
	"""XDG_CONFIG_HOME overrides config dir, joined with UH suffix."""
	tmpdir = str(tmpdir)
	env = {'XDG_CONFIG_HOME': tmpdir}
	config_dir, _, _ = get_user_game_directories(
		home_directory=tmpdir, env=env)
	assert config_dir == os.path.join(tmpdir, 'to-the-unknown')


def test_xdg_data_home_overrides_data_dir(tmpdir):
	"""XDG_DATA_HOME overrides data dir, joined with UH suffix."""
	tmpdir = str(tmpdir)
	env = {'XDG_DATA_HOME': tmpdir}
	_, data_dir, _ = get_user_game_directories(
		home_directory=tmpdir, env=env)
	assert data_dir == os.path.join(tmpdir, 'to-the-unknown')


def test_xdg_cache_home_overrides_cache_dir(tmpdir):
	"""XDG_CACHE_HOME overrides cache dir, joined with UH suffix."""
	tmpdir = str(tmpdir)
	env = {'XDG_CACHE_HOME': tmpdir}
	_, _, cache_dir = get_user_game_directories(
		home_directory=tmpdir, env=env)
	assert cache_dir == os.path.join(tmpdir, 'to-the-unknown')


def test_uh_user_dir_overrides_config_dir(tmpdir):
	"""UH_USER_DIR overrides config dir directly (no UH suffix)."""
	tmpdir = str(tmpdir)
	env = {'XDG_CONFIG_HOME': '/custom/config',
	       'UH_USER_DIR': tmpdir}
	config_dir, _, _ = get_user_game_directories(
		home_directory=tmpdir, env=env)
	assert config_dir == tmpdir


def test_uh_user_config_dir_wins_over_uh_user_dir(tmpdir):
	"""UH_USER_CONFIG_DIR has highest priority for config_dir."""
	tmpdir = str(tmpdir)
	env = {'UH_USER_DIR': tmpdir,
	       'UH_USER_CONFIG_DIR': os.path.join(tmpdir, 'explicit/config')}
	config_dir, _, _ = get_user_game_directories(
		home_directory=tmpdir, env=env)
	assert config_dir == os.path.join(tmpdir, 'explicit/config')


def test_env_missing_uses_defaults(tmpdir):
	"""No env vars means defaults are used unchanged."""
	tmpdir = str(tmpdir)
	config_dir, data_dir, cache_dir = get_user_game_directories(
		home_directory=tmpdir, env={})

	assert config_dir == os.path.join(tmpdir, '.config', 'to-the-unknown')
	assert data_dir == os.path.join(tmpdir, '.local', 'share',
									 'to-the-unknown')
	assert cache_dir == os.path.join(tmpdir, '.cache', 'to-the-unknown')


def test_cache_dir_uses_user_dir_cache_suffix(tmpdir):
	"""UH_USER_DIR is joined with 'cache' for cache_dir."""
	tmpdir = str(tmpdir)
	env = {'UH_USER_DIR': tmpdir}
	_, _, cache_dir = get_user_game_directories(
		home_directory=tmpdir, env=env)
	assert cache_dir == os.path.join(tmpdir, 'cache')


def test_uh_user_dir_overrides_xdg_data_home(tmpdir):
	"""UH_USER_DIR overrides XDG_DATA_HOME for data_dir (direct value)."""
	tmpdir = str(tmpdir)
	env = {'XDG_DATA_HOME': '/custom/data',
	       'UH_USER_DIR': tmpdir}
	_, data_dir, _ = get_user_game_directories(
		home_directory=tmpdir, env=env)
	assert data_dir == tmpdir


def test_settings_and_savegames_of_unknown_horizons_are_copied(tmpdir):
	"""On the first start, config and data of Unknown Horizons are copied, the originals stay."""
	tmpdir = str(tmpdir)
	old_config = os.path.join(tmpdir, '.config', 'unknown-horizons')
	old_save = os.path.join(tmpdir, '.local', 'share', 'unknown-horizons', 'save')
	os.makedirs(old_config)
	os.makedirs(old_save)
	with open(os.path.join(old_config, 'settings.xml'), 'w') as f:
		f.write('<settings/>')
	with open(os.path.join(old_save, 'game.sqlite'), 'w') as f:
		f.write('save')

	config_dir, data_dir, _ = get_user_game_directories(home_directory=tmpdir, env={})

	with open(os.path.join(config_dir, 'settings.xml')) as f:
		assert f.read() == '<settings/>'
	with open(os.path.join(data_dir, 'save', 'game.sqlite')) as f:
		assert f.read() == 'save'
	assert os.path.isfile(os.path.join(old_config, 'settings.xml'))
	assert os.path.isfile(os.path.join(old_save, 'game.sqlite'))


def test_existing_directories_are_not_overwritten(tmpdir):
	"""Once the game has its own directories, nothing is copied from Unknown Horizons again."""
	tmpdir = str(tmpdir)
	os.makedirs(os.path.join(tmpdir, '.local', 'share', 'unknown-horizons', 'save'))
	new_data = os.path.join(tmpdir, '.local', 'share', 'to-the-unknown')
	os.makedirs(new_data)

	_, data_dir, _ = get_user_game_directories(home_directory=tmpdir, env={})

	assert data_dir == new_data
	assert not os.path.exists(os.path.join(new_data, 'save'))


def test_windows_user_dir_copied_without_cache(tmpdir, mocker):
	tmpdir = str(tmpdir)
	mocker.patch('platform.system', return_value='Windows')
	old = os.path.join(tmpdir, 'My Games', 'unknown-horizons')
	os.makedirs(os.path.join(old, 'save'))
	os.makedirs(os.path.join(old, 'cache'))
	with open(os.path.join(old, 'cache', 'atlas-metadata.cache'), 'w') as f:
		f.write('x')

	config_dir, data_dir, cache_dir = get_user_game_directories(home_directory=tmpdir, env={})

	assert config_dir == data_dir == os.path.join(tmpdir, 'My Games', 'to-the-unknown')
	assert os.path.isdir(os.path.join(data_dir, 'save'))
	assert os.listdir(cache_dir) == []


def test_shared_user_dir_is_not_copied(tmpdir):
	"""With UH_USER_DIR both games use the same directory, there is nothing to copy."""
	tmpdir = str(tmpdir)
	user_dir = os.path.join(tmpdir, 'mine')
	os.makedirs(os.path.join(user_dir, 'save'))

	config_dir, data_dir, _ = get_user_game_directories(
		home_directory=tmpdir, env={'UH_USER_DIR': user_dir})

	assert config_dir == data_dir == user_dir
