# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate and install four native HD lookout sprites under the existing ID."""
import hashlib
import json
from pathlib import Path

from PIL import Image

SOURCE = Path('external/uh-gfx/lookout/native')
TARGET = Path('content/gfx/buildings/sailors/lookout/as_lookout0')
BACKUP = Path('external/uh-gfx/lookout/original-sd/as_lookout0')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    report = json.loads((SOURCE / 'manifest.json').read_text())
    assert report['action_set'] == 'as_lookout0'
    assert digest(Path(report['source'])) == report['source_sha256']
    assert len(report['rotated_rope_curves']) == 6
    assert len(report['frames']) == 4
    assert {f['rotation'] for f in report['frames']} == {45, 135, 225, 315}
    for frame in report['frames']:
        relative = Path('idle') / str(frame['rotation']) / '0@2x.png'
        assert digest(SOURCE / relative) == frame['sha256']
        with Image.open(SOURCE / relative) as image:
            assert image.mode == 'RGBA' and image.size == (192, 160)
            bounds = image.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
            assert bounds and 0 < bounds[0] < bounds[2] < 192 and 0 < bounds[1] < bounds[3] < 160, (relative, bounds)
            frame['bounds'] = bounds
        old, backup = TARGET / relative.with_name('0.png'), BACKUP / relative.with_name('0.png')
        assert old.exists() or backup.exists()
        if old.exists() and backup.exists():
            assert digest(old) == digest(backup)
        with Image.open(old if old.exists() else backup) as original:
            assert original.size == (64, 64)
    for frame in report['frames']:
        relative = Path('idle') / str(frame['rotation']) / '0@2x.png'
        old, backup = TARGET / relative.with_name('0.png'), BACKUP / relative.with_name('0.png')
        backup.parent.mkdir(parents=True, exist_ok=True)
        if old.exists() and not backup.exists():
            backup.write_bytes(old.read_bytes())
        (TARGET / relative).write_bytes((SOURCE / relative).read_bytes())
        old.unlink(missing_ok=True)
        assert len(list((TARGET / relative.parent).glob('*.png'))) == 1
        frame['original_sha256'] = digest(backup)
    output = Path('dist/hd-buildings/screenshots/hd-lookout/installed-assets.json')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + '\n')
    print('PASS: four native HD lookout frames; original ID and SD backups retained')


if __name__ == '__main__':
    main()
