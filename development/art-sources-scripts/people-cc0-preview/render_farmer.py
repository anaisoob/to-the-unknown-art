# SPDX-License-Identifier: GPL-2.0-or-later
"""Render Quaternius's CC0 farmer in the game's isometric camera."""
import argparse
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

SOURCE = Path(__file__).resolve().parent
HEADINGS = tuple(range(0, 360, 45))
PALETTE = {
    "Beige": (.34, .27, .16),
    "Brown": (.26, .199, .125),
    "Brown2": (.067, .046, .026),
    "LightBlue": (.118, .145, .099),
    "Red": (.23, .102, .044),
    "Skin": (.43, .29, .164),
}


def soften_materials(meshes):
    for obj in meshes:
        for poly in obj.data.polygons:
            poly.use_smooth = True
    for name, color in PALETTE.items():
        mat = bpy.data.materials[name]
        nodes = mat.node_tree.nodes
        links = mat.node_tree.links
        shader = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
        shader.inputs["Roughness"].default_value = .82
        shader.inputs["Specular IOR Level"].default_value = .25
        if name == "Skin":
            shader.inputs["Base Color"].default_value = (*color, 1)
            continue
        coords = nodes.new("ShaderNodeTexCoord")
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 15
        noise.inputs["Detail"].default_value = 2
        links.new(coords.outputs["Generated"], noise.inputs["Vector"])
        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (*(value * .79 for value in color), 1)
        ramp.color_ramp.elements[1].color = (*(value * 1.17 for value in color), 1)
        links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
        links.new(ramp.outputs["Color"], shader.inputs["Base Color"])


def setup(samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(SOURCE / "quaternius-farmer.glb"))
    scene = bpy.context.scene
    rig = next(obj for obj in scene.objects if obj.type == "ARMATURE")
    meshes = [obj for obj in scene.objects if obj.type == "MESH" and obj.find_armature() == rig]
    assert len(meshes) == 4
    walks = next(action for action in bpy.data.actions if action.name.endswith("|Walk"))
    rig.animation_data.action = walks
    for track in rig.animation_data.nla_tracks:
        track.mute = True
    roots = [obj for obj in scene.objects if obj.parent is None]
    pivot = bpy.data.objects.new("Facing direction", None)
    scene.collection.objects.link(pivot)
    for root in roots:
        root.parent = pivot
    pivot.location.z = .014
    soften_materials(meshes)

    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    scene.cycles.filter_width = 1.15
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 4
    scene.render.resolution_x, scene.render.resolution_y = 64, 84
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.fps = 30
    scene.frame_start, scene.frame_end = (round(value) for value in walks.frame_range)
    scene.world = bpy.data.worlds.new("Soft open sky")
    scene.world.use_nodes = True
    sky = scene.world.node_tree.nodes["Background"]
    sky.inputs["Color"].default_value = (.77, .83, 1.0, 1)
    sky.inputs["Strength"].default_value = .42

    sun = bpy.data.objects.new("Warm daylight", bpy.data.lights.new("Warm daylight", "SUN"))
    scene.collection.objects.link(sun)
    sun.data.energy = 2.5
    sun.data.color = (1, .91, .78)
    sun.data.angle = math.radians(22)
    sun.rotation_euler = Vector((.38, .32, -2.0)).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.mesh.primitive_plane_add(size=200)
    bpy.context.object.name = "Ground shadow"
    bpy.context.object.is_shadow_catcher = True
    camera = bpy.data.objects.new("Game camera", bpy.data.cameras.new("Game camera"))
    scene.collection.objects.link(camera)
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 2.11
    elevation = math.radians(30)
    camera.location = (0, -8 * math.cos(elevation), .84 + 8 * math.sin(elevation))
    camera.rotation_euler = (math.radians(90) - elevation, 0, 0)
    scene.camera = camera
    return scene, pivot, walks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--probe", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    scene, pivot, walk = setup(24 if args.probe else 80)
    start, end = walk.frame_range
    frame_count = 1 if args.probe else 16
    out = SOURCE / ("probe" if args.probe else "walk")
    for heading in HEADINGS:
        pivot.rotation_euler.z = math.radians(90 + heading)
        for index in range(frame_count):
            time = start + (end - start) * index / frame_count
            scene.frame_set(int(time), subframe=time - int(time))
            path = out / str(heading) / f"{index:02d}@2x.png"
            path.parent.mkdir(parents=True, exist_ok=True)
            scene.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)
    if not args.probe:
        pivot.rotation_euler.z = math.radians(90 + 315)
        scene.frame_set(scene.frame_start)
        bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE / "ratar-hd-prototip.blend"))


if __name__ == "__main__":
    main()
