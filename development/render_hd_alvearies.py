# SPDX-License-Identifier: GPL-2.0-or-later
"""Render Kaschte's original bee flight loop in Blender 2.69 Internal."""
import argparse
import hashlib
import math
import os
import sys

import bpy

ROOT = 'external/uh-gfx/alvearies'
ANGLES = (45, 135, 225, 315)
LAYERS = (1, 2, 4, 11, 12, 13, 14)


def require_blob(path, expected):
    with open(path, 'rb') as source:
        data = source.read()
    header = 'blob {}\0'.format(len(data)).encode()
    assert hashlib.sha1(header + data).hexdigest() == expected, path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--heading', type=int, choices=ANGLES)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    assert bpy.app.version[:2] == (2, 69)
    require_blob(bpy.data.filepath, 'cd33faae16f61162b86c19b7096614dee4c820e3')
    texture = os.path.abspath(os.path.join(ROOT, 'dirt_texture1.png'))
    require_blob(texture, '501a68b1b16f864906d8034b74b0aec5e1e92968')
    image = bpy.data.images['dirt_texture1.png']
    image.filepath = texture
    image.reload()

    scene = bpy.context.scene
    render = scene.render
    assert (render.resolution_x, render.resolution_y, render.resolution_percentage) == (192, 192, 100)
    assert render.engine == 'BLENDER_RENDER' and render.alpha_mode == 'TRANSPARENT'
    for index in range(20):
        scene.layers[index] = index + 1 in LAYERS
    # Keep the flowers on layer 2 and remove its reference ground plane.
    scene.objects['field_ground.001'].hide_render = True
    strand = bpy.data.materials['grass'].strand
    assert not strand.use_blender_units
    strand.root_size *= 2
    strand.tip_size *= 2
    render.resolution_x = render.resolution_y = 384

    output = os.path.abspath(os.path.join(ROOT, 'native'))
    os.makedirs(output, exist_ok=True)
    rig = scene.camera.parent
    rotation = rig.rotation_euler.z
    for angle in (ANGLES if args.heading is None else (args.heading,)):
        rig.rotation_euler.z = rotation + math.radians(angle - 45)
        for frame in range(1, 21):
            scene.frame_set(frame)
            scene.update()
            bpy.ops.render.render()
            path = os.path.join(output, '{}-{:02d}.png'.format(angle, frame))
            bpy.data.images['Render Result'].save_render(path)


if __name__ == '__main__':
    main()
