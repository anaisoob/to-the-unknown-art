# SPDX-License-Identifier: GPL-2.0-or-later
"""Render approved toolmaker B with its original eight-frame smoke sequence.

Run with Blender 2.79 Internal and Manthus's smith-HOUSE15.blend. Retain the
approved earth yard: the original missing paving image is intentionally not
replaced. The original procedural material and its missing-image fallback are
preserved, as in the selected B preview. No West paving texture is used.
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
    parser.add_argument('--out', default='external/uh-gfx/toolmaker/native')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    assert bpy.app.version < (2, 80, 0)
    source = open(bpy.data.filepath, 'rb').read()
    assert hashlib.sha1(b'blob ' + str(len(source)).encode() + b'\0' + source).hexdigest() == '01f6f4773c51eedb9e20c1e8d7c79cdae40db22a'
    scene = bpy.context.scene
    assert scene.render.engine == 'BLENDER_RENDER'
    assert (scene.render.resolution_x, scene.render.resolution_y) == (128, 98)
    resources = os.path.abspath('external/uh-gfx/toolmaker/resources')
    for image in bpy.data.images:
        path = os.path.join(resources, os.path.basename(image.filepath))
        if os.path.isfile(path):
            image.filepath = path
            image.reload()
    missing, resource_hashes = [], {}
    for material in bpy.data.materials:
        for index, slot in enumerate(material.texture_slots):
            if not (slot and material.use_textures[index] and slot.texture
                    and slot.texture.type == 'IMAGE' and slot.texture.image):
                continue
            image = slot.texture.image
            path = bpy.path.abspath(image.filepath)
            if not image.packed_file and not os.path.isfile(path):
                missing.append((material.name, os.path.basename(path)))
            elif os.path.isfile(path):
                resource_hashes[os.path.basename(path)] = hashlib.sha256(open(path, 'rb').read()).hexdigest()
        if not material.strand.use_blender_units:
            material.strand.root_size *= 2
            material.strand.tip_size *= 2
    assert missing == [('stone.001', 'paving 2-neu1.png')], missing
    assert set(resource_hashes) == {'base_texture.png', 'normalmap.png', 'specularmap.png', 'dirt_texture1.png'}
    scene.render.resolution_x, scene.render.resolution_y = 256, 196
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.alpha_mode = 'TRANSPARENT'
    scene.render.use_stamp = False
    scene.render.threads_mode, scene.render.threads = 'FIXED', 4
    rig = scene.camera.parent
    rotation = rig.rotation_euler.z
    smoke = scene.objects['smoke.001']
    assert len(smoke.particle_systems) == 1
    assert smoke.particle_systems[0].settings.render_type == 'HALO'
    report = {'source': bpy.data.filepath, 'source_sha256': hashlib.sha256(source).hexdigest(),
              'action_set': 'as_toolmaker0', 'native_pixels': [256, 196],
              'logical_pixels': [128, 98], 'work_cycle_ms': 1400,
              'paving': 'approved B: original missing-map fallback, no replacement',
              'resource_sha256': resource_hashes, 'frames': []}

    def render(action, angle, index, frame):
        path = os.path.abspath(os.path.join(args.out, 'as_toolmaker0', action, str(angle),
                                           '{}@2x.png'.format(index)))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        report['frames'].append({'action': action, 'rotation': angle, 'index': index,
                                 'source_frame': frame, 'path': path,
                                 'sha256': hashlib.sha256(open(path, 'rb').read()).hexdigest()})

    for view, angle in enumerate((45, 135, 225, 315)):
        rig.rotation_euler.z = rotation - math.radians(view * 90)
        smoke.hide_render = True
        scene.frame_set(43)
        scene.update()
        render('idle', angle, 0, 43)
        smoke.hide_render = False
        scene.frame_set(0)
        for frame in range(1, 37):
            scene.frame_set(frame)
            if (frame - 1) % 5 == 0:
                render('work', angle, (frame - 1) // 5, frame)
    with open(os.path.join(args.out, 'as_toolmaker0', 'manifest.json'), 'w') as handle:
        handle.write(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
