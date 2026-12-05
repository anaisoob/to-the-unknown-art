# SPDX-License-Identifier: GPL-2.0-or-later
"""Render original stonemason building at native 2x with original materials.

Run in Blender 2.79 Internal with the original Janexx stonemason source. Preserve
all geometry and original materials and camera/light rig. Symmetric padding retains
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
    parser.add_argument('--out', default='external/uh-gfx/pioneer-static/stonemason-native')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    assert bpy.app.version < (2, 80, 0)
    assert os.path.basename(bpy.data.filepath) == 'stonemason.blend'
    source_bytes = open(bpy.data.filepath, 'rb').read()
    assert hashlib.sha1(b'blob ' + str(len(source_bytes)).encode() + b'\0' + source_bytes).hexdigest() == '9879e76a9701bcaddbf6295820f9cf77600b5460'
    scene = bpy.context.scene
    assert scene.render.engine == 'BLENDER_RENDER'
    resources = os.path.abspath('external/uh-gfx/pioneer-static/stonemason-resources')
    # Source is saved in its buildmenu scene (layer 2, 46px); layer 1 is the building.
    scene.layers = [i == 0 for i in range(20)]
    for layer in scene.render.layers:
        layer.layers = [i == 0 for i in range(20)]
    for image in bpy.data.images:
        if image.source == 'FILE' and not image.packed_file:
            path = os.path.join(resources, os.path.basename(image.filepath))
            if not os.path.isfile(path):
                path = os.path.abspath(os.path.join('external/uh-gfx/deposits/stone/textures/stone_pattern_70', os.path.basename(image.filepath)))
            if os.path.isfile(path):
                image.filepath = path
                image.reload()
    for material in bpy.data.materials:
        for index, slot in enumerate(material.texture_slots):
            if slot and material.use_textures[index] and slot.texture and slot.texture.type == 'IMAGE':
                image = slot.texture.image
                # Original gras material has an empty image slot; retain it unchanged.
                if image:
                    assert image.packed_file or os.path.isfile(bpy.path.abspath(image.filepath)), material.name
        if not material.strand.use_blender_units:
            material.strand.root_size *= 2
            material.strand.tip_size *= 2
    assert (scene.render.resolution_x, scene.render.resolution_y) == (46, 46)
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
    assert rig and rig.name == 'Empty'
    original_rotation = rig.rotation_euler.z
    name = 'as_stonemason0'
    report = {'source': bpy.data.filepath, 'source_sha256': hashlib.sha256(source_bytes).hexdigest(),
              'action_set': name, 'native_pixels': [384, 320], 'logical_pixels': [192, 160],
              'original_logical_pixels': [128, 128], 'appearance': 'faithful original model', 'frames': []}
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
