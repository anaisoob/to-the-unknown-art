# SPDX-License-Identifier: GPL-2.0-or-later
"""Install the four approved native HD stone-tower frames after full preflight."""
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'external/uh-gfx/stone-tower-candidates'
OUT = ROOT / 'dist/hd-buildings/screenshots/hd-stone-tower'
TARGET = ROOT / 'content/gfx/buildings/settlers/tower_stone/as_stonetower0'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    report = json.loads((SOURCE / 'renders/C/manifest.json').read_text())
    assert report['candidate'] == 'C' and report['source_object'] == 'Cube.025'
    assert report['native_pixels'] == [640, 896]
    assert report['ground_anchor_pixels'] == [320, 736]
    assert report['height_tile_units'] == 4.0
    assert digest(Path(report['source'])) == report['source_sha256']
    for path, expected in report['resources'].items():
        assert digest(Path(path)) == expected
    assert len(report['frames']) == 4
    assert {f['rotation'] for f in report['frames']} == {45, 135, 225, 315}
    staged = []
    for frame in report['frames']:
        raw = Path(frame['path'])
        assert digest(raw) == frame['sha256']
        # Installation must keep the exact appearance chosen in comparison C.
        with Image.open(raw) as image:
            assert image.mode == 'RGBA' and image.size == (640, 896)
            with Image.open(SOURCE / 'approved-C' / raw.name) as approved:
                assert ImageChops.difference(image, approved.convert('RGBA')).getbbox(alpha_only=False) is None
            bounds = image.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
            assert bounds and 3 < bounds[0] < bounds[2] < 640
            assert 3 < bounds[1] < bounds[3] < 896
        target = TARGET / 'idle' / str(frame['rotation']) / '0@2x.png'
        staged.append((raw, target, {'action_set': 'as_stonetower0',
                                    'rotation': frame['rotation'],
                                    'path': str(target.relative_to(ROOT)),
                                    'sha256': frame['sha256'], 'bounds': bounds,
                                    'approved_rgba_match': True,
                                    'native_pixels': [640, 896],
                                    'logical_pixels': [320, 448], 'anchor_y': -144}))
    baseline = SOURCE / 'other-assets-before.json'
    if not baseline.exists():
        baseline.write_text(json.dumps({str(p.relative_to(ROOT)): digest(p)
                                       for p in sorted((ROOT / 'content/gfx').rglob('*.png'))
                                       if 'atlas' not in p.relative_to(ROOT).parts
                                       and TARGET not in p.parents}, indent=2) + '\n')
    for raw, target, _ in staged:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw.read_bytes())
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'installed-assets.json').write_text(json.dumps([f for _, _, f in staged], indent=2) + '\n')
    print('PASS: four exact approved C frames installed; wooden tower retained')


if __name__ == '__main__':
    main()
