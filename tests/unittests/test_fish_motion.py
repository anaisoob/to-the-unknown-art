# SPDX-License-Identifier: GPL-2.0-or-later
"""Keep native fish calm, independently moving, and continuous at loop wrap."""
import importlib
import math
from pathlib import Path

import pytest
from PIL import Image

from horizons.util.loaders.loader import GeneralLoader


@pytest.fixture
def motion(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2] / 'development'))
    return importlib.import_module('fish_motion')


def test_swimming_is_slow_and_has_a_continuous_loop(motion):
    steps = 256
    seconds = motion.DURATION / 1000 / steps
    for index in range(6):
        poses = [motion.pose(index, 2*math.pi*frame/steps) for frame in range(steps+1)]
        assert poses[0][0] == pytest.approx(poses[-1][0])
        assert math.sin(poses[0][1]) == pytest.approx(math.sin(poses[-1][1]))
        assert math.cos(poses[0][1]) == pytest.approx(math.cos(poses[-1][1]))
        speeds = [math.dist(a[0], b[0]) / seconds for a, b in zip(poses, poses[1:])]
        assert max(speeds) < 13, 'previous 3.5s circle moved at about 45 units/s'
        headings = [motion.pose(index, 2*math.pi*frame/motion.FRAMES)[1]
                    for frame in range(motion.FRAMES + 1)]
        assert max(abs(math.atan2(math.sin(b-a), math.cos(b-a)))
                   for a, b in zip(headings, headings[1:])) < math.pi / 4


def test_fish_move_independently_instead_of_a_rotating_ring(motion):
    distances = []
    for frame in range(128):
        phase = 2*math.pi*frame/128
        a, b = motion.pose(0, phase)[0], motion.pose(1, phase)[0]
        distances.append(math.dist(a, b))
    assert max(distances) - min(distances) > 5


@pytest.mark.parametrize('rotation', [45, 135, 225, 315])
def test_native_animation_keeps_the_calm_timing(motion, rotation):
    directory = Path('content/gfx/terrain/resources/as_fish0/idle')
    frames = GeneralLoader._load_rotation(str(directory))[rotation]
    assert len(frames) == motion.FRAMES
    assert max(frames.values()) == pytest.approx(motion.DURATION / 1000)
    for path in frames:
        with Image.open(path) as image:
            assert image.mode == 'RGBA'
            assert image.size == (256, 256)
