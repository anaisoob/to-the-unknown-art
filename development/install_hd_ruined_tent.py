# SPDX-License-Identifier: GPL-2.0-or-later
"""Preserve the shipped canvas and install four native tent ruin views."""
from pathlib import Path
from shutil import copyfile

from PIL import Image, ImageChops, ImageStat

ROOT = Path('external/uh-gfx/ruined-tent')
TARGET = Path('content/gfx/buildings/sailors/ruined_tent/as_ruined_tent0/idle')


def main():
    frames = []
    for angle in (45, 135, 225, 315):
        original = TARGET / str(angle) / '0.png'
        backup = ROOT / 'original-sd' / str(angle) / '0.png'
        if original.exists() and backup.exists():
            assert original.read_bytes() == backup.read_bytes()
        with Image.open(original if original.exists() else backup) as image:
            assert image.mode == 'RGBA' and image.size == (128, 96 if angle == 45 else 128)
            alpha = image.getchannel('A')
        with Image.open(ROOT / 'raw' / f'{angle}.png') as rendered:
            assert rendered.mode == 'RGBA' and rendered.size == (256, 256)
            # The shipped 45-degree sprite has 32 empty rows removed at the top.
            sprite = rendered.crop((0, 256 - 2 * alpha.height, 256, 256))
        native_alpha = sprite.getchannel('A').resize(alpha.size, Image.Resampling.LANCZOS)
        assert ImageStat.Stat(ImageChops.difference(native_alpha, alpha)).mean[0] < 2.5, angle
        frames.append((original, backup, sprite))

    for original, backup, sprite in frames:
        backup.parent.mkdir(parents=True, exist_ok=True)
        if original.exists() and not backup.exists():
            copyfile(original, backup)
        sprite.save(original.with_name('0@2x.png'))
        original.unlink(missing_ok=True)


if __name__ == '__main__':
    main()
