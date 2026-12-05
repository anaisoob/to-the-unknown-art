# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate all 148 native windmill frames and preserve original SD backups."""
import hashlib
import json
from pathlib import Path

from PIL import Image

SOURCE = Path('external/uh-gfx/pioneer-static/windmill-native/as_windmill0')
TARGET = Path('content/gfx/buildings/citizens/as_windmill0')
BACKUP = Path('external/uh-gfx/pioneer-static/original-sd/as_windmill0')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    report = json.loads((SOURCE / 'manifest.json').read_text())
    assert report['action_set'] == 'as_windmill0' and report['work_cycle_ms'] == 2000
    assert digest(Path(report['source'])) == report['source_sha256']
    counts = dict(idle=1, idle_full=1, work=35)
    expected = {(action, angle, index) for action, count in counts.items()
                for angle in (45, 135, 225, 315) for index in range(count)}
    assert len(report['frames']) == 148
    assert {(f['action'], f['rotation'], f['index']) for f in report['frames']} == expected
    for frame in report['frames']:
        assert frame['source_frame'] == (frame['index'] if frame['index'] else 34)
        relative = Path(frame['action']) / str(frame['rotation']) / '{:03d}@2x.png'.format(frame['index'])
        native = SOURCE / relative
        assert digest(native) == frame['sha256']
        with Image.open(native) as image:
            assert image.mode == 'RGBA' and image.size == (384, 320)
            bounds = image.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
            assert bounds and 0 < bounds[0] < bounds[2] < 384 and 0 < bounds[1] < bounds[3] < 320, (relative, bounds)
            frame['bounds'] = bounds
        old = TARGET / relative.with_name('{:03d}.png'.format(frame['index']))
        backup = BACKUP / relative.with_name(old.name)
        assert old.exists() or backup.exists()
        if old.exists() and backup.exists():
            assert digest(old) == digest(backup)
        with Image.open(old if old.exists() else backup) as original:
            assert original.mode == 'RGBA' and original.size == (128, 128)
    for angle in (45, 135, 225, 315):
        poses = [SOURCE / action / str(angle) / name for action, name in
                 (('idle', '000@2x.png'), ('idle_full', '000@2x.png'),
                  ('work', '000@2x.png'), ('work', '034@2x.png'))]
        assert len({digest(p) for p in poses}) == 1
        assert len({digest(p) for p in (SOURCE / 'work' / str(angle)).glob('*.png')}) == 34
    for frame in report['frames']:
        relative = Path(frame['action']) / str(frame['rotation']) / '{:03d}@2x.png'.format(frame['index'])
        old = TARGET / relative.with_name('{:03d}.png'.format(frame['index']))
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
    out = Path('dist/hd-buildings/screenshots/hd-windmill/installed-assets.json')
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + '\n')
    print('PASS: 148 native windmill frames installed; original endpoints and SD backups preserved')


if __name__ == '__main__':
    main()
