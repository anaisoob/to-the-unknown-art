# SPDX-License-Identifier: GPL-2.0-or-later
"""Animate a gust on Kaschte's original mature trees in Blender Internal."""

import argparse
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
HEADINGS = (45, 135, 225, 315)
FRAMES = 22
FRAME_MS = 80
WIND = Vector((.82, .57, 0)).normalized()
TREES = {
    "as_maple0": ("javor", (), .125, 1.0),
    "as_birch0": ("breza", ("pmat5", "pmat7", "pmat8.001"), .15, .95),
    "as_spruce0": ("smreka", ("pmat5.004", "pmat5.005"), .075, .5),
    "as_maple1": ("javor-1", ("pmat12", "pmat15", "pmat8"), .115, .95),
    "as_maple2": ("javor-2", ("pmat12", "pmat15", "pmat8"), .105, 1.0),
    "as_maple3": ("javor-3", ("pmat8", "pmat12"), .125, 1.0),
    "as_spruce1": ("smreka-1", ("pmat5.004", "pmat5.005"), .08, .5),
}
GUST = ((0, 0), (.10, .055), (.27, 1), (.43, .43),
        (.57, -.31), (.71, .17), (.87, -.027), (1, 0))


def smooth(t):
    return t * t * (3 - 2 * t)


def wave(t, points):
    for (a, lo), (b, hi) in zip(points, points[1:]):
        if t <= b:
            return lo + (hi - lo) * smooth((t - a) / (b - a))
    return points[-1][1]


def setup(tree):
    scene = bpy.context.scene
    assert scene.render.engine == "BLENDER_RENDER"
    scene.camera.data.ortho_scale *= 160 / 128
    scene.render.resolution_x, scene.render.resolution_y = 256, 320
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.alpha_mode = "TRANSPARENT"
    scene.render.use_antialiasing = True
    scene.render.antialiasing_samples = "16"
    scene.render.use_stamp = False
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 4
    for image in bpy.data.images:
        if image.name.startswith("dirt_texture3") and not image.packed_file:
            image.filepath = str(HERE.parent / "trees/dirt_texture3.png")
            image.reload()
            image.pack()
    if tree == "as_maple0":
        bpy.data.materials["pmat8"].diffuse_color = (.24, .49, .075)
        bpy.data.materials["pmat12"].diffuse_color = (.32, .58, .09)
    elif tree == "as_birch0":
        for material_name in TREES[tree][1]:
            material = bpy.data.materials[material_name]
            r, g, b = material.diffuse_color
            material.diffuse_color = (r * .85, g * .72, b * .85)
    objects = [obj for obj in scene.objects if obj.type == "MESH" and obj.layers[4] and not obj.name.startswith("Plane")]
    trunk = min(objects, key=lambda obj: obj.dimensions.x * obj.dimensions.y)
    base = min((trunk.matrix_world * Vector(p)).z for p in trunk.bound_box)
    top = max((obj.matrix_world * point.co).z for obj in objects for point in obj.data.vertices)
    pivot = Vector((trunk.location.x, trunk.location.y, base))
    for obj in scene.objects:
        if obj.name.startswith("Plane"):
            obj.hide_render = True
    bpy.ops.mesh.primitive_plane_add(radius=12)
    receiver = bpy.context.object
    receiver.name = "HD tree shadow receiver"
    receiver.layers = [True] * 20
    receiver.location.z = base
    shadow = bpy.data.materials.new("HD tree shadow")
    shadow.use_transparency = True
    shadow.use_only_shadow = True
    shadow.alpha = .35
    receiver.data.materials.append(shadow)
    layers = [i == 4 for i in range(20)]
    scene.layers = layers
    for layer in scene.render.layers:
        layer.layers = layers
        layer.layers_exclude = [False] * 20
    scene.frame_start, scene.frame_end = 1, FRAMES
    scene.render.fps = 25
    scene.render.fps_base = 2.0
    return scene, objects, pivot, top - base


def animate(obj, pivot, height, tree):
    obj.data = obj.data.copy()
    basis = obj.shape_key_add(name="Rest")
    lean = obj.shape_key_add(name="Bend with the gust")
    recoil = obj.shape_key_add(name="Crosswind and branch lag")
    local = obj.matrix_world.to_3x3().inverted()
    _, foliage_materials, bend, flutter_strength = TREES[tree]
    legacy_maple = tree == "as_maple0"
    foliage = (len(obj.data.vertices) > 10000 if legacy_maple else
               obj.data.materials[0].name in foliage_materials)
    direction = WIND if legacy_maple else Vector((-.98, -.18, 0)).normalized()
    crosswind = Vector((-direction.y, direction.x, 0))
    for vertex in obj.data.vertices:
        p = obj.matrix_world * vertex.co - pivot
        h = max(0, min(1, (p.z / height - .16) / .84))
        envelope = h * h
        phase = 4.2*p.x - 3.5*p.y + 1.8*p.z
        if legacy_maple:
            pressure = 1 + .21 * math.sin(phase) if foliage else 1
            lag = .059
        else:
            # Use one displacement field for leaves, branches and stem so
            # foliage roots follow the branches they are attached to.
            radius = min(1, math.hypot(p.x, p.y) / (.30 * height))
            pressure = 1 + .15 * radius * math.sin(phase)
            lag = bend * (.39 + .30 * radius * math.cos(phase))
        push = height * envelope * bend * pressure
        drop = -.016 * height * envelope * bend / .125
        lean.data[vertex.index].co = basis.data[vertex.index].co + local * (direction * push + Vector((0, 0, drop)))
        recoil.data[vertex.index].co = basis.data[vertex.index].co + local * (crosswind * (lag * height * envelope))
    flutter = []
    if foliage:
        sin_key = obj.shape_key_add(name="Leaf flutter A")
        cos_key = obj.shape_key_add(name="Leaf flutter B")
        flutter = [sin_key, cos_key]
        for face in obj.data.polygons:
            indices = list(face.vertices)
            assert len(indices) == 4
            leaf = [obj.matrix_world * basis.data[i].co for i in indices]
            root = (leaf[0] + leaf[1]) / 2
            axis = (leaf[1] - leaf[0]).normalized()
            phase = 13.5*root.x + 16.3*root.y + 9.7*root.z + .8*math.sin(4*root.y)
            amount = flutter_strength * (.24 + .12*math.sin(8.7*root.x - 12*root.y))
            for i, point in zip(indices, leaf):
                motion = local * (axis.cross(point - root) * amount)
                sin_key.data[i].co = basis.data[i].co + motion * math.sin(phase)
                cos_key.data[i].co = basis.data[i].co + motion * math.cos(phase)
    for key in [lean, recoil] + flutter:
        key.slider_min = -1
    for frame in range(1, FRAMES+1):
        t = (frame-1) / (FRAMES-1)
        if frame in (1, FRAMES):
            values = [0] * (2+len(flutter))
        else:
            flutter_gate = math.sin(math.pi*t)**2
            secondary = wave(t, ((0,0),(.21,.02),(.38,.48),(.54,.12),(.67,-.28),(.83,.095),(1,0)))
            values = [wave(t, GUST), secondary]
            if flutter:
                phase = (3.4*t + .9*t*t) * 2*math.pi
                values.extend((flutter_gate*math.cos(phase), flutter_gate*math.sin(phase)))
        for key, value in zip([lean, recoil]+flutter, values):
            key.value = value
            obj.data.shape_keys.keyframe_insert(data_path='key_blocks["{}"].value'.format(key.name), frame=frame)
    for curve in obj.data.shape_keys.animation_data.action.fcurves:
        for point in curve.keyframe_points:
            point.interpolation = "LINEAR"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tree", choices=sorted(TREES), default="as_maple0")
    parser.add_argument("--probe", action="store_true")
    parser.add_argument("--heading", type=int, choices=HEADINGS)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    scene, objects, pivot, height = setup(args.tree)
    originals = [obj.matrix_world.copy() for obj in objects]
    for obj in objects:
        animate(obj, pivot, height, args.tree)
    frames = (1, 7, 13, FRAMES) if args.probe else range(1, FRAMES+1)
    slug = TREES[args.tree][0]
    directory = HERE if args.tree == "as_maple0" else HERE.parent / "tree-wind-review" / slug
    output = directory / ("probe" if args.probe else args.tree + "/gust")
    for step, angle in enumerate(HEADINGS):
        if args.heading is not None and angle != args.heading:
            continue
        turn = Matrix.Translation(pivot) * Matrix.Rotation(-step * math.pi/2,4,"Z") * Matrix.Translation(-pivot)
        for obj, original in zip(objects, originals):
            obj.matrix_world = turn * original
        dest = output / str(angle)
        dest.mkdir(parents=True, exist_ok=True)
        for frame in frames:
            scene.frame_set(frame)
            scene.update()
            scene.render.filepath = str(dest / "{:02d}@2x.png".format(frame-1))
            bpy.ops.render.render(write_still=True)
    if not args.probe and args.heading in (None, 45):
        for obj, original in zip(objects, originals):
            obj.matrix_world = original
        scene.frame_set(1)
        scene.render.filepath = "//{}/gust/45/".format(args.tree)
        bpy.ops.wm.save_as_mainfile(filepath=str(directory / (slug + "-udar-vjetra.blend")))


if __name__ == "__main__":
    main()
