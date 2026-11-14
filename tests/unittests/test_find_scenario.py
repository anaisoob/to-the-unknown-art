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

from unittest import mock

import pytest

from horizons.main import _find_scenario

DB = {
	'tutorial': [('en', 'content/scenarios/tutorial_en.yaml'), ('de', 'content/scenarios/tutorial_de.yaml')],
	'tutorial_at_sea': [('en', 'content/scenarios/tutorial_at_sea_en.yaml')],
	'The_Unknown': [('en', 'content/scenarios/The_Unknown_en.yaml')],
}


@pytest.fixture(autouse=True)
def english():
	with mock.patch('horizons.globals.fife') as fife:
		fife.get_locale.return_value = 'en'
		yield


@pytest.mark.parametrize('name, path', [
	('tutorial', 'content/scenarios/tutorial_en.yaml'),  # also the start of another name
	('tutorial_at_sea', 'content/scenarios/tutorial_at_sea_en.yaml'),
	('content/scenarios/tutorial_de.yaml', 'content/scenarios/tutorial_de.yaml'),
	('content/scenarios/tutorial_at_sea_en.yaml', 'content/scenarios/tutorial_at_sea_en.yaml'),
	('content/scenarios/The_Unknown_en.yaml', 'content/scenarios/The_Unknown_en.yaml'),
])
def test_find_scenario(name, path):
	assert _find_scenario(name, DB) == path


def test_unknown_scenario():
	assert _find_scenario('nothing', DB) is None
