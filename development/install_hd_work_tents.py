# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate all eight faithful native HD work-tent frames before installation."""
import hashlib
import json
from pathlib import Path

from PIL import Image

SOURCE = Path('external/uh-gfx/quick-hd-candidates/native')
BACKUP = Path('external/uh-gfx/quick-hd-candidates/original-sd')
TARGETS = {
    'as_hunter0': Path('content/gfx/buildings/sailors/hunter/as_hunter0'),
    'as_fisherman0': Path('content/gfx/buildings/sailors/fisherman/as_fisherman0'),
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    reports = []
    for name, target in TARGETS.items():
        report = json.loads((SOURCE / name / 'manifest.json').read_text())
        assert report['action_set'] == name
        assert digest(Path(report['source'])) == report['source_sha256']
        assert len(report['frames']) == 4
        assert {f['rotation'] for f in report['frames']} == {45, 135, 225, 315}
        for frame in report['frames']:
            relative = Path('idle') / str(frame['rotation']) / '0@2x.png'
            native = SOURCE / name / relative
            assert digest(native) == frame['sha256']
            with Image.open(native) as image:
                assert image.mode == 'RGBA' and image.size == (384, 320)
                bounds = image.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
                assert bounds and 0 < bounds[0] < bounds[2] < 384 and 0 < bounds[1] < bounds[3] < 320, (native, bounds)
                frame['bounds'] = bounds
            old = target / relative.with_name('0.png')
            backup = BACKUP / name / relative.with_name('0.png')
            assert old.exists() or backup.exists()
            if old.exists() and backup.exists():
                assert digest(old) == digest(backup)
            with Image.open(old if old.exists() else backup) as original:
                assert original.size == (128, 128)
        reports.append(report)
    for report in reports:
        name = report['action_set']
        for frame in report['frames']:
            relative = Path('idle') / str(frame['rotation']) / '0@2x.png'
            old = TARGETS[name] / relative.with_name('0.png')
            backup = BACKUP / name / relative.with_name('0.png')
            backup.parent.mkdir(parents=True, exist_ok=True)
            if old.exists() and not backup.exists():
                backup.write_bytes(old.read_bytes())
            (TARGETS[name] / relative).write_bytes((SOURCE / name / relative).read_bytes())
            old.unlink(missing_ok=True)
            assert len(list((TARGETS[name] / relative.parent).glob('*.png'))) == 1
            frame['original_sha256'] = digest(backup)
    output = Path('dist/hd-buildings/screenshots/hd-work-tents/installed-assets.json')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(reports, indent=2) + '\n')
    print('PASS: eight native HD frames installed; original action IDs and SD backups preserved')


if __name__ == '__main__':
    main()
