# SPDX-License-Identifier: GPL-2.0-or-later
from unittest import mock

import pytest

from horizons.world.building.war import Tower


class FakeTower:
	action_sets = {1: {'wood': 10}, 2: {'medieval': 10}, 3: {'castle': 10}}
	_action = 'idle'

	def __init__(self, level, look):
		self.level, self._action_set_id = level, look
		self.act = mock.Mock()

	@classmethod
	def get_random_action_set(cls, level):
		return list(cls.action_sets[min(level, 3)])[0]


@pytest.mark.parametrize('level, look, expected', [
	(1, 'wood', 'wood'), (2, 'wood', 'medieval'), (2, 'oldstone', 'medieval'),
	(2, 'medieval', 'medieval'), (3, 'medieval', 'castle'), (3, 'oldstone', 'castle'),
	(4, 'wood', 'castle'), (4, 'castle', 'castle'), (0, 'wood', 'wood'),
])
def test_tower_takes_the_look_of_its_tier(level, look, expected):
	tower = FakeTower(level, look)
	Tower._refresh_tier_appearance(tower)
	assert tower._action_set_id == expected
	assert tower.act.called == (look != expected)
