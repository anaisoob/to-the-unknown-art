# SPDX-License-Identifier: GPL-2.0-or-later
"""Refined native-HD reconstruction of original Huker's sail plan.

Related Dauerflucher UH hull/fittings (CC BY-SA 3.0), reconstructed rig referenced
to all eight original views. This is not a recovered original Huker .blend.
"""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'development'))
from render_uh_building import new_material, strip_png_text


def line(name, points, radius, mat, parent):
    curve = bpy.data.curves.new(name, 'CURVE')
    curve.dimensions = '3D'
    curve.resolution_u = 1
    curve.bevel_depth = radius
    curve.bevel_resolution = 2
    spline = curve.splines.new('POLY')
    spline.points.add(len(points) - 1)
    for target, point in zip(spline.points, points):
        target.co = (*point, 1)
    obj = bpy.data.objects.new(name, curve)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    obj.parent = parent
    return obj


def spar(name, a, b, radius, mat, parent):
    delta = Vector(b) - Vector(a)
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=radius, depth=delta.length,
                                      location=(Vector(a) + Vector(b)) / 2)
    obj = bpy.context.object
    obj.name = name
    obj.rotation_euler = delta.to_track_quat('Z', 'Y').to_euler()
    obj.data.materials.append(mat)
    obj.parent = parent
    return obj


def surface(name, point, mat, thread, parent, reverse=False):
    nx, nz = 36, 28
    vertices = [point(i / nx, j / nz) for j in range(nz + 1) for i in range(nx + 1)]
    faces = []
    for j in range(nz):
        for i in range(nx):
            k = j * (nx + 1) + i
            faces.append((k, k + 1, k + nx + 2, k + nx + 1))
    if reverse:
        faces = [tuple(reversed(face)) for face in faces]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    obj.data.materials.append(mat)
    for face in mesh.polygons:
        face.use_smooth = True
    # Raised seams and perimeter bolt ropes are geometry, not painted pixels.
    for u in [i / 10 for i in range(1, 10)]:
        line(name + ' seam', [point(u, j / nz) for j in range(nz + 1)], 0.003, thread, parent)
    for u in (0, 1):
        line(name + ' edge', [point(u, j / nz) for j in range(nz + 1)], 0.009, thread, parent)
    for v in (0, 1):
        line(name + ' edge', [point(i / nx, v) for i in range(nx + 1)], 0.009, thread, parent)
    return obj


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', default=str(ROOT / 'dist/hd-buildings/screenshots/huker-installed/rendered'))
    parser.add_argument('--samples', type=int, default=48)
    parser.add_argument('--preview', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    scene = bpy.context.scene
    source = Path(bpy.data.filepath)
    active = list(bpy.data.collections['Collection 2'].objects)
    excluded = ('sail', 'yard', 'mast', 'rigging', 'flag', 'Sphere.001', 'Cylinder.012',
                'Cylinder.013', 'bowsprit', 'cannons', 'Curve.001', 'Plane.')
    keep = {o.name for o in active if o.type in ('MESH', 'CURVE', 'SURFACE')
            and not any(o.name.startswith(prefix) for prefix in excluded)}
    matrices = {name: bpy.data.objects[name].matrix_world.copy() for name in keep}
    for obj in list(bpy.data.objects):
        if obj.name not in keep:
            bpy.data.objects.remove(obj, do_unlink=True)
    for collection in bpy.data.collections:
        collection.hide_render = collection.hide_viewport = False
    pivot = bpy.data.objects.new('faithful Huker reconstruction', None)
    scene.collection.objects.link(pivot)
    wood = new_material('warm oak', 'weathered_planks', 1.8, (0.48, 0.32, 0.16), 0.5)
    deck = new_material('oak deck', 'medieval_wood', 1.5, (0.8, 0.66, 0.43), 0.45)
    black = new_material('dark hull trim', None, 1, (0.055, 0.042, 0.024), 1)
    brass = new_material('aged timber trim', None, 1, (0.28, 0.24, 0.17), 1)
    iron = new_material('worn iron', None, 1, (0.07, 0.075, 0.08), 1)
    cloth = new_material('weathered flax', 'rough_linen', 3, (0.82, 0.78, 0.65), 0)
    # Sparse, low-contrast staining follows the cloth, not camera/world rotation.
    nodes, links = cloth.node_tree.nodes, cloth.node_tree.links
    bsdf = nodes['Principled BSDF']
    clean_color = bsdf.inputs['Base Color'].links[0].from_socket
    coords = nodes.new('ShaderNodeTexCoord')
    stretch = nodes.new('ShaderNodeVectorMath')
    stretch.operation = 'MULTIPLY'
    stretch.inputs[1].default_value = (2.5, 0.6, 0.8)
    links.new(coords.outputs['Object'], stretch.inputs[0])
    stains = nodes.new('ShaderNodeTexNoise')
    stains.inputs['Scale'].default_value = 1.5
    stains.inputs['Detail'].default_value = 3
    stains.inputs['Roughness'].default_value = 0.7
    links.new(stretch.outputs[0], stains.inputs['Vector'])
    tint = nodes.new('ShaderNodeValToRGB')
    tint.color_ramp.elements[0].position = 0.2
    tint.color_ramp.elements[0].color = (0.45, 0.36, 0.23, 1)
    tint.color_ramp.elements[1].position = 0.76
    tint.color_ramp.elements[1].color = (1, 0.97, 0.88, 1)
    middle = tint.color_ramp.elements.new(0.48)
    middle.color = (0.81, 0.75, 0.61, 1)
    links.new(stains.outputs['Fac'], tint.inputs[0])
    patina = nodes.new('ShaderNodeMixRGB')
    patina.blend_type = 'MULTIPLY'
    patina.inputs[0].default_value = 0.36
    links.new(clean_color, patina.inputs[1])
    links.new(tint.outputs[0], patina.inputs[2])
    links.new(patina.outputs[0], bsdf.inputs['Base Color'])
    # Legacy sails have a notably shaded reverse side; preserve that contrast.
    nodes, links = cloth.node_tree.nodes, cloth.node_tree.links
    bsdf = nodes['Principled BSDF']
    original_color = bsdf.inputs['Base Color'].links[0].from_socket
    dim = nodes.new('ShaderNodeMixRGB')
    dim.blend_type = 'MULTIPLY'
    dim.inputs[0].default_value = 1
    dim.inputs[2].default_value = (0.55, 0.55, 0.55, 1)
    links.new(original_color, dim.inputs[1])
    sides = nodes.new('ShaderNodeMixRGB')
    links.new(nodes.new('ShaderNodeNewGeometry').outputs['Backfacing'], sides.inputs[0])
    links.new(original_color, sides.inputs[1])
    links.new(dim.outputs[0], sides.inputs[2])
    links.new(sides.outputs[0], bsdf.inputs['Base Color'])
    thread = new_material('linen seams', None, 1, (0.40, 0.36, 0.26), 1)
    rope = new_material('tarred shrouds', None, 1, (0.055, 0.047, 0.032), 1)
    running = new_material('hemp lines', None, 1, (0.30, 0.25, 0.16), 1)
    parts = []
    for name in sorted(keep):
        obj = bpy.data.objects[name]
        obj.parent = None
        obj.animation_data_clear()
        # Bake world coordinates, then centre the hull rather than its original mast.
        transform = Matrix.Translation((0.05, 0.8, 0)) @ matrices[name]
        obj.data = obj.data.copy()
        obj.data.transform(transform)
        obj.matrix_world = Matrix.Identity(4)
        obj.hide_render = obj.hide_viewport = False
        obj.parent = pivot
        for slot in obj.material_slots:
            old = slot.material.name if slot.material else ''
            slot.material = (deck if old in ('deck', 'deck_constr') else
                             black if old == 'hull_top' else brass if old == 'hull_top_details' else
                             iron if old in ('cannons', 'metal.001') else wood)
        if obj.type == 'MESH':
            bm = bmesh.new()
            bm.from_mesh(obj.data)
            bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces),
                                  plane_co=(0, 0, 0), plane_no=(0, 0, 1), clear_inner=True)
            bm.to_mesh(obj.data)
            bm.free()
        parts.append(obj)
    # Main mast + square lower course/topsail; the aft mast/gaff and three jibs
    # are essential silhouette details visible in the original eight views.
    main_y, aft_y = 0.0, -1.72
    spar('main mast', (0, main_y, 0.7), (0, main_y, 5.85), 0.045, wood, pivot)
    spar('aft mast', (0, aft_y, 0.85), (0, aft_y, 3.55), 0.027, wood, pivot)
    spar('bowsprit', (0, 1.25, 0.85), (0, 3.78, 1.25), 0.025, wood, pivot)
    for index, (width, bottom, top) in enumerate(((2.4, 1.75, 4.05), (1.85, 4.28, 5.5))):
        def point(u, v, width=width, bottom=bottom, top=top):
            x = (u - 0.5) * width * (0.92 + 0.08 * v + 0.07 * math.sin(math.pi * v))
            y = -0.06 - 0.52 * math.sin(math.pi * u) ** 0.8 * math.sin(math.pi * v) ** 0.85
            y += 0.020 * math.sin(u * math.pi * 20 + 0.35 * math.sin(v * math.pi * 3)) * math.sin(math.pi * v)
            z = bottom + (top - bottom) * v - 0.10 * math.sin(math.pi * u) * (1 - v)
            z += 0.018 * math.sin(u * math.pi * 6) * (1 - v)
            return (x, y, z)
        surface('lower course' if index == 0 else 'topsail', point, cloth, thread, pivot)
        spar('yard', (-width * 0.55, -0.05, top), (width * 0.55, -0.05, top), 0.023, wood, pivot)
        for side in (-1, 1):
            line('yard brace', [(side * width * 0.55, -0.05, top), (side * 0.65, -1.4, 0.95)], 0.008, running, pivot)
            line('clew line', [point(0 if side < 0 else 1, 0), (side * 0.62, 0.55, 0.9)], 0.009, running, pivot)
    # Aft sail lies along the hull, visible when the square sails are edge-on.
    def aft_point(u, v):
        y = -1.73 + u * 1.22
        z = 1.35 + v * (1.8 - u * 0.35)
        x = -0.045 - 0.28 * math.sin(math.pi * u) * math.sin(math.pi * v)
        x += 0.015 * math.sin(u * math.pi * 14) * math.sin(math.pi * v)
        return (x, y, z)
    surface('aft gaff sail', aft_point, cloth, thread, pivot)
    spar('aft gaff', aft_point(0, 1), aft_point(1, 1), 0.018, wood, pivot)
    # Staggered triangular headsails, with curved/bellied cloth and bolt ropes.
    for index, (a, b, c) in enumerate((
            ((0.02, 0.3, 4.2), (0.02, 0.90, 1.85), (0.02, 1.62, 1.45)),
            ((-0.02, 0.90, 3.5), (-0.02, 1.90, 1.4), (-0.02, 2.70, 1.30)),
            ((0.015, 1.70, 2.8), (0.015, 2.85, 1.32), (0.015, 3.72, 1.25)))):
        def jib_point(u, v, a=Vector(a), b=Vector(b), c=Vector(c)):
            foot = b.lerp(c, u)
            p = foot.lerp(a, v)
            p.x -= 0.30 * math.sin(math.pi * u) * math.sin(math.pi * v)
            p.x += 0.012 * math.sin(u * math.pi * 12) * math.sin(math.pi * v)
            return tuple(p)
        surface('jib %d' % index, jib_point, cloth, thread, pivot, reverse=True)
        line('forestay', [a, c], 0.008, rope, pivot)
        line('jib sheet', [b, (0.6, 0.8, 0.85)], 0.007, running, pivot)
    # Shrouds and individually modelled ratlines: preserve the fine dense rig.
    for side in (-1, 1):
        for bottom_y in (-0.9, -0.6, -0.3, 0.0, 0.3, 0.6):
            line('main shroud', [(side * 0.67, bottom_y, 0.9), (side * 0.035, 0, 4.0)], 0.009, rope, pivot)
        for index in range(1, 17):
            t = index / 18
            x = side * (0.67 * (1 - t) + 0.035 * t)
            z = 0.9 + 3.1 * t
            line('ratline', [(x, -0.9 * (1 - t), z), (x, 0.6 * (1 - t), z)], 0.005, rope, pivot)
        for bottom_y in (-2.12, -1.6, -1.25):
            line('aft shroud', [(side * 0.6, bottom_y, 0.95), (0, aft_y, 3.1)], 0.007, rope, pivot)
        line('backstay', [(0, 0, 5.82), (side * 0.6, -2.05, 1.0)], 0.008, rope, pivot)
    line('mast stay', [(0, 0, 4.1), (0, aft_y, 3.5), (0, -2.2, 1.0)], 0.009, rope, pivot)
    # Small mast bands and cleats remain visible at HD zoom.
    for z in (0.85, 1.25, 2.0, 3.2, 4.05, 4.2, 5.5):
        spar('mast band', (0, 0, z - 0.018), (0, 0, z + 0.018), 0.052, iron, pivot)
    # Avoid the oversized cabin of the rejected preview: original low aft deck only.
    for x in (-0.42, 0.42):
        spar('deck bollard', (x, -1.95, 0.95), (x, -1.95, 1.12), 0.03, wood, pivot)
    # Render a small blue pennant, not the former pirate flag.
    flag_mat = new_material('blue pennant', None, 1, (0.08, 0.25, 0.52), 1)
    def pennant(u, v):
        return (0.01, 0.45 * u, 5.75 + (v - 0.5) * 0.18 * (1 - u))
    surface('pennant', pennant, flag_mat, running, pivot)
    flag_parts = [o for o in pivot.children if o.name.startswith('pennant')]
    # Neutral base plus owner-colour alpha mask; no baked-in player colour.
    neutral_flag = new_material('neutral pennant', None, 1, (0.6, 0.6, 0.6), 1)
    mask_material = bpy.data.materials.new('owner mask')
    mask_material.use_nodes = True
    mask_nodes = mask_material.node_tree.nodes
    mask_nodes.clear()
    mask_output = mask_nodes.new('ShaderNodeOutputMaterial')
    emission = mask_nodes.new('ShaderNodeEmission')
    emission.inputs[0].default_value = (1, 0, 1, 1)
    mask_material.node_tree.links.new(emission.outputs[0], mask_output.inputs['Surface'])
    holdout_material = bpy.data.materials.new('mask occluder')
    holdout_material.use_nodes = True
    holdout_nodes = holdout_material.node_tree.nodes
    holdout_nodes.clear()
    holdout_output = holdout_nodes.new('ShaderNodeOutputMaterial')
    holdout = holdout_nodes.new('ShaderNodeHoldout')
    holdout_material.node_tree.links.new(holdout.outputs[0], holdout_output.inputs['Surface'])
    for o in flag_parts:
        for slot in o.material_slots:
            slot.material = neutral_flag
    camera_data = bpy.data.cameras.new('camera')
    camera_data.type = 'ORTHO'
    camera_data.ortho_scale = 9.1
    camera = bpy.data.objects.new('camera', camera_data)
    scene.collection.objects.link(camera)
    camera.rotation_euler = (math.radians(60), 0, math.radians(45))
    camera.location = camera.rotation_euler.to_matrix() @ Vector((0, 9.1 / 4, 40))
    scene.camera = camera
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    scene.collection.objects.link(sun)
    sun.rotation_euler = (0.02, -0.549, 2.051)
    sun.data.energy = 3.0
    sun.data.color = (1, 0.94, 0.84)
    sun.data.angle = math.radians(5)
    world = bpy.data.worlds.new('sky')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (0.65, 0.72, 0.85, 1)
    world.node_tree.nodes['Background'].inputs[1].default_value = 0.4
    scene.world = world
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = False
    scene.render.resolution_x = scene.render.resolution_y = 768
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.use_stamp = False
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    out = Path(args.out)
    report = {'source': str(source.relative_to(ROOT)), 'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
              'kind': 'refined faithful reconstruction: fuller weathered sails, subdued hull trim', 'original_source_found': False,
              'native_size': [384, 384], 'logical_size': [192, 192], 'legacy_parts': sorted(keep), 'frames': []}
    for rotation in ((45, 135) if args.preview else range(0, 360, 45)):
        pivot.rotation_euler.z = math.radians(rotation - 45)
        path = out / 'idle' / str(rotation) / '0@2x.png'
        path.parent.mkdir(parents=True, exist_ok=True)
        for action in ('idle', 'color_idle'):
            # Mask render keeps the mast/body as transparent occluders, so it
            # cannot paint over rigging in front of the pennant.
            originals = {o.name: [slot.material for slot in o.material_slots] for o in pivot.children}
            if action == 'color_idle':
                for o in pivot.children:
                    for slot in o.material_slots:
                        slot.material = mask_material if o in flag_parts else holdout_material
            path = out / action / str(rotation) / '0@2x.png'
            path.parent.mkdir(parents=True, exist_ok=True)
            scene.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)
            image = bpy.data.images.load(str(path))
            image.scale(384, 384)
            image.save()
            bpy.data.images.remove(image)
            strip_png_text(str(path))
            report['frames'].append(str(path.relative_to(ROOT)))
            for o in pivot.children:
                for slot, material in zip(o.material_slots, originals[o.name]):
                    slot.material = material
    (out / 'manifest.json').write_text(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
