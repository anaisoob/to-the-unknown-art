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

"""Save general python function decorators here"""

import functools
import time
import types

# A function's results for the same (hashable) arguments; functools.cache.
cachedfunction = functools.cache


def _key(args, kwargs):
	# dicts are not hashable, convert kwargs to a tuple
	return args, tuple(sorted(kwargs.items()))


class cachedmethod:
	"""Caches a method's return values per instance and arguments.

	The cache lives in the instance (a dict in its __dict__), so it goes away
	with the instance; a cache on the class would keep every instance, and with
	it e.g. its game session, alive for good.
	"""
	def __init__(self, func):
		self.func = func
		self.attribute = '_cachedmethod_{}_{}'.format(func.__name__, id(self))
		functools.update_wrapper(self, func)

	def _cache(self, instance):
		try:
			return instance.__dict__[self.attribute]
		except KeyError:
			cache = instance.__dict__[self.attribute] = {}
			return cache

	def _call(self, instance, *args, **kwargs):
		cache = self._cache(instance)
		key = _key(args, kwargs)
		try:
			return cache[key]
		except KeyError:
			value = cache[key] = self.func(instance, *args, **kwargs)
			return value

	def __get__(self, instance, cls=None):
		if instance is None:
			return self
		return types.MethodType(self._call, instance)


class _temporary_cachedmethod(cachedmethod):
	"""cachedmethod whose values expire after *timeout* seconds."""
	def __init__(self, func, timeout):
		super().__init__(func)
		self.timeout = timeout

	def _call(self, instance, *args, **kwargs):
		cache = self._cache(instance)
		key = _key(args, kwargs)
		now = time.time()
		entry = cache.get(key)
		if entry is not None and entry[1] + self.timeout >= now:
			return entry[0]
		value = self.func(instance, *args, **kwargs)
		cache[key] = (value, now)
		return value


def temporary_cachedmethod(timeout):
	"""Same as cachedmethod, but cached values only remain valid for a certain duration
	@param timeout: number of seconds to cache the value for
	"""
	return functools.partial(_temporary_cachedmethod, timeout=timeout)


# A read-only property calculated on first use and then kept in the instance.
cachedproperty = functools.cached_property
