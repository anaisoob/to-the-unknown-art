# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate and install the idle, full and work frames for the salt ponds."""
from pathlib import Path
from shutil import copyfile

from PIL import Image, ImageChops, ImageStat

ROOT = Path('external/uh-gfx/salt-ponds')
TARGET = Path('content/gfx/buildings/settlers/salt_ponds/as_saltponds0')


def main():
    frames = []
    for action, layers in (('idle', (1,)), ('idle_full', (3,)), ('work', (10, 11, 12, 13, 14, 3))):
        for angle in (45, 135, 225, 315):
            for index, layer in enumerate(layers):
                relative = Path(action) / str(angle) / f'{index}.png'
                original = TARGET / relative
                backup = ROOT / 'original-sd' / relative
                native_name = relative.with_name(f'{index}@2x.png')
                native = ROOT / 'native' / f'{angle}-{layer}.png'
                if original.exists() and backup.exists():
                    assert original.read_bytes() == backup.read_bytes()
                height = 128 if angle == 45 and action != 'work' else 192
                with Image.open(native) as image:
                    assert image.mode == 'RGBA' and image.size == (384, 384), native
                    # Preserve the shipped 45-degree idle views' top crop and anchor.
                    sprite = image.crop((0, 384 - 2 * height, 384, 384))
                native_alpha = sprite.getchannel('A').resize((192, height), Image.Resampling.LANCZOS)
                with Image.open(original if original.exists() else backup) as image:
                    assert image.mode == 'RGBA' and image.size == (192, height), original
                    difference = ImageChops.difference(native_alpha, image.getchannel('A'))
                    assert ImageStat.Stat(difference).mean[0] < 2.5, native
                frames.append((original, backup, sprite, TARGET / native_name))

    for original, backup, sprite, target in frames:
        backup.parent.mkdir(parents=True, exist_ok=True)
        if original.exists() and not backup.exists():
            copyfile(original, backup)
        sprite.save(target)
        original.unlink(missing_ok=True)


if __name__ == '__main__':
    main()
