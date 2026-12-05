# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate all 20 native brickyard frames before replacing SD artwork."""
import hashlib
import json
from pathlib import Path

from PIL import Image

SOURCE = Path('external/uh-gfx/pioneer-static/brickyard-native/as_brickyard0')
TARGET = Path('content/gfx/buildings/pioneers/brickyard/as_brickyard0')
BACKUP = Path('external/uh-gfx/pioneer-static/original-sd/as_brickyard0')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    report = json.loads((SOURCE / 'manifest.json').read_text())
    assert report['action_set'] == 'as_brickyard0'
    assert digest(Path(report['source'])) == report['source_sha256']
    counts = dict(idle=0, bricks_01=13, bricks_02=33, bricks_03=58, bricks_04=82)
    expected = {(action, angle) for action in counts for angle in (45, 135, 225, 315)}
    assert len(report['frames']) == 20
    assert {(f['action'], f['rotation']) for f in report['frames']} == expected
    for frame in report['frames']:
        assert frame['stock_bricks'] == counts[frame['action']]
        assert len(set(frame['visible_stock_objects'])) == frame['stock_bricks']
        relative = Path(frame['action']) / str(frame['rotation']) / '000@2x.png'
        native = SOURCE / relative
        assert digest(native) == frame['sha256']
        with Image.open(native) as image:
            assert image.mode == 'RGBA' and image.size == (512, 320)
            bounds = image.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
            assert bounds and 0 < bounds[0] < bounds[2] < 512 and 0 < bounds[1] < bounds[3] < 320, (relative, bounds)
            frame['bounds'] = bounds
        old, backup = TARGET / relative.with_name('000.png'), BACKUP / relative.with_name('000.png')
        assert old.exists() or backup.exists()
        if old.exists() and backup.exists():
            assert digest(old) == digest(backup)
        with Image.open(old if old.exists() else backup) as original:
            assert original.mode == 'RGBA' and original.size == (192, 128)
    for frame in report['frames']:
        relative = Path(frame['action']) / str(frame['rotation']) / '000@2x.png'
        old, backup = TARGET / relative.with_name('000.png'), BACKUP / relative.with_name('000.png')
        backup.parent.mkdir(parents=True, exist_ok=True)
        if old.exists() and not backup.exists():
            backup.write_bytes(old.read_bytes())
        (TARGET / relative).write_bytes((SOURCE / relative).read_bytes())
        old.unlink(missing_ok=True)
        assert len(list((TARGET / relative.parent).glob('*.png'))) == 1
        frame['original_sha256'] = digest(backup)
    out = Path('dist/hd-buildings/screenshots/hd-brickyard/installed-assets.json')
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + '\n')
    print('PASS: 20 native brickyard frames installed; SD backups and stock stages preserved')


if __name__ == '__main__':
    main()
