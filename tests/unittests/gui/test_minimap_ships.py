# SPDX-License-Identifier: GPL-2.0-or-later

from types import SimpleNamespace
from unittest.mock import Mock

from horizons.constants import UNITS
from horizons.gui.widgets.minimap import Minimap


def test_collision_registered_fishers_are_not_drawn_as_minimap_ships():
	owner = SimpleNamespace(color=Mock(), regular_player=False)
	owner.color.to_tuple.return_value = (255, 255, 0)
	ships = [SimpleNamespace(id=kind, in_ship_map=True, owner=owner, position=Mock())
	         for kind in (UNITS.HUKER_SHIP, UNITS.FISHER_BOAT, UNITS.FRIGATE)]
	minimap = Minimap.__new__(Minimap)
	minimap._id = 'test'
	minimap.world = SimpleNamespace(ships=ships, settlements=[], pirate=None)
	minimap.session = SimpleNamespace(world=minimap.world, selected_instances=[])
	minimap.imagemanager = Mock()
	minimap.transform = Mock()
	minimap.transform.world_to_minimap.return_value = (10, 10)
	minimap.minimap_image = Mock()
	minimap._last_settlements = set()

	minimap._timed_update()
	assert minimap.minimap_image.rendertarget.addImage.call_count == 2
	assert minimap.imagemanager.load.call_count == 2
