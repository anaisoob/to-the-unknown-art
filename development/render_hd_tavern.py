# SPDX-License-Identifier: GPL-2.0-or-later
"""Render approved tavern C at native 2x with its restored warm wall material.

Run in Blender 2.79 Internal with the original Kaschte tavern source. Preserve
all geometry, other materials and camera/light rig. Symmetric padding retains
the original 128-square world density while avoiding clipped roof/shadows.
"""
import argparse
import hashlib
import json
import math
import os
import sys

import bpy


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', default='external/uh-gfx/pioneer-static/tavern-native')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    assert bpy.app.version < (2, 80, 0)
    assert os.path.basename(bpy.data.filepath) == 'tavern-kaschte.blend'
    source_bytes = open(bpy.data.filepath, 'rb').read()
    assert hashlib.sha1(b'blob ' + str(len(source_bytes)).encode() + b'\0' + source_bytes).hexdigest() == '1d9d906c561b46c1632a97f7d3318775e59c4385'
    scene = bpy.context.scene
    assert scene.render.engine == 'BLENDER_RENDER'
    # The active historic wood photo is absent from the archive. Approved C
    # restores its warm SD-like wall palette with native procedural fine grain.
    material = bpy.data.materials['Material.002']
    material.diffuse_color = (.74, .65, .43)
    texture = bpy.data.textures.new('Restored warm plaster fine grain', type='CLOUDS')
    texture.noise_scale = .055
    texture.noise_depth = 2
    slot = material.texture_slots[0]
    slot.texture = texture
    slot.texture_coords = 'ORCO'
    slot.color = (.57, .49, .32)
    slot.diffuse_color_factor = .30
    material.use_textures[0] = True
    resources = os.path.abspath('external/uh-gfx/pioneer-static/tavern-resources')
    for image in bpy.data.images:
        if image.source == 'FILE' and not image.packed_file:
            path = os.path.join(resources, os.path.basename(image.filepath))
            if os.path.isfile(path):
                image.filepath = path
                image.reload()
    for material in bpy.data.materials:
        for index, slot in enumerate(material.texture_slots):
            if slot and material.use_textures[index] and slot.texture and slot.texture.type == 'IMAGE':
                image = slot.texture.image
                assert image and (image.packed_file or os.path.isfile(bpy.path.abspath(image.filepath))), material.name
        if not material.strand.use_blender_units:
            material.strand.root_size *= 2
            material.strand.tip_size *= 2
    assert (scene.render.resolution_x, scene.render.resolution_y) == (128, 128)
    scene.camera.data.sensor_fit = 'VERTICAL'
    scene.camera.data.ortho_scale *= 160 / 128
    scene.camera.data.shift_y *= 128 / 160
    scene.render.resolution_x, scene.render.resolution_y = 384, 320
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.alpha_mode = 'TRANSPARENT'
    scene.render.use_stamp = False
    scene.render.use_antialiasing = True
    scene.render.antialiasing_samples = '16'
    scene.render.threads_mode, scene.render.threads = 'FIXED', 4
    rig = scene.camera.parent
    assert rig and rig.name == 'render_setup_center'
    original_rotation = rig.rotation_euler.z
    name = 'as_tavern0'
    report = {'source': bpy.data.filepath, 'source_sha256': hashlib.sha256(source_bytes).hexdigest(),
              'action_set': name, 'native_pixels': [384, 320], 'logical_pixels': [192, 160],
              'original_logical_pixels': [128, 128], 'approved_variant': 'C', 'frames': []}
    for index, angle in enumerate((45, 135, 225, 315)):
        rig.rotation_euler.z = original_rotation - math.radians(index * 90)
        scene.update()
        path = os.path.abspath(os.path.join(args.out, name, 'idle', str(angle), '0@2x.png'))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        report['frames'].append({'rotation': angle, 'path': path,
                                 'sha256': hashlib.sha256(open(path, 'rb').read()).hexdigest()})
    with open(os.path.join(args.out, name, 'manifest.json'), 'w') as handle:
        handle.write(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
