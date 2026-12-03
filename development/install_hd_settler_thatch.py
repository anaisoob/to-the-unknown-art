# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate and install the four native HD thatched settler house views."""
from pathlib import Path
from shutil import copyfile

from PIL import Image

ASSETS = Path('external/uh-gfx/settler-thatch')
TARGET = Path('content/gfx/buildings/settlers/residential/as_house0')


def main():
    files = []
    for angle in (45, 135, 225, 315):
        native = ASSETS / 'native' / f'{angle}.png'
        relative = Path('idle', str(angle), '0.png')
        old = TARGET / relative
        backup = ASSETS / 'original-sd' / relative
        if old.exists() and backup.exists() and old.read_bytes() != backup.read_bytes():
            raise ValueError(f'Existing backup differs from {old}')
        with Image.open(old if old.exists() else backup) as original:
            if original.mode != 'RGBA' or original.size != (128, 128):
                raise ValueError(f'Unexpected dimensions or format: {old}')
        with Image.open(native) as image:
            if image.mode != 'RGBA' or image.size != (256, 256):
                raise ValueError(f'Unexpected dimensions or format: {native}')
            bounds = image.getchannel('A').point(lambda alpha: 255 if alpha > 127 else 0).getbbox()
            if not bounds or min(bounds[:2]) <= 0 or max(bounds[2:]) >= 256:
                raise ValueError(f'Clipped or empty silhouette: {native}')
        files.append((native, old, backup))

    for native, old, backup in files:
        if not backup.exists():
            backup.parent.mkdir(parents=True, exist_ok=True)
            copyfile(old, backup)
        copyfile(native, old.with_name('0@2x.png'))
        old.unlink(missing_ok=True)
    print('Installed four native HD views and retained the SD backups.')


if __name__ == '__main__':
    main()
