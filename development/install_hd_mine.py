# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate all52 original mine frames before replacing the SD actionset."""
import hashlib
import json
from pathlib import Path

from PIL import Image

ROOT = Path('external/uh-gfx/pioneer-static')
SOURCE = ROOT / 'mine-native/as_mine5x5'
BACKUP = ROOT / 'original-sd/as_mine5x5'
TARGET = Path('content/gfx/terrain/mountains/as_mine5x5')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    report = json.loads((SOURCE / 'manifest.json').read_text())
    assert report['action_set'] == 'as_mine5x5'
    assert digest(Path(report['source'])) == report['source_sha256']
    expected = {(action, angle, index)
                for action, count in (('idle', 1), ('work', 12))
                for angle in (45, 135, 225, 315) for index in range(count)}
    assert len(report['frames']) == 52
    assert {(f['action'], f['rotation'], f['index']) for f in report['frames']} == expected
    originals = json.loads((ROOT / 'mine-original-layout.json').read_text())
    original_by_key = {(f['action'], f['rotation'], f['index']): f for f in originals}
    assert set(original_by_key) == expected
    for frame in report['frames']:
        relative = Path(frame['action']) / str(frame['rotation']) / (str(frame['index']) + '@2x.png')
        native = SOURCE / relative
        assert digest(native) == frame['sha256']
        with Image.open(native) as image:
            assert image.mode == 'RGBA' and image.size == (768, 704)
            bounds = image.getchannel('A').point(lambda value: 255 if value > 32 else 0).getbbox()
            assert bounds and 0 < bounds[0] < bounds[2] < 768 and 0 < bounds[1] < bounds[3] < 704, (native, bounds)
            frame['bounds'] = bounds
        old_relative = relative.with_name(str(frame['index']) + '.png')
        old, backup = TARGET / old_relative, BACKUP / old_relative
        original = original_by_key[(frame['action'], frame['rotation'], frame['index'])]
        assert old.exists() or backup.exists()
        assert digest(old if old.exists() else backup) == original['sha256']
        if old.exists() and backup.exists():
            assert digest(old) == digest(backup)
        with Image.open(old if old.exists() else backup) as image:
            assert list(image.size) == original['size']
            cropped_idle = frame['action'] == 'idle' and frame['rotation'] == 45
            assert image.size == ((320, 224) if cropped_idle else (320, 320))
        frame['original_sha256'] = original['sha256']
        frame['end_time'] = original['end_time']
    # Mutate only after every frame and its original backup have passed preflight.
    for frame in report['frames']:
        relative = Path(frame['action']) / str(frame['rotation']) / (str(frame['index']) + '@2x.png')
        old_relative = relative.with_name(str(frame['index']) + '.png')
        old, backup = TARGET / old_relative, BACKUP / old_relative
        backup.parent.mkdir(parents=True, exist_ok=True)
        if old.exists() and not backup.exists():
            backup.write_bytes(old.read_bytes())
        (TARGET / relative).write_bytes((SOURCE / relative).read_bytes())
        old.unlink(missing_ok=True)
    assert len(list(TARGET.rglob('*.png'))) == 52
    out = Path('dist/hd-buildings/screenshots/hd-mine/installed-assets.json')
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + '\n')
    print('PASS: all52 native mine frames installed with original SD backups and timing records')


if __name__ == '__main__':
    main()
