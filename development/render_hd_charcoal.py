# SPDX-License-Identifier: GPL-2.0-or-later
"""Render Manthus's original seven charcoal-production stages in Blender 2.79.

Retain the original 2x3 projection, camera, shaders, textures and stage layers.
The rectangular footprint requires a half-tile camera offset in two views;
source-size registration against the original sprites establishes these shifts.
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
    parser.add_argument('--out', default='external/uh-gfx/charcoal/native')
    parser.add_argument('--sd-proof', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    data = open(bpy.data.filepath, 'rb').read()
    assert bpy.app.version < (2, 80, 0)
    assert hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest() == '80bb302ae75602bc7346a7406339c6994061ec3c'
    scene = bpy.context.scene
    assert scene.render.engine == 'BLENDER_RENDER'
    assert (scene.render.resolution_x, scene.render.resolution_y) == (158, 108)
    resources = os.path.abspath('external/uh-gfx/charcoal/resources')
    hashes = {}
    for image in bpy.data.images:
        path = os.path.join(resources, os.path.basename(image.filepath))
        if os.path.isfile(path):
            image.filepath = path
            image.reload()
            hashes[os.path.basename(path)] = hashlib.sha256(open(path, 'rb').read()).hexdigest()
    assert set(hashes) == {'Rooftiles.jpg', 'Rooftiles1.jpg', 'texture-rotation2.png'}
    for material in bpy.data.materials:
        for index, slot in enumerate(material.texture_slots):
            if slot and material.use_textures[index] and slot.texture and slot.texture.type == 'IMAGE' and slot.texture.image:
                assert slot.texture.image.packed_file or os.path.isfile(bpy.path.abspath(slot.texture.image.filepath))
        if not args.sd_proof and not material.strand.use_blender_units:
            material.strand.root_size *= 2
            material.strand.tip_size *= 2
    emitters = [o for o in scene.objects if o.particle_systems]
    assert len(emitters) == 4
    for obj in emitters:
        for system in obj.particle_systems:
            assert system.settings.render_type == 'HALO'
            system.settings.particle_size = obj.data.materials[system.settings.material - 1].halo.size
    scale = 1 if args.sd_proof else 2
    scene.render.resolution_x, scene.render.resolution_y = 158 * scale, 108 * scale
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.alpha_mode = 'TRANSPARENT'
    scene.render.use_stamp = False
    # UnknownScribe's shipped rerender explicitly uses this pixel filter.
    scene.render.pixel_filter_type = 'CATMULLROM'
    scene.render.threads_mode, scene.render.threads = 'FIXED', 4
    rig, camera = scene.camera.parent, scene.camera.data
    rotation, shift_x, shift_y = rig.rotation_euler.z, camera.shift_x, camera.shift_y
    report = {'source': bpy.data.filepath, 'source_sha256': hashlib.sha256(data).hexdigest(),
              'action_set': 'as_charcoal_burning0', 'native_pixels': [158 * scale, 108 * scale],
              'logical_pixels': [158, 108], 'work_cycle_ms': 20000,
              'resource_sha256': hashes, 'frames': []}

    def render(action, angle, index, layer, smoke=False):
        for i in range(20):
            scene.layers[i] = i in (0, 1, layer)
        for obj in emitters:
            obj.hide_render = not smoke
        scene.frame_set(0)
        for frame in range(1, 16):
            scene.frame_set(frame)
        scene.update()
        filename = '{}{}.png'.format(index, '' if args.sd_proof else '@2x')
        path = os.path.abspath(os.path.join(args.out, 'as_charcoal_burning0', action, str(angle), filename))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        report['frames'].append({'action': action, 'rotation': angle, 'index': index,
                                 'stage_layer': layer, 'smoke': smoke, 'source_frame': 15,
                                 'path': path, 'sha256': hashlib.sha256(open(path, 'rb').read()).hexdigest()})

    for view, (angle, dx, dy) in enumerate(((315, 0, 0), (45, 32, 0), (135, 32, -16), (225, 0, -16))):
        rig.rotation_euler.z = rotation - math.radians(view * 90)
        camera.shift_x, camera.shift_y = shift_x + dx / 158, shift_y - dy / 158
        render('idle', angle, 0, None)
        render('idle_full', angle, 0, 11)
        for index, layer in enumerate((None, 2, 3, 4, 4, 10, 11)):
            render('work', angle, index, layer, smoke=index == 4)
    with open(os.path.join(args.out, 'as_charcoal_burning0', 'manifest.json'), 'w') as handle:
        handle.write(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
