# SPDX-License-Identifier: GPL-2.0-or-later
"""Render Terwarf's faithful pioneer weaver with Blender 2.79 Internal.

Open external/uh-gfx/pioneer-static/weaver.blend. Native frames are staged
outside game content. Original source dirt ground/materials are retained (B).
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
    parser.add_argument('--out', default='external/uh-gfx/pioneer-static/weaver-native')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    assert bpy.app.version < (2, 80, 0)
    scene = bpy.context.scene
    assert scene.render.engine == 'BLENDER_RENDER'
    assert os.path.basename(bpy.data.filepath) == 'weaver.blend'
    # The original dirt image is used by the selected ground patch. The missing
    # grass card image belongs only to the disabled legacy HAIR emitters.
    dirt = bpy.data.images['dirt_texture1.png']
    dirt.filepath = os.path.abspath('external/uh-gfx/lumberjack/dirt_texture1.png')
    assert os.path.isfile(dirt.filepath)
    dirt.reload()
    for obj in scene.objects:
        hair = False
        for modifier in list(obj.modifiers):
            if modifier.type == 'PARTICLE_SYSTEM' and modifier.particle_system.settings.type == 'HAIR':
                obj.modifiers.remove(modifier)
                hair = True
        # The small emitter cards belong to the broken legacy grass, not the tent.
        if hair:
            obj.hide_render = True
    # Preserve source density/ground anchor, with symmetric transparent padding.
    # 192/4 - 160/2 == 128/4 - 128/2 == -32 logical pixels.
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
    name = 'as_weaver0'
    report = {'source': bpy.data.filepath,
              'source_sha256': hashlib.sha256(open(bpy.data.filepath, 'rb').read()).hexdigest(),
              'action_set': name, 'native_pixels': [384, 320],
              'logical_pixels': [192, 160], 'frames': []}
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
