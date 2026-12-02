# SPDX-License-Identifier: GPL-2.0-or-later
"""Render Wentam's original corn field with Blender 2.63 Internal."""
import hashlib
import os

import bpy

ROOT = 'external/uh-gfx/corn-field'


def require_blob(path, expected):
    with open(path, 'rb') as source:
        data = source.read()
    header = 'blob {}\0'.format(len(data)).encode()
    assert hashlib.sha1(header + data).hexdigest() == expected, path


def main():
    assert bpy.app.version[:2] == (2, 63)
    require_blob(bpy.data.filepath, '2701fa17a4428df003e9b874f0481dcc155e31b2')
    # The scene references the earth map shared with orakeldel's tobacco field.
    earth = os.path.abspath('external/uh-gfx/tobacco-field/earth2.png')
    require_blob(earth, '1fb8340acc2b078e5f2c604d927768bcd1202cb4')
    image = bpy.data.images['earth2.png']
    image.filepath = earth
    image.reload()

    scene = bpy.context.scene
    render = scene.render
    assert (scene.frame_start, scene.frame_end) == (1, 16)
    assert (render.resolution_x, render.resolution_y, render.resolution_percentage) == (192, 192, 100)
    assert render.engine == 'BLENDER_RENDER' and render.use_color_management
    render.image_settings.file_format = 'PNG'
    render.image_settings.color_mode = 'RGBA'
    render.alpha_mode = 'PREMUL'
    render.resolution_x = render.resolution_y = 384
    for name in ('stage_1.002', 'stage_1.003'):
        strand = scene.objects[name].data.materials[0].strand
        assert not strand.use_blender_units
        strand.root_size *= 2
        strand.tip_size *= 2

    output = os.path.abspath(os.path.join(ROOT, 'native'))
    os.makedirs(output, exist_ok=True)
    for frame in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(frame)
        bpy.ops.render.render()
        path = os.path.join(output, '{:02d}.png'.format(frame))
        bpy.data.images['Render Result'].save_render(path)


if __name__ == '__main__':
    main()
