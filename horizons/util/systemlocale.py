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
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program; if not, write to the
# Free Software Foundation, Inc.,
# 51 Franklin St, Fifth Floor, Boston, MA  02110-1301  USA
# ###################################################

"""The language the player's system is set to, without locale.getdefaultlocale()
(deprecated since Python 3.11, to be removed in 3.15)."""

import os
import platform

# the order gettext uses: LANGUAGE (a list), then the locale categories
ENVIRONMENT_VARIABLES = ('LANGUAGE', 'LC_ALL', 'LC_MESSAGES', 'LANG')


def _windows_locale():
	"""'de_DE' from the Windows user settings, or None."""
	try:
		import ctypes
		buffer = ctypes.create_unicode_buffer(85) # LOCALE_NAME_MAX_LENGTH
		if ctypes.windll.kernel32.GetUserDefaultLocaleName(buffer, len(buffer)):
			return buffer.value.replace('-', '_') or None
	except (AttributeError, OSError):
		pass
	return None


def get_system_locale(environ=None, system=None):
	"""Locale code of the system language, e.g. 'de_DE', 'pt_BR' or 'sr@latin',
	or None when none is set (also for 'C' and 'POSIX').
	@param environ, system: for tests, default os.environ and platform.system()"""
	environ = os.environ if environ is None else environ
	system = platform.system() if system is None else system

	if system == 'Windows':
		code = _windows_locale()
		if code:
			return code

	for variable in ENVIRONMENT_VARIABLES:
		value = environ.get(variable, '')
		# LANGUAGE may list several ("de:en"); a value may carry an encoding
		value = value.split(':')[0]
		code, _, rest = value.partition('.')
		modifier = rest.partition('@')[2]
		if modifier and '@' not in code:
			code = f'{code}@{modifier}'
		if code and code not in ('C', 'POSIX'):
			return code
	return None
