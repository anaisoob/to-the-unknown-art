# SPDX-License-Identifier: GPL-2.0-or-later
"""Render the original Janexx blender-building at native 2x.

Run in Blender 2.79 Internal with blender-building.blend. Preserve original
geometry, condiment containers, image/procedural materials and camera/light rig. Double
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
    parser.add_argument('--out', default='external/uh-gfx/pioneer-static/blender-building-native')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    assert bpy.app.version < (2, 80, 0)
    data = open(bpy.data.filepath, 'rb').read()
    assert hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest() == '436fb75e727e17e5f81b8e12ab787039cc2cd065'
    scene = bpy.context.scene
    assert scene.render.engine == 'BLENDER_RENDER'
    assert (scene.render.resolution_x, scene.render.resolution_y) == (128, 128)
    assert scene.frame_current == 4
    assert not any(obj.animation_data for obj in scene.objects)
    resources = os.path.abspath('external/uh-gfx/pioneer-static/blender-building-resources')
    for image in bpy.data.images:
        if image.source == 'FILE' and not image.packed_file:
            path = os.path.join(resources, os.path.basename(image.filepath))
            if os.path.isfile(path):
                image.filepath = path
                image.reload()
    for material in bpy.data.materials:
        for index, slot in enumerate(material.texture_slots):
            if slot and material.use_textures[index] and slot.texture and slot.texture.type == 'IMAGE':
                image = slot.texture.image
                assert image and (image.packed_file or os.path.isfile(bpy.path.abspath(image.filepath))), material.name
        if not material.strand.use_blender_units:
            material.strand.root_size *= 2
            material.strand.tip_size *= 2
    scene.render.resolution_x, scene.render.resolution_y = 256, 256
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.alpha_mode = 'TRANSPARENT'
    scene.render.use_stamp = False
    scene.render.use_antialiasing = True
    scene.render.antialiasing_samples = '16'
    scene.render.threads_mode, scene.render.threads = 'FIXED', 4
    rig = scene.camera.parent
    assert rig and rig.name == 'Empty'
    original_rotation = rig.rotation_euler.z
    report = {'action_set': 'as_blender0', 'source': bpy.data.filepath,
              'source_sha256': hashlib.sha256(data).hexdigest(), 'native_pixels': [256, 256],
              'logical_pixels': [128, 128], 'original_pixels': [128, 128], 'frames': []}
    for view, angle in enumerate((45, 135, 225, 315)):
        # Minus rotation matches SD headings; plus swaps the 135/315 views.
        rig.rotation_euler.z = original_rotation - math.radians(view * 90)
        scene.update()
        path = os.path.abspath(os.path.join(args.out, 'as_blender0', 'idle',
                                            str(angle), '0@2x.png'))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        report['frames'].append({'rotation': angle, 'path': path,
                                 'sha256': hashlib.sha256(open(path, 'rb').read()).hexdigest()})
    with open(os.path.join(args.out, 'as_blender0', 'manifest.json'), 'w') as handle:
        handle.write(json.dumps(report, indent=2) + '\n')
    print('PASS: four native blender-building views; original geometry/props/materials retained')


if __name__ == '__main__':
    main()
