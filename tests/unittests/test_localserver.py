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

import subprocess
from unittest import mock

import pytest

from horizons.network import enet, localserver


@pytest.fixture(autouse=True)
def no_server(tmp_path):
	with mock.patch('horizons.constants.PATHS.LOG_DIR', str(tmp_path)):
		yield
	localserver.stop()


@pytest.mark.skipif(enet is None, reason='No enet bindings available')
def test_restart_on_another_port():
	assert localserver.start(42010) is None
	first = localserver._process
	assert localserver.port() == 42010

	assert localserver.start(42010) is None  # running already
	assert localserver._process is first

	assert localserver.start(42011) is None  # another port: a new server
	assert localserver._process is not first
	assert first.poll() is not None
	assert localserver.port() == 42011

	localserver.stop()
	assert not localserver.is_running()
	assert localserver.port() is None


def test_no_preexec_fn_on_windows():
	process = mock.Mock()
	process.poll.return_value = None
	with mock.patch.object(localserver.os, 'name', 'nt'), \
	     mock.patch.object(localserver.subprocess, 'Popen', return_value=process) as popen, \
	     mock.patch.object(localserver, 'START_CHECK_SECONDS', 0):
		assert localserver.start(42012) is None
	assert 'preexec_fn' not in popen.call_args.kwargs
	localserver._process = None
	localserver._port = None


def test_popen_value_error_is_reported():
	with mock.patch.object(localserver.subprocess, 'Popen', side_effect=ValueError('not supported')):
		assert localserver.start(42013) == 'not supported'
	assert not localserver.is_running()
