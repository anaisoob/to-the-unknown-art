# SPDX-License-Identifier: GPL-2.0-or-later
"""Rerender Manthus's original smeltery and its six work states in Blender Internal."""
import argparse
import hashlib
import json
import math
import os
import sys

import bpy


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', default='external/uh-gfx/smeltery/native')
    parser.add_argument('--sd-proof', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    data = open(bpy.data.filepath, 'rb').read()
    assert bpy.app.version < (2, 80, 0)
    assert hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest() == '6f1d681e9fd8a5f62f5705f4816710703e8ad724'
    scene = bpy.context.scene
    assert scene.render.engine == 'BLENDER_RENDER'
    assert (scene.render.resolution_x, scene.render.resolution_y) == (256, 155)
    resources = os.path.abspath('external/uh-gfx/smeltery/resources')
    hashes = {}
    for image in bpy.data.images:
        path = os.path.join(resources, os.path.basename(image.filepath))
        if os.path.isfile(path):
            image.filepath = path
            image.reload()
            hashes[os.path.basename(path)] = hashlib.sha256(open(path, 'rb').read()).hexdigest()
    assert set(hashes) == {'dirt_texture1.png', 'base_texture.png', 'normalmap.png', 'specularmap.png'}
    for material in bpy.data.materials:
        for index, slot in enumerate(material.texture_slots):
            if slot and material.use_textures[index] and slot.texture and slot.texture.type == 'IMAGE' and slot.texture.image:
                assert slot.texture.image.packed_file or os.path.isfile(bpy.path.abspath(slot.texture.image.filepath))
        if not args.sd_proof and not material.strand.use_blender_units:
            material.strand.root_size *= 2
            material.strand.tip_size *= 2
    emitters = [o for o in scene.objects if o.name.startswith('smoke') and o.particle_systems]
    assert len(emitters) == 8
    for obj in emitters:
        for system in obj.particle_systems:
            assert system.settings.render_type == 'HALO'
            system.settings.particle_size = obj.data.materials[system.settings.material - 1].halo.size
    scale = 1 if args.sd_proof else 2
    scene.render.resolution_x, scene.render.resolution_y = 256 * scale, 155 * scale
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.alpha_mode = 'TRANSPARENT'
    scene.render.use_stamp = False
    # UnknownScribe's shipped rerender explicitly uses this pixel filter.
    scene.render.pixel_filter_type = 'CATMULLROM'
    scene.render.threads_mode, scene.render.threads = 'FIXED', 4
    rig = scene.camera.parent
    rotation = rig.rotation_euler.z
    report = {'source': bpy.data.filepath, 'source_sha256': hashlib.sha256(data).hexdigest(),
              'action_set': 'as_smeltery0', 'native_pixels': [256 * scale, 155 * scale],
              'logical_pixels': [256, 155], 'work_cycle_ms': 30000,
              'resource_sha256': hashes, 'frames': []}

    def render(action, angle, index, layer, smoke_frame=None):
        for i in range(20):
            scene.layers[i] = i in (0, 1, 2, 3, 4, layer) or (i == 8 and layer not in (7, 8))
        for obj in emitters:
            obj.hide_render = smoke_frame is None
        scene.frame_set(0)
        for frame in range(1, (smoke_frame or 1) + 1):
            scene.frame_set(frame)
        scene.update()
        filename = '{}{}.png'.format(index, '' if args.sd_proof else '@2x')
        path = os.path.abspath(os.path.join(args.out, 'as_smeltery0', action, str(angle), filename))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        report['frames'].append({'action': action, 'rotation': angle, 'index': index,
                                 'stage_layer': layer, 'smoke_frame': smoke_frame,
                                 'path': path, 'sha256': hashlib.sha256(open(path, 'rb').read()).hexdigest()})

    for view, angle in enumerate((45, 135, 225, 315)):
        rig.rotation_euler.z = rotation - math.radians(view * 90)
        render('idle', angle, 0, None)
        stages = ((None, None), (5, None), (6, None), (6, 29), (7, 29), (7, None))
        for index, (layer, smoke_frame) in enumerate(stages):
            render('work', angle, index, layer, smoke_frame)
    with open(os.path.join(args.out, 'as_smeltery0', 'manifest.json'), 'w') as handle:
        handle.write(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
