# SPDX-License-Identifier: GPL-2.0-or-later
"""Render Wentam's original Pioneer storage hut in Blender 2.79 Internal."""
import hashlib
import os

import bpy

SOURCE_BLOB = 'c30689755167c09cc3f4d3c7ced00d5cb4fb6cdb'
OUTPUT = 'external/uh-gfx/storage-hut/native'


def main():
    with open(bpy.data.filepath, 'rb') as source:
        data = source.read()
    assert hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest() == SOURCE_BLOB

    scene = bpy.context.scene
    render = scene.render
    assert render.engine == 'BLENDER_RENDER'
    assert (render.resolution_x, render.resolution_y, render.resolution_percentage) == (512, 512, 25)
    assert bpy.data.images['dirt_texture1.png.001'].packed_file
    render.resolution_percentage = 50
    render.threads_mode = 'FIXED'
    render.threads = 4
    render.image_settings.file_format = 'PNG'
    render.image_settings.color_mode = 'RGBA'
    for frame, angle in enumerate((45, 315, 225, 135), start=1):
        scene.frame_set(frame)
        path = os.path.abspath(os.path.join(OUTPUT, 'idle', str(angle), '0@2x.png'))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        render.filepath = path
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
