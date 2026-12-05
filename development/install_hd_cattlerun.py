# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate and install all 608 native cattle frames with original SD backups."""
import hashlib
import json
from pathlib import Path

from PIL import Image

SOURCE = Path('external/uh-gfx/pioneer-static/cattlerun-native/as_cattlerun0')
TARGET = Path('content/gfx/buildings/settlers/agricultural/as_cattlerun0')
BACKUP = Path('external/uh-gfx/pioneer-static/original-sd/as_cattlerun0')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    reports = [json.loads((SOURCE / f'manifest-{angle}.json').read_text())
               for angle in (45, 135, 225, 315)]
    report = reports[0].copy()
    report['frames'] = [frame for item in reports for frame in item['frames']]
    assert all(item['source_sha256'] == report['source_sha256'] for item in reports)
    assert report['action_set'] == 'as_cattlerun0'
    assert digest(Path(report['source'])) == report['source_sha256']
    counts = dict(idle=1, idle_full=1, work=150)
    expected = {(action, angle, index) for action, count in counts.items()
                for angle in (45, 135, 225, 315) for index in range(count)}
    assert len(report['frames']) == 608
    assert {(f['action'], f['rotation'], f['index']) for f in report['frames']} == expected
    for frame in report['frames']:
        assert frame['source_frame'] == frame['index']
        relative = Path(frame['action']) / str(frame['rotation']) / f"{frame['index']:03d}@2x.png"
        native = SOURCE / relative
        assert digest(native) == frame['sha256']
        with Image.open(native) as image:
            assert image.mode == 'RGBA' and image.size == (384, 384)
            bounds = image.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
            assert bounds and 0 <= bounds[0] < bounds[2] <= 384 and 0 < bounds[1] < bounds[3] <= 384
            frame['bounds'] = bounds
        old = TARGET / relative.with_name(f"{frame['index']:03d}.png")
        backup = BACKUP / relative.with_name(old.name)
        assert old.exists() or backup.exists()
        if old.exists() and backup.exists():
            assert digest(old) == digest(backup)
        with Image.open(old if old.exists() else backup) as original:
            assert original.mode == 'RGBA' and original.size == (192, 192)
            original_bounds = original.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
            frame['bounds_delta'] = [new - 2 * old for old, new in zip(original_bounds, bounds)]
            assert max(map(abs, frame['bounds_delta'])) <= 4, (relative, frame['bounds_delta'])
    for angle in (45, 135, 225, 315):
        for action in ('idle', 'idle_full'):
            assert digest(SOURCE / action / str(angle) / '000@2x.png') == digest(SOURCE / 'work' / str(angle) / '000@2x.png')
        assert len({digest(p) for p in (SOURCE / 'work' / str(angle)).glob('*.png')}) >= 140
    for frame in report['frames']:
        relative = Path(frame['action']) / str(frame['rotation']) / f"{frame['index']:03d}@2x.png"
        old = TARGET / relative.with_name(f"{frame['index']:03d}.png")
        backup = BACKUP / relative.with_name(old.name)
        backup.parent.mkdir(parents=True, exist_ok=True)
        if old.exists() and not backup.exists():
            backup.write_bytes(old.read_bytes())
        (TARGET / relative).write_bytes((SOURCE / relative).read_bytes())
        old.unlink(missing_ok=True)
        frame['original_sha256'] = digest(backup)
    for action, count in counts.items():
        for angle in (45, 135, 225, 315):
            assert len(list((TARGET / action / str(angle)).glob('*.png'))) == count
    (SOURCE / 'manifest.json').write_text(json.dumps(report, indent=2) + '\n')
    out = Path('dist/hd-buildings/screenshots/hd-cattlerun/installed-assets.json')
    out.write_text(json.dumps(report, indent=2) + '\n')
    print('PASS: 608 native cattle frames installed; original poses and SD backups retained')


if __name__ == '__main__':
    main()
