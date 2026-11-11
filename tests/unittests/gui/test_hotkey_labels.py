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


import re

from horizons.gui.keylisteners.keyconfig import KeyConfig


def test_hotkey_labels_follow_the_actions():
	"""The hotkeys page puts label i next to the buttons of bindable action i."""
	with open('content/gui/xml/mainmenu/hotkeys.xml', encoding='utf-8') as f:
		labels = re.findall(r'name="lbl_([A-Z_]+)"', f.read())
	actions = [str(action) for action in KeyConfig._Actions if str(action) not in ('DEBUG', 'ESCAPE')]
	assert labels == actions
