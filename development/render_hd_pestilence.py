# SPDX-License-Identifier: GPL-2.0-or-later
"""Render the pestilence icon's rotating skull and volumetric mist."""

import argparse
import sys
from math import cos, pi, radians, sin
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "external/uh-gfx/hd-status-icons"
MODEL = ASSETS / "skull.glb"
OUT = ASSETS / "native"
SET_ID = "as_pestilence"
FRAMES = 72


def empty(name, parent=None):
    obj = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    return obj


def bone_material():
    material = bpy.data.materials.new("Aged pale bone")
    material.use_nodes = True
    nodes = material.node_tree.nodes
    link = material.node_tree.links.new
    shader = nodes["Principled BSDF"]
    shader.inputs["Roughness"].default_value = .58
    shader.inputs["Specular IOR Level"].default_value = .32
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 15
    noise.inputs["Detail"].default_value = 3
    coords = nodes.new("ShaderNodeTexCoord")
    link(coords.outputs["Object"], noise.inputs["Vector"])
    tone = nodes.new("ShaderNodeValToRGB")
    tone.color_ramp.elements[0].position = .13
    tone.color_ramp.elements[0].color = (.32, .27, .19, 1)
    tone.color_ramp.elements[1].position = .81
    tone.color_ramp.elements[1].color = (.94, .88, .68, 1)
    link(noise.outputs["Fac"], tone.inputs["Fac"])
    link(tone.outputs[0], shader.inputs["Base Color"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = .19
    bump.inputs["Distance"].default_value = .016
    link(noise.outputs["Fac"], bump.inputs["Height"])
    link(bump.outputs["Normal"], shader.inputs["Normal"])
    return material


def skull():
    pitch = empty("Skull tilt")
    spin = empty("Skull rotation", pitch)
    upright = empty("Align skull003 to the camera", spin)
    upright.rotation_euler.x = radians(-84)
    holder = empty("Normalize imported skull", upright)
    bpy.ops.import_scene.gltf(filepath=str(MODEL))
    parts = [obj for obj in bpy.context.selected_objects if obj.type == "MESH"]
    for obj in bpy.context.selected_objects:
        if obj.parent is None:
            obj.parent = holder
    material = bone_material()
    for obj in parts:
        obj.data.materials.clear()
        obj.data.materials.append(material)
        for polygon in obj.data.polygons:
            polygon.use_smooth = True
    bpy.context.view_layer.update()
    local = holder.matrix_world.inverted()
    points = [local @ obj.matrix_world @ vertex.co for obj in parts for vertex in obj.data.vertices]
    low = Vector(min(point[a] for point in points) for a in range(3))
    high = Vector(max(point[a] for point in points) for a in range(3))
    scale = 1.17 / max(high - low)
    narrow = Vector((.88 * scale, scale, scale))
    holder.scale = narrow
    holder.location = -(low + high) * .5 * narrow
    return pitch, spin


def cloud():
    material = bpy.data.materials.new("Soft green mist")
    material.use_nodes = True
    nodes = material.node_tree.nodes
    link = material.node_tree.links.new
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    volume = nodes.new("ShaderNodeVolumePrincipled")
    volume.inputs["Density Attribute"].default_value = ""
    volume.inputs["Anisotropy"].default_value = .09
    volume.inputs["Color"].default_value = (.20, .35, .19, 1)

    def math(operation, a, b):
        node = nodes.new("ShaderNodeMath")
        node.operation = operation
        for i, value in enumerate((a, b)):
            if isinstance(value, (int, float)):
                node.inputs[i].default_value = value
            else:
                link(value, node.inputs[i])
        return node.outputs[0]

    coords = nodes.new("ShaderNodeTexCoord")
    center = nodes.new("ShaderNodeVectorMath")
    center.operation = "SUBTRACT"
    link(coords.outputs["Generated"], center.inputs[0])
    center.inputs[1].default_value = (.5, .5, .5)
    radius = nodes.new("ShaderNodeVectorMath")
    radius.operation = "LENGTH"
    link(center.outputs[0], radius.inputs[0])
    drift = nodes.new("ShaderNodeVectorMath")
    drift.name = "Looping mist drift"
    drift.operation = "ADD"
    link(coords.outputs["Generated"], drift.inputs[0])
    mottled = nodes.new("ShaderNodeTexNoise")
    mottled.inputs["Scale"].default_value = 4.9
    mottled.inputs["Detail"].default_value = 3.2
    mottled.inputs["Roughness"].default_value = .63
    link(drift.outputs[0], mottled.inputs["Vector"])
    perturb = math("MULTIPLY", math("SUBTRACT", mottled.outputs["Fac"], .5), .21)
    distance = math("ADD", radius.outputs["Value"], perturb)
    falloff = nodes.new("ShaderNodeMapRange")
    falloff.interpolation_type = "SMOOTHSTEP"
    falloff.inputs["From Min"].default_value = .13
    falloff.inputs["From Max"].default_value = .47
    falloff.inputs["To Min"].default_value = 1
    falloff.inputs["To Max"].default_value = 0
    link(distance, falloff.inputs["Value"])
    density = math("MULTIPLY", falloff.outputs[0], 6.5)
    unlit = nodes.new("ShaderNodeTexNoise")
    unlit.inputs["Scale"].default_value = 8.3
    unlit.inputs["Detail"].default_value = 2
    link(drift.outputs[0], unlit.inputs["Vector"])
    color = nodes.new("ShaderNodeValToRGB")
    color.color_ramp.elements[0].position = .29
    color.color_ramp.elements[0].color = (.092, .167, .089, 1)
    color.color_ramp.elements[1].position = .70
    color.color_ramp.elements[1].color = (.224, .437, .217, 1)
    link(unlit.outputs["Fac"], color.inputs["Fac"])
    flecks = nodes.new("ShaderNodeTexNoise")
    flecks.inputs["Scale"].default_value = 19
    flecks.inputs["Detail"].default_value = 1.8
    link(drift.outputs[0], flecks.inputs["Vector"])
    shade = nodes.new("ShaderNodeMapRange")
    shade.interpolation_type = "SMOOTHSTEP"
    shade.inputs["From Min"].default_value = .57
    shade.inputs["From Max"].default_value = .73
    shade.inputs["To Min"].default_value = .81
    shade.inputs["To Max"].default_value = .16
    link(flecks.outputs["Fac"], shade.inputs["Value"])
    link(color.outputs[0], volume.inputs["Emission Color"])
    link(density, volume.inputs["Density"])
    link(math("MULTIPLY", density, shade.outputs[0]), volume.inputs["Emission Strength"])
    link(volume.outputs[0], output.inputs["Volume"])
    bpy.ops.mesh.primitive_cube_add(size=2)
    obj = bpy.context.object
    obj.name = "Volumetric green mist"
    obj.data.materials.append(material)
    return obj, drift


def setup(samples):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.render.fps = 12
    scene.frame_start = 1
    scene.frame_end = FRAMES
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.volume_step_rate = .55
    scene.render.resolution_x = scene.render.resolution_y = 128
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.world = bpy.data.worlds.new("Low ambient fill")
    scene.world.use_nodes = True
    world = scene.world.node_tree.nodes["Background"]
    world.inputs["Color"].default_value = (.66, .72, .79, 1)
    world.inputs["Strength"].default_value = .29
    for name, pos, color, energy, radius in (
        ("Soft ivory key", (-2.8, -3.4, 4), (1, .97, .87), 758, 1.8),
        ("Soft upper fill", (2.6, .2, 3.6), (.80, 1, .83), 105, 2.4),
    ):
        data = bpy.data.lights.new(name, "AREA")
        data.color, data.energy, data.size = color, energy, radius
        light = bpy.data.objects.new(name, data)
        scene.collection.objects.link(light)
        light.location = pos
        light.rotation_euler = (-light.location).to_track_quat("-Z", "Y").to_euler()
    data = bpy.data.cameras.new("Status icon orthographic")
    data.type = "ORTHO"
    data.ortho_scale = 2.73
    camera = bpy.data.objects.new(data.name, data)
    scene.collection.objects.link(camera)
    camera.location = (0, -8, .38)
    camera.rotation_euler = (-camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = camera
    return scene


def build(samples, model_out=None):
    scene = setup(samples)
    pitch, spin = skull()
    mist, drift = cloud()
    for frame in range(FRAMES + 1):
        angle = frame * 2 * pi / FRAMES
        front, side = cos(angle), sin(angle)
        pitch.location = (.157 * side, -.03 * front, -.099 - .085 * cos(2 * angle))
        pitch.rotation_euler = (radians(7) * (1 - front) / 2, -.46 * side, 0)
        spin.rotation_euler.z = angle
        cover = ((1 - front) / 2) ** 2
        mist.location = (-.51 * side - .073 * front + .022 + .13 * side * cover,
                         .76 * front + .055,
                         .061 + .244 * front - .074 * side + .025 * cos(2 * angle) + .15 * cover)
        mist.rotation_euler.y = -.23 * side - .07 * front + .50 * cover - .13 * max(0., -side)
        mist.scale = (.66 + .13 * side * side + .065 * cover, .39, .79 + .12 * side * side + .092 * cover)
        drift.inputs[1].default_value = (.17 * cos(angle), .13 * sin(angle), .095 * sin(2 * angle))
        for obj, props in ((pitch, ("location", "rotation_euler")), (spin, ("rotation_euler",)),
                           (mist, ("location", "rotation_euler", "scale"))):
            for prop in props:
                obj.keyframe_insert(data_path=prop, frame=frame + 1)
        drift.inputs[1].keyframe_insert(data_path="default_value", frame=frame + 1)
    scene.frame_set(1)
    scene.render.filepath = "//pestilence.png"
    if model_out is not None:
        bpy.ops.file.pack_all()
        bpy.context.preferences.filepaths.save_version = 0
        model_out.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(model_out.resolve()))
    return scene


def render_icon(out=OUT, samples=32, model_out=None):
    scene = build(samples, model_out)
    path = out / SET_ID / "idle" / "45"
    path.mkdir(parents=True, exist_ok=True)
    (path.parent / "tm_6000").touch()
    for number in range(FRAMES):
        scene.frame_set(number + 1)
        scene.render.filepath = str((path / f"{number:03d}@2x.png").resolve())
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--samples", type=int, default=32)
    parser.add_argument("--model-out", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    render_icon(args.out, args.samples, args.model_out)
