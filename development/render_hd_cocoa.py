# SPDX-License-Identifier: GPL-2.0-or-later
"""Render Janexx's five original cocoa layers at native 2x in Blender 2.79.

The original SD headings are pixel-identical: the saved Empty has no children.
Keep that original camera/light view. A .25 camera shift reproduces the SD
48-logical-pixel vertical offset without changing geometry, density or canvas.
"""
import argparse
import hashlib
import json
import os
import sys

import bpy


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', default='external/uh-gfx/pioneer-static/cocoa-native')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    assert bpy.app.version < (2, 80, 0)
    data = open(bpy.data.filepath, 'rb').read()
    assert hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest() == 'e2a99dae6ea9233deabd3cfeb7232da0b2a67302'
    scene = bpy.context.scene
    assert scene.render.engine == 'BLENDER_RENDER'
    assert (scene.render.resolution_x, scene.render.resolution_y) == (192, 192)
    assert scene.camera.parent is None and not scene.objects['Empty'].children
    resources = os.path.abspath('external/uh-gfx/pioneer-static/cocoa-resources')
    for image in bpy.data.images:
        if image.source == 'FILE' and not image.packed_file:
            path = os.path.join(resources, os.path.basename(image.filepath))
            if os.path.isfile(path):
                image.filepath = path
                image.reload()
    # Hidden leaveLP has an unused material slot with a missing normal-map reference.
    used = {m for obj in scene.objects if obj.type == 'MESH' and not obj.hide_render
            for m in obj.data.materials if m}
    for material in used:
        for index, slot in enumerate(material.texture_slots):
            if slot and material.use_textures[index] and slot.texture and slot.texture.type == 'IMAGE':
                image = slot.texture.image
                assert image and (image.packed_file or os.path.isfile(bpy.path.abspath(image.filepath))), material.name
    helper = scene.objects['leaveLP']
    assert helper.hide_render
    assert not any(poly.material_index == i for i, mat in enumerate(helper.data.materials)
                   if mat and mat.name == 'LP' for poly in helper.data.polygons)
    scene.camera.data.shift_y += .25
    scene.render.resolution_x, scene.render.resolution_y = 384, 384
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.alpha_mode = 'TRANSPARENT'
    scene.render.use_stamp = False
    scene.render.use_antialiasing = True
    scene.render.antialiasing_samples = '16'
    scene.render.threads_mode, scene.render.threads = 'FIXED', 4
    report = {'action_set': 'as_cocoafield0', 'source': bpy.data.filepath,
              'source_sha256': hashlib.sha256(data).hexdigest(), 'native_pixels': [384, 384],
              'logical_pixels': [192, 192], 'original_pixels': [192, 192], 'frames': []}
    pixels = {}
    for stage in range(5):
        for layer in range(1, 20):
            scene.layers[layer] = False
        scene.layers[0] = True
        scene.layers[10 + stage] = True
        scene.update()
        path = os.path.abspath(os.path.join(args.out, 'as_cocoafield0', 'work', '45', '{}@2x.png'.format(stage)))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        pixels[stage] = open(path, 'rb').read()
    for action, indices in (('work', range(5)), ('idle', (0,)), ('idle_full', (0,))):
        for angle in (45, 135, 225, 315):
            for index in indices:
                stage = 4 if action == 'idle_full' else index
                path = os.path.abspath(os.path.join(args.out, 'as_cocoafield0', action, str(angle), '{}@2x.png'.format(index)))
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, 'wb') as handle:
                    handle.write(pixels[stage])
                report['frames'].append({'action': action, 'rotation': angle, 'index': index,
                                         'source_layer': 10 + stage, 'path': path,
                                         'sha256': hashlib.sha256(pixels[stage]).hexdigest()})
    with open(os.path.join(args.out, 'as_cocoafield0', 'manifest.json'), 'w') as handle:
        handle.write(json.dumps(report, indent=2) + '\n')
    print('PASS: 28 native cocoa frames; original layers, identical headings and logical anchor retained')


if __name__ == '__main__':
    main()
