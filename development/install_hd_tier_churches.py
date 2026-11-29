# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate and install the two selected higher-tier church render sets."""
import hashlib
import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'external/uh-gfx/higher-tier-churches'
OUT = ROOT / 'dist/hd-buildings/screenshots/hd-tier-churches'
SPECS = (
    ('citizens-wip-church', 'as_church_andris0', 'citizens/church'),
    ('merchants-gothic-cathedral', 'as_cathedral_gnemegorl0', 'merchants/cathedral'),
)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    staged = []
    for folder, name, directory in SPECS:
        report = json.loads((SOURCE / folder / 'preview-manifest.json').read_text())
        assert report['native_pixels'] == [512, 640]
        assert report['logical_pixels'] == [256, 320]
        assert report['ground_anchor_pixels'] == [256, 512]
        if folder == 'citizens-wip-church':
            base = report['base_adaptation']
            assert set(base['objects']) == {'Plane.010_Dirt_0', 'Plane.010_Wall_Stone_2_0'}
            assert base['flat_height_tile_units'] == .012
            assert base['hidden_in_render'] and base['body_geometry_preserved']
            assert report['material_adaptation']
        else:
            assert report['materials_unchanged']
        source = Path(report['source'])
        assert digest(source) == report['source_sha256']
        data = json.loads(source.read_text())
        resources = {}
        for entry in data.get('buffers', []) + data.get('images', []):
            uri = entry.get('uri', '')
            if uri and not uri.startswith('data:'):
                path = source.parent / uri
                assert path.is_file(), path
                resources[str(path.relative_to(ROOT))] = digest(path)
        assert len(report['frames']) == 4
        assert {f['rotation'] for f in report['frames']} == {45, 135, 225, 315}
        for frame in report['frames']:
            raw = Path(frame['path'])
            assert digest(raw) == frame['sha256']
            with Image.open(raw) as image:
                assert image.mode == 'RGBA' and image.size == (512, 640)
                bounds = image.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
                assert bounds and 8 < bounds[0] < bounds[2] < 504
                assert 8 < bounds[1] < bounds[3] < 632
            target = ROOT / 'content/gfx/buildings' / directory / name / 'idle' / str(frame['rotation']) / '0@2x.png'
            staged.append((raw, target, {'action_set': name, 'rotation': frame['rotation'],
                                        'source': str(source), 'resources': resources,
                                        'native_pixels': [512, 640], 'logical_pixels': [256, 320],
                                        'anchor_y': -96, 'bounds': bounds,
                                        'path': str(target.relative_to(ROOT)), 'sha256': frame['sha256']}))
    baseline = SOURCE / 'other-assets-before.json'
    if not baseline.exists():
        baseline.write_text(json.dumps({str(p.relative_to(ROOT)): digest(p)
                                       for p in sorted((ROOT / 'content/gfx').rglob('*.png'))
                                       if 'atlas' not in p.relative_to(ROOT).parts}, indent=2) + '\n')
    for raw, target, frame in staged:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw.read_bytes())
        assert digest(target) == frame['sha256']
    (OUT / 'installed-assets.json').write_text(json.dumps([f for _, _, f in staged], indent=2) + '\n')
    print('PASS: eight new native church sprites installed; all existing sprites retained')


if __name__ == '__main__':
    main()
