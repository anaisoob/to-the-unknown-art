# SPDX-License-Identifier: GPL-2.0-or-later
"""Render the approved sandstone residence for the as_stonehouse3 action set."""

import argparse
import sys
from math import cos, radians, sin, sqrt
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1] / "external/uh-gfx/citizen-house3-review"
HEADINGS = (45, 135, 225, 315)


def render(out):
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / "stonehouse3-sandstone.blend"), load_ui=False)
    scene = bpy.context.scene
    camera = scene.camera
    out.mkdir(parents=True, exist_ok=True)
    for index, heading in enumerate(HEADINGS):
        a = radians(-45 - 90 * index)
        camera.location = (8 * cos(a), 8 * sin(a), 8 / sqrt(3))
        camera.rotation_euler = (-camera.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str((out / f"{heading}.png").resolve())
        bpy.ops.render.render(write_still=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "native")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    render(args.out)


if __name__ == "__main__":
    main()
