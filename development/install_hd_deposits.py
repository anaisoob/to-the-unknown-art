# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate all original stone/clay native HD frames before replacing sprites."""
import hashlib
import json
from pathlib import Path

from PIL import Image

SOURCE = Path('external/uh-gfx/deposits/native')
BACKUP = Path('external/uh-gfx/deposits/original-sd')
TARGET = Path('content/gfx/terrain/resources')
SPECS = {'as_stonedeposit0': (512, 320), 'as_clay0': (512, 448)}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    reports = []
    for name, dimensions in SPECS.items():
        report = json.loads((SOURCE / name / 'manifest.json').read_text())
        assert report['action_set'] == name
        assert digest(Path(report['source'])) == report['source_sha256']
        assert len(report['frames']) == 4
        assert {f['rotation'] for f in report['frames']} == {45, 135, 225, 315}
        for frame in report['frames']:
            angle = frame['rotation']
            relative = Path('idle') / str(angle) / '0@2x.png'
            native = SOURCE / name / relative
            assert digest(native) == frame['sha256']
            with Image.open(native) as image:
                assert image.mode == 'RGBA' and image.size == dimensions
                bounds = image.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
                assert bounds and 0 < bounds[0] < bounds[2] < dimensions[0] and 0 < bounds[1] < bounds[3] < dimensions[1], (native, bounds)
                frame['bounds'] = bounds
            original_name = '0.png' if name == 'as_stonedeposit0' else str((angle - 45) // 90 + 1) + '.png'
            old = TARGET / name / relative.with_name(original_name)
            backup = BACKUP / name / relative.with_name(original_name)
            assert old.exists() or backup.exists()
            if old.exists() and backup.exists():
                assert digest(old) == digest(backup)
            with Image.open(old if old.exists() else backup) as image:
                assert image.size == ((192, 128) if name == 'as_stonedeposit0' or angle == 45 else (192, 192))
            frame['original_name'] = original_name
        reports.append(report)
    for report in reports:
        name = report['action_set']
        for frame in report['frames']:
            relative = Path('idle') / str(frame['rotation']) / '0@2x.png'
            old = TARGET / name / relative.with_name(frame['original_name'])
            backup = BACKUP / name / relative.with_name(frame['original_name'])
            backup.parent.mkdir(parents=True, exist_ok=True)
            if old.exists() and not backup.exists():
                backup.write_bytes(old.read_bytes())
            (TARGET / name / relative).write_bytes((SOURCE / name / relative).read_bytes())
            old.unlink(missing_ok=True)
            assert len(list((TARGET / name / relative.parent).glob('*.png'))) == 1
            frame['original_sha256'] = digest(backup)
    output = Path('dist/hd-buildings/screenshots/hd-deposits/installed-assets.json')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(reports, indent=2) + '\n')
    print('PASS: eight native HD deposit frames; original IDs and SD backups retained')


if __name__ == '__main__':
    main()
