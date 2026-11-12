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

"""The random map preview runs in a child process; nothing of it is left behind."""

import os
import tempfile
from unittest import mock

import pytest

from horizons.gui.modules import singleplayermenu
from horizons.gui.modules.singleplayermenu import RandomMapWidget


class FakeProcess:
	def __init__(self, *args, **kwargs):
		self.returncode = None
		self.killed = self.waited = False

	def poll(self):
		return self.returncode

	def kill(self):
		self.killed = True
		self.returncode = -9

	def wait(self):
		self.waited = True
		return self.returncode


@pytest.fixture
def widget():
	directory = tempfile.mkdtemp()
	real_mkstemp = tempfile.mkstemp
	w = RandomMapWidget.__new__(RandomMapWidget)
	w._gui = mock.Mock()
	w._gui.findChild.return_value.width = w._gui.findChild.return_value.height = 100
	w._last_map_parameters = None
	w._preview_process = w._preview_output = w._preview_stdout = None
	w._map_preview = None
	w._set_map_preview_status = mock.Mock()
	seeds = iter(range(100))
	w._get_map_parameters = lambda: ('seed', next(seeds))
	processes = []

	def popen(*args, **kwargs):
		processes.append(FakeProcess())
		return processes[-1]

	with mock.patch.object(singleplayermenu.subprocess, 'Popen', side_effect=popen), \
	     mock.patch.object(singleplayermenu, 'ExtScheduler'), \
	     mock.patch.object(singleplayermenu, '_get_horizons_main'), \
	     mock.patch.object(singleplayermenu.tempfile, 'mkstemp',
	                       side_effect=lambda: real_mkstemp(dir=directory)):
		yield w, processes, directory


def test_new_preview_and_closing_leave_no_files_or_processes(widget):
	w, processes, directory = widget
	w._update_map_preview()
	w._update_map_preview()   # parameters changed while the first one runs
	assert processes[0].killed and processes[0].waited
	assert len(os.listdir(directory)) == 1
	w.end()
	assert processes[1].killed and processes[1].waited
	assert os.listdir(directory) == []


def test_failed_preview_leaves_no_file(widget):
	w, processes, directory = widget
	w._update_map_preview()
	processes[0].returncode = 1
	w._poll_preview_process()
	assert processes[0].waited
	assert os.listdir(directory) == []
	assert w._set_map_preview_status.called


def test_preview_without_data_leaves_no_file(widget):
	w, processes, directory = widget
	w._update_map_preview()
	processes[0].returncode = 0
	w._poll_preview_process()   # the process wrote nothing
	assert os.listdir(directory) == []
	assert w._set_map_preview_status.called
