# SPDX-License-Identifier: GPL-2.0-or-later
"""Render Janexx/Terwarf's original brickyard and four stock overlays at native 2x.

Run in Blender 2.79 Internal with brickyard-overlays.blend. Preserve the original
materials, packed yard map, camera/light rig and stock bricks. Symmetric padding
adds 32 logical pixels horizontally and 16 vertically without changing density.
"""
import argparse
import hashlib
import json
import math
import os
import sys

import bpy

# The SD overlays reveal partial rows, not whole rows. Recover their original
# visibility from all four SD alpha silhouettes using the source object-ID pass.
# Each tuple gives visible bricks in source rows 01..07, ordered along the row.
STOCK_COUNTS = {
    0: (0, 0, 0, 0, 0, 0, 0),
    1: (0, 0, 0, 1, 3, 4, 5),
    3: (4, 0, 3, 6, 6, 7, 7),
    5: (8, 6, 6, 8, 9, 10, 11),
    7: (11, 11, 9, 12, 13, 13, 13),
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', default='external/uh-gfx/pioneer-static/brickyard-native')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    assert bpy.app.version < (2, 80, 0)
    data = open(bpy.data.filepath, 'rb').read()
    blob = hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()
    assert blob == '9871b1418a9a89bb234d2722ab53b5d119046372'
    scene = bpy.context.scene
    assert scene.render.engine == 'BLENDER_RENDER'
    assert (scene.render.resolution_x, scene.render.resolution_y) == (192, 128)
    for material in bpy.data.materials:
        for index, slot in enumerate(material.texture_slots):
            if slot and material.use_textures[index] and slot.texture and slot.texture.type == 'IMAGE':
                image = slot.texture.image
                assert image and image.packed_file, material.name
    camera = scene.camera
    # The original landscape camera uses width as its sensor dimension. Convert
    # both scale and shift to the padded vertical sensor, preserving world pixels.
    camera.data.sensor_fit = 'VERTICAL'
    camera.data.ortho_scale *= 160 / 192
    camera.data.shift_y *= 192 / 160
    scene.render.resolution_x, scene.render.resolution_y = 512, 320
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.alpha_mode = 'TRANSPARENT'
    scene.render.use_stamp = False
    scene.render.use_antialiasing = True
    scene.render.antialiasing_samples = '16'
    scene.render.threads_mode, scene.render.threads = 'FIXED', 4
    rig = camera.parent
    assert rig and rig.name == 'Empty'
    original_rotation = rig.rotation_euler.z
    bricks = set(obj.name for obj in bpy.data.groups['Group'].objects)
    assert len(bricks) == 82
    stock_rows = []
    for index in range(1, 8):
        row = scene.objects['Bricks Row {:02d}'.format(index)]
        objects = [obj for obj in scene.objects if obj.name in bricks and (obj == row or obj.parent == row)]
        axis = 0 if index <= 2 else 1
        objects.sort(key=lambda obj: obj.matrix_world.translation[axis])
        assert len(objects) == STOCK_COUNTS[7][index - 1]
        stock_rows.append(objects)
    report = {'action_set': 'as_brickyard0', 'source': bpy.data.filepath,
              'source_sha256': hashlib.sha256(data).hexdigest(), 'source_blob': blob,
              'native_pixels': [512, 320], 'logical_pixels': [256, 160],
              'original_pixels': [192, 128], 'frames': []}
    for action, level in (('idle', 0), ('bricks_01', 1), ('bricks_02', 3),
                         ('bricks_03', 5), ('bricks_04', 7)):
        # Layer 5 contains the nine tent parts and seven stock rows. The base
        # includes the tent with no stock; overlays retain its original occlusion.
        layers = (1, 2, 3, 5, 6) if action == 'idle' else (5, 6)
        scene.layers = [index + 1 in layers for index in range(20)]
        for layer in scene.render.layers:
            layer.layers = list(scene.layers)
            layer.layers_exclude = [False] * 20
        visible = []
        for objects, count in zip(stock_rows, STOCK_COUNTS[level]):
            for index, obj in enumerate(objects):
                obj.hide_render = index >= count
                if not obj.hide_render:
                    visible.append(obj.name)
        for view, angle in enumerate((45, 135, 225, 315)):
            rig.rotation_euler.z = original_rotation + math.radians(view * 90)
            scene.update()
            path = os.path.abspath(os.path.join(args.out, 'as_brickyard0', action,
                                                str(angle), '000@2x.png'))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            scene.render.filepath = path
            bpy.ops.render.render(write_still=True)
            report['frames'].append({'action': action, 'rotation': angle,
                                     'stock_bricks': len(visible),
                                     'visible_stock_objects': sorted(visible), 'path': path,
                                     'sha256': hashlib.sha256(open(path, 'rb').read()).hexdigest()})
    path = os.path.join(args.out, 'as_brickyard0', 'manifest.json')
    with open(path, 'w') as handle:
        handle.write(json.dumps(report, indent=2) + '\n')
    print('PASS: 20 native brickyard views, original stock silhouettes and materials retained')


if __name__ == '__main__':
    main()
