# SPDX-License-Identifier: GPL-2.0-or-later
"""Render the terracotta Grab3D Mansion for the as_estate0 action set."""
from math import cos, radians, sin, sqrt
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1] / "external/uh-gfx/merchant-estate0-review"
HEADINGS = (45, 135, 225, 315)


def import_house():
    bpy.ops.import_scene.gltf(filepath=str(ROOT / "mansion/mansion.glb"))
    objects = list(bpy.context.selected_objects)
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    bounds = [obj.matrix_world @ Vector(vertex) for obj in meshes for vertex in obj.bound_box]
    minima = [min(vertex[axis] for vertex in bounds) for axis in range(3)]
    maxima = [max(vertex[axis] for vertex in bounds) for axis in range(3)]
    center = Vector(((minima[0] + maxima[0]) / 2, (minima[1] + maxima[1]) / 2, minima[2]))
    scale = 3.48 / ((maxima[0] - minima[0]) + (maxima[1] - minima[1]))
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


def tint_slate():
    material = bpy.data.materials["mansion_body_pbr"]
    nodes = material.node_tree.nodes
    link = material.node_tree.links.new
    base = nodes.get("Principled BSDF").inputs["Base Color"]
    texture = base.links[0].from_socket

    channels = nodes.new("ShaderNodeSeparateColor")
    link(texture, channels.inputs["Color"])
    blue_bias = nodes.new("ShaderNodeMath")
    blue_bias.operation = "SUBTRACT"
    link(channels.outputs["Blue"], blue_bias.inputs[0])
    link(channels.outputs["Red"], blue_bias.inputs[1])

    # The slate regions in the baked body atlas are blue-grey. Leave the
    # ochre plaster and pale mouldings on the same atlas in their source colors.
    mask = nodes.new("ShaderNodeMapRange")
    mask.interpolation_type = "SMOOTHSTEP"
    mask.inputs["From Min"].default_value = 0.015
    mask.inputs["From Max"].default_value = 0.040
    link(blue_bias.outputs[0], mask.inputs["Value"])

    tile = nodes.new("ShaderNodeMixRGB")
    tile.blend_type = "MULTIPLY"
    tile.inputs[0].default_value = 1
    tile.inputs[2].default_value = (2.65, 0.72, 0.36, 1)
    link(texture, tile.inputs[1])

    color = nodes.new("ShaderNodeMixRGB")
    link(mask.outputs["Result"], color.inputs[0])
    link(texture, color.inputs[1])
    link(tile.outputs["Color"], color.inputs[2])
    link(color.outputs["Color"], base)


def main():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    import_house()
    tint_slate()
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
    output = ROOT / "native-terracotta"
    output.mkdir(exist_ok=True)
    for index, heading in enumerate(HEADINGS):
        a = radians(-45 - 90 * index)
        camera.location = (8 * cos(a), 8 * sin(a), 8 / sqrt(3))
        camera.rotation_euler = (-camera.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(output / f"{heading}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
