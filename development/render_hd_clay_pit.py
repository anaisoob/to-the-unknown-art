# SPDX-License-Identifier: GPL-2.0-or-later
"""Render approved clay pit B with Blender 2.79 Internal and original materials.

Open external/uh-gfx/pioneer-static/clay-pit.blend. Preserve the original timber,
straw/grass roof HAIR and packed clay yard; stage padded native frames outside game content.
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
    parser.add_argument('--out', default='external/uh-gfx/pioneer-static/clay-pit-native')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    assert bpy.app.version < (2, 80, 0)
    assert os.path.basename(bpy.data.filepath) == 'clay-pit.blend'
    scene = bpy.context.scene
    assert scene.render.engine == 'BLENDER_RENDER'
    # Original yard images are packed. Unused reference renders in the source
    # are not texture inputs; only the shared original project map needs repair.
    for image in bpy.data.images:
        if image.name == 'Unbenannt-1.jpg':
            image.filepath = os.path.abspath('external/uh-gfx/lumberjack/Unbenannt-1.jpg')
            assert os.path.isfile(image.filepath)
            image.reload()
    # Preserve roof grass and straw HAIR on the source buildings. Only the
    # two broken ground grass emitters are excluded, as in the faithful preview.
    for obj in scene.objects:
        if obj.name in ('grass_clay_box', 'Grass'):
            for modifier in list(obj.modifiers):
                if modifier.type == 'PARTICLE_SYSTEM':
                    obj.modifiers.remove(modifier)
            obj.hide_render = True
    for material in bpy.data.materials:
        if not material.strand.use_blender_units:
            material.strand.root_size *= 2
            material.strand.tip_size *= 2
    # Add32 logical pixels horizontally and16 vertically on each side. Original
    # density and world position remain unchanged: 256/4-224/2 == 192/4-192/2.
    scene.camera.data.sensor_fit = 'VERTICAL'
    scene.camera.data.ortho_scale *= 224 / 192
    scene.camera.data.shift_y *= 192 / 224
    scene.render.resolution_x, scene.render.resolution_y = 512, 448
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
    name = 'as_clay_pit0'
    report = {'source': bpy.data.filepath,
              'source_sha256': hashlib.sha256(open(bpy.data.filepath, 'rb').read()).hexdigest(),
              'action_set': name, 'native_pixels': [512, 448],
              'logical_pixels': [256, 224], 'frames': []}
    for index, angle in enumerate((45, 135, 225, 315)):
        rotation = Matrix.Rotation(math.radians(index * 90), 4, 'Z')
        for obj in objects:
            obj.matrix_world = rotation * originals[obj.name]
        path = os.path.abspath(os.path.join(args.out, name, 'idle', str(angle), '0@2x.png'))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        report['frames'].append({'rotation': angle, 'path': path,
                                 'sha256': hashlib.sha256(open(path, 'rb').read()).hexdigest()})
    with open(os.path.join(args.out, name, 'manifest.json'), 'w') as handle:
        handle.write(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
