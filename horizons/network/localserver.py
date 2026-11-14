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

"""A multiplayer server run by the game itself, for games in the player's own network.

There are no public servers. A player who hosts starts run_server.py next to the
game as a child process; it stops when the game ends.
"""

import atexit
import logging
import os
import socket
import subprocess
import sys
import time

from horizons.constants import NETWORK, PATHS

log = logging.getLogger("network.localserver")

# where run_server.py lies: the game's root directory
GAME_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SERVER_SCRIPT = os.path.join(GAME_DIR, "run_server.py")

# how long to wait for the server to fail at start (e.g. port taken)
START_CHECK_SECONDS = 1.0

# the port a hosting player's server listens on; NETWORK.SERVER_PORT changes with the
# address a player joins, so it is taken here once
DEFAULT_PORT = NETWORK.SERVER_PORT

_process = None
_port = None


def is_running():
	return _process is not None and _process.poll() is None


def port():
	"""The port the running server listens on, or None."""
	return _port if is_running() else None


def start(port=DEFAULT_PORT):
	"""Start the server if it is not running yet, listening on all network interfaces.
	A server running on another port is restarted on this one.

	@return: None on success, else a text describing the problem
	"""
	global _process, _port
	if is_running():
		if _port == port:
			return None
		stop()
	if not os.path.isfile(SERVER_SCRIPT):
		return f"{SERVER_SCRIPT} is missing."

	log_path = os.path.join(PATHS.LOG_DIR, "server.log")
	os.makedirs(PATHS.LOG_DIR, exist_ok=True)
	log_file = open(log_path, "a")
	args = [sys.executable, "-s", SERVER_SCRIPT, "-p", str(port), "0.0.0.0"]
	log.info("starting %s", args)
	# preexec_fn exists only on POSIX systems (Popen raises ValueError on Windows)
	extra = {'preexec_fn': _stop_with_parent} if os.name == 'posix' else {}
	try:
		_process = subprocess.Popen(args, cwd=GAME_DIR, stdout=log_file, stderr=log_file,
		                            stdin=subprocess.DEVNULL, **extra)
	except (OSError, ValueError) as e:
		log_file.close()
		return str(e)
	log_file.close()  # the child has its own handle

	deadline = time.monotonic() + START_CHECK_SECONDS
	while time.monotonic() < deadline:
		if _process.poll() is not None:
			code = _process.returncode
			_process = None
			return f"The server stopped at once (exit code {code}), see {log_path}."
		time.sleep(0.05)
	_port = port
	return None


def stop():
	global _process, _port
	_port = None
	if _process is None:
		return
	if _process.poll() is None:
		_process.terminate()
		try:
			_process.wait(timeout=3)
		except subprocess.TimeoutExpired:
			_process.kill()
	_process = None


atexit.register(stop)


def _stop_with_parent():
	"""Runs in the child before the server starts: on Linux, end it when the game dies,
	even after a crash."""
	if not sys.platform.startswith("linux"):
		return
	try:
		import ctypes
		import signal
		PR_SET_PDEATHSIG = 1
		ctypes.CDLL("libc.so.6", use_errno=True).prctl(PR_SET_PDEATHSIG, signal.SIGTERM)
	except Exception:
		pass


def lan_address():
	"""The address other computers in the network reach this one with, or None.

	Connecting a UDP socket sends nothing; it only makes the system choose the
	interface it would route through.
	"""
	for target in ("192.168.0.1", "10.0.0.1", "8.8.8.8"):
		try:
			with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
				s.connect((target, 9))
				address = s.getsockname()[0]
		except OSError:
			continue
		if address and not address.startswith("127."):
			return address
	return None
