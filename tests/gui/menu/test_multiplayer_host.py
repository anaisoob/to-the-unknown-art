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

import pytest

from horizons.network import enet, localserver
from horizons.network.networkinterface import NetworkInterface
from tests.gui import gui_test

pytestmark = pytest.mark.skipif(enet is None, reason='No enet bindings available')


@gui_test(timeout=120)
def test_host_on_this_computer(gui):
	"""'Host on this computer' starts the game's own server and goes straight to
	choosing the map, then into the lobby; leaving both returns to the main menu."""
	def host():
		gui.trigger('multiplayer_connect_window/host')
		# then a popup tells the address the other players join with
		while not gui.find('popup_window'):
			gui.run()
		gui.trigger('popup_window/okButton')

	with gui.handler(host):
		gui.trigger('menu/multi_label')
	gui.run(1)

	assert localserver.is_running()
	assert NetworkInterface().is_connected
	assert not gui.find('multiplayermenu')  # no list of games
	assert gui.find('multiplayer_creategame')

	gui.find('maplist').select('quattro')
	gui.find('playerlimit').select(2)
	gui.trigger('multiplayer_creategame/create')
	assert len(NetworkInterface().get_active_games()) == 1

	# send a chat message, change the name in the lobby
	gui.find('chatTextField').write('Text').enter()
	gui.trigger('multiplayer_gamelobby/pname_' + NetworkInterface().get_client_name())
	gui.find('set_player_details_dialog_window/playername').write('Darkwing')
	gui.trigger('set_player_details_dialog_window/okButton')
	gui.run(2)
	assert NetworkInterface().get_client_name() == 'Darkwing'

	gui.trigger('multiplayer_gamelobby/cancel')
	gui.trigger('multiplayer_creategame/cancel')
	gui.run(1)
	assert gui.find('menu')
	assert not NetworkInterface().is_connected
	localserver.stop()
	assert not localserver.is_running()
