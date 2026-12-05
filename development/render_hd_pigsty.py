# SPDX-License-Identifier: GPL-2.0-or-later
"""Render Janexx's original pigsty animation at native 2x in Blender 2.79.

The SD rendering script did not reset its first frame. Preserve the observed
mapping: work00 is source25 at45deg and source80 in other views; idle is source25.
"""
import argparse
import hashlib
import json
import math
import os
import sys

import bpy

ROOT = 'external/uh-gfx/pioneer-static'
SOURCE = ROOT + '/pigsty.blend'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', default=ROOT + '/pigsty-native')
    parser.add_argument('--angles', type=int, nargs='+', default=[45, 135, 225, 315])
    parser.add_argument('--threads', type=int, default=4)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    assert bpy.app.version < (2, 80, 0)
    assert len(set(args.angles)) == len(args.angles) and set(args.angles) <= {45, 135, 225, 315}
    data = open(bpy.data.filepath, 'rb').read()
    assert hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest() == '1d5c4e1184a988254e9db626223fb9c19d56d3e5'
    scene = bpy.context.scene
    assert scene.render.engine == 'BLENDER_RENDER'
    assert (scene.render.resolution_x, scene.render.resolution_y) == (192, 192)
    assert scene.frame_current == 80
    assert not any(obj.particle_systems for obj in scene.objects)
    for material in bpy.data.materials:
        for index, slot in enumerate(material.texture_slots):
            if slot and material.use_textures[index] and slot.texture and slot.texture.type == 'IMAGE':
                assert slot.texture.image and slot.texture.image.packed_file, material.name
    scene.render.resolution_x = scene.render.resolution_y = 384
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.alpha_mode = 'TRANSPARENT'
    scene.render.use_stamp = False
    scene.render.use_antialiasing = True
    scene.render.antialiasing_samples = '16'
    scene.render.threads_mode, scene.render.threads = 'FIXED', args.threads
    rig = scene.camera.parent
    assert rig and rig.name == 'Empty'
    original_rotation = rig.rotation_euler.z
    combined = []
    for angle in args.angles:
        report = {'action_set': 'as_pigsty0', 'source': bpy.data.filepath,
                  'source_sha256': hashlib.sha256(data).hexdigest(), 'native_pixels': [384, 384],
                  'logical_pixels': [192, 192], 'original_pixels': [192, 192], 'frames': []}
        for frame in range(1, 81):
            scene.frame_set(frame)
            rig.rotation_euler.z = original_rotation - math.radians(angle - 45)
            scene.update()
            path = os.path.abspath(os.path.join(args.out, 'as_pigsty0', 'work', str(angle), '{:02d}@2x.png'.format(frame)))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            scene.render.filepath = path
            bpy.ops.render.render(write_still=True)
            report['frames'].append({'action': 'work', 'rotation': angle, 'index': frame,
                                     'source_frame': frame, 'path': path,
                                     'sha256': hashlib.sha256(open(path, 'rb').read()).hexdigest()})
            if frame % 20 == 0:
                print('PIGSTY_PROGRESS angle={} source_frame={}/80'.format(angle, frame), flush=True)
        for action, source_frame, filename in (('work', 25 if angle == 45 else 80, '00@2x.png'),
                                                ('idle', 25, '0@2x.png')):
            path = os.path.abspath(os.path.join(args.out, 'as_pigsty0', action, str(angle), filename))
            donor = os.path.join(args.out, 'as_pigsty0', 'work', str(angle), '{:02d}@2x.png'.format(source_frame))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'wb') as handle:
                handle.write(open(donor, 'rb').read())
            report['frames'].append({'action': action, 'rotation': angle, 'index': 0,
                                     'source_frame': source_frame, 'path': path,
                                     'sha256': hashlib.sha256(open(path, 'rb').read()).hexdigest()})
        with open(os.path.join(args.out, 'as_pigsty0', 'manifest-{}.json'.format(angle)), 'w') as handle:
            handle.write(json.dumps(report, indent=2) + '\n')
        combined.extend(report['frames'])
    if set(args.angles) == {45, 135, 225, 315}:
        report['frames'] = combined
        with open(os.path.join(args.out, 'as_pigsty0', 'manifest.json'), 'w') as handle:
            handle.write(json.dumps(report, indent=2) + '\n')
    print('PASS: native original pigsty frames rendered for {}'.format(args.angles))


if __name__ == '__main__':
    main()
