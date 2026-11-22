# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate every original mountain/ambient native HD frame before installation."""
import hashlib
import json
from pathlib import Path

from PIL import Image

SOURCE = Path('external/uh-gfx/hd-rocks/native')
BACKUP = Path('external/uh-gfx/hd-rocks/original-sd')
TARGETS = {'as_mountain5x5': Path('content/gfx/terrain/mountains/as_mountain5x5')}
TARGETS.update({f'as_rock{i}': Path(f'content/gfx/terrain/ambient/as_rock{i}') for i in range(5)})


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    reports = []
    for name, target in TARGETS.items():
        mountain = name == 'as_mountain5x5'
        dimensions = (768, 704) if mountain else (192, 160)
        report = json.loads((SOURCE / name / 'manifest.json').read_text())
        assert report['action_set'] == name
        assert digest(Path(report['source'])) == report['source_sha256']
        assert len(report['frames']) == 4
        assert {f['rotation'] for f in report['frames']} == {45, 135, 225, 315}
        for frame in report['frames']:
            relative = Path('idle') / str(frame['rotation']) / '0@2x.png'
            assert digest(SOURCE / name / relative) == frame['sha256']
            with Image.open(SOURCE / name / relative) as image:
                assert image.mode == 'RGBA' and image.size == dimensions
                bounds = image.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
                assert bounds and 0 < bounds[0] < bounds[2] < dimensions[0] and 0 < bounds[1] < bounds[3] < dimensions[1], (name, relative, bounds)
                frame['bounds'] = bounds
            old, backup = target / relative.with_name('0.png'), BACKUP / name / relative.with_name('0.png')
            assert old.exists() or backup.exists()
            if old.exists() and backup.exists():
                assert digest(old) == digest(backup)
            with Image.open(old if old.exists() else backup) as original:
                assert original.size == ((320, 224) if mountain else (64, 64))
        reports.append(report)
    for report in reports:
        name = report['action_set']
        for frame in report['frames']:
            relative = Path('idle') / str(frame['rotation']) / '0@2x.png'
            old, backup = TARGETS[name] / relative.with_name('0.png'), BACKUP / name / relative.with_name('0.png')
            backup.parent.mkdir(parents=True, exist_ok=True)
            if old.exists() and not backup.exists():
                backup.write_bytes(old.read_bytes())
            (TARGETS[name] / relative).write_bytes((SOURCE / name / relative).read_bytes())
            old.unlink(missing_ok=True)
            assert len(list((TARGETS[name] / relative.parent).glob('*.png'))) == 1
            frame['original_sha256'] = digest(backup)
    output = Path('dist/hd-buildings/screenshots/hd-rocks/installed-assets.json')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(reports, indent=2) + '\n')
    print('PASS:24 original native HD mountain/rock frames; IDs and SD backups preserved')


if __name__ == '__main__':
    main()
