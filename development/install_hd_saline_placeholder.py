# SPDX-License-Identifier: GPL-2.0-or-later
"""Install the existing saline placeholder's native grayscale renders."""
import hashlib
from pathlib import Path
from shutil import copyfile

from PIL import Image, ImageChops, ImageStat

ROOT = Path('external/uh-gfx/saline-placeholder')
SOURCE = ROOT.parent / 'pioneer-static'
TARGET = Path('content/gfx/buildings/placeholder/as_2x2/idle')


def require_blob(path, expected):
    data = path.read_bytes()
    header = f'blob {len(data)}\0'.encode()
    assert hashlib.sha1(header + data).hexdigest() == expected, path


def main():
    require_blob(SOURCE / 'farm-dauerflucher.blend', '75ab1febcab7530f8f423f17780ae3d708504624')
    require_blob(SOURCE / 'grass_4.png', '2a638344f1e050fe0d29f5a7da2416f02ea1ff93')
    frames = []
    for angle in (45, 135, 225, 315):
        relative = Path(str(angle)) / '0.png'
        original = TARGET / relative
        backup = ROOT / 'original-sd' / relative
        if original.exists() and backup.exists():
            assert original.read_bytes() == backup.read_bytes(), original
        height = 96 if angle == 45 else 128
        with Image.open(ROOT / 'native' / f'{angle}.png') as image:
            assert image.mode == 'RGBA' and image.size == (256, 256)
            # The old placeholder desaturated the meadow. Keep its bottom-aligned crop.
            sprite = image.crop((0, 256 - 2 * height, 256, 256)).convert('LA').convert('RGBA')
        with Image.open(original if original.exists() else backup) as reference:
            assert reference.mode == 'LA' and reference.size == (128, height)
            alpha = sprite.getchannel('A').resize(reference.size, Image.Resampling.LANCZOS)
            difference = ImageChops.difference(alpha, reference.getchannel('A'))
            assert ImageStat.Stat(difference).mean[0] < 8, original
        frames.append((original, backup, sprite))

    for original, backup, sprite in frames:
        backup.parent.mkdir(parents=True, exist_ok=True)
        if original.exists() and not backup.exists():
            copyfile(original, backup)
        sprite.save(original.with_name('0@2x.png'))
        original.unlink(missing_ok=True)


if __name__ == '__main__':
    main()
