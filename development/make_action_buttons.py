#!/usr/bin/env python3
"""Generate small action buttons for the existing 34 x 40 GUI hitboxes.

Both palettes use the same clean strokes and rounded outline. Supersampling
keeps the compact check, close, bin and reset glyphs legible.
"""

import math
from pathlib import Path

from PIL import Image, ImageDraw

SCALE = 4
SIZE = (34, 40)
PALETTES = {
    'light': {
        'normal': ((238, 233, 221), (178, 151, 105), (92, 74, 45)),
        'hover': ((233, 218, 180), (198, 160, 92), (68, 42, 2)),
        'pressed': ((218, 200, 157), (164, 130, 65), (68, 42, 2)),
        'disabled': ((231, 226, 215), (199, 189, 168), (167, 158, 140)),
    },
    'dark': {
        'normal': ((28, 36, 41), (102, 96, 76), (224, 213, 189)),
        'hover': ((66, 56, 37), (198, 160, 92), (248, 235, 209)),
        'pressed': ((89, 72, 42), (198, 160, 92), (248, 235, 209)),
        'disabled': ((25, 32, 36), (59, 64, 61), (94, 101, 99)),
    },
}


def button(kind, colors, pressed=False):
    body, edge, ink = colors
    image = Image.new('RGBA', (SIZE[0] * SCALE, SIZE[1] * SCALE))
    draw = ImageDraw.Draw(image)

    def box(points):
        return tuple(round(value * SCALE) for value in points)

    draw.rounded_rectangle(box((1, 4, 32, 35)), radius=6 * SCALE,
                           fill=body, outline=edge, width=SCALE)
    offset = 1 if pressed else 0

    def line(points, width=2):
        coords = [(round(x * SCALE), round((y + offset) * SCALE)) for x, y in points]
        draw.line(coords, fill=ink, width=round(width * SCALE), joint='curve')
        for x, y in (coords[0], coords[-1]):
            r = width * SCALE / 2
            draw.ellipse((round(x-r), round(y-r), round(x+r), round(y+r)), fill=ink)

    if kind == 'ok':
        line(((9, 20), (14, 25), (25, 14)), 2.2)
    elif kind == 'close':
        line(((11, 14), (23, 26)))
        line(((23, 14), (11, 26)))
    elif kind == 'delete':
        line(((10, 15), (24, 15)), 1.8)
        line(((14, 12), (20, 12)), 1.8)
        line(((12, 18), (13, 27), (21, 27), (22, 18)), 1.7)
        line(((16, 18), (16, 24)), 1.3)
        line(((19, 18), (19, 24)), 1.3)
    elif kind == 'reset':
        arc = [(17 + 8 * math.cos(a), 20 + 8 * math.sin(a))
               for a in [math.radians(-55 + i * 300 / 30) for i in range(31)]]
        line(arc, 1.8)
        line(((11, 12), (13, 17), (8, 16)), 1.8)
    return image.resize(SIZE, Image.Resampling.LANCZOS)


def main():
    directory = Path(__file__).resolve().parents[1] / 'content/gui/images/buttons/actions'
    for theme, palette in PALETTES.items():
        target = directory / theme
        target.mkdir(parents=True, exist_ok=True)
        for kind in ('ok', 'close', 'delete', 'reset'):
            for state, suffix in (('normal', ''), ('hover', '_h'), ('pressed', '_d'), ('disabled', '_bw')):
                button(kind, palette[state], state == 'pressed').save(target / (kind + suffix + '.png'))


if __name__ == '__main__':
    main()
