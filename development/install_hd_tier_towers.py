# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate and install the settlers' and citizens' defense towers.

Rendered by render_hd_medieval_tower.py and render_hd_castle_tower.py.
"""
import hashlib
import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'external/uh-gfx/stone-tower-candidates'
TARGET = ROOT / 'content/gfx/buildings'
def without_text(png):
    """The PNG without its text chunks (Blender writes the .blend's full path there)."""
    out, i = [png[:8]], 8
    while i < len(png):
        size = int.from_bytes(png[i:i + 4], 'big')
        if png[i + 4:i + 8] not in (b'tEXt', b'iTXt', b'zTXt'):
            out.append(png[i:i + 12 + size])
        i += 12 + size
    return b''.join(out)


SPECS = (('medieval-tower', 'settlers/tower_medieval/as_medievaltower0'),
         ('medieval-castle-tower', 'citizens/tower_castle/as_castletower0'))


def main():
    for folder, action_set in SPECS:
        native = SOURCE / folder / 'native'
        manifest = json.loads((native / 'manifest.json').read_text())
        for path, digest in manifest['sources'].items():
            assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == digest, path
        assert set(manifest['frames']) == {'45', '135', '225', '315'}
        for rotation, digest in manifest['frames'].items():
            raw = (native / (rotation + '@2x.png')).read_bytes()
            assert hashlib.sha256(raw).hexdigest() == digest
            assert raw[24] == 8  # bits per channel
            with Image.open(native / (rotation + '@2x.png')) as image:
                assert image.mode == 'RGBA' and image.size == (640, 896)
                bounds = image.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
                assert bounds[0] > 3 and bounds[1] > 3 and bounds[2] < 637 and bounds[3] < 893
            target = TARGET / action_set / 'idle' / rotation / '0@2x.png'
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(without_text(raw))
        print('PASS:', action_set, 'installed')


if __name__ == '__main__':
    main()
