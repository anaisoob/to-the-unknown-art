# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate and install the five approved native road material sets."""
import json
from pathlib import Path

from PIL import Image, ImageChops

from development.make_hd_roads import ROOT, SPECS, digest


def main():
    report = json.loads((ROOT / 'native/manifest.json').read_text())
    originals = json.loads((ROOT / 'original-layout.json').read_text())
    assert len(report['frames']) == 300
    for hashes in report['materials'].values():
        for path, expected in hashes.items():
            assert digest(Path(path)) == expected
    for tier, name, _, mask_set in SPECS:
        frames = [f for f in report['frames'] if f['action_set'] == name]
        expected = {(Path(p).parts[0], int(Path(p).parts[1])) for p in originals[mask_set]['files']}
        assert len(frames) == 60
        assert {(f['action'], f['rotation']) for f in frames} == expected
        rgb = None
        for frame in frames:
            path = Path(frame['path'])
            assert path == ROOT / 'native' / tier / 'streets' / name / frame['action'] / str(frame['rotation']) / '0@2x.png'
            assert digest(path) == frame['sha256']
            with Image.open(path) as native, Image.open(frame['mask_path']) as old:
                assert native.mode == 'RGBA' and native.size == (128, 64)
                coverage = old.getchannel('A').resize((128, 64), Image.Resampling.LANCZOS)
                assert ImageChops.difference(native.getchannel('A'), coverage).getbbox() is None
                # Rotated connection aliases must not rotate a tile's texture.
                pixels = native.convert('RGB').tobytes()
                if rgb is None:
                    rgb = pixels
                assert pixels == rgb
        for relative, expected_hash in originals.get(name, {}).get('files', {}).items():
            old = Path(originals[name]['path']) / relative
            backup = ROOT / 'original-sd' / name / relative
            assert digest(backup) == expected_hash
            if old.exists():
                assert digest(old) == expected_hash
    for frame in report['frames']:
        target = Path('content/gfx/buildings') / frame['tier'] / 'streets' / frame['action_set'] / frame['action'] / str(frame['rotation']) / '0@2x.png'
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(Path(frame['path']).read_bytes())
    for spec in originals.values():
        for relative in spec['files']:
            (Path(spec['path']) / relative).unlink(missing_ok=True)
    out = Path('dist/hd-buildings/screenshots/hd-roads/installed-assets.json')
    out.write_text(json.dumps(report, indent=2) + '\n')
    print('PASS: 300 native road views installed; all 180 SD originals preserved externally')


if __name__ == '__main__':
    main()
