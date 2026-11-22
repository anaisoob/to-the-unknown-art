# SPDX-License-Identifier: GPL-2.0-or-later
"""Native 2x original stone/clay deposits, rendered with Blender 2.79.

Open external/uh-gfx/deposits/{stone,clay}/source.blend and pass -- --kind stone
or clay. Keep Janexx's Cycles stone materials and Terwarf's packed clay maps.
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
    parser.add_argument('--kind', choices=('stone', 'clay'), required=True)
    parser.add_argument('--out', default='external/uh-gfx/deposits/native')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    assert bpy.app.version < (2, 80, 0)
    scene = bpy.context.scene
    assert os.path.basename(os.path.dirname(bpy.data.filepath)) == args.kind
    stone = args.kind == 'stone'
    name = 'as_stonedeposit0' if stone else 'as_clay0'
    assert scene.render.engine == ('CYCLES' if stone else 'BLENDER_RENDER')
    # Convert the source AUTO horizontal fit to an explicit vertical fit, then
    # pad symmetrically without changing native pixel density or world position.
    # Stone: original192x128 -> logical256x160; same -16 ground shift.
    # Clay: source192x192 -> logical256x224; same -48 ground shift. The old
    # 45-degree sprite cropped64px off the source top; this larger canvas keeps
    # that view's original world anchor too, without needing the old crop.
    logical_width, logical_height = 256, 160 if stone else 224
    camera = scene.camera.data
    camera.sensor_fit = 'VERTICAL'
    camera.ortho_scale *= logical_height / 192
    camera.shift_y *= 192 / logical_height
    scene.render.resolution_x = logical_width * 2
    scene.render.resolution_y = logical_height * 2
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.use_stamp = False
    scene.render.threads_mode, scene.render.threads = 'FIXED', 4
    if stone:
        scene.cycles.device = 'CPU'
        scene.cycles.samples = 128
        scene.cycles.seed = 0
        scene.cycles.film_transparent = True
        for image in bpy.data.images:
            if image.type == 'IMAGE' and not image.packed_file:
                assert os.path.isfile(bpy.path.abspath(image.filepath)), image.filepath
    else:
        scene.render.alpha_mode = 'TRANSPARENT'
        scene.render.use_antialiasing = True
        scene.render.antialiasing_samples = '16'
    objects = [o for o in scene.objects if o.type in ('MESH', 'CURVE')]
    originals = {o.name: o.matrix_world.copy() for o in objects}
    report = {'source': bpy.data.filepath,
              'source_sha256': hashlib.sha256(open(bpy.data.filepath, 'rb').read()).hexdigest(),
              'action_set': name, 'renderer': scene.render.engine,
              'native_pixels': [logical_width * 2, logical_height * 2],
              'logical_pixels': [logical_width, logical_height], 'frames': []}
    for index, angle in enumerate((45, 135, 225, 315)):
        if stone:
            turn = Matrix.Rotation(math.radians(index * 90), 4, 'Z')
            for obj in objects:
                obj.matrix_world = turn * originals[obj.name]
        else:
            # The original animated scene parent supplies the four rotations.
            scene.frame_set(index + 1)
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
