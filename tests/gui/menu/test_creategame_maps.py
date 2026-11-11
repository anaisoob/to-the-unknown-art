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


"""The create-game window offers a player limit that fits the map.

It runs without a master server (and without enet), unlike test_multiplayer.py.
"""

import os

import horizons.globals
import horizons.main
from horizons.gui.modules.multiplayermenu import CreateGame
from tests.gui import gui_test


def _selected_limit(gui):
	limit = gui.find('playerlimit')
	return limit.items[limit.selected]


@gui_test()
def test_player_limit_fits_the_map(gui):
	"""The player limit follows the map, a larger one shows a warning."""
	windows = horizons.main.gui.windows
	windows.open(CreateGame(windows))
	gui.run()
	warning = gui.find('too_many_players_lbl')

	gui.find('maplist').select('quattro')
	assert _selected_limit(gui) == 4
	assert warning.text == ""

	gui.find('playerlimit').select(5)
	assert '5' in warning.text

	# singularity is made for one player, two is the smallest game
	gui.find('maplist').select('singularity40')
	assert _selected_limit(gui) == 2
	assert '2' in warning.text

	shot = os.environ.get('UH_TEST_SCREENSHOT')
	if shot:
		gui.run(5)
		horizons.globals.fife.engine.getRenderBackend().captureScreen(shot)

	gui.trigger('multiplayer_creategame/cancel')
