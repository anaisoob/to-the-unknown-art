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

# tiles of sea the evaluator looks at around a tower (its cannons reach 15 from the middle;
# the near sea is where ships shell the coast)
COVER_RADIUS = 10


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
	need_collector_connection = False

	@classmethod
	def create(cls, area_builder, x, y, orientation):
		builder = BasicBuilder.create(BUILDINGS.WOODEN_TOWER, (x, y), orientation)
		settlement = area_builder.settlement
		centre = builder.position.center
		# what already covers the sea: the warehouse's cannons and the towers built
		guards = [(warehouse.position.center, Battery.RANGE)
		          for warehouse in settlement.buildings_by_id.get(BUILDINGS.WAREHOUSE, [])]
		guards += [(tower.position.center, COVER_RADIUS)
		           for tower in settlement.buildings_by_id.get(BUILDINGS.WOODEN_TOWER, [])]
		guards = [(guard.x, guard.y, reach * reach) for guard, reach in guards]
		water = area_builder.session.world.water
		new_sea = 0
		for (x, y) in builder.position.get_radius_coordinates(COVER_RADIUS):
			if (x, y) in water and not any((x - gx) ** 2 + (y - gy) ** 2 <= reach2
			                               for gx, gy, reach2 in guards):
				new_sea += 1
		if not new_sea:
			return None # nothing to guard that is not guarded yet
		buildings = sum(1 for building in settlement.buildings
		                if not building.walkable and building.position.distance(centre) <= COVER_RADIUS)

		personality = area_builder.owner.personality_manager.get('TowerEvaluator')
		alignment = cls._get_alignment(area_builder, builder.position.tuple_iter())
		value = (new_sea * personality.new_sea_importance + buildings * personality.building_importance
		         + alignment * personality.alignment_importance)
		return TowerEvaluator(area_builder, builder, value)

	@property
	def purpose(self):
		return BUILDING_PURPOSE.TOWER


AbstractTower.register_buildings()
