# SPDX-License-Identifier: GPL-2.0-or-later
"""Render Janexx's original four stump layers at native 2x in Blender 2.79."""
import argparse
import hashlib
import json
import math
import os
import sys

import bpy


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', default='external/uh-gfx/pioneer-static/treestumps-native')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    assert bpy.app.version < (2, 80, 0)
    data = open(bpy.data.filepath, 'rb').read()
    assert hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest() == '079c12a4e91cd7ffc1132af910ee3033336c68fd'
    scene = bpy.context.scene
    assert scene.render.engine == 'BLENDER_RENDER'
    assert (scene.render.resolution_x, scene.render.resolution_y) == (64, 64)
    assert all(i.packed_file for i in bpy.data.images if i.source == 'FILE')
    scene.render.resolution_x = scene.render.resolution_y = 128
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.alpha_mode = 'TRANSPARENT'
    scene.render.use_stamp = False
    scene.render.threads_mode, scene.render.threads = 'FIXED', 4
    rig = bpy.data.objects['Empty']
    assert scene.camera.parent == rig
    original_rotation = rig.rotation_euler.z
    report = {'source': bpy.data.filepath, 'source_sha256': hashlib.sha256(data).hexdigest(),
              'native_pixels': [128, 128], 'logical_pixels': [64, 64], 'frames': []}
    for variant in range(4):
        scene.layers = [i == variant for i in range(20)]
        for layer in scene.render.layers:
            layer.layers = list(scene.layers)
            layer.layers_exclude = [False] * 20
        name = 'as_treestumps' + str(variant)
        for index, angle in enumerate((45, 135, 225, 315)):
            rig.rotation_euler.z = original_rotation - math.pi * index / 2
            scene.update()
            path = os.path.abspath(os.path.join(args.out, name, 'idle', str(angle), '0@2x.png'))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            scene.render.filepath = path
            bpy.ops.render.render(write_still=True)
            report['frames'].append({'action_set': name, 'rotation': angle, 'source_layer': variant,
                                     'path': path, 'sha256': hashlib.sha256(open(path, 'rb').read()).hexdigest()})
    with open(os.path.join(args.out, 'manifest.json'), 'w') as handle:
        handle.write(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
