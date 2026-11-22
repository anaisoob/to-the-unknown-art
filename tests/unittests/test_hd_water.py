# SPDX-License-Identifier: GPL-2.0-or-later

"""Native water surfaces preserve the old terrain footprint and timing."""
from pathlib import Path

import pytest
from PIL import Image, ImageChops

from horizons.util.loaders.loader import GeneralLoader
from horizons.util.loaders.sqliteanimationloader import image_scale

BASE = Path('content/gfx/base/moderate')


@pytest.mark.parametrize(('name', 'count', 'size'), [
    ('ts_deep0', 32, (1280, 640)),
    ('ts_shallow0', 4, (128, 128)),
    ('ts_shallow-deep0', 12, (128, 128)),
    ('ts_beach-shallow-waves0', 384, (128, 128)),
])
def test_active_water_is_native_hd_with_original_footprint(name, count, size):
    paths = list((BASE / name).rglob('*.png'))
    assert len(paths) == count
    assert all(p.name.endswith('@2x.png') for p in paths)
    for path in paths:
        with Image.open(path) as image:
            assert image.size == size
        assert image_scale(path) == .5


def test_unused_legacy_shore_is_preserved():
    paths = list((BASE / 'ts_beach-shallow0').rglob('*.png'))
    assert len(paths) == 12
    assert all(p.name == '0.png' for p in paths)


def test_hd_coast_frames_are_loaded_in_temporal_order():
    rotations = GeneralLoader._load_rotation(str(BASE / 'ts_beach-shallow-waves0/straight'))
    for frames in rotations.values():
        ordered = sorted(frames, key=frames.get)
        assert [Path(p).stem for p in ordered] == [f'{i}@2x' for i in range(32)]
        assert max(frames.values()) == pytest.approx(8)


def test_all_sea_camera_views_share_the_same_frames():
    from horizons.util.loaders.water import share_sea_views

    rotations = GeneralLoader._load_rotation(str(BASE / 'ts_deep0/straight'))
    sets = {'ts_deep0': {'straight': rotations}}
    share_sea_views(sets)
    assert set(rotations) == {45, 135, 225, 315}
    assert all(rotations[angle] is rotations[45] for angle in rotations)
    assert len({path for view in rotations.values() for path in view}) == 32


def test_translucent_water_diamonds_never_blend_twice_at_shared_edges():
    mask = Image.open(BASE / 'ts_shallow0/straight/45/0@2x.png').getchannel('A')
    mask = mask.point(lambda value: 255 if value else 0)
    assert mask.histogram()[255] == 4096
    first = Image.new('L', (256, 256))
    first.paste(mask, (32, 64))
    for offset in ((96, 32), (96, 96)):
        neighbour = Image.new('L', (256, 256))
        neighbour.paste(mask, offset)
        assert ImageChops.multiply(first, neighbour).getbbox() is None


def test_shallow_water_has_no_opaque_tile_rim():
    for path in (BASE / 'ts_shallow0').rglob('*.png'):
        alpha = Image.open(path).getchannel('A')
        transmission = [value for value, count in enumerate(alpha.histogram()) if value and count]
        assert 0 < min(transmission) < 255
        assert max(transmission) - min(transmission) <= 1
