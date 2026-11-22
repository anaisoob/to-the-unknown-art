# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate and install the approved faithful native-HD as_hut2 frames."""
import hashlib
import json
from pathlib import Path

from PIL import Image

SOURCE = Path('external/uh-gfx/residential/pioneer-native')
TARGET = Path('content/gfx/buildings/pioneers/residential/as_hut2')
BACKUP = Path('external/uh-gfx/residential/pioneer-original-sd/as_hut2')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    manifest = json.loads((SOURCE / 'manifest.json').read_text())
    assert digest(Path(manifest['source'])) == manifest['source_sha256']
    assert {frame['rotation'] for frame in manifest['frames']} == {45, 135, 225, 315}
    assert len(manifest['frames']) == 4
    for frame in manifest['frames']:
        path = SOURCE / 'idle' / str(frame['rotation']) / '0@2x.png'
        assert digest(path) == frame['sha256']
        with Image.open(path) as image:
            assert image.mode == 'RGBA' and image.size == (384, 320)
            bounds = image.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
            assert bounds and 0 < bounds[0] < bounds[2] < 384 and 0 < bounds[1] < bounds[3] < 320
            frame['bounds'] = bounds
    for frame in manifest['frames']:
        relative = Path('idle') / str(frame['rotation'])
        old, backup = TARGET / relative / '0.png', BACKUP / relative / '0.png'
        backup.parent.mkdir(parents=True, exist_ok=True)
        if old.exists():
            if backup.exists():
                assert digest(old) == digest(backup)
            else:
                backup.write_bytes(old.read_bytes())
        assert backup.exists()
        (TARGET / relative / '0@2x.png').write_bytes((SOURCE / relative / '0@2x.png').read_bytes())
        old.unlink(missing_ok=True)
        assert len(list((TARGET / relative).glob('*.png'))) == 1
        frame['original_sha256'] = digest(backup)
    report = Path('dist/hd-buildings/screenshots/hd-pioneer/installed-assets.json')
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(json.dumps(manifest, indent=2) + '\n')
    print('PASS: four native HD frames installed, action ID and originals preserved')


if __name__ == '__main__':
    main()
