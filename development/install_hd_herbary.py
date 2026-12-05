# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate all 28 native herbary frames and preserve original SD backups."""
import hashlib
import json
from pathlib import Path

from PIL import Image

SOURCE = Path('external/uh-gfx/pioneer-static/herbary-native/as_herbary0')
TARGET = Path('content/gfx/buildings/settlers/agricultural/as_herbary0')
BACKUP = Path('external/uh-gfx/pioneer-static/original-sd/as_herbary0')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    report = json.loads((SOURCE / 'manifest.json').read_text())
    assert report['action_set'] == 'as_herbary0'
    assert digest(Path(report['source'])) == report['source_sha256']
    counts = dict(idle=1, idle_full=1, work=5)
    expected = {(action, angle, index) for action, count in counts.items()
                for angle in (45, 135, 225, 315) for index in ((4,) if action == 'idle_full' else range(count))}
    assert len(report['frames']) == 28
    assert {(f['action'], f['rotation'], f['index']) for f in report['frames']} == expected
    for frame in report['frames']:
        assert frame['source_frame'] == frame['index'] + 1
        relative = Path(frame['action']) / str(frame['rotation']) / '{:03d}@2x.png'.format(frame['index'])
        native = SOURCE / relative
        assert digest(native) == frame['sha256']
        with Image.open(native) as image:
            assert image.mode == 'RGBA' and image.size == (384, 384)
            bounds = image.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
            assert bounds and 0 < bounds[0] < bounds[2] < 384 and 0 < bounds[1] < bounds[3] < 384, (relative, bounds)
            frame['bounds'] = bounds
        old = TARGET / relative.with_name('{:03d}.png'.format(frame['index']))
        backup = BACKUP / relative.with_name(old.name)
        assert old.exists() or backup.exists()
        if old.exists() and backup.exists():
            assert digest(old) == digest(backup)
        with Image.open(old if old.exists() else backup) as original:
            assert original.mode == 'RGBA' and original.size == (192, 192)
    for angle in (45, 135, 225, 315):
        for action, index in (('idle', 0), ('idle_full', 4)):
            assert digest(SOURCE / action / str(angle) / '{:03d}@2x.png'.format(index)) == digest(SOURCE / 'work' / str(angle) / '{:03d}@2x.png'.format(index))
        assert len({digest(p) for p in (SOURCE / 'work' / str(angle)).glob('*.png')}) == 5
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
    out = Path('dist/hd-buildings/screenshots/hd-herbary/installed-assets.json')
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + '\n')
    print('PASS: 28 native herbary frames installed; original growth stages and SD backups preserved')


if __name__ == '__main__':
    main()
