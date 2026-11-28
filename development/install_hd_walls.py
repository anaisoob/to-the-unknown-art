# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate and install both original native HD wall libraries."""
import hashlib
import json
from pathlib import Path

from PIL import Image

ROOT = Path('external/uh-gfx/hd-walls')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    originals = json.loads((ROOT / 'original-layout.json').read_text())
    reports = []
    for name, layout in originals.items():
        report = json.loads((ROOT / 'native' / name / 'manifest.json').read_text())
        assert report['action_set'] == name and len(report['frames']) == 60
        assert digest(Path(report['source'])) == report['source_sha256']
        expected = {(Path(p).parts[0], int(Path(p).parts[1])) for p in layout['files']}
        assert {(f['action'], f['rotation']) for f in report['frames']} == expected
        for frame in report['frames']:
            relative = Path(frame['action']) / str(frame['rotation']) / '0.png'
            backup = ROOT / 'original-sd' / name / relative
            old = Path(layout['path']) / relative
            assert digest(backup) == layout['files'][str(relative)]
            if old.exists():
                assert digest(old) == digest(backup)
            native = ROOT / 'native' / name / relative.with_name('0@2x.png')
            assert digest(native) == frame['sha256']
            with Image.open(native) as image, Image.open(backup) as original:
                assert image.size == (128, 128) and image.mode == 'RGBA'
                assert original.size == (64, 64)
                bounds = image.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
                old_bounds = original.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
                assert bounds and old_bounds
                assert max(abs(n - 2 * s) for n, s in zip(bounds, old_bounds)) <= 2
                frame.update(bounds=bounds, original_bounds=old_bounds, original_sha256=digest(backup))
        reports.append(report)
    for report in reports:
        name = report['action_set']
        for frame in report['frames']:
            relative = Path(frame['action']) / str(frame['rotation']) / '0@2x.png'
            target = Path(originals[name]['path']) / relative
            target.write_bytes((ROOT / 'native' / name / relative).read_bytes())
            target.with_name('0.png').unlink(missing_ok=True)
    out = Path('dist/hd-buildings/screenshots/hd-walls/installed-assets.json')
    out.write_text(json.dumps(reports, indent=2) + '\n')
    print('PASS: 120 native wall frames installed; original logical canvases/connections/SD backups preserved')


if __name__ == '__main__':
    main()
