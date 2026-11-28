# SPDX-License-Identifier: GPL-2.0-or-later
"""Render the original AndyMender/Janexx publicbath at native 2x.

Run in Blender 2.79 Cycles with publicbath.blend. Preserve original
geometry, pools, image/procedural materials and camera/light rig. Double
the original 128-square canvas without changing its logical size or ground anchor.
"""
import argparse
import hashlib
import json
import math
import os
import sys

import bpy


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', default='external/uh-gfx/pioneer-static/publicbath-native')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    assert bpy.app.version < (2, 80, 0)
    data = open(bpy.data.filepath, 'rb').read()
    assert hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest() == 'c26d072a979062febf60a5089c04c62c54efc5d3'
    scene = bpy.context.scene
    assert scene.render.engine == 'CYCLES'
    assert scene.cycles.samples == 128
    assert scene.cycles.film_transparent
    scene.cycles.device = 'CPU'
    assert (scene.render.resolution_x, scene.render.resolution_y) == (128, 128)
    assert scene.frame_current == 1
    assert not any(obj.animation_data for obj in scene.objects)
    resources = os.path.abspath('external/uh-gfx/pioneer-static/publicbath-resources')
    for image in bpy.data.images:
        if image.source == 'FILE' and not image.packed_file:
            path = os.path.join(resources, os.path.basename(image.filepath))
            if os.path.isfile(path):
                image.filepath = path
                image.reload()
    for material in bpy.data.materials:
        assert material.use_nodes
        for node in material.node_tree.nodes:
            if node.type == 'TEX_IMAGE':
                image = node.image
                assert image and (image.packed_file or os.path.isfile(bpy.path.abspath(image.filepath))), material.name
    scene.render.resolution_x, scene.render.resolution_y = 256, 256
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.alpha_mode = 'TRANSPARENT'
    scene.render.use_stamp = False
    scene.render.threads_mode, scene.render.threads = 'FIXED', 4
    rig = scene.camera.parent
    assert rig and rig.name == 'Empty'
    original_rotation = rig.rotation_euler.z
    report = {'action_set': 'as_bath', 'source': bpy.data.filepath,
              'source_sha256': hashlib.sha256(data).hexdigest(), 'native_pixels': [256, 256],
              'logical_pixels': [128, 128], 'original_pixels': [128, 128], 'frames': []}
    for view, angle in enumerate((45, 135, 225, 315)):
        # Plus rotation matches the original public bath headings.
        rig.rotation_euler.z = original_rotation + math.radians(view * 90)
        scene.update()
        path = os.path.abspath(os.path.join(args.out, 'as_bath', 'idle',
                                            str(angle), '000@2x.png'))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        report['frames'].append({'rotation': angle, 'path': path,
                                 'sha256': hashlib.sha256(open(path, 'rb').read()).hexdigest()})
    with open(os.path.join(args.out, 'as_bath', 'manifest.json'), 'w') as handle:
        handle.write(json.dumps(report, indent=2) + '\n')
    print('PASS: four native publicbath views; original geometry/pools/materials retained')


if __name__ == '__main__':
    main()
