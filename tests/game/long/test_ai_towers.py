# SPDX-License-Identifier: GPL-2.0-or-later

"""An AI player at war builds wooden towers on the coast of its settlements, by its
buildings (-s prints how many each tower has in reach; 4.8 on average before the
TowerEvaluator weighed buildings first, 12.9 after)."""

from functools import partial

import pytest

from horizons.ai.aiplayer.goal.tower import CoastalTowerGoal
from horizons.command.diplomacy import AddEnemyPair
from horizons.component.storagecomponent import StorageComponent
from horizons.constants import BUILDINGS, RES
from horizons.util.random_map import generate_map_from_seed
from tests.game import game_test


@pytest.mark.long
@pytest.mark.parametrize("seed", [5, 6])
def test_ai_at_war_builds_coastal_towers(seed):
	@game_test(mapgen=partial(generate_map_from_seed, seed), human_player=False, ai_players=2, timeout=10 * 60)
	def test(session, _):
		session.run(seconds=6 * 60)
		ais = [p for p in session.world.players if hasattr(p, 'navy_planner')]
		assert len(ais) == 2 and all(ai.settlements for ai in ais)
		for ai in ais:
			goal = next(g for m in ai.settlement_managers for g in m._goals if isinstance(g, CoastalTowerGoal))
			assert not goal.active # at peace
		AddEnemyPair(*ais).execute(session)
		for ai in ais:
			ai.settler_level = max(ai.settler_level, 1) # pioneers: towers can be built
			for settlement in ai.settlements:
				inventory = settlement.get_component(StorageComponent).inventory
				for res, amount in ((RES.CANNON, 4), (RES.BOARDS, 40), (RES.TOOLS, 10), (RES.GOLD, 2000)):
					inventory.alter(res, amount)
		session.run(seconds=4 * 60)
		water = session.world.water
		for ai in ais:
			towers = [t for s in ai.settlements for t in s.buildings_by_id.get(BUILDINGS.WOODEN_TOWER, [])]
			assert towers, ai
			for tower in towers:
				centre = tower.position.center
				reach = [b for b in tower.settlement.buildings
				         if b is not tower and b.takes_cannon_fire() and b.position.distance(centre) <= 15]
				print(f'\nseed {seed} {ai.name}: tower at {centre.to_tuple()}, {len(reach)} buildings in reach')
				assert reach, 'a tower that guards none of its buildings'

			for tower in towers: # on the coast
				assert any((x + dx, y + dy) in water for (x, y) in tower.position.tuple_iter()
				           for dx in range(-4, 5) for dy in range(-4, 5))

	test()


@pytest.mark.long
@pytest.mark.parametrize("seed", [5])
def test_ai_at_war_buys_the_materials_of_its_towers(seed):
	"""A settlement that made no tools nor cannons never got its tower: the AI bought
	other goods with its few trade slots (a game of the user, 2026-11-15)."""
	@game_test(mapgen=partial(generate_map_from_seed, seed), human_player=False, ai_players=2, timeout=10 * 60)
	def test(session, _):
		from horizons.component.tradepostcomponent import TradePostComponent
		session.run(seconds=6 * 60)
		ais = [p for p in session.world.players if hasattr(p, 'navy_planner')]
		AddEnemyPair(*ais).execute(session)
		for ai in ais:
			ai.settler_level = max(ai.settler_level, 1)
			ai.get_component(StorageComponent).inventory.alter(RES.GOLD, 20000)
			for settlement in ai.settlements:
				inventory = settlement.get_component(StorageComponent).inventory
				for res in (RES.CANNON, RES.TOOLS):
					inventory.alter(res, -inventory[res])
		session.run(seconds=60)
		for ai in ais:
			for manager in ai.settlement_managers:
				if manager.feeder_island:
					continue
				buy = manager.settlement.get_component(TradePostComponent).buy_list
				assert RES.CANNON in buy and RES.TOOLS in buy, (ai, dict(buy))

	test()
