# SPDX-License-Identifier: GPL-2.0-or-later
"""Verify and install the four native HD Settlers warehouse views."""
from pathlib import Path
from shutil import copyfile

from PIL import Image, ImageChops, ImageStat

ROOT = Path('external/uh-gfx/warehouse-settlers')
TARGET = Path('content/gfx/buildings/settlers/warehouse/as_warehouse_settler0/idle')


def main():
    frames = []
    for angle in (45, 135, 225, 315):
        relative = Path(str(angle)) / '000.png'
        original = TARGET / relative
        backup = ROOT / 'original-sd' / relative
        if original.exists() and backup.exists():
            assert original.read_bytes() == backup.read_bytes(), original
        native = ROOT / 'native' / f'{angle}.png'
        with Image.open(native) as image, Image.open(original if original.exists() else backup) as sd:
            assert image.mode == 'RGBA' and image.size == (384, 384), native
            assert sd.mode == 'RGBA' and sd.size == (192, 192), original
            alpha = image.getchannel('A').resize(sd.size, Image.Resampling.LANCZOS)
            difference = ImageChops.difference(alpha, sd.getchannel('A'))
            assert ImageStat.Stat(difference).mean[0] < 1.5, original
        frames.append((original, backup, native))

    for original, backup, native in frames:
        backup.parent.mkdir(parents=True, exist_ok=True)
        if original.exists() and not backup.exists():
            copyfile(original, backup)
        copyfile(native, original.with_name('000@2x.png'))
        original.unlink(missing_ok=True)


if __name__ == '__main__':
    main()
