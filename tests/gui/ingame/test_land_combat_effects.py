"""Render the land effects in a real scene and check decorative collapse cleanup."""
import os
from pathlib import Path

import horizons.globals
from horizons.command.building import Build
from horizons.component.healthcomponent import HealthComponent
from horizons.constants import BUILDINGS, GAME_SPEED, WEAPONS
from horizons.extscheduler import ExtScheduler
from horizons.util.shapes import Point
from horizons.world.building.rubble import Rubble
from horizons.world.units.weapon import Weapon
from tests.gui import cooperative, gui_test
from tests.gui.helper import found_settlement


def shot(name):
	folder = os.environ.get('UH_LAND_PREVIEW_DIR')
	if folder:
		Path(folder).mkdir(parents=True, exist_ok=True)
		horizons.globals.fife.engine.getRenderBackend().captureScreen(str(Path(folder) / name))


@gui_test(use_dev_map=True, timeout=120)
def test_land_hits_and_collapse(gui):
	session = gui.session
	settlement = found_settlement(gui, (11, 1), (11, 6))
	island = settlement.warehouse.island
	player = session.world.player
	gui.select([])
	centre = settlement.warehouse.position.center
	spot = next(Point(x, y) for x, y in sorted(settlement.ground_map,
	            key=lambda c: (centre.distance(Point(*c)), c))
	            if 6 <= centre.distance(Point(x, y)) <= 10
	            and all((x + a, y + b) in island.ground_map
	                   and island.get_tile(Point(x + a, y + b)).object is None
	                   and 'constructible' in island.get_tile(Point(x + a, y + b)).classes
	                   for a in range(2) for b in range(2)))
	building = Build(BUILDINGS.LUMBERJACK, spot.x, spot.y, island, settlement=settlement)(player)
	assert building
	footprint = list(building.position.tuple_iter())
	centre = building.position.center
	session.view.center(centre.x, centre.y)
	session.view.zoom = 1.5
	session.speed_set(GAME_SPEED.TICKS_PER_SECOND)
	gui.run(.5)
	shot('01-before.png')
	Weapon.on_impact(session, WEAPONS.CANNON, 50, centre, session.world.pirate.worldid)
	gui.run(.2)
	shot('02-wall-impact.png')
	assert building.get_component(HealthComponent).health > 0
	gui.run(1)
	# An empty patch of land next to the building, with its own earth effect.
	ground = next(Point(x, y) for x, y in sorted(settlement.ground_map)
	              if island.get_tile(Point(x, y)).object is None and centre.distance(Point(x, y)) < 4)
	session.combat_effects.impact(ground, None)
	gui.run(.15)
	shot('03-ground-impact.png')
	gui.run(1)
	Weapon.on_impact(session, WEAPONS.CANNON, 10000, centre, session.world.pirate.worldid)
	gui.run(.1)
	assert all(isinstance(island.get_tile(Point(*p)).object, Rubble) for p in footprint)
	assert session.combat_effects.collapses # visual copy outlives the real building
	# Pause must hold the fading silhouette while the real-time renderer keeps running.
	session.speed_set(0)
	age = session.combat_effects.collapses[0][1]
	done = []
	ExtScheduler().add_new_object(lambda: done.append(True), None, .2)
	while not done:
		cooperative.schedule()
	assert session.combat_effects.collapses[0][1] == age
	session.speed_set(GAME_SPEED.TICKS_PER_SECOND)
	for index in range(14):
		shot(f'collapse-{index:02d}.png')
		gui.run(.12)
	gui.run(.5)
	assert not session.combat_effects.collapses
	shot('04-rubble.png')
