# SPDX-License-Identifier: GPL-2.0-or-later
"""Render the original unknownscribe herbary at native 2x.

Run in Blender 2.79 Internal with herbary.blend. Preserve original
geometry, plants, packed textures, original growth F-curves and camera/light rig. Double
the original 192-square canvas without changing its logical size or ground anchor.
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
    parser.add_argument('--out', default='external/uh-gfx/pioneer-static/herbary-native')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    assert bpy.app.version < (2, 80, 0)
    data = open(bpy.data.filepath, 'rb').read()
    assert hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest() == 'e344508c62390699b6bad8ee0ed1af8825373d48'
    scene = bpy.context.scene
    assert scene.render.engine == 'BLENDER_RENDER'
    assert (scene.render.resolution_x, scene.render.resolution_y) == (192, 192)
    assert scene.frame_current == 5
    resources = os.path.abspath('external/uh-gfx/pioneer-static/herbary-resources')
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
    scene.render.resolution_x, scene.render.resolution_y = 384, 384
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
    report = {'action_set': 'as_herbary0', 'source': bpy.data.filepath,
              'source_sha256': hashlib.sha256(data).hexdigest(), 'native_pixels': [384, 384],
              'logical_pixels': [192, 192], 'original_pixels': [192, 192], 'frames': []}
    for view, angle in enumerate((45, 135, 225, 315)):
        # Minus rotation matches SD headings; plus swaps the 135/315 views.
        rig.rotation_euler.z = original_rotation - math.radians(view * 90)
        scene.update()
        for action, indices in (('work', range(5)), ('idle', (0,)), ('idle_full', (4,))):
            for index in indices:
                source_frame = index + 1
                scene.frame_set(source_frame)
                scene.update()
                path = os.path.abspath(os.path.join(args.out, 'as_herbary0', action,
                                                    str(angle), '{:03d}@2x.png'.format(index)))
                os.makedirs(os.path.dirname(path), exist_ok=True)
                if action == 'work':
                    scene.render.filepath = path
                    bpy.ops.render.render(write_still=True)
                else:
                    donor = os.path.join(args.out, 'as_herbary0', 'work', str(angle),
                                         '{:03d}@2x.png'.format(index))
                    with open(path, 'wb') as handle:
                        handle.write(open(donor, 'rb').read())
                report['frames'].append({'action': action, 'rotation': angle, 'index': index,
                                         'source_frame': source_frame, 'path': path,
                                         'sha256': hashlib.sha256(open(path, 'rb').read()).hexdigest()})
    with open(os.path.join(args.out, 'as_herbary0', 'manifest.json'), 'w') as handle:
        handle.write(json.dumps(report, indent=2) + '\n')
    print('PASS: 28 native herbary frames; original geometry/plants/materials/growth retained')


if __name__ == '__main__':
    main()
