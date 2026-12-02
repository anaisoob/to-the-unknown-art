# SPDX-License-Identifier: GPL-2.0-or-later
"""Verify and install the four native HD stone pit views."""
from pathlib import Path
from shutil import copyfile

from PIL import Image

ROOT = Path('external/uh-gfx/stone-pit')
TARGET = Path('content/gfx/buildings/citizens/as_stone_pit0/idle')


def main():
    frames = []
    for angle in (45, 135, 225, 315):
        relative = Path(str(angle)) / '0.png'
        original = TARGET / relative
        backup = ROOT / 'original-sd' / relative
        native = ROOT / 'native-final' / f'{angle}.png'
        if original.exists() and backup.exists():
            assert original.read_bytes() == backup.read_bytes(), original
        with Image.open(native) as image, Image.open(original if original.exists() else backup) as sd:
            assert image.mode == 'RGBA' and image.size == (384, 256), native
            assert sd.size == (192, 128), original
            bounds = image.getchannel('A').getbbox()
            assert bounds and 0 < bounds[0] < bounds[2] < 384, (native, bounds)
            assert 0 < bounds[1] < bounds[3] < 256, (native, bounds)
        frames.append((original, backup, native))

    for original, backup, native in frames:
        backup.parent.mkdir(parents=True, exist_ok=True)
        if original.exists() and not backup.exists():
            copyfile(original, backup)
        copyfile(native, original.with_name('0@2x.png'))
        original.unlink(missing_ok=True)


if __name__ == '__main__':
    main()
