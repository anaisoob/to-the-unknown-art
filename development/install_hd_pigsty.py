# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate all 328 native pigsty frames and preserve original SD backups."""
import hashlib
import json
from pathlib import Path

from PIL import Image

SOURCE = Path('external/uh-gfx/pioneer-static/pigsty-native/as_pigsty0')
TARGET = Path('content/gfx/buildings/citizens/as_pigsty0')
BACKUP = Path('external/uh-gfx/pioneer-static/original-sd/as_pigsty0')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def relative_frame(action, angle, index, native=True):
    name = f'{index:02d}' if action == 'work' else str(index)
    return Path(action) / str(angle) / (name + ('@2x.png' if native else '.png'))


def main():
    reports = [json.loads((SOURCE / f'manifest-{angle}.json').read_text())
               for angle in (45, 135, 225, 315)]
    report = reports[0].copy()
    report['frames'] = [frame for item in reports for frame in item['frames']]
    assert all(item['source_sha256'] == report['source_sha256'] for item in reports)
    assert report['action_set'] == 'as_pigsty0'
    assert digest(Path(report['source'])) == report['source_sha256']
    counts = dict(idle=1, work=81)
    expected = {(action, angle, index) for action, count in counts.items()
                for angle in (45, 135, 225, 315) for index in range(count)}
    assert len(report['frames']) == 328
    assert {(f['action'], f['rotation'], f['index']) for f in report['frames']} == expected
    for frame in report['frames']:
        action, angle, index = frame['action'], frame['rotation'], frame['index']
        source_frame = 25 if action == 'idle' else (25 if angle == 45 else 80) if index == 0 else index
        assert frame['source_frame'] == source_frame
        native = SOURCE / relative_frame(action, angle, index)
        assert digest(native) == frame['sha256']
        with Image.open(native) as image:
            assert image.mode == 'RGBA' and image.size == (384, 384)
            bounds = image.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
            assert bounds and 0 <= bounds[0] < bounds[2] <= 384 and 0 < bounds[1] < bounds[3] <= 384
            frame['bounds'] = bounds
        old_relative = relative_frame(action, angle, index, native=False)
        old, backup = TARGET / old_relative, BACKUP / old_relative
        assert old.exists() or backup.exists()
        if old.exists() and backup.exists():
            assert digest(old) == digest(backup)
        with Image.open(old if old.exists() else backup) as original:
            assert original.mode == 'RGBA' and original.size == (192, 192)
            original_bounds = original.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
            frame['bounds_delta'] = [new - 2 * old for old, new in zip(original_bounds, bounds)]
            assert max(map(abs, frame['bounds_delta'])) <= 4, (old_relative, frame['bounds_delta'])
    for angle in (45, 135, 225, 315):
        for action, index, source_frame in (('idle', 0, 25), ('work', 0, 25 if angle == 45 else 80)):
            assert digest(SOURCE / relative_frame(action, angle, index)) == digest(SOURCE / relative_frame('work', angle, source_frame))
            assert digest(BACKUP / relative_frame(action, angle, index, False)) == digest(BACKUP / relative_frame('work', angle, source_frame, False))
        assert len({digest(p) for p in (SOURCE / 'work' / str(angle)).glob('*.png')}) >= 75
    for frame in report['frames']:
        action, angle, index = frame['action'], frame['rotation'], frame['index']
        native_relative = relative_frame(action, angle, index)
        old_relative = relative_frame(action, angle, index, native=False)
        old, backup = TARGET / old_relative, BACKUP / old_relative
        backup.parent.mkdir(parents=True, exist_ok=True)
        if old.exists() and not backup.exists():
            backup.write_bytes(old.read_bytes())
        (TARGET / native_relative).write_bytes((SOURCE / native_relative).read_bytes())
        old.unlink(missing_ok=True)
        frame['original_sha256'] = digest(backup)
    for action, count in counts.items():
        for angle in (45, 135, 225, 315):
            assert len(list((TARGET / action / str(angle)).glob('*.png'))) == count
    (SOURCE / 'manifest.json').write_text(json.dumps(report, indent=2) + '\n')
    out = Path('dist/hd-buildings/screenshots/hd-pigsty/installed-assets.json')
    out.write_text(json.dumps(report, indent=2) + '\n')
    print('PASS: 328 native pigsty frames installed; original pose mapping and SD backups retained')


if __name__ == '__main__':
    main()
