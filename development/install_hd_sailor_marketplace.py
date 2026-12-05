# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate/install 104 native sailors Main Square frames, retaining SD backups."""
import hashlib
import json
from pathlib import Path

from PIL import Image

ROOT = Path('external/uh-gfx/pioneer-static')
SOURCE = ROOT / 'mainsquare-sailors-native/as_mainsquare0'
TARGET = Path('content/gfx/buildings/sailors/mainsquare/as_mainsquare0')
BACKUP = ROOT / 'original-sd/as_mainsquare0'


def main():
    frames = []
    for angle in (45, 135, 225, 315):
        assert len(list((SOURCE / 'work' / str(angle)).glob('*.png'))) == 26
        assert len({p.read_bytes() for p in (SOURCE / 'work' / str(angle)).glob('*.png')}) >= 24
        for index in range(26):
            relative = Path('work') / str(angle) / f'{index:03d}.png'
            native_relative = relative.with_name(f'{index:03d}@2x.png')
            native = SOURCE / native_relative
            old, backup = TARGET / relative, BACKUP / relative
            assert old.exists() or backup.exists()
            if old.exists():
                assert old.read_bytes() == backup.read_bytes()
            with Image.open(backup) as image:
                assert image.mode == 'RGBA' and image.size == (384, 224)
            with Image.open(native) as image:
                assert image.mode == 'RGBA' and image.size == (768, 448)
                bounds = image.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
                assert bounds and 0 < bounds[0] < bounds[2] < 768 and 0 < bounds[1] < bounds[3] < 448
            frames.append({'path': str(native_relative), 'sha256': hashlib.sha256(native.read_bytes()).hexdigest(),
                           'original_sha256': hashlib.sha256(backup.read_bytes()).hexdigest(), 'bounds': bounds})
    for frame in frames:
        relative = Path(frame['path'])
        (TARGET / relative).write_bytes((SOURCE / relative).read_bytes())
        (TARGET / relative.with_name(relative.name.replace('@2x', ''))).unlink(missing_ok=True)
    report = {'action_set': 'as_mainsquare0', 'native_pixels': [768, 448],
              'logical_pixels': [384, 224], 'frames': frames,
              'loop': 'Original master_loop.blend: raw15..29 / raw0..14, gamma cross11..14',
              'projection_offset_native_y': 13, 'ground_map': 'Original Kaschte dirt_texture2.png'}
    (SOURCE / 'manifest.json').write_text(json.dumps(report, indent=2) + '\n')
    Path('dist/hd-buildings/screenshots/hd-mainsquare-sailors/installed-assets.json').write_text(json.dumps(report, indent=2) + '\n')
    print('PASS: 104 native sailors Main Square frames installed')


if __name__ == '__main__':
    main()
