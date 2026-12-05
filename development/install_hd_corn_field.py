# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate and install the 24 native HD corn field sprites."""
from pathlib import Path
from shutil import copyfile

from PIL import Image, ImageChops, ImageStat

ROOT = Path('external/uh-gfx/corn-field')
TARGET = Path('content/gfx/buildings/citizens/as_cornfield0')
# Each block in the scene contains four stages for one heading.
FIRST_FRAME = {45: 13, 135: 9, 225: 5, 315: 1}
ACTION_STAGES = {'idle': (0,), 'work': (0, 1, 2, 3), 'idle_full': (3,)}


def main():
    frames = []
    for action, stages in ACTION_STAGES.items():
        for angle, first in FIRST_FRAME.items():
            height = 128 if action == 'idle_full' and angle == 45 else 192
            for index, stage in enumerate(stages):
                relative = Path(action) / str(angle) / f'{index}.png'
                original = TARGET / relative
                backup = ROOT / 'original-sd' / relative
                if original.exists() and backup.exists():
                    assert original.read_bytes() == backup.read_bytes(), original
                native = ROOT / 'native' / f'{first + stage:02d}.png'
                with Image.open(native) as image:
                    assert image.mode == 'RGBA' and image.size == (384, 384), native
                    # Preserve the bottom-aligned crop of the 45-degree mature view.
                    sprite = image.crop((0, 384 - 2 * height, 384, 384))
                with Image.open(original if original.exists() else backup) as image:
                    assert image.mode == 'RGBA' and image.size == (192, height), original
                    alpha = sprite.getchannel('A').resize(image.size, Image.Resampling.LANCZOS)
                    difference = ImageChops.difference(alpha, image.getchannel('A'))
                    # The dense, fine leaf geometry in stage three samples differently at 2x.
                    limit = 3.8 if stage == 2 else 1.8
                    assert ImageStat.Stat(difference).mean[0] < limit, original
                frames.append((original, backup, sprite, original.with_name(f'{index}@2x.png')))

    for original, backup, sprite, target in frames:
        backup.parent.mkdir(parents=True, exist_ok=True)
        if original.exists() and not backup.exists():
            copyfile(original, backup)
        sprite.save(target)
        original.unlink(missing_ok=True)


if __name__ == '__main__':
    main()
