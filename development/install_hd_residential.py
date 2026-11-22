# SPDX-License-Identifier: GPL-2.0-or-later
"""Install approved faithful residential B while preserving original SD frames."""
import hashlib
import json
import shutil
import zipfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'dist/hd-buildings/screenshots/hd-residential'
BASE = ROOT / 'content/gfx/buildings/sailors/residential'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    report = {'approved_look': 'B / faithful, all six', 'frames': [], 'preserved_existing_hd': {}}
    for index in (0, 1):
        root = BASE / ('as_tent' + str(index))
        report['preserved_existing_hd'].update({str(p.relative_to(ROOT)): digest(p) for p in root.rglob('*') if p.is_file()})
    for index in range(6):
        count = 25 if index == 1 else 1
        name = 'as_tent' + str(index)
        source = OUT / 'native' / name
        manifest = json.loads((OUT / 'native' / (name + '-manifest.json')).read_text())
        assert digest(Path(manifest['source'])) == manifest['source_sha256']
        assert len(manifest['frames']) == count * 4
        assert len(list(source.rglob('*.png'))) == count * 4
        for angle in (45, 135, 225, 315):
            paths = sorted((source / 'idle' / str(angle)).glob('*.png'))
            assert len(paths) == count
            pixel_hashes = set()
            for path in paths:
                image = Image.open(path).convert('RGBA')
                assert image.size == (384, 320)
                bounds = image.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
                assert bounds and 0 < bounds[0] < bounds[2] < 384 and 0 < bounds[1] < bounds[3] < 320, (path, bounds)
                pixel_hashes.add(hashlib.sha256(image.tobytes()).hexdigest())
                report['frames'].append({'path': str((BASE / name / path.relative_to(source)).relative_to(ROOT)),
                                         'sha256': digest(path), 'bounds': bounds})
            if count > 1:
                assert len(pixel_hashes) >= 20, (angle, len(pixel_hashes), 'fire must animate')
    # Both new action sets fully validated before any replacement.
    old_hashes = {}
    for name in ('as_tent' + str(i) for i in range(6)):
        target, backup = BASE / name, OUT / 'original-sd' / name
        if not backup.exists():
            assert not list(target.rglob('*@2x.png'))
            shutil.copytree(target, backup)
        for path in backup.rglob('*'):
            if path.is_file():
                old_hashes[str(path.relative_to(OUT / 'original-sd'))] = digest(path)
    assert sum(p.endswith('.png') for p in old_hashes) == 120
    (OUT / 'original-hashes.json').write_text(json.dumps(old_hashes, indent=2) + '\n')
    archive_path = OUT / 'original-residential-sd.zip'
    with zipfile.ZipFile(archive_path, 'w', zipfile.ZIP_DEFLATED) as archive:
        for path in sorted((OUT / 'original-sd').rglob('*')):
            if path.is_file():
                archive.write(path, str(path.relative_to(OUT / 'original-sd')))
    preserved = ROOT / 'external/uh-gfx/residential/original-sd'
    shutil.copytree(OUT / 'original-sd', preserved, dirs_exist_ok=True)
    for relative, expected in old_hashes.items():
        assert digest(preserved / relative) == expected
    for name in ('as_tent' + str(i) for i in range(6)):
        target = BASE / name
        for path in target.rglob('*.png'):
            path.unlink()
        shutil.copytree(OUT / 'native' / name, target, dirs_exist_ok=True)
    for entry in report['frames']:
        assert digest(ROOT / entry['path']) == entry['sha256']
    for path, expected in report['preserved_existing_hd'].items():
        assert digest(ROOT / path) == expected
    (OUT / 'installed-assets.json').write_text(json.dumps(report, indent=2) + '\n')
    print('Installed120 native frames across all6 tents; all120 original SD frames preserved; prior104 HD frames unchanged')


if __name__ == '__main__':
    main()
