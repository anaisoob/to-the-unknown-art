# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate and install four native barracks views with SD backups."""
import hashlib
import json
from pathlib import Path

from PIL import Image

SOURCE = Path('external/uh-gfx/pioneer-static/barracks-native/as_barracks0')
TARGET = Path('content/gfx/buildings/settlers/barracks/as_barracks0')
BACKUP = Path('external/uh-gfx/pioneer-static/original-sd/as_barracks0')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    report = json.loads((SOURCE / 'manifest.json').read_text())
    assert report['action_set'] == 'as_barracks0'
    assert digest(Path(report['source'])) == report['source_sha256']
    assert len(report['frames']) == 4
    assert {f['rotation'] for f in report['frames']} == {45, 135, 225, 315}
    for frame in report['frames']:
        relative = Path('idle') / str(frame['rotation']) / '000@2x.png'
        native = SOURCE / relative
        assert digest(native) == frame['sha256']
        with Image.open(native) as image:
            assert image.mode == 'RGBA' and image.size == (384, 384)
            bounds = image.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
            assert bounds and 0 < bounds[0] < bounds[2] < 384 and 0 < bounds[1] < bounds[3] < 384, (relative, bounds)
            frame['bounds'] = bounds
        old, backup = TARGET / relative.with_name('000.png'), BACKUP / relative.with_name('000.png')
        assert old.exists() or backup.exists()
        if old.exists() and backup.exists():
            assert digest(old) == digest(backup)
        with Image.open(old if old.exists() else backup) as original:
            original_bounds = original.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
            assert max(abs(new - 2 * old) for old, new in zip(original_bounds, bounds)) <= 2
            assert original.mode == 'RGBA' and original.size == (192, 192)
    for frame in report['frames']:
        relative = Path('idle') / str(frame['rotation']) / '000@2x.png'
        old, backup = TARGET / relative.with_name('000.png'), BACKUP / relative.with_name('000.png')
        backup.parent.mkdir(parents=True, exist_ok=True)
        if old.exists() and not backup.exists():
            backup.write_bytes(old.read_bytes())
        (TARGET / relative).write_bytes((SOURCE / relative).read_bytes())
        old.unlink(missing_ok=True)
        frame['original_sha256'] = digest(backup)
        assert len(list((TARGET / relative.parent).glob('*.png'))) == 1
    out = Path('dist/hd-buildings/screenshots/hd-barracks/installed-assets.json')
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + '\n')
    print('PASS: four native barracks views installed; SD backups preserved')


if __name__ == '__main__':
    main()
