# SPDX-License-Identifier: GPL-2.0-or-later
"""Render the original Janexx Citizens house0 at native 2x in Blender 2.79.

Keep original geometry, materials, layers, camera/light rig and logical canvas.
Unused external image references are not substituted."""
import argparse
import hashlib
import json
import math
import os
import sys

import bpy


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', default='external/uh-gfx/pioneer-static/citizen-house0-native')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    assert bpy.app.version < (2, 80, 0)
    assert os.path.basename(bpy.data.filepath) == 'citizen-house0.blend'
    source_bytes = open(bpy.data.filepath, 'rb').read()
    assert hashlib.sha1(b'blob ' + str(len(source_bytes)).encode() + b'\0' + source_bytes).hexdigest() == '6fa104e8f2da859f49a7f7fc78aa2c33742bd710'
    scene = bpy.context.scene
    assert scene.render.engine == 'BLENDER_RENDER'
    resources = os.path.abspath('external/uh-gfx/pioneer-static/citizen-house0-resources')
    for image in bpy.data.images:
        if image.source == 'FILE' and not image.packed_file:
            path = os.path.join(resources, os.path.basename(image.filepath))
            if os.path.isfile(path):
                image.filepath = path
                image.reload()
    used = {m for o in scene.objects if o.type == 'MESH' and not o.hide_render
            and any(a and b for a, b in zip(o.layers, scene.layers))
            for m in o.data.materials if m}
    for material in used:
        for index, slot in enumerate(material.texture_slots):
            if slot and material.use_textures[index] and slot.texture and slot.texture.type == 'IMAGE':
                image = slot.texture.image
                assert image and (image.packed_file or os.path.isfile(bpy.path.abspath(image.filepath))), material.name
        if not material.strand.use_blender_units:
            material.strand.root_size *= 2
            material.strand.tip_size *= 2
    assert (scene.render.resolution_x, scene.render.resolution_y) == (128, 128)
    scene.render.resolution_x = scene.render.resolution_y = 256
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.alpha_mode = 'TRANSPARENT'
    scene.render.use_stamp = False
    scene.render.use_antialiasing = True
    scene.render.antialiasing_samples = '16'
    scene.render.threads_mode, scene.render.threads = 'FIXED', 4
    rig = scene.objects['Empty']
    original_rotation = rig.rotation_euler.z
    action_set = 'as_stonehouse0'
    report = {'source': bpy.data.filepath, 'source_sha256': hashlib.sha256(source_bytes).hexdigest(),
              'action_set': action_set, 'native_pixels': [256, 256],
              'logical_pixels': [128, 128], 'frames': []}
    for index, angle in enumerate((45, 135, 225, 315)):
        # The shipped citizen-house headings turn the rig in the positive direction.
        rig.rotation_euler.z = original_rotation + math.radians(index * 90)
        scene.update()
        path = os.path.abspath(os.path.join(args.out, action_set, 'idle', str(angle), '000@2x.png'))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        report['frames'].append({'rotation': angle, 'path': path,
                                 'sha256': hashlib.sha256(open(path, 'rb').read()).hexdigest()})
    with open(os.path.join(args.out, action_set, 'manifest.json'), 'w') as handle:
        handle.write(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
