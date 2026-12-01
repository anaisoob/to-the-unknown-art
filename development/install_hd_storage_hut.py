# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate and install the four native Pioneer storage hut views."""
from pathlib import Path
from shutil import copyfile

from PIL import Image, ImageChops, ImageStat

ROOT = Path('external/uh-gfx/storage-hut')
TARGET = Path('content/gfx/buildings/pioneers/storagetent/as_storagetent1')


def main():
    frames = [Path('idle') / str(angle) / '0.png' for angle in (45, 135, 225, 315)]
    for frame in frames:
        native = ROOT / 'native' / frame.with_name('0@2x.png')
        original = TARGET / frame
        backup = ROOT / 'original-sd' / frame
        with Image.open(native) as image:
            assert image.mode == 'RGBA' and image.size == (256, 256)
            native_alpha = image.getchannel('A').resize((128, 128), Image.Resampling.LANCZOS)
        with Image.open(original if original.exists() else backup) as image:
            assert image.mode == 'RGBA' and image.size == (128, 128)
            # The original ground shadow already touches the bottom in two views.
            difference = ImageChops.difference(native_alpha, image.getchannel('A'))
            assert ImageStat.Stat(difference).mean[0] < 1, frame
        if original.exists() and backup.exists():
            assert original.read_bytes() == backup.read_bytes()

    for frame in frames:
        original = TARGET / frame
        backup = ROOT / 'original-sd' / frame
        backup.parent.mkdir(parents=True, exist_ok=True)
        if original.exists() and not backup.exists():
            copyfile(original, backup)
        native = frame.with_name('0@2x.png')
        copyfile(ROOT / 'native' / native, TARGET / native)
        original.unlink(missing_ok=True)


if __name__ == '__main__':
    main()
