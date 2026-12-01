# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate and install the native HD vineyard frames."""
from pathlib import Path
from shutil import copyfile

from PIL import Image, ImageChops, ImageStat

ROOT = Path('external/uh-gfx/vineyard')
TARGET = Path('content/gfx/buildings/citizens/as_vineyard0')
ACTIONS = {'idle': (1,), 'idle_full': (4,), 'work': (1, 2, 3, 4)}


def main():
    frames = []
    for action, stages in ACTIONS.items():
        for angle in (45, 135, 225, 315):
            for index, stage in enumerate(stages):
                relative = Path(action) / str(angle) / f'{index:03d}.png'
                original = TARGET / relative
                backup = ROOT / 'original-sd' / relative
                if original.exists() and backup.exists():
                    assert original.read_bytes() == backup.read_bytes(), original
                native = ROOT / 'native' / f'{angle}-{stage}.png'
                with Image.open(native) as image:
                    assert image.mode == 'RGBA' and image.size == (384, 384), native
                    alpha = image.getchannel('A').resize((192, 192), Image.Resampling.LANCZOS)
                with Image.open(original if original.exists() else backup) as image:
                    assert image.mode == 'RGBA' and image.size == (192, 192), original
                    difference = ImageChops.difference(alpha, image.getchannel('A'))
                    assert ImageStat.Stat(difference).mean[0] < 3, native
                frames.append((original, backup, native, original.with_name(f'{index:03d}@2x.png')))

    for original, backup, native, target in frames:
        backup.parent.mkdir(parents=True, exist_ok=True)
        if original.exists() and not backup.exists():
            copyfile(original, backup)
        copyfile(native, target)
        original.unlink(missing_ok=True)


if __name__ == '__main__':
    main()
