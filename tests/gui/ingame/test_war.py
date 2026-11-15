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

import time
from unittest import mock

from fife import fife

import horizons.globals
from horizons.command.unit import CreateUnit
from horizons.component.ambientsoundcomponent import AmbientSoundComponent
from horizons.component.healthcomponent import HealthComponent
from horizons.component.stancecomponent import NoneStance
from horizons.constants import UNITS, WEAPONS
from horizons.gui.mousetools import AttackingTool, SelectionTool
from horizons.gui.mousetools.attackingtool import ATTACK_ORDER_SOUND
from horizons.util.shapes import Point
from horizons.world.units import weapon
from tests.gui import gui_test
from tests.gui.helper import get_player_ship


def _run_real_seconds(gui, seconds):
	"""Let *seconds* of real time pass (gui.run counts game time, faster in the tests)."""
	end = time.monotonic() + seconds
	while time.monotonic() < end:
		gui.run(0.5)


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


@gui_test(use_fixture='plain', timeout=60)
def test_an_attack_order_is_heard(gui):
	session = gui.session
	player = session.world.player
	pirate = session.world.pirate
	x, y = _open_water(session)
	frigate = CreateUnit(player.worldid, UNITS.FRIGATE, x, y)(player)
	enemy = CreateUnit(pirate.worldid, UNITS.PIRATE_SHIP, x + 8, y)(pirate)
	gui.select([frigate])
	tool = session.ingame_gui.cursor
	assert isinstance(tool, AttackingTool)

	evt = mock.Mock()
	evt.getButton.return_value = fife.MouseEvent.RIGHT
	evt.isConsumedByWidgets.return_value = False
	evt.getX.return_value = evt.getY.return_value = 100
	with mock.patch.object(AmbientSoundComponent, 'play_ambient_once') as play, \
	     mock.patch.object(tool, '_get_attackable_instance', return_value=enemy):
		tool.mousePressed(evt)
	# (the cannons may already fire too)
	assert [c for c in play.call_args_list if c[0] == (ATTACK_ORDER_SOUND,)] == [mock.call(ATTACK_ORDER_SOUND)]
	assert frigate.get_attack_target() is enemy

	# a plain move order is silent
	with mock.patch.object(AmbientSoundComponent, 'play_ambient_once') as play, \
	     mock.patch.object(tool, '_get_attackable_instance', return_value=None):
		tool.mousePressed(evt)
	assert not [c for c in play.call_args_list if c[0] == (ATTACK_ORDER_SOUND,)]


def _effects(session):
	return [i for layer in session.view.layers for i in layer.getInstances()
	        if i.getName().startswith('combatfx_')]


@gui_test(use_fixture='plain', timeout=60)
def test_shots_show_smoke_hits_and_splashes(gui):
	session = gui.session
	effects = session.combat_effects
	player = session.world.player
	pirate = session.world.pirate
	x, y = _open_water(session)
	frigate = CreateUnit(player.worldid, UNITS.FRIGATE, x, y)(player)
	frigate.stance = NoneStance # at war with the pirate, it would start a fight of its own
	enemy = CreateUnit(pirate.worldid, UNITS.PIRATE_SHIP, x + 8, y)(pirate)

	# the pirate ship has no fire animation: powder smoke on its side
	assert not enemy.has_action('fire_left')
	enemy.act_attack(frigate.position)
	assert len(_effects(session)) == 3

	# a ball arriving at a ship hits it, one arriving in open water splashes
	with mock.patch.object(AmbientSoundComponent, 'play_ambient_once') as play:
		weapon.Weapon.on_impact(session, WEAPONS.CANNON, 1, enemy.position)
		weapon.Weapon.on_impact(session, WEAPONS.CANNON, 1, Point(x, y + 4))
	sounds = [c[0][0] for c in play.call_args_list]
	assert sounds == ['content/audio/sounds/cannon_hit.ogg', 'content/audio/sounds/cannon_splash.ogg']
	assert len(_effects(session)) == 5

	# they play once and are removed
	gui.run(3)
	assert not effects.effects
	assert not _effects(session)


@gui_test(use_fixture='plain', timeout=60)
def test_a_destroyed_ship_sinks(gui):
	session = gui.session
	effects = session.combat_effects
	pirate = session.world.pirate
	x, y = _open_water(session)
	enemy = CreateUnit(pirate.worldid, UNITS.PIRATE_SHIP, x, y)(pirate)
	gui.run()
	pirate.ships[enemy] = pirate.shipStates.idle # as if the pirate had built it

	health = enemy.get_component(HealthComponent)
	with mock.patch.object(AmbientSoundComponent, 'play_ambient_once') as play:
		health.deal_damage(WEAPONS.CANNON, health.health)
	assert enemy not in session.world.ships
	assert mock.call('content/audio/sounds/ship_sinking.ogg', mock.ANY) in play.call_args_list
	wrecks = [i for i in _effects(session) if i.getName().startswith('combatfx_wreck_')]
	assert len(wrecks) == 1
	# the wreck is no game object: hovering it must not fail
	assert wrecks[0].getName() not in [str(s.worldid) for s in session.world.ships]

	_run_real_seconds(gui, 6) # the sinking plays in real time, whatever the game speed
	assert not effects.effects
	assert not _effects(session)


@gui_test(use_fixture='plain', timeout=60)
def test_sinking_outlives_ship_owned_graphics(gui):
	"""An overlay gives a ship a private FIFE Object, destroyed with its instance.

	The wreck must use the model's shared Object, otherwise the next layer update
	can dereference freed memory in Object::isMultiObject / CellCacheChangeListener.
	"""
	session = gui.session
	player = session.world.player
	x, y = _open_water(session)
	ship = CreateUnit(player.worldid, UNITS.FRIGATE, x, y)(player)
	gui.run(0.2) # finish the ship's deferred stance initialization before destroying it
	shared = ship.__class__._fife_object
	ship._instance.convertToOverlays(f'idle_{ship._action_set_id}', False)
	assert int(ship._instance.getObject().this) != int(shared.this)

	health = ship.get_component(HealthComponent)
	health.deal_damage(WEAPONS.CANNON, health.health)
	wrecks = [i for i in _effects(session) if i.getName().startswith('combatfx_wreck_')]
	assert len(wrecks) == 1
	assert int(wrecks[0].getObject().this) == int(shared.this)
	_run_real_seconds(gui, 6)
	assert not session.combat_effects.effects
