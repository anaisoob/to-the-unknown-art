# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate and install all 36 native weaponsmith frames, preserving SD backups."""
import hashlib
import json
from pathlib import Path

from PIL import Image

SOURCE = Path('external/uh-gfx/pioneer-static/weaponsmith-native/as_weaponsmith0')
TARGET = Path('content/gfx/buildings/settlers/weaponsmith/as_weaponsmith0')
BACKUP = Path('external/uh-gfx/pioneer-static/original-sd/as_weaponsmith0')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    report = json.loads((SOURCE / 'manifest.json').read_text())
    assert report['action_set'] == 'as_weaponsmith0' and report['work_cycle_ms'] == 1400
    assert digest(Path(report['source'])) == report['source_sha256']
    expected = {(action, angle, index) for action, count in (('idle', 1), ('work', 8))
                for angle in (45, 135, 225, 315) for index in range(count)}
    assert len(report['frames']) == 36
    assert {(f['action'], f['rotation'], f['index']) for f in report['frames']} == expected
    for frame in report['frames']:
        relative = Path(frame['action']) / str(frame['rotation']) / '{:03d}@2x.png'.format(frame['index'])
        native = SOURCE / relative
        assert digest(native) == frame['sha256']
        with Image.open(native) as image:
            assert image.mode == 'RGBA' and image.size == (384, 320)
            bounds = image.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
            assert bounds and 0 < bounds[0] < bounds[2] < 384 and 0 < bounds[1] < bounds[3] < 320, (relative, bounds)
            frame['bounds'] = bounds
        sd_name = '{:03d}.png'.format(frame['index'])
        old, backup = TARGET / relative.with_name(sd_name), BACKUP / relative.with_name(sd_name)
        assert old.exists() or backup.exists()
        if old.exists() and backup.exists():
            assert digest(old) == digest(backup)
        with Image.open(old if old.exists() else backup) as original:
            assert original.mode == 'RGBA' and original.size == (128, 128)
    for frame in report['frames']:
        relative = Path(frame['action']) / str(frame['rotation']) / '{:03d}@2x.png'.format(frame['index'])
        sd_name = '{:03d}.png'.format(frame['index'])
        old, backup = TARGET / relative.with_name(sd_name), BACKUP / relative.with_name(sd_name)
        backup.parent.mkdir(parents=True, exist_ok=True)
        if old.exists() and not backup.exists():
            backup.write_bytes(old.read_bytes())
        (TARGET / relative).write_bytes((SOURCE / relative).read_bytes())
        old.unlink(missing_ok=True)
        frame['original_sha256'] = digest(backup)
    for action, count in (('idle', 1), ('work', 8)):
        for angle in (45, 135, 225, 315):
            assert len(list((TARGET / action / str(angle)).glob('*.png'))) == count
    out = Path('dist/hd-buildings/screenshots/hd-weaponsmith/installed-assets.json')
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + '\n')
    print('PASS: 36 native weaponsmith frames installed; SD backups, actions and work cycle preserved')


if __name__ == '__main__':
    main()
