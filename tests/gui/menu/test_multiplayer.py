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

import functools
import os
import subprocess
import sys

import pytest

from horizons.network import enet
from horizons.network.networkinterface import NetworkInterface
from tests.gui import gui_test

pytestmark = pytest.mark.skipif(enet is None, reason='No enet bindings available')


@pytest.fixture(autouse=True)
def master_server():
	"""
	Start our own master server for the multiplayer test because the official one is probably
	too old.
	"""
	args = [sys.executable, "run_server.py", "-p", "2002", "localhost"]
	process = subprocess.Popen(args, stdout=sys.stdout, stderr=sys.stderr)
	yield
	process.terminate()


mpmenu_test = functools.partial(gui_test, additional_cmdline=["--mp-master", "localhost:2002"])


def join(gui, address='localhost'):
	"""Main menu -> Multiplayer, join the server at *address*. With no game on the
	server a popup says so, and it is closed."""
	def connect():
		gui.find('multiplayer_connect_window/server_address').write(address)
		gui.trigger('multiplayer_connect_window/join')
		# no game on this server yet: a popup says so
		while not gui.find('popup_window'):
			gui.run()
		gui.trigger('popup_window/okButton')

	with gui.handler(connect):
		gui.trigger('menu/multi_label')


@mpmenu_test()
def test_join_without_a_game(gui):
	"""Joining a server without a game tells so and returns to the main menu."""
	join(gui)
	gui.run(1)
	assert gui.find('menu')
	assert not gui.find('multiplayermenu')
	assert not NetworkInterface().is_connected


@mpmenu_test()
def test_cancel(gui):
	def cancel():
		gui.trigger('multiplayer_connect_window/cancelButton')

	with gui.handler(cancel):
		gui.trigger('menu/multi_label')
	assert gui.find('menu')


@mpmenu_test()
def test_join_without_an_address(gui):
	"""Join with an empty address asks for one and comes back to the dialog."""
	def dialog():
		gui.find('multiplayer_connect_window/server_address').write('')
		gui.trigger('multiplayer_connect_window/join')
		while not gui.find('popup_window'):
			gui.run()
		gui.trigger('popup_window/okButton')
		# the dialog is shown again
		while not gui.find('multiplayer_connect_window'):
			gui.run()
		gui.trigger('multiplayer_connect_window/cancelButton')

	with gui.handler(dialog):
		gui.trigger('menu/multi_label')
	assert gui.find('menu')
	assert NetworkInterface() is None or not NetworkInterface().is_connected


@mpmenu_test()
def test_escape_closes_the_dialog(gui):
	"""Esc closes the Multiplayer dialog like its cancel button (the cancel event
	must not be None, or the dialog ignores Esc)."""
	import horizons.main
	from horizons.gui.widgets.imagebutton import CancelButton

	def escape():
		# Esc calls trigger_close(cancel), which does nothing for a None event
		dialog = horizons.main.gui.windows._windows[-1]
		assert dialog.return_events.get(CancelButton.DEFAULT_NAME) is not None
		gui.trigger('multiplayer_connect_window/cancelButton')

	with gui.handler(escape):
		gui.trigger('menu/multi_label')
	assert gui.find('menu')
	assert not gui.find('multiplayer_connect_window')
