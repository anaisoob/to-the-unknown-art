# SPDX-License-Identifier: GPL-2.0-or-later
"""Install the native foundry sprites after validating them against the SD set."""
import argparse
import shutil
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

SOURCE = Path('external/uh-gfx/cannon-foundry/native')
TARGET = Path('content/gfx/buildings/citizens/as_cannonfoundry')
BACKUP = Path('external/uh-gfx/cannon-foundry/original-sd')
HEADINGS = (45, 135, 225, 315)


def source_frame(index):
    # The first render run started on frame 1 but advanced to 3 for image 002.
    # A resumed run duplicated the pose from image 124 in image 125, then
    # matched the source numbering from 126 onward.
    return index + 1 if 2 <= index <= 124 else index


def files():
    for heading in HEADINGS:
        for index in range(1, 141):
            yield Path('work', str(heading), f'{index:03d}.png'), source_frame(index)
        yield Path('idle', str(heading), '001.png'), 1
        yield Path('idle_full', str(heading), '001.png'), 140


def check_frame(original_path, native_path):
    with Image.open(original_path) as original, Image.open(native_path) as native:
        if original.mode != 'RGBA' or original.size != (192, 192):
            raise ValueError(f'Unexpected source dimensions or format: {original_path}')
        if native.mode != 'RGBA' or native.size != (384, 384):
            raise ValueError(f'Unexpected HD dimensions or format: {native_path}')
        downsampled = native.resize(original.size, Image.Resampling.LANCZOS)
        alpha_delta = ImageChops.difference(original.getchannel('A'), downsampled.getchannel('A'))
        error = ImageStat.Stat(alpha_delta).mean[0]
        if error > 3:
            raise ValueError(f'HD silhouette differs by {error:.3f}/255: {original_path}')
        return error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Validate without installing')
    args = parser.parse_args()
    pairs = []
    errors = []
    for relative, frame in files():
        old = TARGET / relative
        backup = BACKUP / relative
        if old.exists() and backup.exists() and old.read_bytes() != backup.read_bytes():
            raise ValueError(f'SD backup differs: {backup}')
        native = SOURCE / 'work' / relative.parent.name / f'{frame:03d}@2x.png'
        errors.append(check_frame(old if old.exists() else backup, native))
        pairs.append((old, backup, native))

    print(f'Validated {len(pairs)} frames. Maximum downsampled alpha MAE: {max(errors):.3f}/255.')
    if args.check:
        return
    for old, backup, native in pairs:
        if not backup.exists():
            backup.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(old, backup)
        installed = old.with_name(old.stem + '@2x.png')
        shutil.copyfile(native, installed)
        old.unlink(missing_ok=True)


if __name__ == '__main__':
    main()
