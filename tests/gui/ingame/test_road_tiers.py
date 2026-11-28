# SPDX-License-Identifier: GPL-2.0-or-later
"""Road materials follow population upgrades and migrate old visual fallbacks."""
from horizons.command.building import Build, Tear
from horizons.constants import BUILDINGS
from horizons.messaging import SettlerUpdate
from horizons.util.worldobject import WorldObject
from tests.gui import gui_test
from tests.gui.helper import found_settlement, saveload


@gui_test(use_dev_map=True, timeout=180)
def test_road_tiers(gui):
    settlement = found_settlement(gui, (11, 1), (11, 6))
    player = gui.session.world.player
    x, y = 8, 15
    tile = settlement.island.ground_map[x, y]
    if tile.object:
        assert tile.object.id in (BUILDINGS.TREE, BUILDINGS.AMBIENT)
        Tear(tile.object)(issuer=None)
    road = Build(BUILDINGS.TRAIL, x, y, settlement.island, settlement=settlement)(player)
    assert road._action_set_id == 'as_trail'
    names = ('as_gravel_path', 'as_rough_stone_path', 'as_stone_path', 'as_flagstone_path')
    worldid = road.worldid
    for level, expected in enumerate(names, 1):
        # Use the real player -> settlement -> building upgrade notification.
        player.notify_settler_reached_level(SettlerUpdate(road, level, 1))
        assert road.level == level and road._action_set_id == expected
        assert road.owner is player and road.position.origin.to_tuple() == (x, y)
        # Simulate pre-HD saves at the two tiers that used visual fallbacks.
        if level in (2, 4):
            road._action_set_id = 'as_gravel_path' if level == 2 else 'as_stone_path'
            road.act(road._action, repeating=True)
        saveload(gui)
        road = WorldObject.get_object_by_id(worldid)
        player = gui.session.world.player
        assert road.level == level and road._action_set_id == expected
        assert road.position.origin.to_tuple() == (x, y)
    print('PASS: four real road tier upgrades, four save/load cycles and both legacy fallbacks')
