# SPDX-License-Identifier: GPL-2.0-or-later
"""Install approved B+C deer; keep both original SD sets and hashes outside content."""
import hashlib
import json
import shutil
import zipfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'dist/hd-buildings/screenshots/hd-deer'
ANIMALS = ROOT / 'content/gfx/units/animals'
ORIGINAL_NAMES = ('as_fallowdeer0', 'as_reddeer0')
NAMES = ORIGINAL_NAMES + ('as_doe_cdmir_hd', 'as_stag_cdmir_hd')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    report = {'approved_variant': 'B-matte-calm+C-walk', 'source': 'Quaternius; CDmir + TinyWorlds / CC0', 'frames': []}
    for name in NAMES:
        source = OUT / 'native' / name
        files = sorted(source.rglob('*.png'))
        is_legacy = name in ('as_doe_cdmir_hd', 'as_stag_cdmir_hd')
        total = 256 if is_legacy else 208
        assert len(files) == total, (name, len(files))
        for action in ('idle', 'move'):
            count = 16 if action == 'idle' or is_legacy else 10
            timing = source / action / 'tm_4000' / '.keepme'
            assert timing.is_file() if action == 'idle' else not timing.exists()
            for angle in range(0, 360, 45):
                folder = source / action / str(angle)
                assert {p.name for p in folder.glob('*.png')} == {str(i) + '@2x.png' for i in range(count)}
                assert len({digest(p) for p in folder.glob('*.png')}) >= 8, folder
        for path in files:
            with Image.open(path) as image:
                assert image.mode == 'RGBA' and image.size == (128, 128), path
                bounds = image.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
                assert bounds and bounds[0] > 0 and bounds[1] > 0 and bounds[2] < 128 and bounds[3] < 128, (path, bounds)
            report['frames'].append({'path': str((ANIMALS / name / path.relative_to(source)).relative_to(ROOT)),
                                     'bounds': bounds, 'sha256': digest(path)})
    # Validate all four new sets before replacing any active frames.
    for name in ORIGINAL_NAMES:
        target = ANIMALS / name
        backup = OUT / 'original-sd' / name
        if not backup.exists():
            assert len(list(target.rglob('*.png'))) == 160
            assert not list(target.rglob('*@2x.png'))
            shutil.copytree(target, backup)
            shutil.copytree(target, ROOT / 'external/uh-gfx/deer/original-sd' / name)
        hashes = {str(p.relative_to(backup)): digest(p) for p in sorted(backup.rglob('*')) if p.is_file()}
        (OUT / (name + '-original-hashes.json')).write_text(json.dumps(hashes, indent=2) + '\n')
        for relative, expected in hashes.items():
            assert digest(ROOT / 'external/uh-gfx/deer/original-sd' / name / relative) == expected
    with zipfile.ZipFile(OUT / 'original-deer-sd.zip', 'w', zipfile.ZIP_DEFLATED) as archive:
        for path in sorted((OUT / 'original-sd').rglob('*')):
            if path.is_file():
                archive.write(path, str(path.relative_to(OUT / 'original-sd')))
    for name in NAMES:
        target = ANIMALS / name
        for path in target.rglob('*.png'):
            path.unlink()
        shutil.copytree(OUT / 'native' / name, target, dirs_exist_ok=True)
    for entry in report['frames']:
        assert digest(ROOT / entry['path']) == entry['sha256']
    (OUT / 'installed-assets.json').write_text(json.dumps(report, indent=2) + '\n')
    print('Installed 928 native HD frames; all 320 SD originals preserved twice and archived')


if __name__ == '__main__':
    main()
