# SPDX-License-Identifier: GPL-2.0-or-later
"""Render Janexx's original sheep pasture at native 2x in Blender 2.79.

Preserve the original first-frame quirk: work000 uses source0 at45deg, source199
in other headings. Idle always uses source0. Source1..199 map directly to work.
"""
import argparse
import hashlib
import json
import math
import os
import sys

import bpy

ROOT = 'external/uh-gfx/pioneer-static'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', default=ROOT + '/pasture-native')
    parser.add_argument('--angles', type=int, nargs='+', default=[45, 135, 225, 315])
    parser.add_argument('--threads', type=int, default=4)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    assert bpy.app.version < (2, 80, 0)
    assert len(set(args.angles)) == len(args.angles) and set(args.angles) <= {45, 135, 225, 315}
    data = open(bpy.data.filepath, 'rb').read()
    assert hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest() == '3a73eb50eb602da7f6a1f1965fd3daa3048911cd'
    scene = bpy.context.scene
    assert scene.render.engine == 'BLENDER_RENDER'
    assert (scene.render.resolution_x, scene.render.resolution_y) == (192, 192)
    assert scene.frame_current == 0
    for material in bpy.data.materials:
        for index, slot in enumerate(material.texture_slots):
            if slot and material.use_textures[index] and slot.texture and slot.texture.type == 'IMAGE':
                assert slot.texture.image and slot.texture.image.packed_file, material.name
        if not material.strand.use_blender_units:
            material.strand.root_size *= 2
            material.strand.tip_size *= 2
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
        report = {'action_set': 'as_pasture0', 'source': bpy.data.filepath,
                  'source_sha256': hashlib.sha256(data).hexdigest(), 'native_pixels': [384, 384],
                  'logical_pixels': [192, 192], 'original_pixels': [192, 192], 'frames': []}
        for frame in range(200):
            scene.frame_set(frame)
            rig.rotation_euler.z = original_rotation - math.radians(angle - 45)
            scene.update()
            action = 'idle' if frame == 0 else 'work'
            path = os.path.abspath(os.path.join(args.out, 'as_pasture0', action, str(angle), '{:03d}@2x.png'.format(frame)))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            scene.render.filepath = path
            bpy.ops.render.render(write_still=True)
            report['frames'].append({'action': action, 'rotation': angle, 'index': frame,
                                     'source_frame': frame, 'path': path,
                                     'sha256': hashlib.sha256(open(path, 'rb').read()).hexdigest()})
            if frame % 25 == 0:
                print('PASTURE_PROGRESS angle={} frame={}/200'.format(angle, frame + 1), flush=True)
        path = os.path.abspath(os.path.join(args.out, 'as_pasture0', 'work', str(angle), '000@2x.png'))
        donor_action, source_frame = ('idle', 0) if angle == 45 else ('work', 199)
        donor = os.path.join(args.out, 'as_pasture0', donor_action, str(angle), '{:03d}@2x.png'.format(source_frame))
        with open(path, 'wb') as handle:
            handle.write(open(donor, 'rb').read())
        report['frames'].append({'action': 'work', 'rotation': angle, 'index': 0,
                                 'source_frame': source_frame, 'path': path,
                                 'sha256': hashlib.sha256(open(path, 'rb').read()).hexdigest()})
        with open(os.path.join(args.out, 'as_pasture0', 'manifest-{}.json'.format(angle)), 'w') as handle:
            handle.write(json.dumps(report, indent=2) + '\n')
        combined.extend(report['frames'])
    if set(args.angles) == {45, 135, 225, 315}:
        report['frames'] = combined
        with open(os.path.join(args.out, 'as_pasture0', 'manifest.json'), 'w') as handle:
            handle.write(json.dumps(report, indent=2) + '\n')
    print('PASS: native original pasture frames rendered for {}'.format(args.angles))


if __name__ == '__main__':
    main()
