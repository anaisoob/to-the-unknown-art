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


from horizons.ai.aiplayer.basicbuilder import BasicBuilder
from horizons.ai.aiplayer.building import AbstractBuilding
from horizons.ai.aiplayer.buildingevaluator import BuildingEvaluator
from horizons.ai.aiplayer.constants import BUILDING_PURPOSE
from horizons.constants import BUILDINGS
from horizons.world.building.battery import Battery

# tiles a tower's cannons reach from its middle (the range of a cannon; Tower sets no less)
TOWER_REACH = 15
SEA_STEP = 2 # the sea in reach is counted on every SEA_STEP-th tile (fast enough, as exact)


class AbstractTower(AbstractBuilding):
	"""Wooden towers on the coast of a settlement at war (CoastalTowerGoal)."""

	@classmethod
	def _get_buildability_intersection(cls, settlement_manager, size, terrain_type, need_collector_connection):
		coords_set = super()._get_buildability_intersection(settlement_manager, size, terrain_type, need_collector_connection)
		personality = settlement_manager.owner.personality_manager.get('TowerEvaluator')
		water = settlement_manager.session.world.water
		near_coast = set()
		for (x, y) in coords_set:
			if any((x + dx, y + dy) in water
			       for dx in range(-personality.coast_distance, size[0] + personality.coast_distance)
			       for dy in range(-personality.coast_distance, size[1] + personality.coast_distance)):
				near_coast.add((x, y))
		return near_coast

	@property
	def evaluator_class(self):
		return TowerEvaluator

	@property
	def producer_building(self):
		"""Towers don't produce anything."""
		return False

	@classmethod
	def register_buildings(cls):
		cls._available_buildings[BUILDINGS.WOODEN_TOWER] = cls


class TowerEvaluator(BuildingEvaluator):
	"""Where a tower defends most: its own buildings in its reach that the warehouse and
	the other towers do not cover yet come first, then the danger noted there
	(NavyPlanner.danger_near: hostile warships seen, hits taken), then sea not covered
	yet, which only tells similar places apart."""
	need_collector_connection = False

	@classmethod
	def create(cls, area_builder, x, y, orientation):
		builder = BasicBuilder.create(BUILDINGS.WOODEN_TOWER, (x, y), orientation)
		settlement = area_builder.settlement
		owner = area_builder.owner
		centre = builder.position.center
		reach2 = TOWER_REACH * TOWER_REACH

		# what already guards: the warehouse's cannons and the towers built
		guards = [(w.position.center, Battery.RANGE) for w in settlement.buildings_by_id.get(BUILDINGS.WAREHOUSE, [])]
		guards += [(t.position.center, TOWER_REACH) for t in settlement.buildings_by_id.get(BUILDINGS.WOODEN_TOWER, [])]
		guards = [(guard.x, guard.y, reach * reach) for guard, reach in guards]

		def guarded(px, py):
			return any((px - gx) ** 2 + (py - gy) ** 2 <= r2 for gx, gy, r2 in guards)

		buildings = 0
		for building in settlement.buildings:
			if not building.takes_cannon_fire():
				continue
			bc = building.position.center
			if (bc.x - centre.x) ** 2 + (bc.y - centre.y) ** 2 <= reach2 and not guarded(bc.x, bc.y):
				buildings += 1

		water = area_builder.session.world.water
		new_sea = 0
		for px in range(centre.x - TOWER_REACH, centre.x + TOWER_REACH + 1, SEA_STEP):
			for py in range(centre.y - TOWER_REACH, centre.y + TOWER_REACH + 1, SEA_STEP):
				if (px - centre.x) ** 2 + (py - centre.y) ** 2 <= reach2 and (px, py) in water \
				   and not guarded(px, py):
					new_sea += 1
		if not buildings and not new_sea:
			return None # nothing to guard that is not guarded yet

		planner = getattr(owner, 'navy_planner', None)
		# danger where the warehouse or a tower already guards does not call for another
		# tower there (else the second one went right next to the first)
		danger = planner.danger_near(centre, TOWER_REACH, guarded) if planner is not None else 0.0

		personality = owner.personality_manager.get('TowerEvaluator')
		alignment = cls._get_alignment(area_builder, builder.position.tuple_iter())
		value = (buildings * personality.building_importance + danger * personality.danger_importance
		         + new_sea * personality.new_sea_importance + alignment * personality.alignment_importance)
		return TowerEvaluator(area_builder, builder, value)

	@property
	def purpose(self):
		return BUILDING_PURPOSE.TOWER


AbstractTower.register_buildings()
