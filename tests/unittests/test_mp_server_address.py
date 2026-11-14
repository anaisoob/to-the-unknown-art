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

from horizons.constants import NETWORK
from horizons.gui.modules.multiplayermenu import parse_server_address


@pytest.mark.parametrize('text, expected', [
	('192.168.1.20', ('192.168.1.20', NETWORK.SERVER_PORT)),
	('  192.168.1.20  ', ('192.168.1.20', NETWORK.SERVER_PORT)),
	('myhost:2003', ('myhost', 2003)),
	('', None),
	('   ', None),
	(':2003', None),
	('host:notaport', None),
	('host:0', None),
	('host:70000', None),
])
def test_parse_server_address(text, expected):
	assert parse_server_address(text) == expected
