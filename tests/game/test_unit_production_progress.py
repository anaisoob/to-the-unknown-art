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

from horizons.command.building import Build
from horizons.component.storagecomponent import StorageComponent
from horizons.constants import BUILDINGS, PRODUCTIONLINES, RES
from horizons.world.production.producer import Producer
from tests.game import game_test, settle


@game_test()
def test_progress_follows_the_building_time(s, p):
	"""With all resources there at once, the progress grows with the building time
	and reaches 100 % when the ship is launched, not when the resources are taken."""
	settlement, island = settle(s)
	builder = Build(BUILDINGS.BOAT_BUILDER, 35, 20, island, settlement=settlement)(p)
	inventory = builder.get_component(StorageComponent).inventory
	inventory.alter(RES.TEXTILE, 10)
	inventory.alter(RES.BOARDS, 10)
	inventory.alter(RES.TOOLS, 5)
	producer = builder.get_component(Producer)
	ships = len(s.world.ships)
	producer.add_production_by_id(PRODUCTIONLINES.HUKER)

	s.run(ticks=2)
	assert producer.get_production_progress() < 0.1

	values = []
	while len(s.world.ships) == ships:
		values.append(producer.get_production_progress())
		s.run(seconds=5)
		assert len(values) < 40, 'no ship after 200 s'
	assert values == sorted(values)  # never goes back
	assert 0.4 < values[len(values) // 2] < 0.6
	assert max(values) < 1.0
