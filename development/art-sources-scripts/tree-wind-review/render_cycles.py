# SPDX-License-Identifier: GPL-2.0-or-later
"""Prepare and render gust clips for the native Cycles tree sets in Blender 4.5."""

import argparse
import math
import sys
from pathlib import Path
from types import SimpleNamespace

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(ROOT / "development")]
import render_polyhaven_tree as renderer
from catalog import LABELS, POLY_HAVEN, POSES, TEVY, TEVY_SUPERSAMPLE_4

N = 22
GUST = ((0, 0), (.10, .055), (.27, 1), (.43, .43),
        (.57, -.31), (.71, .17), (.87, -.027), (1, 0))
LAG = ((0, 0), (.21, .02), (.38, .48), (.54, .12),
       (.67, -.28), (.83, .095), (1, 0))


def wave(t, points):
    for (a, lo), (b, hi) in zip(points, points[1:]):
        if t <= b:
            x = (t - a) / (b - a)
            return lo + (hi - lo) * x * x * (3 - 2 * x)
    return points[-1][1]


def add_key(tree, name, coords, displacement, weights):
    key = tree.shape_key_add(name=name)
    key.data.foreach_set("co", np.ascontiguousarray(coords + displacement, np.float32).ravel())
    key.slider_min = -1
    for i, weight in enumerate(weights, start=1):
        key.value = weight
        key.keyframe_insert(data_path="value", frame=i)
    return key


def animate(tree, bend, foliage_flex):
    tree.shape_key_add(name="Rest")
    coords = np.empty(3 * len(tree.data.vertices), dtype=np.float32)
    tree.data.vertices.foreach_get("co", coords)
    coords = coords.reshape((-1, 3))
    x, y, z = coords.T
    height = float(np.ptp(z))
    h = np.clip(((z - z.min()) / height - .16) / .84, 0, 1)
    bend_profile = h * h
    radius = np.hypot(x, y)
    edge = np.clip(radius / (.25 * height), 0, 1)
    branch_phase = (9 * x - 12 * y) / height + 5.5 * h
    direction = np.array([-.98, -.18, -.11], dtype=np.float32)
    side = np.array([.18, -.98, .03], dtype=np.float32)
    displacement = height * bend * bend_profile * (1 + .13 * edge * np.sin(branch_phase))
    lag = height * bend * bend_profile * (.31 + .26 * edge * np.cos(branch_phase))
    phases = (35 * x + 23 * y + 28 * z) / height
    # Finer motion at branch tips, with continuous displacement through wood and leaves.
    tremor = height * foliage_flex * h * edge * (.6 + .4 * np.sin(branch_phase) ** 2)
    t = np.linspace(0, 1, N)
    pulse = np.sin(np.pi * t) ** 2
    pulse[[0, -1]] = 0
    phase_t = (3.4 * t + .9 * t * t) * (2 * np.pi)
    add_key(tree, "Bend with the gust", coords, displacement[:, None] * direction,
            [wave(moment, GUST) for moment in t])
    add_key(tree, "Bough lag", coords, lag[:, None] * side,
            [wave(moment, LAG) for moment in t])
    add_key(tree, "Tip flutter A", coords, (tremor * np.sin(phases))[:, None] * side,
            pulse * np.cos(phase_t))
    add_key(tree, "Tip flutter B", coords, (tremor * np.cos(phases))[:, None] * side,
            pulse * np.sin(phase_t))
    action = tree.data.shape_keys.animation_data.action
    for curve in action.fcurves:
        for point in curve.keyframe_points:
            point.interpolation = "LINEAR"


def tevy_tree(model):
    bpy.ops.import_scene.gltf(filepath=str(ROOT / "external/tevy" / (model + "-v1-decoded.glb")))
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH" and not obj.is_shadow_catcher]
    bpy.ops.object.select_all(action="DESELECT")
    for obj in meshes:
        matrix = obj.matrix_world.copy()
        obj.parent = None
        obj.matrix_world = matrix
        obj.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return bpy.context.object


def setup(name, samples, factor):
    is_tevy = name in TEVY
    renderer.WIDTH, renderer.HEIGHT = (128, 144) if is_tevy else (96, 128)
    renderer.SUPERSAMPLE = factor or (2 if is_tevy else 4)
    renderer.setup_scene(SimpleNamespace(sun=3, sky=.5, samples=samples))
    if is_tevy:
        spec, bend = TEVY[name]
        obj, height, flutter = tevy_tree(spec), 10.5, .012
    else:
        spec, height, bend = POLY_HAVEN[name]
        obj = renderer.load_object(str(ROOT / "external/polyhaven"), spec)
        flutter = .009 if name == "as_broadleaf_ph1_hd" else .005
        if name == "as_fir_ph_b_fuller_hd":
            renderer.fuller_crown(obj)
    renderer.fit_height(obj, height)
    animate(obj, bend, flutter)
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 1, N
    scene.render.fps, scene.render.fps_base = 25, 2.0
    scene.render.use_persistent_data = name != "as_fir_ph_b_fuller_hd"
    # Keep Cycles randomness stable for the gust.
    scene.cycles.use_animated_seed = False
    return scene, obj


def render_frame(scene, path):
    temporary = path.with_suffix(".rendering.png")
    scene.render.filepath = str(temporary)
    bpy.ops.render.render(write_still=True)
    native = (2 * renderer.WIDTH, 2 * renderer.HEIGHT)
    if (scene.render.resolution_x, scene.render.resolution_y) != native:
        im = bpy.data.images.load(str(temporary))
        im.scale(*native)
        im.save()
        bpy.data.images.remove(im)
    renderer.strip_png_text(temporary)
    temporary.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tree", choices=sorted(POLY_HAVEN | TEVY), required=True)
    parser.add_argument("--heading", type=int, choices=renderer.ROTATIONS)
    parser.add_argument("--probe", action="store_true")
    parser.add_argument("--samples", type=int, default=24)
    parser.add_argument("--factor", type=int, choices=(2, 4))
    parser.add_argument("--frames", type=int, nargs="+")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    scene, obj = setup(args.tree, args.samples, args.factor)
    home_render = scene.render.resolution_x, scene.render.resolution_y, scene.render.filter_size
    slug = LABELS[args.tree][0]
    directory = HERE / slug
    output = directory / ("probe" if args.probe else "poses")
    frames = args.frames or ((1, 7) if args.probe else POSES)
    for angle in renderer.ROTATIONS:
        if args.heading and angle != args.heading:
            continue
        obj.rotation_euler.z = math.radians(renderer.ROTATIONS.index(angle) * 90)
        if args.tree in TEVY and args.factor is None:
            # The shipped broadleaf stills contain two supersampling settings.
            factor = 4 if angle in TEVY_SUPERSAMPLE_4[args.tree] else 2
            scene.render.resolution_x = renderer.WIDTH * factor
            scene.render.resolution_y = renderer.HEIGHT * factor
            scene.render.filter_size = 1.5 * factor / 2
        dest = output / str(angle)
        dest.mkdir(parents=True, exist_ok=True)
        for frame in frames:
            scene.frame_set(frame)
            render_frame(scene, dest / f"{frame - 1:02d}@2x.png")
    if not args.probe and args.heading in (None, 45):
        obj.rotation_euler.z = 0
        scene.frame_set(1)
        scene.render.resolution_x, scene.render.resolution_y, scene.render.filter_size = home_render
        scene.render.filepath = "//poses/45/"
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(directory / f"{slug}-udar-vjetra.blend"), compress=True)


if __name__ == "__main__":
    main()
