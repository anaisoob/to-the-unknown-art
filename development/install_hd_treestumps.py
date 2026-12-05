# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate and install all sixteen native stump views, retaining SD originals."""
import hashlib
import json
from pathlib import Path

from PIL import Image

ROOT = Path('external/uh-gfx/pioneer-static')
SOURCE = ROOT / 'treestumps-native'
TARGET = Path('content/gfx/terrain/ambient')
BACKUP = ROOT / 'original-sd'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    report = json.loads((SOURCE / 'manifest.json').read_text())
    assert digest(Path(report['source'])) == report['source_sha256']
    expected = {(f'as_treestumps{v}', a) for v in range(4) for a in (45, 135, 225, 315)}
    assert len(report['frames']) == 16
    assert {(f['action_set'], f['rotation']) for f in report['frames']} == expected
    # Validate every input before mutating the installed artwork.
    for frame in report['frames']:
        name, angle = frame['action_set'], frame['rotation']
        assert frame['source_layer'] == int(name[-1])
        relative = Path(name) / 'idle' / str(angle) / '0@2x.png'
        native = SOURCE / relative
        old = TARGET / relative.with_name('0.png')
        backup = BACKUP / relative.with_name('0.png')
        original = old if old.exists() else backup
        assert digest(native) == frame['sha256']
        if old.exists() and backup.exists():
            assert digest(old) == digest(backup)
        with Image.open(native) as image, Image.open(original) as sd:
            assert image.size == (128, 128) and image.mode == 'RGBA'
            assert sd.size == (64, 64) and sd.mode == 'RGBA'
            bounds = image.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
            old_bounds = sd.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
            assert bounds and old_bounds
            assert max(abs(n - 2 * s) for n, s in zip(bounds, old_bounds)) <= 2
            frame.update(bounds=bounds, original_bounds=old_bounds, original_sha256=digest(original))
    for frame in report['frames']:
        relative = Path(frame['action_set']) / 'idle' / str(frame['rotation']) / '0@2x.png'
        old = TARGET / relative.with_name('0.png')
        backup = BACKUP / relative.with_name('0.png')
        backup.parent.mkdir(parents=True, exist_ok=True)
        if old.exists() and not backup.exists():
            backup.write_bytes(old.read_bytes())
        (TARGET / relative).write_bytes((SOURCE / relative).read_bytes())
        old.unlink(missing_ok=True)
    out = Path('dist/hd-buildings/screenshots/hd-treestumps/installed-assets.json')
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + '\n')
    print('PASS: 16 native stump views; original materials, headings and logical anchors preserved')


if __name__ == '__main__':
    main()
