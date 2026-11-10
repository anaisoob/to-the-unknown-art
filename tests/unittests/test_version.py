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
# Free Software Foundation, Inc., 51 Franklin St, Fifth Floor, Boston, MA  02110-1301  USA
# ###################################################


import pytest

from horizons.constants import is_release_version


@pytest.mark.parametrize('version,result', [
	('0.1.0', True),
	('1.12.3', True),
	('0.1.0-3-gabc1234', False),
	('0.1.0-dirty', False),
	('2019.1', False),
	('36c33ab', False),
	('0.0', False)])
def test_is_release_version(version, result):
	"""Only an exact release tag is a release build; it checks for updates."""
	assert is_release_version(version) == result
