# SPDX-License-Identifier: GPL-2.0-or-later
"""Render Dauerflucher's original potato field with Blender 2.59 Internal."""
import argparse
import hashlib
import os
import sys

import bpy

ROOT = 'external/uh-gfx'
ANGLES = (45, 135, 225, 315)
# Match the shipped silhouettes by scaling the original hairs about their roots.
STAGES = (('idle-0', .11), ('work-0', .36), ('work-1', .464),
          ('work-2', .602), ('work-3', .779), ('work-4', 1), ('idle_full-0', 1))


def require_blob(path, expected):
    with open(path, 'rb') as source:
        data = source.read()
    header = 'blob {}\0'.format(len(data)).encode()
    assert hashlib.sha1(header + data).hexdigest() == expected, path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--probe', action='store_true', help='Render at the original 192px size')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    assert bpy.app.version[:2] == (2, 59)
    require_blob(bpy.data.filepath, '75ab1febcab7530f8f423f17780ae3d708504624')
    earth = os.path.abspath(os.path.join(ROOT, 'pioneer-static/earth.png'))
    require_blob(earth, '1fb8340acc2b078e5f2c604d927768bcd1202cb4')
    image = bpy.data.images['earth.png']
    image.filepath = earth
    image.reload()

    scene = bpy.context.scene
    render = scene.render
    assert (render.resolution_x, render.resolution_y, render.resolution_percentage) == (192, 192, 100)
    assert render.engine == 'BLENDER_RENDER' and render.alpha_mode == 'PREMUL'
    scene.layers = [index in (0, 3) for index in range(20)]
    for layer in render.layers:
        layer.layers = list(scene.layers)
    render.file_format = 'PNG'
    render.color_mode = 'RGBA'
    if not args.probe:
        render.resolution_x = render.resolution_y = 384
        for material in ('grass', 'Material'):
            strand = bpy.data.materials[material].strand
            assert not strand.use_blender_units
            strand.root_size *= 2
            strand.tip_size *= 2

    output = os.path.abspath(os.path.join(ROOT, 'potato-field', 'reference' if args.probe else 'native'))
    os.makedirs(output, exist_ok=True)
    potatoes = scene.objects['potatoes'].particle_systems[0]
    flowers = scene.objects['flowers']
    scene.frame_set(1)
    scene.update()
    strands = [[key.co_hair_space.copy() for key in particle.hair_keys] for particle in potatoes.particles]
    assert len(strands) == 3000 and all(strands)
    for frame, angle in enumerate(ANGLES, 1):
        scene.frame_set(frame)
        for stage, factor in STAGES:
            flowers.hide_render = stage != 'idle_full-0'
            for particle, positions in zip(potatoes.particles, strands):
                root = positions[0]
                for key, position in zip(particle.hair_keys, positions):
                    key.co_hair_space = root + (position - root) * factor
            scene.update()
            bpy.ops.render.render()
            path = os.path.join(output, '{}-{}.png'.format(angle, stage))
            bpy.data.images['Render Result'].save_render(path)


if __name__ == '__main__':
    main()
