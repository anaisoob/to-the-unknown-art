# SPDX-License-Identifier: GPL-2.0-or-later
"""Render approved faithful riidom pioneer house using Blender 2.79 Internal.

Open external/uh-gfx/residential/riidom/extracted/uh_pioneer_house_01_A.blend.
Native output is staged outside game content; install_hd_pioneer.py validates it.
"""
import argparse
import hashlib
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', default='external/uh-gfx/residential/pioneer-native')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    assert bpy.app.version < (2, 80, 0)
    scene = bpy.context.scene
    assert scene.render.engine == 'BLENDER_RENDER'
    scene.render.resolution_x, scene.render.resolution_y = 384, 320
    scene.camera.data.sensor_fit = 'VERTICAL'
    scene.camera.data.ortho_scale = 2.83 * 160 / 128
    scene.camera.location += scene.camera.rotation_euler.to_matrix() * Vector((0, .7075, 0))
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.alpha_mode = 'TRANSPARENT'
    scene.render.use_stamp = False
    scene.render.use_antialiasing = True
    scene.render.antialiasing_samples = '16'
    scene.render.threads_mode, scene.render.threads = 'FIXED', 4
    for obj in scene.objects:
        for modifier in list(obj.modifiers):
            if modifier.type == 'PARTICLE_SYSTEM' and modifier.particle_system.settings.type == 'HAIR':
                obj.modifiers.remove(modifier)
    bpy.data.objects['Plane.003'].hide_render = True
    bpy.data.materials['Material.001'].use_only_shadow = True
    objects = [obj for obj in scene.objects if obj.type == 'MESH']
    originals = {obj.name: obj.matrix_world.copy() for obj in objects}
    for obj in objects:
        obj.parent = None
        obj.matrix_world = originals[obj.name]
    report = {'source': bpy.data.filepath,
              'source_sha256': hashlib.sha256(open(bpy.data.filepath, 'rb').read()).hexdigest(),
              'action_set': 'as_hut2', 'native_pixels': [384, 320],
              'logical_pixels': [192, 160], 'frames': []}
    for index, angle in enumerate((45, 135, 225, 315)):
        rotation = Matrix.Rotation(math.radians(90 + index * 90), 4, 'Z')
        for obj in objects:
            obj.matrix_world = rotation * originals[obj.name]
            obj.matrix_world.translation.z += 1.22157
        path = os.path.abspath(os.path.join(args.out, 'idle', str(angle), '0@2x.png'))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        report['frames'].append({'rotation': angle, 'path': path,
                                 'sha256': hashlib.sha256(open(path, 'rb').read()).hexdigest()})
    with open(os.path.join(args.out, 'manifest.json'), 'w') as handle:
        handle.write(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
