# SPDX-License-Identifier: GPL-2.0-or-later
"""Render orakeldel's shipped salt pond model in Blender 2.59 Internal."""
import hashlib
import math
import os

import bpy

ROOT = 'external/uh-gfx/salt-ponds'
LAYERS = (1, 10, 11, 12, 13, 14, 3)


def require_blob(path, expected):
    with open(path, 'rb') as source:
        data = source.read()
    assert hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest() == expected


def main():
    assert bpy.app.version[:2] == (2, 59)
    require_blob(bpy.data.filepath, '98e5adb470dffc2df1ad6b4ed37bfce464ae10e6')
    texture = os.path.abspath(os.path.join(ROOT, 'salt.png'))
    require_blob(texture, '19529dc150b1ea32f3096f8f81565af13adf91ac')
    image = bpy.data.images['untitled']
    image.filepath = texture
    image.reload()

    scene = bpy.context.scene
    render = scene.render
    assert (render.resolution_x, render.resolution_y, render.resolution_percentage) == (192, 192, 100)
    for material in bpy.data.materials:
        if not material.strand.use_blender_units:
            material.strand.root_size *= 2
            material.strand.tip_size *= 2
    render.resolution_x = render.resolution_y = 384
    render.use_stamp = False
    render.threads_mode = 'FIXED'
    render.threads = 4

    rig = scene.camera.parent
    rotation = rig.rotation_euler.z
    for view, angle in enumerate((45, 135, 225, 315)):
        rig.rotation_euler.z = rotation - view * math.pi / 2
        for layer in LAYERS:
            for index in range(20):
                scene.layers[index] = index in (0, layer)
            scene.update()
            path = os.path.abspath(os.path.join(ROOT, 'native', '{}-{}.png'.format(angle, layer)))
            if not os.path.isdir(os.path.dirname(path)):
                os.makedirs(os.path.dirname(path))
            render.filepath = path
            bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
