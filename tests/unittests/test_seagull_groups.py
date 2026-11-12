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


"""Seagulls fly in loose, irregular groups, not in a V."""

import math
import random

from horizons.world.seagulls import FLOCK_SIZES, MIN_SPACING, loose_group


def test_groups_keep_their_distance_and_differ():
	random.seed(4)
	shapes = set()
	for number in FLOCK_SIZES:
		for _ in range(20):
			places = loose_group(number)
			assert len(places) == number
			assert places[0] == (0.0, 0.0)
			for i, (b1, s1) in enumerate(places):
				assert b1 >= 0
				for b2, s2 in places[i + 1:]:
					assert math.hypot(b1 - b2, s1 - s2) >= MIN_SPACING - 1e-9
			shapes.add(tuple(round(c, 1) for place in places for c in place))
	assert len(shapes) > 100, 'every group looks different'
