# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate and install the citizens' chapel rendered by render_hd_border_chapel.py."""
import hashlib
import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
NATIVE = ROOT / 'external/uh-gfx/higher-tier-churches/border-town-chapel/native'
TARGET = ROOT / 'content/gfx/buildings/citizens/chapel/as_chapel_bordertown0/idle'


def main():
    manifest = json.loads((NATIVE / 'manifest.json').read_text())
    for path, digest in manifest['sources'].items():
        assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == digest, path
    assert set(manifest['frames']) == {'45', '135', '225', '315'}
    for rotation, digest in manifest['frames'].items():
        raw = (NATIVE / (rotation + '@2x.png')).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == digest
        assert raw[24] == 8  # bits per channel
        with Image.open(NATIVE / (rotation + '@2x.png')) as image:
            assert image.mode == 'RGBA' and image.size == (512, 640)
            bounds = image.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
            assert bounds[0] > 8 and bounds[1] > 8 and bounds[2] < 504 and bounds[3] < 632
        target = TARGET / rotation / '0@2x.png'
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
    print('PASS: variant', manifest['variant'], 'installed')


if __name__ == '__main__':
    main()
