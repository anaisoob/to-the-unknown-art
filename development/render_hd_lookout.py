# SPDX-License-Identifier: GPL-2.0-or-later
"""Render the original lookout at native 2x with Blender 2.79 Internal.

Open external/uh-gfx/lookout/kaschte.blend. Stage native sprites under external/;
install_hd_lookout.py validates all four rotations before updating game content.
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
    parser.add_argument('--out', default='external/uh-gfx/lookout/native')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    assert bpy.app.version < (2, 80, 0)
    scene = bpy.context.scene
    assert scene.render.engine == 'BLENDER_RENDER'
    # These old grass/flower cards depend on missing textures. Current terrain
    # supplies the ground; retain a flat transparent shadow catcher instead.
    bpy.data.objects['Plane'].hide_render = True
    bpy.data.objects['Plane.001'].hide_render = True
    bpy.ops.mesh.primitive_plane_add(radius=2, location=(0, 0, 0))
    catcher = bpy.context.object
    catcher.name = 'HD shadow catcher'
    material = bpy.data.materials.new('HD ground shadow')
    material.use_only_shadow = True
    material.use_transparent_shadows = True
    catcher.data.materials.append(material)
    # Symmetric padding retains the original -16 logical pixel ground shift:
    # 96/4 - 80/2 == 64/4 - 64/2. No model enlargement or footprint change.
    scene.camera.data.sensor_fit = 'VERTICAL'
    scene.camera.data.ortho_scale *= 80 / 64
    scene.camera.data.shift_y *= 64 / 80
    scene.render.resolution_x, scene.render.resolution_y = 192, 160
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.alpha_mode = 'TRANSPARENT'
    scene.render.use_stamp = False
    scene.render.use_antialiasing = True
    scene.render.antialiasing_samples = '16'
    scene.render.threads_mode, scene.render.threads = 'FIXED', 4
    # The guy ropes are CURVEs, not meshes. Rotate both together; keep the
    # original camera and lighting stationary as in the installed sprites.
    objects = [obj for obj in scene.objects if obj.type in ('MESH', 'CURVE')]
    originals = {obj.name: obj.matrix_world.copy() for obj in objects}
    report = {'source': bpy.data.filepath,
              'source_sha256': hashlib.sha256(open(bpy.data.filepath, 'rb').read()).hexdigest(),
              'action_set': 'as_lookout0', 'native_pixels': [192, 160],
              'logical_pixels': [96, 80], 'rotated_rope_curves':
              sorted(obj.name for obj in objects if obj.type == 'CURVE'), 'frames': []}
    for index, angle in enumerate((45, 135, 225, 315)):
        rotation = Matrix.Rotation(math.radians(index * 90), 4, 'Z')
        for obj in objects:
            obj.matrix_world = rotation * originals[obj.name]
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
