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

"""Which buildings produce a resource, and where to find or build them.

Used by the production overview: clicking an input resource leads to the
buildings that produce it.
"""

from horizons.constants import BUILDINGS
from horizons.entities import Entities

_cache = {}  # type: dict
_cache_source = None


def get_producer_building_ids(res_id):
	"""Building ids that a player can build and that produce `res_id`, lowest tier first."""
	global _cache, _cache_source
	if _cache_source is not Entities.buildings:
		_cache, _cache_source = _build_map(), Entities.buildings
	return _cache.get(res_id, [])


def _build_map():
	producers = {}
	building_ids = set(Entities.buildings._future_entries) | set(dict.keys(Entities.buildings))
	for building_id in building_ids:
		building_class = Entities.buildings[building_id]
		if not building_class.costs:
			continue  # not buildable, e.g. fish deposits
		for entry in building_class.component_templates:
			if not isinstance(entry, dict):
				continue
			for component in entry.values():
				if not isinstance(component, dict):
					continue
				for line in component.get('productionlines', {}).values():
					for res, _amount in line.get('produces') or []:
						producers.setdefault(res, set()).add(building_id)
	return {res: sorted(ids, key=lambda b: (Entities.buildings[b].settler_level, b))
	        for res, ids in producers.items()}


def find_own_producers(res_id, building):
	"""The player's buildings in the settlement of `building` that produce `res_id`,
	nearest to `building` first."""
	settlement = building.settlement
	if settlement is None:
		return []
	found = []
	for building_id in get_producer_building_ids(res_id):
		if building_id == BUILDINGS.TREE:
			continue  # jumping between single trees is no help, plant one instead
		found.extend(settlement.buildings_by_id.get(building_id, []))
	origin = building.position.center
	return sorted(found, key=lambda b: (b.position.distance(origin), b.worldid))


def get_buildable_producer(res_id, player):
	"""Id of the lowest tier building producing `res_id` that `player` may build, or None."""
	for building_id in get_producer_building_ids(res_id):
		if Entities.buildings[building_id].settler_level <= player.settler_level:
			return building_id
	return None
