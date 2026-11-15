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


from horizons.constants import GAME_SPEED
from horizons.scheduler import Scheduler
from horizons.world.building.buildable import BuildableSingle
from horizons.world.building.building import BasicBuilding


class Rubble(BasicBuilding, BuildableSingle):
	"""What a building shot down by ships leaves on each of its tiles (see
	BasicBuilding.shot_down). It goes after LIFETIME seconds; anything may be built
	on it, and it may be torn down.

	NOTE: Inheriting from BuildableSingle is needed as for the ruined tent (SettlerRuin).
	"""
	buildable_upon = True
	walkable = True
	LIFETIME = 5 * 60

	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
		self._vanish_in(GAME_SPEED.TICKS_PER_SECOND * self.LIFETIME)

	def _vanish_in(self, ticks):
		Scheduler().add_new_object(self.remove, self, run_in=max(1, ticks))

	def save(self, db):
		super().save(db)
		db("INSERT INTO rubble(rowid, remaining_ticks) VALUES(?, ?)",
		   self.worldid, Scheduler().get_remaining_ticks(self, self.remove))

	def load(self, db, worldid):
		super().load(db, worldid)
		rows = db("SELECT remaining_ticks FROM rubble WHERE rowid = ?", worldid)
		self._vanish_in(rows[0][0] if rows else 1)
