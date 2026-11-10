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

import os
import platform
import shutil

CSIDL_PERSONAL = 5 # 'My documents' folder for win32 API


def get_home_directory(home=None):
	"""
	Returns the home directory of the user running UH.
	"""
	if home is not None:
		return home
	if platform.system() != "Windows":
		return os.path.expanduser('~')
	else:
		import ctypes.wintypes
		buf = ctypes.create_unicode_buffer(ctypes.wintypes.MAX_PATH)
		# get the My Documents folder into buf.value
		ctypes.windll.shell32.SHGetFolderPathW(0, CSIDL_PERSONAL, 0, 0, buf)
		return buf.value


# define here as string to reduce chance of typos
# directory name of this fork (To The Unknown) in the user directories
UH = "to-the-unknown"
# directory name of Unknown Horizons; its settings and data are copied once
ORIGINAL_UH = "unknown-horizons"


def get_old_user_game_directory():
	"""
	Returns the old directory where for game-related data.
	This is used when migrating from the old structure to the new
	"""
	user_dir = os.environ.get("UH_USER_DIR")
	if user_dir: # not None or empty string
		return user_dir

	home_directory = get_home_directory()
	if platform.system() != "Windows":
		return os.path.join(home_directory, "." + UH)
	else:
		return os.path.join(home_directory, 'My Games', UH)


def _try_directories(paths, default=None):
	# takes a list of lists of strings as first argument
	# returns the joined path for the first list where all strings exist and are nonempty
	# or the second argument if there is no such list
	# (lists could also be tuples of course)
	for parts in paths:
		if all(parts):
			return os.path.join(*parts)
	return default


# Mapping of (target_dir_key, env_var_name, use_suffix).
# The suffix is the game's directory name (or 'cache' for UH_USER_DIR).
# Applied in order; later entries override earlier ones, so highest-priority
# overrides come last.
_ENV_VAR_OVERRIDES = (
    # config_dir overrides (lowest to highest priority)
    ('config_dir', 'XDG_CONFIG_HOME', True),
    ('config_dir', 'UH_USER_DIR', None),
    ('config_dir', 'UH_USER_CONFIG_DIR', None),
    # data_dir overrides
    ('data_dir', 'XDG_DATA_HOME', True),
    ('data_dir', 'UH_USER_DIR', None),
    ('data_dir', 'UH_USER_DATA_DIR', None),
    # cache_dir overrides
    ('cache_dir', 'XDG_CACHE_HOME', True),
    ('cache_dir', 'UH_USER_DIR', 'cache'),
    ('cache_dir', 'UH_USER_CACHE_DIR', None),
)


def _resolve_directories_with_env(defaults: dict, env: dict, name: str = UH) -> dict:
	"""
	Pure function: applies environment variable overrides to default directory
	paths. No global state is read — everything comes from ``env``.
	``name`` is the game's directory name appended to the XDG directories.

	Returns a new dict; ``defaults`` is not modified.
	"""
	resolved = dict(defaults)
	for key, env_var, suffix in _ENV_VAR_OVERRIDES:
		value = env.get(env_var)
		if value:
			if suffix is True:
				resolved[key] = os.path.join(value, name)
			elif suffix is not None:
				resolved[key] = os.path.join(value, suffix)
			else:
				resolved[key] = value
	return resolved


def _default_directories(home_directory, name):
	if platform.system() == "Windows":
		user_dir = os.path.join(home_directory, 'My Games', name)
		return {
			'config_dir': user_dir,
			'data_dir': user_dir,
			'cache_dir': os.path.join(user_dir, "cache"),
		}
	return {
		'config_dir': os.path.join(home_directory, ".config", name),
		'data_dir': os.path.join(home_directory, ".local", "share", name),
		'cache_dir': os.path.join(home_directory, ".cache", name),
	}


def _take_over_original_directories(resolved, original):
	"""
	On the first start of To The Unknown, copy the settings and the user data (savegames,
	maps, screenshots) of Unknown Horizons, so a player of the original keeps them.
	The originals stay untouched; the cache is rebuilt instead of copied.
	"""
	for key in ('config_dir', 'data_dir'):
		new, old = resolved[key], original[key]
		if new == old or os.path.exists(new) or not os.path.isdir(old):
			continue # on Windows the data dir is the config dir, copied just before
		shutil.copytree(old, new, symlinks=True, ignore=shutil.ignore_patterns('cache'))


def get_user_game_directories(home_directory=None, env=None):
	"""
	Returns a triplet of directories for game-related data.
	The first value is the directory for configuration files (settings.xml)
	The second is the directory for game data (saves, maps, screenshots, logs)
	The third is the directory for cache (atlas-metadata.cache, yamldata.cache)

	If they do not exist yet, the config and data directories are copied from
	those of Unknown Horizons.

	``home_directory`` and ``env`` are explicit parameters, making this
	function fully testable without mocking ``os.environ`` or
	``platform.system``.
	"""
	home_directory = home_directory or get_home_directory()
	env = env if env is not None else os.environ

	resolved = _resolve_directories_with_env(_default_directories(home_directory, UH), env, UH)
	original = _resolve_directories_with_env(
		_default_directories(home_directory, ORIGINAL_UH), env, ORIGINAL_UH)
	_take_over_original_directories(resolved, original)

	config_dir = resolved['config_dir']
	data_dir = resolved['data_dir']
	cache_dir = resolved['cache_dir']

	for directory in (config_dir, data_dir, cache_dir):
		os.makedirs(directory, exist_ok=True)

	return config_dir, data_dir, cache_dir
