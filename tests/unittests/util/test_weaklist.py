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

import gc

from horizons.util.python.weaklist import WeakList


class Thing:
	def __init__(self, value):
		self.value = value

	def __lt__(self, other):
		return self.value < other.value


def _values(weak_list):
	return [thing.value for thing in weak_list]


def test_sort():
	things = [Thing(3), Thing(1), Thing(2)]
	weak = WeakList(things)
	weak.sort()
	assert _values(weak) == [1, 2, 3]
	weak.sort(key=lambda t: t.value, reverse=True)
	assert _values(weak) == [3, 2, 1]


def test_slices():
	things = [Thing(i) for i in range(4)]
	weak = WeakList(things)
	assert isinstance(weak[:], WeakList)
	assert _values(weak[1:3]) == [1, 2]
	assert _values(weak[::-1]) == [3, 2, 1, 0]
	extra = Thing(9)
	weak[1:3] = [extra]
	assert _values(weak) == [0, 9, 3]
	del weak[:]
	assert len(weak) == 0


def test_dead_objects_leave_the_list():
	things = [Thing(1), Thing(2)]
	weak = WeakList(things)
	del things[0]
	gc.collect()
	assert _values(weak) == [2]
