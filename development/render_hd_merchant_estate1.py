# SPDX-License-Identifier: GPL-2.0-or-later
"""Render the olive-shuttered Grab3D villa for the as_estate1 action set."""
from math import cos, radians, sin, sqrt
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1] / "external/uh-gfx/merchant-estate1-review/grab3d"
HEADINGS = (45, 135, 225, 315)


def import_house():
    bpy.ops.import_scene.gltf(filepath=str(ROOT / "mediterranean-villa.glb"))
    objects = list(bpy.context.selected_objects)
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    bounds = [obj.matrix_world @ Vector(vertex) for obj in meshes for vertex in obj.bound_box]
    minima = [min(vertex[axis] for vertex in bounds) for axis in range(3)]
    maxima = [max(vertex[axis] for vertex in bounds) for axis in range(3)]
    center = Vector(((minima[0] + maxima[0]) / 2, (minima[1] + maxima[1]) / 2, minima[2]))
    scale = 3.52 / ((maxima[0] - minima[0]) + (maxima[1] - minima[1]))
    transform = Matrix.Scale(scale, 4)
    transform = transform @ Matrix.Translation(-center)
    roots = [obj for obj in (objects or meshes) if obj.parent is None]
    for obj in roots:
        obj.matrix_world = transform @ obj.matrix_world


def lighting(scene):
    scene.world = bpy.data.worlds.new("Sky")
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes["Background"]
    background.inputs["Color"].default_value = (0.50, 0.60, 0.75, 1)
    background.inputs["Strength"].default_value = 0.44
    data = bpy.data.lights.new("Sun", "SUN")
    data.energy = 2.6
    data.angle = radians(16)
    data.color = (1, 0.92, 0.80)
    sun = bpy.data.objects.new("Sun", data)
    scene.collection.objects.link(sun)
    sun.rotation_euler = Vector((-2, 4, -7)).to_track_quat("-Z", "Y").to_euler()


def finish_grab3d():
    colors = {
        "mediterranean-villa_shutter_sky_x": (0.12, 0.18, 0.079, 1),
        "mediterranean-villa_door_sky_x": (0.082, 0.132, 0.057, 1),
    }
    for name, color in colors.items():
        shader = bpy.data.materials[name].node_tree.nodes["Principled BSDF"]
        shader.inputs["Base Color"].default_value = color


def main():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    import_house()
    finish_grab3d()
    scene = bpy.context.scene
    lighting(scene)
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.render.resolution_x = scene.render.resolution_y = 256
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    data = bpy.data.cameras.new("Isometric")
    data.type = "ORTHO"
    data.ortho_scale = sqrt(8)
    data.shift_y = 0.25
    camera = bpy.data.objects.new("Isometric", data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    output = ROOT / "native"
    output.mkdir(exist_ok=True)
    for index, heading in enumerate(HEADINGS):
        a = radians(-45 - 90 * index)
        camera.location = (8 * cos(a), 8 * sin(a), 8 / sqrt(3))
        camera.rotation_euler = (-camera.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(output / f"{heading}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
