# SPDX-License-Identifier: GPL-2.0-or-later
"""Render the original Janexx/Wentam windmill natively in Blender 2.79 Internal.

The saved original render script starts on frame 34, then renders frames 1..34.
Preserve that duplicate endpoint, both original animated objects, and identical
idle/idle_full/work000 poses. Symmetric padding preserves the original density.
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
    parser.add_argument('--out', default='external/uh-gfx/pioneer-static/windmill-native')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    assert bpy.app.version < (2, 80, 0)
    data = open(bpy.data.filepath, 'rb').read()
    assert hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest() == 'dd288fbaa5f15ff1565a5fa0f8502d7438647dcf'
    scene = bpy.context.scene
    assert scene.render.engine == 'BLENDER_RENDER'
    assert scene.frame_current == 34
    assert (scene.render.resolution_x, scene.render.resolution_y) == (128, 128)
    resources = os.path.abspath('external/uh-gfx/pioneer-static/windmill-resources')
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
    assert {obj.name for obj in scene.objects if obj.animation_data} == {'sails', 'wheel'}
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
    report = {'action_set': 'as_windmill0', 'source': bpy.data.filepath,
              'source_sha256': hashlib.sha256(data).hexdigest(), 'native_pixels': [384, 320],
              'logical_pixels': [192, 160], 'work_cycle_ms': 2000, 'frames': []}
    for view, angle in enumerate((45, 135, 225, 315)):
        rig.rotation_euler.z = original_rotation + math.radians(view * 90)
        for index in range(35):
            source_frame = 34 if index == 0 else index
            scene.frame_set(source_frame)
            scene.update()
            path = os.path.abspath(os.path.join(args.out, 'as_windmill0', 'work',
                                                str(angle), '{:03d}@2x.png'.format(index)))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            if index == 34:
                # Same evaluated pose; also keep PNG metadata byte-identical.
                first = os.path.join(os.path.dirname(path), '000@2x.png')
                with open(path, 'wb') as handle:
                    handle.write(open(first, 'rb').read())
            else:
                scene.render.filepath = path
                bpy.ops.render.render(write_still=True)
            report['frames'].append({'action': 'work', 'rotation': angle, 'index': index,
                                     'source_frame': source_frame, 'path': path,
                                     'sha256': hashlib.sha256(open(path, 'rb').read()).hexdigest()})
        # The SD idle, full, work000 and work034 images are pixel-identical.
        pixels = open(path, 'rb').read()
        for action in ('idle', 'idle_full'):
            idle = os.path.abspath(os.path.join(args.out, 'as_windmill0', action,
                                                str(angle), '000@2x.png'))
            os.makedirs(os.path.dirname(idle), exist_ok=True)
            with open(idle, 'wb') as handle:
                handle.write(pixels)
            report['frames'].append({'action': action, 'rotation': angle, 'index': 0,
                                     'source_frame': 34, 'path': idle,
                                     'sha256': hashlib.sha256(pixels).hexdigest()})
    with open(os.path.join(args.out, 'as_windmill0', 'manifest.json'), 'w') as handle:
        handle.write(json.dumps(report, indent=2) + '\n')
    print('PASS: 148 native windmill frames; original poses, materials and animation retained')


if __name__ == '__main__':
    main()
