# SPDX-License-Identifier: GPL-2.0-or-later
"""Render original weaponsmith idle/work artwork natively in Blender 2.79 Internal.

Preserve original materials, geometry and 8-frame smoke animation. Warm the
original three halo emitters from frame 1 before rendering frames 19..26,
matching the saved source animation start. Idle hides only smoke.000 and
smoke.001; all original scene layers and props remain enabled. Symmetric padding preserves world density.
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
    parser.add_argument('--out', default='external/uh-gfx/pioneer-static/weaponsmith-native')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    assert bpy.app.version < (2, 80, 0)
    assert os.path.basename(bpy.data.filepath) == 'weaponsmith.blend'
    data = open(bpy.data.filepath, 'rb').read()
    assert hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest() == 'd453a0d2dbd61a87b4bda29944152f2892f56852'
    scene = bpy.context.scene
    assert scene.render.engine == 'BLENDER_RENDER'
    resources = os.path.abspath('external/uh-gfx/pioneer-static/weaponsmith-resources')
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
    assert (scene.render.resolution_x, scene.render.resolution_y) == (128, 128)
    scene.camera.data.sensor_fit = 'VERTICAL'
    scene.camera.data.ortho_scale *= 160 / 128
    scene.camera.data.shift_y *= 128 / 160
    scene.render.resolution_x, scene.render.resolution_y = 384, 320
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.alpha_mode = 'TRANSPARENT'
    scene.render.use_stamp = False
    scene.render.use_antialiasing = True
    scene.render.antialiasing_samples = '16'
    scene.render.threads_mode, scene.render.threads = 'FIXED', 4
    rig = scene.camera.parent
    assert rig and rig.name == 'render_setup_center'
    original_rotation = rig.rotation_euler.z
    smokes = [scene.objects[name] for name in ('smoke.000', 'smoke.001')]
    assert [len(o.particle_systems) for o in smokes] == [1, 2]
    assert all(p.settings.render_type == 'HALO' for o in smokes for p in o.particle_systems)
    report = {'source': bpy.data.filepath, 'source_sha256': hashlib.sha256(data).hexdigest(),
              'action_set': 'as_weaponsmith0', 'native_pixels': [384, 320],
              'logical_pixels': [192, 160], 'original_logical_pixels': [128, 128],
              'work_cycle_ms': 1400, 'frames': []}

    def render(action, angle, index, source_frame):
        path = os.path.abspath(os.path.join(args.out, 'as_weaponsmith0', action, str(angle),
                                           '{:03d}@2x.png'.format(index)))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        report['frames'].append({'action': action, 'rotation': angle, 'index': index,
                                 'source_frame': source_frame, 'path': path,
                                 'sha256': hashlib.sha256(open(path, 'rb').read()).hexdigest()})

    for view, angle in enumerate((45, 135, 225, 315)):
        # Minus camera rotation matches all four existing game headings.
        rig.rotation_euler.z = original_rotation - math.radians(view * 90)
        for smoke in smokes:
            smoke.hide_render = False
        scene.update()
        for frame in range(0, 19):
            scene.frame_set(frame)
        for index in range(8):
            scene.frame_set(index + 19)
            render('work', angle, index, index + 19)
        scene.frame_set(19)
        for smoke in smokes:
            smoke.hide_render = True
        scene.update()
        render('idle', angle, 0, 19)
    with open(os.path.join(args.out, 'as_weaponsmith0', 'manifest.json'), 'w') as handle:
        handle.write(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
