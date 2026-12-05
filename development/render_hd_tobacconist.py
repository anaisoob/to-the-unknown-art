# SPDX-License-Identifier: GPL-2.0-or-later
"""Render orakeldel's original tobacconist in Blender 2.79 Internal."""
import hashlib
import math
import os

import bpy

ROOT = 'external/uh-gfx/tobacconist'


def require_blob(path, expected):
    with open(path, 'rb') as source:
        data = source.read()
    assert hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest() == expected


def main():
    require_blob(bpy.data.filepath, 'aea75bb1c9e71606469e2c4e2714914c5125a4d2')
    dirt_path = os.path.abspath(os.path.join(ROOT, 'dirt.png'))
    require_blob(dirt_path, '253ddc6a18c9cfde99e5f04bc90fd92c8e582135')
    dirt = bpy.data.images['untitled']
    dirt.filepath = dirt_path
    dirt.reload()

    scene = bpy.context.scene
    render = scene.render
    assert render.engine == 'BLENDER_RENDER'
    assert (render.resolution_x, render.resolution_y, render.resolution_percentage) == (128, 128, 100)
    for material in bpy.data.materials:
        if not material.strand.use_blender_units:
            material.strand.root_size *= 2
            material.strand.tip_size *= 2
    render.resolution_x = render.resolution_y = 256
    render.image_settings.file_format = 'PNG'
    render.image_settings.color_mode = 'RGBA'
    render.alpha_mode = 'TRANSPARENT'
    render.use_stamp = False
    render.threads_mode = 'FIXED'
    render.threads = 4
    rig = scene.camera.parent
    rotation = rig.rotation_euler.z
    for view, angle in enumerate((45, 135, 225, 315)):
        rig.rotation_euler.z = rotation - view * math.pi / 2
        scene.update()
        path = os.path.abspath(os.path.join(ROOT, 'native', 'idle', str(angle), '0@2x.png'))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        render.filepath = path
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
