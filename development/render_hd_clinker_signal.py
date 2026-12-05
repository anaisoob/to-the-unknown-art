# SPDX-License-Identifier: GPL-2.0-or-later
"""Restore the original clinker signal fire with Blender 2.79 Internal."""

import argparse
import hashlib
import math
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "external/uh-gfx"
OUTPUT = ASSETS / "clinker-signal-review"
HEADINGS = (45, 135, 225, 315)


def relink_materials():
    plank = ROOT / "external/polyhaven/weathered_planks/weathered_planks_diff_2k.png"
    clay = bpy.data.materials["white clay"].texture_slots[0]
    clay.texture.image = bpy.data.images.load(str(plank), check_existing=True)
    # Keep the light infill of the original while retaining the worn grain.
    clay.diffuse_color_factor = .27
    clay.normal_factor = .35
    for image in bpy.data.images:
        if image.source != "FILE" or image.packed_file:
            continue
        file = Path(image.filepath).name
        if file in ("stones.png", "stones_bump.png", "planks_a.png", "dirt_texture1.png", "dirt_texture3.png"):
            file = "dirt_texture1.png" if file.startswith("dirt_texture") else file
            image.filepath = str(ASSETS / "signalfire/resources" / file)
            image.reload()
            image.pack()
    clay.texture.image.pack()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUTPUT)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    scene = bpy.context.scene
    blend = Path(bpy.data.filepath).read_bytes()
    assert hashlib.sha1(b"blob " + str(len(blend)).encode() + b"\0" + blend).hexdigest() == "f28901f25149ef50a6731e4df6fb1ab78c0cfa48"
    relink_materials()
    for name in ("Sphere", "Sphere.001"):
        emitter = scene.objects[name]
        for system in emitter.particle_systems:
            halo = emitter.data.materials[system.settings.material - 1]
            system.settings.particle_size = halo.halo.size

    scene.render.resolution_x, scene.render.resolution_y = 128, 256
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.alpha_mode = "TRANSPARENT"
    scene.render.use_stamp = False
    scene.render.threads_mode, scene.render.threads = "FIXED", 4
    rig = scene.camera.parent
    initial_angle = rig.rotation_euler.z
    frames = range(4, 80, 5)
    native = args.out / "native"
    native.mkdir(parents=True, exist_ok=True)
    scene.frame_set(0)
    for frame in range(1, max(frames) + 1):
        scene.frame_set(frame)
        scene.update()
        if frame not in frames:
            continue
        for index, heading in enumerate(HEADINGS):
            rig.rotation_euler.z = initial_angle - (index + 1) * math.pi / 2
            scene.update()
            path = native / str(heading) / "{:02d}@2x.png".format(frames.index(frame))
            path.parent.mkdir(parents=True, exist_ok=True)
            scene.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)
    rig.rotation_euler.z = initial_angle
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out / "signalfire-clinker-hd.blend"))


if __name__ == "__main__":
    main()
