# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate all four faithful native HD citizen house frames before installation."""
import hashlib
import json
from pathlib import Path

from PIL import Image

SOURCE = Path('external/uh-gfx/pioneer-static/citizen-house0-native')
BACKUP = Path('external/uh-gfx/pioneer-static/original-sd')
TARGETS = {name: Path('content/gfx/buildings/citizens/residential') / name
           for name in ('as_stonehouse0',)}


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
            relative = Path('idle') / str(frame['rotation']) / '000@2x.png'
            native = SOURCE / name / relative
            assert digest(native) == frame['sha256']
            with Image.open(native) as image:
                assert image.mode == 'RGBA' and image.size == (256, 256)
                bounds = image.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
                assert bounds and 0 < bounds[0] < bounds[2] < 256 and 0 < bounds[1] < bounds[3] < 256, (native, bounds)
                frame['bounds'] = bounds
            old = target / relative.with_name('000.png')
            backup = BACKUP / name / relative.with_name('000.png')
            assert old.exists() or backup.exists()
            if old.exists() and backup.exists():
                assert digest(old) == digest(backup)
            with Image.open(old if old.exists() else backup) as original:
                assert original.size == (128, 128)
                old_bounds = original.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
                assert old_bounds
                assert max(abs(n - 2 * s) for n, s in zip(frame['bounds'], old_bounds)) <= 1
        reports.append(report)
    for report in reports:
        name = report['action_set']
        for frame in report['frames']:
            relative = Path('idle') / str(frame['rotation']) / '000@2x.png'
            old = TARGETS[name] / relative.with_name('000.png')
            backup = BACKUP / name / relative.with_name('000.png')
            backup.parent.mkdir(parents=True, exist_ok=True)
            if old.exists() and not backup.exists():
                backup.write_bytes(old.read_bytes())
            (TARGETS[name] / relative).write_bytes((SOURCE / name / relative).read_bytes())
            old.unlink(missing_ok=True)
            assert len(list((TARGETS[name] / relative.parent).glob('*.png'))) == 1
            frame['original_sha256'] = digest(backup)
    output = Path('dist/hd-buildings/screenshots/hd-citizen-house0/installed-assets.json')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(reports, indent=2) + '\n')
    print('PASS: four native HD frames installed; original action IDs and SD backups preserved')


if __name__ == '__main__':
    main()
