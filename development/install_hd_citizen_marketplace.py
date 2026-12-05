# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate and install the original citizen marketplace at native HD resolution."""
import hashlib
import json
from pathlib import Path

from PIL import Image

SOURCE = Path('external/uh-gfx/pioneer-static/marketplace-citizens-janexx-native')
BACKUP = Path('external/uh-gfx/pioneer-static/original-sd')
ACTION_SET = 'as_mainsquare_stone0'
TARGET = Path('content/gfx/buildings/citizens/mainsquare') / ACTION_SET


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    report = json.loads((SOURCE / ACTION_SET / 'manifest.json').read_text())
    original_source = Path(report['source'])
    assert digest(original_source) == report['source_sha256']
    assert report['native_pixels'] == [768, 448]
    assert report['logical_pixels'] == [384, 224]
    assert len(report['frames']) == 4
    backups = []
    for frame in report['frames']:
        angle = frame['rotation']
        assert angle in (45, 135, 225, 315)
        relative = Path('idle') / str(angle) / '000'
        native = SOURCE / ACTION_SET / relative.with_name('000@2x.png')
        assert digest(native) == frame['sha256']
        with Image.open(native) as image:
            assert image.mode == 'RGBA' and image.size == (768, 448)
            bounds = image.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
            assert bounds and 0 < bounds[0] < bounds[2] < 768 and 0 < bounds[1] < bounds[3] < 448, (native, bounds)
            frame['bounds'] = bounds
        old = TARGET / relative.with_name('000.png')
        backup = BACKUP / ACTION_SET / relative.with_name('000.png')
        assert old.exists() or backup.exists()
        if old.exists() and backup.exists():
            assert digest(old) == digest(backup)
        with Image.open(old if old.exists() else backup) as original:
            assert original.mode == 'RGBA' and original.size == (384, 224)
        backups.append((old, backup, native))
    for old, backup, native in backups:
        backup.parent.mkdir(parents=True, exist_ok=True)
        if old.exists() and not backup.exists():
            backup.write_bytes(old.read_bytes())
        old.unlink(missing_ok=True)
        (old.parent / '000@2x.png').write_bytes(native.read_bytes())
        assert len(list(old.parent.glob('*.png'))) == 1
    output = Path('dist/hd-buildings/screenshots/hd-citizen-marketplace/installed-assets.json')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps([report], indent=2) + '\n')
    print('PASS: four native HD marketplace frames installed; original action set and SD backups preserved')


if __name__ == '__main__':
    main()
