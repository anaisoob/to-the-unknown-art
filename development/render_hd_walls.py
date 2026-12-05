# SPDX-License-Identifier: GPL-2.0-or-later
"""Render both original Janexx wall libraries at native 2x in Blender 2.79.

The original fifteen layer groups match the shipped canonical wall connections.
The wooden file is saved at icon resolution; its game canvas is 64x64, as
confirmed by reproducing the original SD frames before native rendering.
"""
import argparse
import hashlib
import json
import math
import os
import sys

import bpy

ACTIONS = ('a', 'ab', 'abc', 'abcd', 'abcde', 'abcdef', 'abcdefg',
           'abcdefgh', 'abcdeg', 'abce', 'abcef', 'abcf', 'abe', 'ac', 'single')
BLOBS = {'stone': 'dd2789dd510b9dbbea546f9999f3f3512e1696ae',
         'wooden': '531de09e2d79c2050b2e9e2bb4166e63ad337fca'}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--kind', choices=('stone', 'wooden'), required=True)
    parser.add_argument('--out', default='external/uh-gfx/hd-walls/native')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    assert bpy.app.version < (2, 80, 0)
    source = open(bpy.data.filepath, 'rb').read()
    assert hashlib.sha1(b'blob ' + str(len(source)).encode() + b'\0' + source).hexdigest() == BLOBS[args.kind]
    scene = bpy.context.scene
    assert scene.render.engine == 'BLENDER_RENDER'
    if args.kind == 'stone':
        moss = os.path.abspath('external/uh-gfx/pioneer-static/wall-moss.png')
        data = open(moss, 'rb').read()
        assert hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest() == '29b8fc83b4de060cfadee99622435d688b160ecf'
        bpy.data.images['moss.png'].filepath = moss
        bpy.data.images['moss.png'].reload()
    scene.render.resolution_x = scene.render.resolution_y = 128
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.alpha_mode = 'TRANSPARENT'
    scene.render.use_stamp = False
    scene.render.threads_mode, scene.render.threads = 'FIXED', 4
    name = 'as_claywall' if args.kind == 'stone' else 'as_wall'
    rig = bpy.data.objects['Empty']
    original_rotation = rig.rotation_euler.z
    report = {'action_set': name, 'source': bpy.data.filepath,
              'source_sha256': hashlib.sha256(source).hexdigest(),
              'native_pixels': [128, 128], 'logical_pixels': [64, 64], 'frames': []}
    for layer_index, action in enumerate(ACTIONS):
        scene.layers = [i == layer_index for i in range(20)]
        for layer in scene.render.layers:
            layer.layers = list(scene.layers)
            layer.layers_exclude = [False] * 20
        for index, angle in enumerate((45, 135, 225, 315)):
            rig.rotation_euler.z = original_rotation - math.pi * index / 2
            scene.update()
            path = os.path.abspath(os.path.join(args.out, name, action, str(angle), '0@2x.png'))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            scene.render.filepath = path
            bpy.ops.render.render(write_still=True)
            report['frames'].append({'action': action, 'rotation': angle, 'source_layer': layer_index,
                                     'path': path, 'sha256': hashlib.sha256(open(path, 'rb').read()).hexdigest()})
    with open(os.path.join(args.out, name, 'manifest.json'), 'w') as handle:
        handle.write(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
