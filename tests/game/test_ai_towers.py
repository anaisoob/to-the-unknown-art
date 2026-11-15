# SPDX-License-Identifier: GPL-2.0-or-later

"""Where an AI player puts its towers: its buildings not yet guarded, and danger."""

from unittest import mock

from horizons.ai.aiplayer.building.tower import TOWER_REACH, TowerEvaluator
from horizons.ai.aiplayer.navyplanner import NavyPlanner
from horizons.ai.aiplayer.personality.default import DefaultPersonality
from horizons.command.building import Build
from horizons.component.healthcomponent import HealthComponent
from horizons.component.storagecomponent import StorageComponent
from horizons.constants import BUILDINGS, GAME_SPEED, RES, WEAPONS
from horizons.util.shapes import Point
from tests.game import game_test, settle


def ai_like(s, p):
	"""The local player standing in for an AI player: personality and a NavyPlanner."""
	p.personality_manager = mock.Mock(get=lambda name: getattr(DefaultPersonality, name))
	p.settlement_managers = []
	p._enabled = False # no ticks of the planner
	p.navy_planner = NavyPlanner(p)
	return p.navy_planner


def value(s, p, settlement, x, y):
	area_builder = mock.Mock(settlement=settlement, session=s, owner=p)
	with mock.patch.object(TowerEvaluator, '_get_alignment', return_value=0):
		evaluator = TowerEvaluator.create(area_builder, x, y, 0)
	return evaluator.value if evaluator is not None else 0


@game_test()
def test_danger_is_noted_where_buildings_are_hit_and_fades(s, p):
	settlement, island = settle(s)
	planner = ai_like(s, p)
	jack = Build(BUILDINGS.LUMBERJACK, 30, 25, island, settlement=settlement)(p)
	centre = jack.position.center
	assert planner.danger_near(centre, 5) == 0
	jack.get_component(HealthComponent).deal_damage(WEAPONS.CANNON, 10)
	hit = DefaultPersonality.NavyPlanner.danger_hit
	assert planner.danger_near(centre, 5) == hit
	assert planner.danger_near(Point(centre.x + 40, centre.y), 5) == 0
	minutes = DefaultPersonality.NavyPlanner.danger_minutes
	s.run(seconds=minutes * 30)
	assert 0 < planner.danger_near(centre, 5) < hit
	s.run(seconds=minutes * 30 + GAME_SPEED.TICKS_PER_SECOND)
	assert planner.danger_near(centre, 5) == 0


@game_test()
def test_a_tower_is_worth_more_by_buildings_not_yet_guarded_and_by_danger(s, p):
	settlement, island = settle(s)
	planner = ai_like(s, p)
	home = settlement.warehouse.position.center
	# the settlement tile farthest from the warehouse (beyond its cannons' reach)
	x0, y0 = max(sorted(settlement.ground_map), key=lambda c: home.distance(Point(*c)))
	assert home.distance(Point(x0, y0)) > 12
	before = value(s, p, settlement, x0, y0)

	# buildings next to it, not guarded by the warehouse
	built = [b for b in (Build(BUILDINGS.LUMBERJACK, x0 + dx, y0 + dy, island, settlement=settlement)(p)
	                     for dx in range(-6, 7, 2) for dy in range(-6, 7, 2)) if b]
	unguarded = [b for b in built if home.distance(b.position.center) > 12]
	assert unguarded
	with_buildings = value(s, p, settlement, x0, y0)
	importance = DefaultPersonality.TowerEvaluator.building_importance
	assert with_buildings >= before + importance * len(unguarded) - 1e-6

	planner.note_danger(Point(x0, y0), 5)
	assert value(s, p, settlement, x0, y0) > with_buildings


@game_test()
def test_danger_has_a_cap_and_a_bombardment_counts_once_per_half_minute(s, p):
	settlement, island = settle(s)
	planner = ai_like(s, p)
	cap = DefaultPersonality.NavyPlanner.danger_cell_cap
	for _ in range(50):
		planner.note_danger(Point(5, 5), 5) # away from the buildings below
	assert planner.danger_near(Point(5, 5), 4) == cap

	jack = Build(BUILDINGS.LUMBERJACK, 30, 25, island, settlement=settlement)(p)
	centre = jack.position.center
	for _ in range(20): # a volley: many balls within a second
		jack.get_component(HealthComponent).deal_damage(WEAPONS.CANNON, 1)
	hit = DefaultPersonality.NavyPlanner.danger_hit
	assert planner.danger_near(centre, 4) == hit


@game_test()
def test_danger_a_tower_already_guards_does_not_call_for_another_there(s, p):
	settlement, island = settle(s)
	planner = ai_like(s, p)
	home = settlement.warehouse.position.center
	x0, y0 = max(sorted(settlement.ground_map), key=lambda c: home.distance(Point(*c)))
	planner.note_danger(Point(x0, y0), 10)
	before = value(s, p, settlement, x0, y0)
	settlement.get_component(StorageComponent).inventory.alter(RES.CANNON, 2)
	tower = next(t for t in (Build(BUILDINGS.WOODEN_TOWER, x0 + dx, y0 + dy, island, settlement=settlement)(p)
	                         for dx in range(-3, 4) for dy in range(-3, 4)) if t)
	assert tower
	# the place next to the tower: its danger is guarded now
	assert value(s, p, settlement, x0, y0) < before - DefaultPersonality.TowerEvaluator.danger_importance * 5
