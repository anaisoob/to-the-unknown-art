# SPDX-License-Identifier: GPL-2.0-or-later
"""Render the original animated iron mine at native2x in Blender 2.79 Internal.

Open external/uh-gfx/mountain/source.blend. Preserve original materials,
camera/light orientations and all12 lorry poses; stage52 padded native frames.
"""
import argparse
import hashlib
import json
import os
import sys

import bpy

ORIENTATION_FRAMES = ((45, 12), (135, 11), (225, 10), (315, 13))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', default='external/uh-gfx/pioneer-static/mine-native')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    assert bpy.app.version < (2, 80, 0)
    source = os.path.abspath('external/uh-gfx/mountain/source.blend')
    assert os.path.abspath(bpy.data.filepath) == source
    name = 'as_mine5x5'
    report = {'source': source,
              'source_sha256': hashlib.sha256(open(source, 'rb').read()).hexdigest(),
              'action_set': name, 'native_pixels': [768, 704],
              'logical_pixels': [384, 352], 'frames': []}
    for angle, orientation_frame in ORIENTATION_FRAMES:
        # Reopen per orientation so neither frozen rig actions nor lorry poses
        # leak into the next view. These camera frames match the original game.
        bpy.ops.wm.open_mainfile(filepath=source)
        scene = bpy.context.scene
        assert scene.render.engine == 'BLENDER_RENDER'
        scene.frame_set(orientation_frame)
        rig = [obj for obj in scene.objects
               if obj.type in ('CAMERA', 'LAMP', 'EMPTY') and obj.animation_data]
        matrices = {obj.name: obj.matrix_world.copy() for obj in rig}
        for obj in rig:
            obj.animation_data_clear()
        for obj in rig:
            obj.parent = None
            obj.matrix_world = matrices[obj.name]
        # Original5x5 mountain/vegetation plus original lorry and mine parts.
        scene.layers = [index in (0, 1, 2, 10, 11) for index in range(20)]
        for layer in scene.render.layers:
            layer.layers = list(scene.layers)
            layer.layers_exclude = [False] * 20
        # Preserve320-square source density with32/16 logical pixels of padding.
        # The old idle45 view cropped96 pixels off the source top; removing it
        # keeps its world anchor through the standard image-placement formula.
        camera = scene.camera.data
        camera.sensor_fit = 'VERTICAL'
        camera.ortho_scale *= 352 / 320
        camera.shift_y *= 320 / 352
        scene.render.resolution_x, scene.render.resolution_y = 768, 704
        scene.render.resolution_percentage = 100
        scene.render.image_settings.file_format = 'PNG'
        scene.render.image_settings.color_mode = 'RGBA'
        scene.render.alpha_mode = 'TRANSPARENT'
        scene.render.use_stamp = False
        scene.render.use_antialiasing = True
        scene.render.antialiasing_samples = '16'
        scene.render.threads_mode, scene.render.threads = 'FIXED', 4
        for action, count in (('idle', 1), ('work', 12)):
            for index in range(count):
                scene.frame_set(10 + index)
                path = os.path.abspath(os.path.join(
                    args.out, name, action, str(angle), str(index) + '@2x.png'))
                os.makedirs(os.path.dirname(path), exist_ok=True)
                scene.render.filepath = path
                bpy.ops.render.render(write_still=True)
                report['frames'].append({
                    'action': action, 'rotation': angle, 'index': index,
                    'orientation_frame': orientation_frame, 'lorry_frame': 10 + index,
                    'path': path,
                    'sha256': hashlib.sha256(open(path, 'rb').read()).hexdigest()})
    with open(os.path.join(args.out, name, 'manifest.json'), 'w') as handle:
        handle.write(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
