#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Generate native double-resolution sand for the game terrain."""

import argparse
import math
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
    soft = Noise(rng, 5, 6)
    elongated = Noise(rng, 13, 30)
    medium = Noise(rng, 24, 21)
    fine = Noise(rng, 67, 63)
    flecks = Noise(rng, 87, 83)

    def sample(u, v):
        u %= 1
        v %= 1
        warp = .06 * soft.sample(u, v)
        wave = (10.4 * elongated.sample(u + .13 * math.sin(math.tau * v), v + warp)
                + 7.9 * medium.sample(u, v)
                + 8.6 * fine.sample(u, v) + 3.8 * soft.sample(u, v))
        wave -= 16 * max(0, flecks.sample(u, v) - .55)
        return tuple(round(base + wave * tone) for base, tone in zip(BASE_COLOR, (1, .94, .77)))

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


def shared_beach():
    """Sand aligned in camera space for every dry ground and surf sprite."""
    # The surf views encode shoreline orientation, and can be shared across
    # camera rotations. Keep this sand phase the same in all three terrain sets.
    return render(45, sand_material(), tile_mask())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUT)
    options = parser.parse_args()
    frame = shared_beach()
    for rotation in AXES:
        path = options.out / "straight" / str(rotation) / "0@2x.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        frame.save(path, optimize=True)
        if rotation == 45:
            # FIFE cursors use the bitmap's dimensions directly.
            frame.resize((CELL, CELL), Image.Resampling.BOX).save(options.out / "cursor_sand.png", optimize=True)


if __name__ == "__main__":
    main()
