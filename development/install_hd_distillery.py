# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate and install the four idle and twenty work frames."""
from pathlib import Path
from shutil import copyfile

from PIL import Image, ImageChops, ImageStat

ROOT = Path('external/uh-gfx/distillery')
TARGET = Path('content/gfx/buildings/pioneers/distillery/as_distillery0')


def main():
    frames = []
    for action, count in (('idle', 1), ('work', 5)):
        for angle in (45, 135, 225, 315):
            for index in range(count):
                relative = Path(action) / str(angle) / f'{index}.png'
                original = TARGET / relative
                backup = ROOT / 'original-sd' / relative
                native_name = relative.with_name(f'{index}@2x.png')
                native = ROOT / 'native' / native_name
                if original.exists() and backup.exists():
                    assert original.read_bytes() == backup.read_bytes()
                with Image.open(native) as image:
                    assert image.mode == 'RGBA' and image.size == (256, 196), native
                    native_alpha = image.getchannel('A').resize((128, 98), Image.Resampling.LANCZOS)
                with Image.open(original if original.exists() else backup) as image:
                    assert image.mode == 'RGBA' and image.size == (128, 98), original
                    difference = ImageChops.difference(native_alpha, image.getchannel('A'))
                    assert ImageStat.Stat(difference).mean[0] < 4, native
                frames.append((original, backup, native, TARGET / native_name))

    for original, backup, native, target in frames:
        backup.parent.mkdir(parents=True, exist_ok=True)
        if original.exists() and not backup.exists():
            copyfile(original, backup)
        copyfile(native, target)
        original.unlink(missing_ok=True)


if __name__ == '__main__':
    main()
