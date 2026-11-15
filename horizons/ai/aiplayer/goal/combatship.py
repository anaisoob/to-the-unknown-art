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

from horizons.ai.aiplayer.goal.settlementgoal import SettlementGoal
from horizons.component.storagecomponent import StorageComponent
from horizons.constants import BUILDINGS, RES

# the cannons of a frigate (content/objects/buildings/boatbuilder.yaml): without them its
# production waits, and the boat builder builds nothing else meanwhile
FRIGATE_CANNONS = 7


class CombatShipGoal(SettlementGoal):
	def get_personality_name(self):
		return 'CombatShipGoal'

	@property
	def priority(self):
		if self.owner.navy_planner.alarmed:
			return self.personality.alarm_priority
		return super().priority

	def _has_cannons(self):
		boat_builder = self.owner.unit_builder._get_boat_builders()[0]
		inventory = boat_builder.settlement.get_component(StorageComponent).inventory
		return inventory[RES.CANNON] >= FRIGATE_CANNONS

	@property
	def active(self):
		return super().active \
			and self.owner.count_buildings(BUILDINGS.BOAT_BUILDER) \
			and self.owner.need_more_combat_ships \
			and not self.owner.unit_builder.num_ships_being_built \
			and self._has_cannons()

	def execute(self):
		self.settlement_manager.log.info('%s start building frigate', self)
		self.owner.unit_builder.build_combat_ship()
