# SPDX-License-Identifier: GPL-2.0-or-later
"""Render orakeldel's tobacco field at native 2x in Blender 2.59 Internal."""
import hashlib
import math
import os

import bpy

ROOT = 'external/uh-gfx/tobacco-field'
LAYERS = (2, 3, 11, 12, 13, 14, 15)


def require_blob(path, expected):
    with open(path, 'rb') as source:
        data = source.read()
    header = 'blob {}\0'.format(len(data)).encode()
    assert hashlib.sha1(header + data).hexdigest() == expected, path


def main():
    assert bpy.app.version[:2] == (2, 59)
    require_blob(bpy.data.filepath, 'cedd1d2009150adc801d5ac1a7a3755dd054aa44')
    texture = os.path.abspath(os.path.join(ROOT, 'earth2.png'))
    require_blob(texture, '1fb8340acc2b078e5f2c604d927768bcd1202cb4')
    image = bpy.data.images['earth2.png']
    image.filepath = texture
    image.reload()

    scene = bpy.context.scene
    render = scene.render
    assert (render.resolution_x, render.resolution_y, render.resolution_percentage) == (192, 192, 100)
    strand = bpy.data.materials['tobacco_small'].strand
    assert not strand.use_blender_units
    strand.root_size *= 2
    strand.tip_size *= 2
    render.resolution_x = render.resolution_y = 384

    output = os.path.abspath(os.path.join(ROOT, 'native'))
    if not os.path.isdir(output):
        os.makedirs(output)
    rig = scene.camera.parent
    rotation = rig.rotation_euler.z
    for view, angle in enumerate((45, 135, 225, 315)):
        rig.rotation_euler.z = rotation - view * math.pi / 2
        for layer in LAYERS:
            for index in range(20):
                scene.layers[index] = index in (0, layer - 1)
            scene.update()
            bpy.ops.render.render()
            path = os.path.join(output, '{}-{}.png'.format(angle, layer))
            bpy.data.images['Render Result'].save_render(path)


if __name__ == '__main__':
    main()
