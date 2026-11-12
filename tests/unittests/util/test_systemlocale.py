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

from unittest import mock

import pytest

from horizons.util import systemlocale
from horizons.util.systemlocale import get_system_locale


@pytest.mark.parametrize('environ, expected', [
	({'LANG': 'de_DE.UTF-8'}, 'de_DE'),
	({'LANG': 'pt_BR'}, 'pt_BR'),
	({'LANG': 'sr_RS.UTF-8@latin'}, 'sr_RS@latin'),
	({'LANGUAGE': 'hr:en', 'LANG': 'de_DE.UTF-8'}, 'hr'),
	({'LC_ALL': 'fr_FR.UTF-8', 'LANG': 'de_DE.UTF-8'}, 'fr_FR'),
	({'LC_MESSAGES': 'it_IT.UTF-8', 'LANG': 'de_DE.UTF-8'}, 'it_IT'),
	({'LANG': 'C.UTF-8'}, None),
	({'LANG': 'POSIX'}, None),
	({'LANGUAGE': '', 'LANG': ''}, None),
	({}, None),
])
def test_linux(environ, expected):
	assert get_system_locale(environ, 'Linux') == expected


def test_windows_uses_the_user_setting():
	with mock.patch.object(systemlocale, '_windows_locale', return_value='de_DE'):
		assert get_system_locale({}, 'Windows') == 'de_DE'


def test_windows_without_a_setting_falls_back_to_the_environment():
	with mock.patch.object(systemlocale, '_windows_locale', return_value=None):
		assert get_system_locale({'LANG': 'nl_NL'}, 'Windows') == 'nl_NL'
		assert get_system_locale({}, 'Windows') is None


def test_windows_api_missing_elsewhere():
	assert systemlocale._windows_locale() is None   # no ctypes.windll here


def test_scenario_language_without_a_system_language():
	"""No language set (e.g. LANG unset): English, not a crash on None.split."""
	from horizons.constants import LANGUAGENAMES
	from horizons.gui.modules import singleplayermenu
	available = [LANGUAGENAMES['en'], LANGUAGENAMES['de']]
	with mock.patch.object(singleplayermenu, 'get_system_locale', return_value=None):
		assert singleplayermenu.ScenarioMapWidget.guess_suitable_default_locale(available) == 'en'
	with mock.patch.object(singleplayermenu, 'get_system_locale', return_value='de_AT'):
		assert singleplayermenu.ScenarioMapWidget.guess_suitable_default_locale(available) == 'de'
