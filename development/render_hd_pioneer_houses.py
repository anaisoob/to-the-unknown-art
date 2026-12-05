# SPDX-License-Identifier: GPL-2.0-or-later
"""Render both original pioneer houses at native2x in Blender 2.79 Internal.

Open external/uh-gfx/pioneer-static/pioneer-house-01.blend or02.blend and pass
-- --variant 0 or -- --variant 1. Preserve original materials,
valid grass HAIR and128-square world density on a padded native canvas.
"""
import argparse
import hashlib
import json
import math
import os
import sys

import bpy
from mathutils import Matrix


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--variant', type=int, choices=(0, 1), required=True)
    parser.add_argument('--out', default='external/uh-gfx/pioneer-static/pioneer-houses-native')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    assert bpy.app.version < (2, 80, 0)
    assert os.path.basename(bpy.data.filepath) == 'pioneer-house-{:02d}.blend'.format(args.variant + 1)
    scene = bpy.context.scene
    assert scene.render.engine == 'BLENDER_RENDER'
    # All active photo maps are packed. The absent legacy plank/moss references
    # in house02 are unused or disabled; never replace the original materials.
    for material in bpy.data.materials:
        for index, slot in enumerate(material.texture_slots):
            if slot and material.use_textures[index] and slot.texture and slot.texture.type == 'IMAGE':
                image = slot.texture.image
                assert image and (image.packed_file or os.path.isfile(bpy.path.abspath(image.filepath)))
        if not material.strand.use_blender_units:
            material.strand.root_size *= 2
            material.strand.tip_size *= 2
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
    objects = [obj for obj in scene.objects if obj.type in ('MESH', 'CURVE')]
    originals = {obj.name: obj.matrix_world.copy() for obj in objects}
    for obj in objects:
        obj.parent = None
        obj.matrix_world = originals[obj.name]
    name = 'as_hut' + str(args.variant)
    report = {'source': bpy.data.filepath,
              'source_sha256': hashlib.sha256(open(bpy.data.filepath, 'rb').read()).hexdigest(),
              'action_set': name, 'native_pixels': [384, 320],
              'logical_pixels': [192, 160], 'frames': []}
    initial_turn = 1 if args.variant == 0 else 0
    for index, angle in enumerate((45, 135, 225, 315)):
        turn = (index + initial_turn) * 90
        rotation = Matrix.Rotation(math.radians(turn), 4, 'Z')
        for obj in objects:
            obj.matrix_world = rotation * originals[obj.name]
        path = os.path.abspath(os.path.join(args.out, name, 'idle', str(angle), '0@2x.png'))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        report['frames'].append({'rotation': angle, 'source_rotation_degrees': turn, 'path': path,
                                 'sha256': hashlib.sha256(open(path, 'rb').read()).hexdigest()})
    with open(os.path.join(args.out, name, 'manifest.json'), 'w') as handle:
        handle.write(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
