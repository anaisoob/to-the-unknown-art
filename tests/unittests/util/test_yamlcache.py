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
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program; if not, write to the
# Free Software Foundation, Inc.,
# 51 Franklin St, Fifth Floor, Boston, MA 02110-1301 USA
# ###################################################

import os
import tempfile
from unittest import mock

from horizons.extscheduler import ExtScheduler
from horizons.util.yamlcache import YamlCache
from horizons.util.yamlcachestorage import YamlCacheStorage


def test_get_file_without_scheduler_writes_cache_and_releases_lock():
	"""Without an ExtScheduler the cache is written at once, and the lock is free again."""
	directory = tempfile.mkdtemp()
	yaml_file = os.path.join(directory, 'data.yaml')
	with open(yaml_file, 'w') as f:
		f.write('a: 1\n')
	storage = YamlCacheStorage.open(os.path.join(directory, 'cache'))

	with mock.patch.object(ExtScheduler, 'instance', None), \
	     mock.patch.object(YamlCache, 'cache', storage), \
	     mock.patch.object(YamlCache, 'sync_scheduled', False), \
	     mock.patch.object(storage, 'sync', wraps=storage.sync) as sync:
		assert YamlCache.get_file(yaml_file) == {'a': 1}
		assert sync.called
		assert not YamlCache.sync_scheduled
		assert not YamlCache.lock.locked()


def test_bad_game_data_keeps_its_error_and_names_the_file():
	"""The original error comes through, with a note naming the file (it used
	to be replaced by an AttributeError about e.message)."""
	import pytest

	directory = tempfile.mkdtemp()
	yaml_file = os.path.join(directory, 'bad.yaml')
	with open(yaml_file, 'w') as f:
		f.write('id: UNITS.NO_SUCH_UNIT\n')
	storage = YamlCacheStorage.open(os.path.join(directory, 'cache'))
	with mock.patch.object(ExtScheduler, 'instance', None), \
	     mock.patch.object(YamlCache, 'cache', storage), \
	     mock.patch.object(YamlCache, 'sync_scheduled', False):
		with pytest.raises(Exception) as info:
			YamlCache.get_file(yaml_file, game_data=True)
	assert not isinstance(info.value, AttributeError)
	assert 'NO_SUCH_UNIT' in str(info.value)
	assert any(yaml_file in note for note in getattr(info.value, '__notes__', []))
