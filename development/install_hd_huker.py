# SPDX-License-Identifier: GPL-2.0-or-later
"""Install approved native-HD Huker F, preserving the old SD set for later reuse.

Run: uv run --no-project --with numpy --with pillow python -m development.install_hd_huker
"""
import hashlib
import json
import shutil
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

from development.make_sink_frames import DURATION_MS, sink_frames

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'dist/hd-buildings/screenshots/huker-installed'
SOURCE = OUT / 'rendered'
TARGET = ROOT / 'content/gfx/units/ships/merchants/as_huker0'
ARCHIVE = ROOT / 'dist/hd-buildings/screenshots/huker-original-sd'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    for rotation in range(0, 360, 45):
        for action in ('idle', 'color_idle'):
            with Image.open(SOURCE / action / str(rotation) / '0@2x.png') as image:
                assert image.mode == 'RGBA' and image.size == (384, 384)
                assert image.getchannel('A').getbbox(), (action, rotation)
    originals = ARCHIVE / 'as_huker0'
    if not originals.exists():
        assert all('@2x' not in path.name for path in TARGET.rglob('*.png'))
        shutil.copytree(TARGET, originals)
        old_hashes = {str(p.relative_to(originals)): digest(p) for p in sorted(originals.rglob('*.png'))}
        assert len(old_hashes) == 544
        (ARCHIVE / 'original-hashes.json').write_text(json.dumps(old_hashes, indent=2) + '\n')
        preserved = ROOT / 'external/uh-gfx/huker/original-sd/as_huker0'
        shutil.copytree(originals, preserved, dirs_exist_ok=True)
        for relative, expected in old_hashes.items():
            assert digest(preserved / relative) == expected
        with zipfile.ZipFile(ARCHIVE / 'original-huker-sd.zip', 'w', zipfile.ZIP_DEFLATED) as archive:
            for path in sorted(originals.rglob('*')):
                if path.is_file():
                    archive.write(path, str(path.relative_to(ARCHIVE)))
    staged = OUT / 'staged/as_huker0'
    staged.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(5)
    report = {'action_set': 'as_huker0', 'approved_variant': 'F', 'native_pixels': [384, 384],
              'logical_pixels': [192, 192], 'old_sd_preserved': str(originals.relative_to(ROOT)),
              'savegame_id_preserved': True, 'frames': []}
    for rotation in range(0, 360, 45):
        base = Image.open(SOURCE / 'idle' / str(rotation) / '0@2x.png').convert('RGBA')
        overlay = Image.open(SOURCE / 'color_idle' / str(rotation) / '0@2x.png').convert('RGBA')
        mask = Image.new('RGBA', overlay.size, (255, 0, 255, 0))
        mask.putalpha(overlay.getchannel('A'))
        for action in ('idle', 'move', 'color_idle', 'color_move', 'attack_left', 'attack_right'):
            folder = staged / action / str(rotation)
            folder.mkdir(parents=True, exist_ok=True)
            frames = [mask] if action.startswith('color') else [base]
            if action.startswith('attack'):
                frames *= 2  # unarmed trader; keep historical action compatibility
            for index, frame in enumerate(frames):
                frame.save(folder / f'{index}@2x.png', optimize=True)
        folder = staged / 'sink' / str(rotation)
        folder.mkdir(parents=True, exist_ok=True)
        for index, frame in enumerate(sink_frames(base, rng)):
            frame.save(folder / f'{index:02d}@2x.png', optimize=True)
    timing = staged / 'sink' / f'tm_{DURATION_MS}'
    timing.mkdir(parents=True, exist_ok=True)
    (timing / '.keepme').touch()
    frames = sorted(staged.rglob('*.png'))
    assert len(frames) == 544
    for path in frames:
        with Image.open(path) as image:
            assert image.size == (384, 384)
            bounds = image.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
            if '/sink/' not in str(path):
                assert bounds and min(bounds[:2]) > 0 and max(bounds[2:]) < 384, path
            if '/sink/' in str(path) and int(path.stem.split('@')[0]) >= 47:
                assert image.getchannel('A').getbbox() is None
            report['frames'].append({'path': str((TARGET / path.relative_to(staged)).relative_to(ROOT)),
                                    'bounds': bounds, 'sha256': digest(path)})
    # Everything is generated/validated before touching active files. Backups stay outside content.
    for path in TARGET.rglob('*.png'):
        path.unlink()
    shutil.copytree(staged, TARGET, dirs_exist_ok=True)
    for entry in report['frames']:
        assert digest(ROOT / entry['path']) == entry['sha256']
    (OUT / 'assets.json').write_text(json.dumps(report, indent=2) + '\n')
    print('Installed 544 native HD frames, preserving all 544 original SD frames')


if __name__ == '__main__':
    main()
