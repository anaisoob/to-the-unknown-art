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

"""Cache decorators keep results, but not the objects they belong to."""

import gc
import weakref
from unittest import mock

from horizons.util.python import decorators


class Counter:
	def __init__(self):
		self.calls = 0

	@decorators.cachedmethod
	def double(self, value):
		self.calls += 1
		return 2 * value

	@decorators.temporary_cachedmethod(timeout=10)
	def triple(self, value):
		self.calls += 1
		return 3 * value


def test_cachedmethod_caches_per_instance():
	a, b = Counter(), Counter()
	assert a.double(2) == a.double(2) == 4
	assert a.calls == 1
	assert b.double(2) == 4
	assert b.calls == 1


def test_cachedmethod_does_not_keep_the_instance_alive():
	"""The cache used to be a dict on the class with the instance in its keys:
	every object (and its game session) stayed in memory for good."""
	counter = Counter()
	counter.double(1)
	counter.triple(1)
	ref = weakref.ref(counter)
	del counter
	gc.collect()
	assert ref() is None


def test_bound_method_keeps_its_instance():
	"""A method fetched from one object stays bound to it (it used to call the
	object whose method was fetched last)."""
	a, b = Counter(), Counter()
	method = a.double
	b.double(5)
	method(1)
	assert (a.calls, b.calls) == (1, 1)


def test_temporary_cachedmethod_expires():
	counter = Counter()
	with mock.patch.object(decorators.time, 'time', return_value=100.0):
		assert counter.triple(1) == 3
		counter.triple(1)
	assert counter.calls == 1
	with mock.patch.object(decorators.time, 'time', return_value=111.0):
		counter.triple(1)
	assert counter.calls == 2


def test_cachedfunction():
	calls = []

	@decorators.cachedfunction
	def square(x):
		calls.append(x)
		return x * x

	assert square(3) == square(3) == 9
	assert calls == [3]


def test_deposit_ranges_can_be_used_twice():
	"""The ranges were a cached generator: empty from the second use on, so the
	deposit tab showed no ranges once the deposit had been filled."""
	from horizons.component.depositcomponent import DepositComponent
	deposit = DepositComponent({4: {'min_amount': 10, 'max_amount': 20}, 7: {'max_amount': 5}})
	first = list(deposit.get_res_ranges())
	second = list(deposit.get_res_ranges())
	assert first == second == [(4, 10, 20), (7, 0, 5)]
