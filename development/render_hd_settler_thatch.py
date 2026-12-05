# SPDX-License-Identifier: GPL-2.0-or-later
"""Reconstruct the thatch and well on Kaschte's original house."""
import argparse
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

ASSETS = Path(__file__).resolve().parents[1] / "external/uh-gfx/settler-thatch"
HEADINGS = (45, 135, 225, 315)


def remove_face_material(obj, index):
    mesh = bmesh.new()
    mesh.from_mesh(obj.data)
    faces = [face for face in mesh.faces if face.material_index == index]
    bmesh.ops.delete(mesh, geom=faces, context=5)
    mesh.to_mesh(obj.data)
    mesh.free()


def roof_material():
    material = bpy.data.materials.new('Hand laid thatch')
    material.diffuse_color = (.45, .29, .135)
    material.diffuse_intensity = .82
    material.specular_intensity = .07
    for name in ('diff', 'nor_gl'):
        texture = bpy.data.textures.new('Thatch ' + name, type='IMAGE')
        texture.image = bpy.data.images.load(str(ASSETS / ('thatch_roof_angled_' + name + '_2k.jpg')))
        texture.use_mipmap = True
        slot = material.texture_slots.add()
        slot.texture = texture
        slot.texture_coords = 'UV'
        if name == 'diff':
            slot.blend_type = 'MIX'
            slot.diffuse_color_factor = .58
        else:
            texture.use_normal_map = True
            slot.use_map_color_diffuse = False
            slot.use_map_normal = True
            slot.normal_factor = .34
    return material


def thatch_panel(scene, name, corners, material, seed):
    eave_a, eave_b, ridge_a, ridge_b = corners
    fall = eave_a - ridge_a
    across = eave_b - eave_a
    normal = across.cross(-fall).normalized()
    if normal.z < 0:
        normal = -normal
    size = across.length
    runs = max(15, round(size * 54))
    depth = 14
    rng = random.Random(seed)
    eave_offsets = [rng.uniform(-.024, .024) for _ in range(runs + 1)]
    surface_offsets = [rng.uniform(-.006, .006) for _ in range(runs + 1)]
    verts, faces, uvs = [], [], []
    for row in range(depth + 1):
        t = row / depth
        for col in range(runs + 1):
            u = col / runs
            along_eave = eave_a.lerp(eave_b, u)
            along_ridge = ridge_a.lerp(ridge_b, u)
            course = (t * 6 + .11 * math.sin(u * 15 + seed)) % 1
            padding = .023 + surface_offsets[col] + .011 * course
            point = along_ridge.lerp(along_eave, t) + normal * padding
            point += fall.normalized() * (t**8) * (.018 + eave_offsets[col])
            # The two slopes overlap underneath the hand-laid ridge instead
            # of separating when the surface is raised above the old mesh.
            point -= fall.normalized() * .025 * ((1 - t)**8)
            verts.append(tuple(point))
            uvs.append((size * u * 1.10 + seed * .23, -fall.length * t * 1.10 + course * .037))
    for row in range(depth):
        for col in range(runs):
            i = row * (runs + 1) + col
            face = (i, i + 1, i + runs + 2, i + runs + 1)
            if (Vector(verts[face[1]]) - Vector(verts[face[0]])).cross(
                    Vector(verts[face[2]]) - Vector(verts[face[0]])).z < 0:
                face = tuple(reversed(face))
            faces.append(face)
    # Give the edge a bundled profile in the views that look across the eave.
    edge = depth * (runs + 1)
    for col in range(runs + 1):
        x, y, z = verts[edge + col]
        verts.append((x, y, z - .023 - eave_offsets[col] * .26))
        u, v = uvs[edge + col]
        uvs.append((u, v - .019))
    for col in range(runs):
        a = edge + col
        b = a + runs + 1
        face = (a, b, b + 1, a + 1)
        edge_normal = (Vector(verts[b]) - Vector(verts[a])).cross(
            Vector(verts[b + 1]) - Vector(verts[a]))
        faces.append(face if edge_normal.dot(fall) > 0 else tuple(reversed(face)))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.uv_textures.new()
    uv_layer = mesh.uv_layers.active
    for poly in mesh.polygons:
        poly.use_smooth = True
        for index in poly.loop_indices:
            uv_layer.data[index].uv = uvs[mesh.loops[index].vertex_index]
    obj = bpy.data.objects.new(name, mesh)
    scene.objects.link(obj)
    mesh.materials.append(material)


def world_points(obj, face_index, corners):
    poly = obj.data.polygons[face_index]
    points = [obj.matrix_world * obj.data.vertices[v].co for v in poly.vertices]
    return [points[i] for i in corners]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=ASSETS / 'native')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    scene = bpy.context.scene
    material = roof_material()
    main_house = scene.objects['Cube']
    wing = scene.objects['Cube.007']
    well = scene.objects['well.001']
    for name, obj, face, indices in (
        ('Main left slope', main_house, 14, (1, 2, 0, 3)),
        ('Main right slope', main_house, 15, (0, 3, 1, 2)),
        ('Wing near slope', wing, 918, (0, 1, 3, 2)),
        ('Wing far slope', wing, 919, (3, 2, 0, 1)),
    ):
        thatch_panel(scene, name, world_points(obj, face, indices), material, face)
    remove_face_material(wing, 5)
    for name in ('roof tile', 'house_chimney', 'Window.001', 'Cube.008', 'Cube.009',
                 'Cube.010', 'Cube.011', 'Cube.491'):
        scene.objects[name].hide_render = True

    # The SD well keeps the original round stone shaft and a smaller shingled
    # cover. Use the existing rafters as the envelope of the new roof.
    original_well_center = Vector((.695, .699, 0))
    target_well_center = Vector((.829, .862, 0))
    scale = .51
    for face, indices in ((44253, (3, 2, 0, 1)), (44264, (1, 2, 0, 3))):
        corners = [(p - original_well_center) * scale + target_well_center
                   for p in world_points(well, face, indices)]
        thatch_panel(scene, 'Well roof', corners, material, face)
    remove_face_material(well, 5)
    well.animation_data_clear()
    well.scale *= scale
    well.location = (well.location - original_well_center) * scale + target_well_center

    # Use the archived diffuse colors and a small increase in fill to approach
    # the lighter plaster and beam contrast of the current in-game views.
    scene.objects['ambient'].data.energy = .40
    for m in (bpy.data.materials['CLAY'], bpy.data.materials['CLAY.001']):
        m.diffuse_color = (.87, .65, .34)
    for m in bpy.data.materials:
        if not m.strand.use_blender_units:
            m.strand.root_size *= 2
            m.strand.tip_size *= 2
    for obj in scene.objects:
        for psys in obj.particle_systems:
            psys.settings.render_step = max(3, psys.settings.render_step)

    rig = scene.camera.parent
    initial_angle = rig.rotation_euler.z
    scene.render.resolution_x = scene.render.resolution_y = 256
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.alpha_mode = 'TRANSPARENT'
    scene.render.use_stamp = False
    scene.render.use_antialiasing = True
    scene.render.antialiasing_samples = '16'
    out = args.out.absolute()
    out.mkdir(parents=True, exist_ok=True)
    for index, angle in enumerate(HEADINGS):
        rig.rotation_euler.z = initial_angle - math.radians(index * 90)
        scene.update()
        scene.render.filepath = str(out / '{:d}.png'.format(angle))
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
