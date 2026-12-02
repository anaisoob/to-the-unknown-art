# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate and install the original ground-level signal fire's HD loop."""
import hashlib
from pathlib import Path
from shutil import copyfile

from PIL import Image, ImageChops, ImageStat

ROOT = Path('external/uh-gfx/signalfire-ground')
TARGET = Path('content/gfx/buildings/sailors/signalfire/as_signalfire0/idle')
SOURCE_FRAMES = (45, 51, 57, 63, 69, 75, 69, 63, 57, 51)


def require_blob(path, expected):
    data = path.read_bytes()
    header = f'blob {len(data)}\0'.encode()
    assert hashlib.sha1(header + data).hexdigest() == expected, path


def main():
    require_blob(ROOT / 'signalfire-II-BLENDER_v248.blend', 'd61043b7254ddcb730d686b4d80ce0fe69e55ba2')
    resources = ROOT.parent / 'signalfire/resources'
    require_blob(resources / 'planks_a.png', '56709e3ce7725924d7a1abc4bea0d5dfb7e2e7c2')
    require_blob(resources / 'stones.png', '765454198fbf1bb562f75d3859c6c4afa67104d0')
    require_blob(resources / 'stones_bump.png', 'd75c5c57e4d8a7594aceadd0eb23e3638786dff1')

    frames = []
    originals = {}
    for angle in (45, 135, 225, 315):
        for index, frame in enumerate(SOURCE_FRAMES):
            relative = Path(str(angle)) / f'{index}.png'
            original = TARGET / relative
            backup = ROOT / 'original-sd' / relative
            sd = original if original.exists() else backup
            if original.exists() and backup.exists():
                assert original.read_bytes() == backup.read_bytes(), original
            native = ROOT / 'native' / f'{frame:04d}.png'
            with Image.open(native) as image, Image.open(sd) as reference:
                assert image.mode == 'RGBA' and image.size == (128, 256), native
                assert reference.mode == 'RGBA' and reference.size == (64, 128), sd
                pixels = reference.tobytes()
                assert originals.setdefault(frame, pixels) == pixels, original
                alpha = image.getchannel('A').resize(reference.size, Image.Resampling.LANCZOS)
                difference = ImageChops.difference(alpha, reference.getchannel('A'))
                assert ImageStat.Stat(difference).mean[0] < 1.1, original
            frames.append((original, backup, native, original.with_name(f'{index}@2x.png')))

    for original, backup, native, target in frames:
        backup.parent.mkdir(parents=True, exist_ok=True)
        if original.exists() and not backup.exists():
            copyfile(original, backup)
        # Blender 2.49b already writes the legacy premultiplied PNG colours.
        copyfile(native, target)
        original.unlink(missing_ok=True)


if __name__ == '__main__':
    main()
