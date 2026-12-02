# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate and install the 28 native HD potato field sprites."""
from pathlib import Path
from shutil import copyfile

from PIL import Image, ImageChops, ImageStat

ROOT = Path('external/uh-gfx/potato-field')
TARGET = Path('content/gfx/buildings/pioneers/agricultural/as_potatofield0')
ACTIONS = {'idle': 1, 'work': 5, 'idle_full': 1}


def main():
    frames = []
    for action, count in ACTIONS.items():
        for angle in (45, 135, 225, 315):
            height = 128 if action == 'idle_full' and angle == 45 else 192
            for index in range(count):
                relative = Path(action) / str(angle) / f'{index}.png'
                original = TARGET / relative
                backup = ROOT / 'original-sd' / relative
                if original.exists() and backup.exists():
                    assert original.read_bytes() == backup.read_bytes(), original
                native = ROOT / 'native' / f'{angle}-{action}-{index}.png'
                with Image.open(native) as image:
                    assert image.mode == 'RGBA' and image.size == (384, 384), native
                    # Preserve the bottom-aligned crop and logical anchor of the 45-degree mature view.
                    sprite = image.crop((0, 384 - 2 * height, 384, 384))
                with Image.open(original if original.exists() else backup) as image:
                    assert image.mode == 'RGBA' and image.size == (192, height), original
                    alpha = sprite.getchannel('A').resize(image.size, Image.Resampling.LANCZOS)
                    difference = ImageChops.difference(alpha, image.getchannel('A'))
                    assert ImageStat.Stat(difference).mean[0] < 1, native
                frames.append((original, backup, sprite, original.with_name(f'{index}@2x.png')))

    for original, backup, sprite, target in frames:
        backup.parent.mkdir(parents=True, exist_ok=True)
        if original.exists() and not backup.exists():
            copyfile(original, backup)
        sprite.save(target)
        original.unlink(missing_ok=True)


if __name__ == '__main__':
    main()
