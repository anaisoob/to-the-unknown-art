# SPDX-License-Identifier: GPL-2.0-or-later
"""Render Janexx's original foundry scene in Blender 2.79b Internal.

Open the original blend next to its textures/ and cache_fluid/ directories.
Run once with --bake-smoke-cache after -- to recover the missing smoke cache.
Then pass the output folder, heading and optional inclusive source-frame range
after --. The installer maps source frames to their original game positions.
"""
import argparse
import math
import sys
from pathlib import Path

import bpy

HEADINGS = (45, 135, 225, 315)
FRAME_COUNT = 140
LOGICAL_SIZE = 192


def bake_smoke_cache(scene):
    domain = scene.objects["Smoke Domain"]
    cache = domain.modifiers["Smoke"].domain_settings.point_cache
    override = bpy.context.copy()
    override.update(object=domain, active_object=domain, point_cache=cache)
    if cache.is_baked:
        bpy.ops.ptcache.free_bake(override)
    cache.use_disk_cache = True
    scene.frame_set(cache.frame_start)
    bpy.ops.ptcache.bake(override, bake=True)
    if not cache.is_baked:
        raise RuntimeError("The foundry smoke cache did not bake")


def smoke_density(frame):
    # Fitted against the original sprite alpha outside the building silhouette.
    # The archived scene has the correct smoke rig but its density is set to 0.
    fade_in = (.1, .1, 1.5, 4.2, 6.6, 8.1, 8.9, 9.4, 9.6, 9.7, 9.8)
    fade_out = (8.6, 5.0, 1.3)
    if 3 <= frame <= 13:
        return fade_in[frame - 3]
    if 14 <= frame <= 42:
        return 9.9
    if 43 <= frame <= 45:
        return fade_out[frame - 43]
    return 0


def main():
    arguments = sys.argv[sys.argv.index("--") + 1:]
    scene = bpy.context.scene
    if arguments == ["--bake-smoke-cache"]:
        bake_smoke_cache(scene)
        return
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("heading", type=int, choices=HEADINGS)
    parser.add_argument("--first", type=int, default=1)
    parser.add_argument("--last", type=int, default=FRAME_COUNT)
    args = parser.parse_args(arguments)
    if not 1 <= args.first <= args.last <= FRAME_COUNT:
        parser.error("Expected a frame range within 1–140")

    rig = scene.objects["Empty"]
    domain = scene.objects["Smoke Domain"]
    volume = domain.data.materials[0].volume
    if max(smoke_density(frame) for frame in range(args.first, args.last + 1)):
        settings = domain.modifiers["Smoke"].domain_settings
        scene.frame_set(27)
        if not any(settings.density_grid):
            raise RuntimeError("Run --bake-smoke-cache before rendering smoke frames")
    rig.rotation_euler.z += math.radians(args.heading - 45)
    scene.render.resolution_x = LOGICAL_SIZE
    scene.render.resolution_y = LOGICAL_SIZE
    scene.render.resolution_percentage = 200

    directory = args.output.absolute() / "work" / str(args.heading)
    directory.mkdir(parents=True, exist_ok=True)
    for frame in range(args.first, args.last + 1):
        scene.frame_set(frame)
        volume.density_scale = smoke_density(frame)
        scene.render.filepath = str(directory / "{:03d}@2x.png".format(frame))
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
