# SPDX-License-Identifier: GPL-2.0-or-later
"""Render Kaschte's original vineyard growth cycle in Blender 2.69 Internal."""
import hashlib
import math
import os
import sys

import bpy

ROOT = 'external/uh-gfx/vineyard'


def require_blob(path, expected):
    with open(path, 'rb') as source:
        data = source.read()
    header = 'blob {}\0'.format(len(data)).encode()
    assert hashlib.sha1(header + data).hexdigest() == expected, path


def main():
    assert bpy.app.version[:2] == (2, 69)
    require_blob(bpy.data.filepath, 'e93d22e0bc4d4706e497c177943ac9088abf6057')
    texture = os.path.abspath(os.path.join(ROOT, 'dirt_texture1.png'))
    require_blob(texture, '501a68b1b16f864906d8034b74b0aec5e1e92968')
    image = bpy.data.images['dirt_texture1.png']
    image.filepath = texture
    image.reload()

    scene = bpy.context.scene
    render = scene.render
    assert (render.resolution_x, render.resolution_y, render.resolution_percentage) == (192, 192, 100)
    assert render.engine == 'BLENDER_RENDER' and render.alpha_mode == 'TRANSPARENT'
    render.image_settings.file_format = 'PNG'
    render.image_settings.color_mode = 'RGBA'
    for index in range(20):
        # The ground reference on layer 2 fills gaps between the shipped vine rows.
        scene.layers[index] = index in (0, 11)
    probe = '--sd-probe' in sys.argv
    if not probe:
        strand = bpy.data.materials['grass'].strand
        assert not strand.use_blender_units
        strand.root_size *= 2
        strand.tip_size *= 2
        render.resolution_x = render.resolution_y = 384

    output = os.path.abspath(os.path.join(ROOT, 'matched-sd' if probe else 'native'))
    if not os.path.isdir(output):
        os.makedirs(output)
    rig = scene.camera.parent
    rotation = rig.rotation_euler.z
    for view, angle in enumerate((45, 135, 225, 315)):
        rig.rotation_euler.z = rotation + view * math.pi / 2
        for frame in range(1, 5):
            scene.frame_set(frame)
            bpy.ops.render.render()
            path = os.path.join(output, '{}-{}.png'.format(angle, frame))
            bpy.data.images['Render Result'].save_render(path)


if __name__ == '__main__':
    main()
