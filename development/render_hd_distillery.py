# SPDX-License-Identifier: GPL-2.0-or-later
"""Render Manthus's original distillery in Blender 2.76 Internal."""
import argparse
import hashlib
import math
import os
import sys

import bpy

ROOT = 'external/uh-gfx/distillery'
HEADINGS = (45, 135, 225, 315)
WORK_FRAMES = (35, 45, 55, 65, 75)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--sd-proof', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    assert bpy.app.version[:2] == (2, 76)
    with open(bpy.data.filepath, 'rb') as source:
        data = source.read()
    assert hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest() == 'd39905480e4e3d0874a9b5bfbc989ed9acacff09'

    dirt = bpy.data.images['dirt_texture1.png']
    dirt.filepath = os.path.abspath(os.path.join(ROOT, 'resources', 'dirt_texture1.png'))
    assert os.path.isfile(dirt.filepath)
    dirt.reload()
    assert bpy.data.images['Moss0087_1_S.jpg'].packed_file

    scene = bpy.context.scene
    render = scene.render
    assert (render.engine, render.resolution_x, render.resolution_y, render.resolution_percentage) == (
        'BLENDER_RENDER', 128, 98, 100)
    output = 'sd-proof' if args.sd_proof else 'native'
    if not args.sd_proof:
        render.resolution_x *= 2
        render.resolution_y *= 2
        for material in bpy.data.materials:
            if not material.strand.use_blender_units:
                material.strand.root_size *= 2
                material.strand.tip_size *= 2
    render.image_settings.file_format = 'PNG'
    render.image_settings.color_mode = 'RGBA'
    render.alpha_mode = 'TRANSPARENT'
    render.pixel_filter_type = 'CATMULLROM'
    render.use_stamp = False
    render.threads_mode = 'FIXED'
    render.threads = 4

    rig = scene.camera.parent
    rotation = rig.rotation_euler.z
    smoke = scene.objects['smoke']
    smoke_system = smoke.particle_systems[0]
    assert smoke_system.settings.render_type == 'HALO'
    smoke_system.settings.particle_size = smoke.data.materials[smoke_system.settings.material - 1].halo.size

    def render_frame(action, angle, index):
        suffix = '' if args.sd_proof else '@2x'
        path = os.path.abspath(os.path.join(ROOT, output, action, str(angle), '{}{}.png'.format(index, suffix)))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        render.filepath = path
        bpy.ops.render.render(write_still=True)

    for view, angle in enumerate(HEADINGS):
        rig.rotation_euler.z = rotation - view * math.pi / 2
        smoke.hide_render = True
        scene.frame_set(WORK_FRAMES[0])
        scene.update()
        render_frame('idle', angle, 0)
        smoke.hide_render = False
        scene.frame_set(0)
        for frame in range(1, WORK_FRAMES[-1] + 1):
            scene.frame_set(frame)
            if frame in WORK_FRAMES:
                render_frame('work', angle, WORK_FRAMES.index(frame))


if __name__ == '__main__':
    main()
