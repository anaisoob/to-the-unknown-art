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

from horizons.util.python.weakmethodlist import WeakMethodList


class Listener:
	def __init__(self):
		self.calls = []

	def first(self):
		self.calls.append('first')

	def second(self):
		self.calls.append('second')


def test_callbacks_from_a_list_or_another_weakmethodlist():
	"""A collector teleported home passes its move callbacks (a WeakMethodList) on:
	isinstance() was called with three arguments, so this always failed."""
	listener = Listener()
	callbacks = WeakMethodList([listener.first, listener.second])
	WeakMethodList(callbacks).execute()
	WeakMethodList((listener.first,)).execute()
	assert listener.calls == ['first', 'second', 'first']
