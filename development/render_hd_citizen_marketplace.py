# SPDX-License-Identifier: GPL-2.0-or-later
"""Render the original citizen marketplace at faithful native 2x resolution.

Open the recovered Viktoria source with Blender 2.79 Internal. The original
384x224 composition is kept at 768x448; no crop or canvas padding is needed.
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
    parser.add_argument('--out', default='external/uh-gfx/pioneer-static/marketplace-citizens-janexx-native')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    assert bpy.app.version < (2, 80, 0)
    assert os.path.basename(bpy.data.filepath) == 'marketplace-citizens-janexx.blend'
    source_bytes = open(bpy.data.filepath, 'rb').read()
    assert hashlib.sha1(b'blob ' + str(len(source_bytes)).encode() + b'\0' + source_bytes).hexdigest() == 'ccaf0fb46294b633aa3c4882f7e8ef440a0fe312'
    scene = bpy.context.scene
    assert scene.render.engine == 'BLENDER_RENDER'
    source_root = os.path.abspath('external/uh-gfx/pioneer-static/marketplace-citizens-janexx-resources')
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
    rig = scene.objects['Empty']
    original_rotation = rig.rotation_euler.z
    action_set = 'as_mainsquare_stone0'
    report = {'source': bpy.data.filepath,
              'source_sha256': hashlib.sha256(open(bpy.data.filepath, 'rb').read()).hexdigest(),
              'action_set': action_set, 'native_pixels': [768, 448],
              'logical_pixels': [384, 224], 'frames': []}
    for index, angle in enumerate((45, 135, 225, 315)):
        rig.rotation_euler.z = original_rotation - math.radians(index * 90)
        scene.update()
        path = os.path.abspath(os.path.join(args.out, action_set, 'idle', str(angle), '000@2x.png'))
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
