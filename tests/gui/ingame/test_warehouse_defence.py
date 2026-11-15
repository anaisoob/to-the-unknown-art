# SPDX-License-Identifier: GPL-2.0-or-later

"""The warehouse fires at a hostile warship; a building shot down leaves rubble, and
the owner is told. UH_DEFENCE_PREVIEW_DIR: screenshots of both."""

import os
from pathlib import Path

import horizons.globals
from horizons.command.building import Build
from horizons.command.unit import CreateUnit
from horizons.component.healthcomponent import HealthComponent
from horizons.component.namedcomponent import NamedComponent
from horizons.component.selectablecomponent import SelectableComponent
from horizons.component.stancecomponent import NoneStance
from horizons.constants import BUILDINGS, GAME_SPEED, UNITS, WEAPONS
from horizons.util.shapes import Point
from horizons.world.building.rubble import Rubble
from horizons.world.units.weapon import Weapon
from tests.gui import gui_test
from tests.gui.helper import found_settlement


def _shot(name):
	preview = os.environ.get('UH_DEFENCE_PREVIEW_DIR')
	if preview:
		Path(preview).mkdir(parents=True, exist_ok=True)
		horizons.globals.fife.engine.getRenderBackend().captureScreen(str(Path(preview) / name))


def _message(session):
	label = session.ingame_gui.message_widget.text_widget.findChild(name='text')
	return ' '.join(label.text.split())


@gui_test(use_dev_map=True, timeout=120)
def test_warehouse_fires_and_buildings_fall_to_rubble(gui):
	session = gui.session
	settlement = found_settlement(gui, (11, 1), (11, 6))
	warehouse = settlement.warehouse
	island = session.world.get_island(Point(11, 6))
	player = session.world.player
	pirate = session.world.pirate
	centre = warehouse.position.center

	# a hostile warship in open water within the warehouse's range
	water = sorted((p for p in session.world.water
	                if 6 <= centre.distance(Point(*p)) <= 9 and session.world.get_island_tuple(p) is None),
	               key=lambda p: (centre.distance(Point(*p)), p))
	x, y = water[0]
	ship = CreateUnit(pirate.worldid, UNITS.PIRATE_SHIP, x, y)(pirate)
	ship.stance = NoneStance
	for own in [s for s in session.world.ships if s.owner is player]:
		own.remove() # the player's ship stays out of the picture
	session.view.center((centre.x + x) // 2, (centre.y + y) // 2)
	health = ship.get_component(HealthComponent)
	gui.run(4)
	_shot('defence-firing.png')
	gui.run(8)
	assert health.health < health.max_health

	# a building next to the warehouse, shot down by the pirate's balls
	spot = next(Point(px, py) for (px, py) in sorted(settlement.ground_map, key=lambda c: (centre.distance(Point(*c)), c))
	            if all((px + a, py + b) in island.ground_map and island.get_tile(Point(px + a, py + b)).object is None
	                   and 'constructible' in island.get_tile(Point(px + a, py + b)).classes
	                   for a in range(2) for b in range(2)))
	jack = Build(BUILDINGS.LUMBERJACK, spot.x, spot.y, island, settlement=settlement)(player)
	assert jack
	tiles = sorted(jack.position.tuple_iter())
	gui.run(1)
	Weapon.on_impact(session, WEAPONS.CANNON, 1000, jack.position.center, pirate.worldid)
	gui.run(2)
	assert all(isinstance(island.get_tile(Point(*c)).object, Rubble) for c in tiles)
	name = settlement.get_component(NamedComponent).name
	text = _message(session)
	assert text == f'A building in {name} was shot down.', text
	session.view.center(spot.x, spot.y)
	gui.run(0.5)
	_shot('defence-rubble.png')

	# a damaged building shows its health: for a while after the hit, and while selected
	hut = Build(BUILDINGS.LUMBERJACK, spot.x, spot.y, island, settlement=settlement)(player)
	assert hut
	Weapon.on_impact(session, WEAPONS.CANNON, 400, hut.position.center, pirate.worldid)
	gui.run(1)
	assert session.view.has_change_listener(hut.draw_health)
	selectable = hut.get_component(SelectableComponent)
	gui.select([hut]) # the tab only (see gui.select): select the building as a click does
	selectable.select()
	hut._hide_health_after_hit() # as the real-time scheduler does after a while
	assert session.view.has_change_listener(hut.draw_health) # still selected
	gui.run(0.5)
	_shot('defence-health.png')
	selectable.deselect()
	gui.select([])
	gui.run(0.2)
	assert not session.view.has_change_listener(hut.draw_health)


@gui_test(use_fixture='plain', timeout=60)
def test_an_attacked_ship_is_told_with_an_alarm(gui):
	session = gui.session
	player = session.world.player
	ship = next(s for s in session.world.ships if s.owner is player)
	name = ship.get_component(NamedComponent).name
	ship.get_component(HealthComponent).deal_damage(WEAPONS.CANNON, 5)
	gui.run(1)
	assert _message(session) == f'Your ship {name} is under attack!'
	_shot('defence-ship-attacked.png')


@gui_test(use_dev_map=True, timeout=120)
def test_destruction_plays_at_the_normal_speed_in_a_fast_game(gui):
	"""At 20x a ship sank and a building fell in a blink: these effects run in real
	time (the rest of the fight with the game speed); a pause stops them."""
	session = gui.session
	settlement = found_settlement(gui, (11, 1), (11, 6))
	island = session.world.get_island(Point(11, 6))
	player = session.world.player
	effects = session.combat_effects
	centre = settlement.warehouse.position.center
	session.view.center(centre.x, centre.y)
	spot = next(Point(px, py) for (px, py) in sorted(settlement.ground_map, key=lambda c: (centre.distance(Point(*c)), c))
	            if all((px + a, py + b) in island.ground_map and island.get_tile(Point(px + a, py + b)).object is None
	                   and 'constructible' in island.get_tile(Point(px + a, py + b)).classes
	                   for a in range(2) for b in range(2)))
	jack = Build(BUILDINGS.LUMBERJACK, spot.x, spot.y, island, settlement=settlement)(player)
	gui.run(1)

	session.speed_set(GAME_SPEED.TICK_RATES[-1]) # 20x
	gui.run(1)
	effects.collapse(jack)
	real = [e for e in effects.effects if e[4]]
	assert real
	assert abs(real[0][0].getTimeMultiplier() - 1 / 20) < 1e-6
	gui.run(4) # 4 s of the game: 0.2 s of real time
	assert [e for e in effects.effects if e[4]] # still showing
	gui.run(100) # 5 s of real time
	assert not [e for e in effects.effects if e[4]]
