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
# MERCHANTABILITY OR FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program; if not, write to the
# Free Software Foundation, Inc.,
# 51 Franklin St, Fifth Floor, Boston, MA  02110-1301  USA
# ###################################################

from horizons.command.building import Build
from horizons.component.storagecomponent import StorageComponent
from horizons.constants import BUILDINGS, RES
from horizons.entities import Entities
from horizons.gui.mousetools.buildingtool import BuildingTool
from tests.gui import gui_test
from tests.gui.helper import found_settlement


def _build(gui, settlement, building_id, candidates):
	player = gui.session.world.player
	for x, y in candidates:
		building = Build(building_id, x, y, settlement.island, settlement=settlement)(player)
		if building:
			return building
	raise AssertionError(f"could not place building {building_id}")


def _iron_ingots_button(gui, toolmaker):
	gui.select([toolmaker])
	gui.run()
	inputs = gui.find('input_res')
	buttons = [w for w in inputs.children if getattr(w, 'res_id', None) == RES.IRON_INGOTS]
	assert buttons, "the toolmaker should show iron ingots as input"
	return buttons[0].button


SPOTS = [(x, y) for y in range(8, 20, 3) for x in range(4, 20, 3)]


@gui_test(use_dev_map=True, timeout=120)
def test_input_resource_leads_to_producer(gui):
	settlement = found_settlement(gui, (11, 1), (11, 6))
	player = gui.session.world.player
	inventory = settlement.get_component(StorageComponent).inventory
	for res in (RES.BOARDS, RES.TOOLS, RES.BRICKS):
		inventory.alter(res, 50)
	player.get_component(StorageComponent).inventory.alter(RES.GOLD, 10000)
	player.settler_level = Entities.buildings[BUILDINGS.SMELTERY].settler_level
	toolmaker = _build(gui, settlement, BUILDINGS.TOOLMAKER, SPOTS)

	# no smeltery yet: the click starts building one
	button = _iron_ingots_button(gui, toolmaker)
	assert 'Smeltery' in button.helptext
	gui.trigger(button)
	assert isinstance(gui.cursor, BuildingTool)
	assert gui.cursor._class.id == BUILDINGS.SMELTERY
	gui.press_key(gui.Key.ESCAPE)

	# with a smeltery, the click selects it
	smeltery = _build(gui, settlement, BUILDINGS.SMELTERY, SPOTS)
	button = _iron_ingots_button(gui, toolmaker)
	gui.trigger(button)
	assert gui.session.selected_instances == {smeltery}
