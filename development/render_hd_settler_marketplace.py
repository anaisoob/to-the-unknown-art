# SPDX-License-Identifier: GPL-2.0-or-later
"""Render the approved settler marketplace with SD-style paths at native 2x resolution.

Open the recovered Viktoria source with Blender 2.79 Internal. The original
384x224 composition is kept at 768x448; no crop or canvas padding is needed.
"""
import argparse
import hashlib
import json
import math
import os
import sys

import bmesh
import bpy


def adapt_paths(scene):
    # The SD artwork has two projecting cross paths, not a closed outer ring.
    for name in ('ARoad.002', 'ARoad.003'):
        scene.objects[name].hide_render = True
    scene.objects['ARoad.001'].modifiers['Mirror'].show_render = False
    # Match the quieter, warm timber of the installed SD paths; keep the
    # source plank geometry and its procedural grain at native resolution.
    timber = bpy.data.materials['OakWhiteFreshZXY'].copy()
    timber.name = 'SD path warm timber'
    timber.diffuse_color = (.36, .23, .115)
    timber.specular_intensity = .025
    for slot in timber.texture_slots:
        if slot and slot.use_map_color_diffuse:
            slot.color = (.24, .14, .065)
            slot.diffuse_color_factor = .5
    for obj in scene.objects:
        if obj.name.startswith('ARoad'):
            obj.data = obj.data.copy()
            obj.data.materials[0] = timber
            # Narrow inter-plank gaps to the SD appearance. Preserve absolute
            # Array spacing and path endpoints rather than shortening the paths.
            xs = [vertex.co.x for vertex in obj.data.vertices]
            center = (min(xs) + max(xs)) / 2
            for vertex in obj.data.vertices:
                vertex.co.x = center + (vertex.co.x - center) * 1.16
            for modifier in obj.modifiers:
                if modifier.type == 'ARRAY' and modifier.use_relative_offset:
                    modifier.relative_offset_displace[0] /= 1.16
            # Rebuild legacy quad tessellation explicitly before Array/Mirror.
            mesh = bmesh.new()
            mesh.from_mesh(obj.data)
            bmesh.ops.triangulate(mesh, faces=list(mesh.faces))
            mesh.to_mesh(obj.data)
            mesh.free()
            obj.data.update(calc_tessface=True)
    # Keep original textured earth only beneath the well. The game terrain fills
    # the rest of the plaza; a shadow-only plane retains contact shadows there.
    ground = scene.objects['Ground']
    patch = ground.copy()
    patch.data = ground.data.copy()
    patch.name = 'SD well earth patch'
    scene.objects.link(patch)
    bm = bmesh.new()
    bm.from_mesh(patch.data)
    for co, normal in (((1.35, 0, 0), (-1, 0, 0)), ((2.70, 0, 0), (1, 0, 0)),
                       ((0, 1.30, 0), (0, -1, 0)), ((0, 2.65, 0), (0, 1, 0))):
        bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces),
                              plane_co=co, plane_no=normal, clear_outer=True, clear_inner=False)
    bm.to_mesh(patch.data)
    bm.free()
    # Fade the surviving dirt into the terrain around the well instead of
    # exposing the hard rectangular crop left by the archived full-plaza map.
    earth = patch.data.materials[0].copy()
    earth.name = 'SD well earth with soft edge'
    patch.data.materials[0] = earth
    reference = bpy.data.objects.new('SD well earth fade coordinates', None)
    reference.location = (2.0246377, 1.9255537, 0)
    reference.scale = (.74, .74, .74)
    scene.objects.link(reference)
    fade = bpy.data.textures.new('SD well earth edge fade', type='BLEND')
    fade.progression = 'SPHERICAL'
    fade.use_color_ramp = True
    fade.color_ramp.elements[0].position = 0
    fade.color_ramp.elements[0].color = (0, 0, 0, 0)
    fade.color_ramp.elements[1].position = .20
    fade.color_ramp.elements[1].color = (1, 1, 1, 1)
    slot = earth.texture_slots.add()
    slot.texture = fade
    slot.texture_coords = 'OBJECT'
    slot.object = reference
    slot.use_map_color_diffuse = False
    slot.use_map_alpha = True
    slot.blend_type = 'MULTIPLY'
    shadow = bpy.data.materials.new('SD plaza contact shadows')
    shadow.use_only_shadow = True
    ground.data.materials.clear()
    ground.data.materials.append(shadow)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', default='external/uh-gfx/pioneer-static/marketplace-settlers-native')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    assert bpy.app.version < (2, 80, 0)
    assert os.path.basename(bpy.data.filepath) == 'marketplace-settlers.blend'
    source_bytes = open(bpy.data.filepath, 'rb').read()
    assert hashlib.sha1(b'blob ' + str(len(source_bytes)).encode() + b'\0' + source_bytes).hexdigest() == '45981ae94f5fa2f0876205604d9a80a0ba4014e8'
    scene = bpy.context.scene
    assert scene.render.engine == 'BLENDER_RENDER'
    source_root = os.path.abspath('external/uh-gfx/pioneer-static/marketplace-settlers-resources')
    for image in bpy.data.images:
        if image.source == 'FILE' and not image.packed_file:
            candidate = os.path.join(source_root, os.path.basename(image.filepath))
            if os.path.isfile(candidate):
                image.filepath = candidate
                image.reload()
    for material in bpy.data.materials:
        for index, slot in enumerate(material.texture_slots):
            if slot and material.use_textures[index] and slot.texture and slot.texture.type == 'IMAGE':
                image = slot.texture.image
                assert image and (image.packed_file or image.source == 'GENERATED' or
                                  os.path.isfile(bpy.path.abspath(image.filepath))), material.name
        if not material.strand.use_blender_units:
            material.strand.root_size *= 2
            material.strand.tip_size *= 2
    assert (scene.render.resolution_x, scene.render.resolution_y) == (384, 224)
    scene.render.resolution_x, scene.render.resolution_y = 768, 448
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.alpha_mode = 'STRAIGHT' if bpy.app.version < (2, 66, 0) else 'TRANSPARENT'
    scene.render.use_stamp = False
    scene.render.use_antialiasing = True
    scene.render.antialiasing_samples = '16'
    scene.render.threads_mode, scene.render.threads = 'FIXED', 4
    adapt_paths(scene)
    rig = scene.objects['Empty']
    original_rotation = rig.rotation_euler.z
    action_set = 'as_mainsquare_timberframed0'
    report = {'source': bpy.data.filepath,
              'source_sha256': hashlib.sha256(open(bpy.data.filepath, 'rb').read()).hexdigest(),
              'action_set': action_set, 'native_pixels': [768, 448],
              'logical_pixels': [384, 224], 'frames': []}
    for index, angle in enumerate((45, 135, 225, 315)):
        rig.rotation_euler.z = original_rotation - math.radians(index * 90)
        scene.update()
        path = os.path.abspath(os.path.join(args.out, action_set, 'idle', str(angle), '0@2x.png'))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        report['frames'].append({'rotation': angle, 'source_rotation_degrees': index * 90,
                                 'path': path,
                                 'sha256': hashlib.sha256(open(path, 'rb').read()).hexdigest()})
    os.makedirs(args.out, exist_ok=True)
    with open(os.path.join(args.out, action_set, 'manifest.json'), 'w') as handle:
        handle.write(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
