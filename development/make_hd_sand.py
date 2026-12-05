#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Generate native double-resolution sand for the game terrain."""

import argparse
from math import floor
from pathlib import Path
from random import Random

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "external/uh-gfx/beach-sand/native"
HABITAT = ROOT / "content/gfx/base/moderate/ts_habitat0/straight/45/0@2x.png"
SIZE = 128
CELL = 64
BASE_COLOR = (194, 181, 144)
# Inverse world-tile basis, matching the habitat terrain and map cameras.
AXES = {
    45: (.5, -1, .5, 1),
    135: (-.5, -1, .5, -1),
    225: (-.5, 1, -.5, -1),
    315: (.5, 1, -.5, 1),
}


def fade(x):
    return x * x * (3 - 2 * x)


class Noise:
    """Small periodic noise grid with continuous interpolation on each axis."""

    def __init__(self, rng, width, height):
        self.width = width
        self.height = height
        self.values = [[rng.uniform(-1, 1) for _ in range(width)] for _ in range(height)]

    def sample(self, u, v):
        x, y = u * self.width, v * self.height
        ix, iy = floor(x), floor(y)
        rx, ry = fade(x - ix), fade(y - iy)
        top = self.values[iy % self.height]
        bottom = self.values[(iy + 1) % self.height]
        left, right = ix % self.width, (ix + 1) % self.width
        a = top[left] + (top[right] - top[left]) * rx
        b = bottom[left] + (bottom[right] - bottom[left]) * rx
        return a + (b - a) * ry


def sand_material():
    rng = Random(78311)
    ripple = Noise(rng, 4, 8)
    patches = Noise(rng, 15, 11)
    fine_grains = Noise(rng, 53, 49)
    flecks = Noise(rng, 79, 83)

    def sample(u, v):
        # Wrap on whole world tiles, including grain detail along both seams.
        u %= 1
        v %= 1
        light = (4.8 * ripple.sample(u, v)
                 + 5.2 * patches.sample(u, v)
                 + 5.7 * fine_grains.sample(u, v))
        stone = flecks.sample(u, v)
        if stone > .68:
            light -= 14 * (stone - .68)
        return tuple(round(base + light * tone) for base, tone in zip(BASE_COLOR, (1, .95, .88)))

    return sample


def projected_color(sample, rotation, x, y):
    ax, ay, bx, by = AXES[rotation]
    x, y = x + .5 - CELL, y + .5 - 94
    u, v = (ax * x + ay * y) / CELL, (bx * x + by * y) / CELL
    return sample(u, v)


def tile_mask():
    # The full ground diamond is shared with the cropped HD habitat tiles.
    with Image.open(HABITAT) as source:
        coverage = source.getchannel("A")
    alpha = Image.new("L", (SIZE, SIZE))
    alpha.paste(coverage, (0, SIZE - coverage.height))
    return alpha


def render(rotation, sample, alpha):
    rgb = Image.new("RGB", (SIZE, SIZE))
    rgb.putdata([projected_color(sample, rotation, x, y) for y in range(SIZE) for x in range(SIZE)])
    image = rgb.convert("RGBA")
    image.putalpha(alpha)
    return image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUT)
    options = parser.parse_args()
    material = sand_material()
    coverage = tile_mask()
    for rotation in AXES:
        path = options.out / "straight" / str(rotation) / "0@2x.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        frame = render(rotation, material, coverage)
        frame.save(path, optimize=True)
        if rotation == 45:
            # FIFE cursors use the bitmap's dimensions directly.
            frame.resize((CELL, CELL), Image.Resampling.BOX).save(options.out / "cursor_sand.png", optimize=True)


if __name__ == "__main__":
    main()
