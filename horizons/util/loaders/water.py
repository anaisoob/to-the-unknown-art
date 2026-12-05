# SPDX-License-Identifier: GPL-2.0-or-later
"""Dependency-free animated sea and translucent shoreline material metadata.

The sea is screen-oriented and periodic in both ten-cell isometric directions.
Its four camera views share the same native frames, while shoreline silhouettes
keep their original rotations. All water animations follow the map's own clock.
"""

SEA_SET = 'ts_deep0'
SURF_SET = 'ts_beach-shallow-waves0'
FRAMES = 32
DURATION = 8000


def share_sea_views(tile_sets):
    """Alias camera metadata before packing, avoiding four large image copies."""
    rotations = tile_sets.get(SEA_SET, {}).get('straight', {})
    if 45 in rotations:
        for rotation in (135, 225, 315):
            rotations[rotation] = rotations[45]


def synchronised(name):
    return name in (SEA_SET, SURF_SET)


def start_animation(instance, action, duration=DURATION):
    """Late-created tiles join the existing wave phase, including after pause."""
    now = instance.getRuntime64()
    instance.actRepeat(action)
    instance.setActionRuntime64(now % duration)
