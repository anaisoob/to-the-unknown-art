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

"""The logo and icons are named after the game; old settings still get an icon."""

import os
import re
from glob import glob

from horizons.constants import PATHS
from horizons.engine.engine import window_icon


def test_logo_and_icons_exist():
	for path in (PATHS.UH_LOGO_FILE, PATHS.DEFAULT_WINDOW_ICON_PATH,
	             'content/packages/to-the-unknown.ico', 'content/packages/to-the-unknown.xpm'):
		assert os.path.isfile(path), path


def test_old_window_icon_setting_falls_back():
	"""Settings of older versions (and of Unknown Horizons) name uh_32.png."""
	assert window_icon('content/gui/images/logos/uh_32.png') == PATHS.DEFAULT_WINDOW_ICON_PATH
	assert window_icon(None) == PATHS.DEFAULT_WINDOW_ICON_PATH
	assert window_icon(PATHS.DEFAULT_WINDOW_ICON_PATH) == PATHS.DEFAULT_WINDOW_ICON_PATH


def test_images_named_in_scenarios_exist():
	missing = []
	for scenario in glob('content/scenarios/*.yaml'):
		with open(scenario, encoding='utf-8') as f:
			for path in re.findall(r'content/[\w/.\-]+\.(?:png|xpm)', f.read()):
				# the logbook shows the HD image (0@2x.png) where only that is left
				if not os.path.isfile(path) and not os.path.isfile(path[:-4] + '@2x.png'):
					missing.append((scenario, path))
	assert not missing
