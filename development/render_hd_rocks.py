# SPDX-License-Identifier: GPL-2.0-or-later
"""Render original mountain/ambient rock sources at native 2x in Blender 2.79.

Open external/uh-gfx/{mountain,hd-rocks}/source.blend and pass -- --kind mountain
or rocks. All production staging is under external/, never dist/.
"""
import argparse
import hashlib
import json
import math
import os
import sys

import bpy
from mathutils import Matrix

ANGLES = (45, 135, 225, 315)
MOUNTAIN_FRAMES = (12, 11, 10, 13)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--kind', choices=('mountain', 'rocks'), required=True)
    parser.add_argument('--out', default='external/uh-gfx/hd-rocks/native')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    assert bpy.app.version < (2, 80, 0)
    scene = bpy.context.scene
    assert scene.render.engine == 'BLENDER_RENDER'
    mountain = args.kind == 'mountain'
    expected_source = 'mountain' if mountain else 'hd-rocks'
    assert os.path.basename(os.path.dirname(bpy.data.filepath)) == expected_source
    camera = scene.camera.data
    original_ortho, original_shift = camera.ortho_scale, camera.shift_y
    # Both sources use square canvases. Keep pixel density and add symmetric
    # transparent padding. Mountain's original game frames additionally cropped
    # 96px off the source top; the new canvas retains that view's world anchor.
    original_size = 320 if mountain else 64
    width, height = (384, 352) if mountain else (96, 80)
    scene.render.resolution_x, scene.render.resolution_y = width * 2, height * 2
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.alpha_mode = 'TRANSPARENT'
    scene.render.use_stamp = False
    scene.render.use_antialiasing = True
    scene.render.antialiasing_samples = '16'
    scene.render.threads_mode, scene.render.threads = 'FIXED', 4
    objects = [o for o in scene.objects if o.type in ('MESH', 'CURVE')]
    originals = {o.name: o.matrix_world.copy() for o in objects}
    for variant in range(1 if mountain else 5):
        name = 'as_mountain5x5' if mountain else 'as_rock' + str(variant)
        report = {'action_set': name, 'source': bpy.data.filepath,
                  'source_sha256': hashlib.sha256(open(bpy.data.filepath, 'rb').read()).hexdigest(),
                  'native_pixels': [width * 2, height * 2],
                  'logical_pixels': [width, height], 'frames': []}
        if not mountain:
            scene.layers = [i == variant for i in range(20)]
            for layer in scene.render.layers:
                layer.layers = list(scene.layers)
                layer.layers_exclude = [False] * 20
        for index, angle in enumerate(ANGLES):
            if mountain:
                # Source frames move the original camera/lighting rig together.
                # This verified mapping reproduces the installed silhouettes.
                scene.frame_set(MOUNTAIN_FRAMES[index])
            else:
                turn = Matrix.Rotation(math.radians(index * 90), 4, 'Z')
                for obj in objects:
                    obj.matrix_world = turn * originals[obj.name]
            camera.sensor_fit = 'VERTICAL'
            camera.ortho_scale = original_ortho * height / original_size
            camera.shift_y = original_shift * original_size / height
            path = os.path.abspath(os.path.join(args.out, name, 'idle', str(angle), '0@2x.png'))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            scene.render.filepath = path
            bpy.ops.render.render(write_still=True)
            report['frames'].append({'rotation': angle, 'path': path,
                                     'source_frame_or_layer': MOUNTAIN_FRAMES[index] if mountain else variant,
                                     'sha256': hashlib.sha256(open(path, 'rb').read()).hexdigest()})
        with open(os.path.join(args.out, name, 'manifest.json'), 'w') as handle:
            handle.write(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
