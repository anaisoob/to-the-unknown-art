# SPDX-License-Identifier: GPL-2.0-or-later
"""Render the original Janexx cattle animation at native 2x in Blender 2.79.

Run from factory startup with --python (no .blend argument needed). Install the
original density map at its saved path BEFORE loading the source: loading with a
missing mask silently caches zero grass hairs, and later image.reload is too late.
"""
import argparse
import hashlib
import json
import math
import os
import sys

import bpy

ROOT = 'external/uh-gfx/pioneer-static'
SOURCE = ROOT + '/cattlerun.blend'
RESOURCE_NAMES = ('Unbenannt-1.jpg', 'cow_fur.png', 'cow_fur2.png', 'dirt1.png',
                  'grass.png', 'grass_density.png', 'imgp5498_seamless.jpg', 'skin4.png')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', default=ROOT + '/cattlerun-native')
    parser.add_argument('--angles', type=int, nargs='+', default=[45, 135, 225, 315])
    parser.add_argument('--threads', type=int, default=4)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    assert bpy.app.version < (2, 80, 0)
    assert len(set(args.angles)) == len(args.angles) and set(args.angles) <= {45, 135, 225, 315}
    data = open(SOURCE, 'rb').read()
    assert hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest() == '20907eaf09cf74298b4a23b6f8fde0eeba12e2e4'
    os.makedirs(ROOT + '/textures', exist_ok=True)
    for name in RESOURCE_NAMES:
        resource = open(ROOT + '/cattlerun-resources/' + name, 'rb').read()
        target = ROOT + '/textures/' + name
        if os.path.exists(target):
            assert open(target, 'rb').read() == resource, target
        else:
            with open(target, 'wb') as handle:
                handle.write(resource)
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(SOURCE))
    scene = bpy.context.scene
    assert scene.render.engine == 'BLENDER_RENDER'
    assert (scene.render.resolution_x, scene.render.resolution_y) == (192, 192)
    for image in bpy.data.images:
        if image.source == 'FILE' and not image.packed_file:
            path = os.path.abspath(ROOT + '/cattlerun-resources/' + os.path.basename(image.filepath))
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
    # Keep the saved ground material: grass above it comes from the original hair.
    assert not bpy.data.materials['grass'].use_textures[0]
    assert bpy.data.materials['grass'].use_textures[1]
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
        report = {'action_set': 'as_cattlerun0', 'source': os.path.abspath(SOURCE),
                  'source_sha256': hashlib.sha256(data).hexdigest(), 'native_pixels': [384, 384],
                  'logical_pixels': [192, 192], 'original_pixels': [192, 192], 'frames': []}
        for frame in range(150):
            scene.frame_set(frame)
            rig.rotation_euler.z = original_rotation - math.radians(angle - 45)
            scene.update()
            path = os.path.abspath(os.path.join(args.out, 'as_cattlerun0', 'work', str(angle), '{:03d}@2x.png'.format(frame)))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            scene.render.filepath = path
            bpy.ops.render.render(write_still=True)
            report['frames'].append({'action': 'work', 'rotation': angle, 'index': frame,
                                     'source_frame': frame, 'path': path,
                                     'sha256': hashlib.sha256(open(path, 'rb').read()).hexdigest()})
            if frame % 25 == 0:
                print('CATTLE_PROGRESS angle={} frame={}/150'.format(angle, frame + 1), flush=True)
        for action in ('idle', 'idle_full'):
            path = os.path.abspath(os.path.join(args.out, 'as_cattlerun0', action, str(angle), '000@2x.png'))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'wb') as handle:
                handle.write(open(os.path.join(args.out, 'as_cattlerun0', 'work', str(angle), '000@2x.png'), 'rb').read())
            report['frames'].append({'action': action, 'rotation': angle, 'index': 0,
                                     'source_frame': 0, 'path': path,
                                     'sha256': hashlib.sha256(open(path, 'rb').read()).hexdigest()})
        with open(os.path.join(args.out, 'as_cattlerun0', 'manifest-{}.json'.format(angle)), 'w') as handle:
            handle.write(json.dumps(report, indent=2) + '\n')
        combined.extend(report['frames'])
    if set(args.angles) == {45, 135, 225, 315}:
        report['frames'] = combined
        with open(os.path.join(args.out, 'as_cattlerun0', 'manifest.json'), 'w') as handle:
            handle.write(json.dumps(report, indent=2) + '\n')
    print('PASS: native original cattle frames rendered for {}'.format(args.angles))


if __name__ == '__main__':
    main()
