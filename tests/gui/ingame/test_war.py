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

"""Fighting at sea: the attack cursor, the health of an enemy ship, cannon shots."""

from unittest import mock

import horizons.globals
from horizons.command.unit import CreateUnit
from horizons.component.ambientsoundcomponent import AmbientSoundComponent
from horizons.component.healthcomponent import HealthComponent
from horizons.constants import UNITS, WEAPONS
from horizons.gui.mousetools import AttackingTool, SelectionTool
from horizons.util.shapes import Point
from horizons.world.units import weapon
from tests.gui import gui_test
from tests.gui.helper import get_player_ship


def _open_water(session):
	"""A tile of open water near the middle of the view with open water around it."""
	world = session.world
	centre = session.view.cam.getLocation().getExactLayerCoordinates()
	ok = lambda x, y: all((x + a, y + b) in world.water and world.get_island_tuple((x + a, y + b)) is None
	                      for a in range(-4, 5) for b in range(-4, 5))
	near = sorted(world.water, key=lambda p: abs(p[0] - centre.x) + abs(p[1] - centre.y))
	return next(p for p in near if ok(*p))


@gui_test(use_fixture='plain', timeout=60)
def test_attack_cursor_is_reset_when_another_tool_takes_over(gui):
	"""Clicking a building while the sword was shown over an enemy kept the sword."""
	session = gui.session
	engine = horizons.globals.fife
	player = session.world.player
	x, y = _open_water(session)
	frigate = CreateUnit(player.worldid, UNITS.FRIGATE, x, y)(player)
	gui.select([frigate])
	assert isinstance(session.ingame_gui.cursor, AttackingTool)
	engine.set_cursor_image('attacking') # the mouse is over an enemy

	# a click on a ship that cannot fight (or a building) selects it
	gui.select([get_player_ship(session)])
	assert isinstance(session.ingame_gui.cursor, SelectionTool)
	assert not isinstance(session.ingame_gui.cursor, AttackingTool)
	assert engine._tool_cursor is engine.cursor_images['default']


@gui_test(use_fixture='plain', timeout=60)
def test_enemy_ship_shows_its_health(gui):
	session = gui.session
	pirate = session.world.pirate
	assert pirate is not None
	x, y = _open_water(session)
	ship = CreateUnit(pirate.worldid, UNITS.PIRATE_SHIP, x, y)(pirate)
	gui.select([ship])
	label = gui.find('health_label')
	assert label is not None and label.isVisible()
	health = ship.get_component(HealthComponent)
	assert label.text == f'{int(health.health)}/{int(health.max_health)}'

	health.deal_damage(WEAPONS.CANNON, 7)
	gui.run()
	assert label.text == f'{int(health.health)}/{int(health.max_health)}'


@gui_test(use_fixture='plain', timeout=60)
def test_cannon_shots_are_heard_in_view(gui):
	session = gui.session
	player = session.world.player
	x, y = _open_water(session)
	frigate = CreateUnit(player.worldid, UNITS.FRIGATE, x, y)(player)
	frigate.add_weapon_to_storage(WEAPONS.CANNON)
	cannon = next(w for w in frigate._weapon_storage if w.weapon_id == WEAPONS.CANNON)
	reach = (cannon.get_minimum_range() + cannon.get_maximum_range()) // 2
	target = Point(x + reach, y)

	with mock.patch.object(AmbientSoundComponent, 'play_ambient_once') as play:
		frigate.fire_all_weapons(target)
		# one call per cannon of the broadside; min_gap (not mocked here) thins them out
		shots = play.call_count
		assert shots >= 1
		assert all(c[0][0] in weapon.CANNON_SOUNDS for c in play.call_args_list)
		assert all(c[0][1] == frigate.position.center for c in play.call_args_list)

		# a shot far out of view is not heard
		cannon._play_shot(Point(x + 200, y + 200))
		assert play.call_count == shots
