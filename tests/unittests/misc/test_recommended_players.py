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
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program; if not, write to the
# Free Software Foundation, Inc.,
# 51 Franklin St, Fifth Floor, Boston, MA 02110-1301 USA
# ###################################################


import os

import pytest

from horizons.gui.util import too_many_players_text
from horizons.savegamemanager import SavegameManager, parse_max_recommended_players


@pytest.mark.parametrize('value, expected', [
	('1', 1),
	('4', 4),
	('4-6', 6),
	(3, 3),
	('undefined', None),
	('', None),
])
def test_parse_max_recommended_players(value, expected):
	assert parse_max_recommended_players(value) == expected


def test_shipped_maps_say_how_many_players_they_fit():
	maps_dir = os.path.join('content', 'maps')
	for name in os.listdir(maps_dir):
		if name.endswith('.sqlite'):
			assert SavegameManager.get_max_recommended_players(os.path.join(maps_dir, name)), name


def test_singularity_is_a_map_for_one_player():
	assert SavegameManager.get_max_recommended_players('content/maps/singularity40.sqlite') == 1


def test_warning_only_above_what_the_map_fits():
	assert too_many_players_text(1, 1) == ""
	assert too_many_players_text(4, 6) == ""
	assert too_many_players_text(3, None) == ""
	assert "3" in too_many_players_text(3, 1)
