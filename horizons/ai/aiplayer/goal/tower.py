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


from horizons.ai.aiplayer.building import AbstractBuilding
from horizons.ai.aiplayer.goal.settlementgoal import SettlementGoal
from horizons.component.storagecomponent import StorageComponent
from horizons.constants import BUILDINGS, RES
from horizons.entities import Entities


class CoastalTowerGoal(SettlementGoal):
	"""While at war (NavyPlanner.at_war), a few wooden towers on the coast of each
	settlement, where they cover sea and buildings the warehouse's cannons do not."""

	def get_personality_name(self):
		return 'CoastalTowerGoal'

	@property
	def priority(self):
		if self.owner.navy_planner.alarmed:
			return self.personality.alarm_priority
		return super().priority

	def wants_tower(self):
		"""At war, with fewer towers than wanted (whether it has the materials or not)."""
		return (super().active and self.owner.navy_planner.at_war()
		        and self.settlement.count_buildings(BUILDINGS.WOODEN_TOWER) < self.personality.towers)

	def missing_materials(self):
		"""{resource: amount} of the tower's materials (not gold) the settlement lacks while
		it wants a tower: they go to the top of its buy list (ResourceManager.manager_buysell).
		Without them a settlement that made no tools nor cannons, and bought others, never
		got its tower (seen in a game of the user: plenty of gold, 1-2 tools)."""
		if not self.wants_tower():
			return {}
		inventory = self.settlement.get_component(StorageComponent).inventory
		costs = Entities.buildings[BUILDINGS.WOODEN_TOWER].costs
		return {res: amount for res, amount in costs.items()
		        if res != RES.GOLD and inventory[res] < amount}

	@property
	def active(self):
		if not self.wants_tower():
			return False
		# only with the cannons in stock: waiting for them would hold up all building here
		cannons = Entities.buildings[BUILDINGS.WOODEN_TOWER].costs.get(RES.CANNON, 0)
		return self.settlement.get_component(StorageComponent).inventory[RES.CANNON] >= cannons

	def execute(self):
		result = AbstractBuilding.buildings[BUILDINGS.WOODEN_TOWER].build(self.settlement_manager, None)[0]
		self._log_generic_build_result(result, 'coastal tower')
		return self._translate_build_result(result)
