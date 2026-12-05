# SPDX-License-Identifier: GPL-2.0-or-later
"""Render Kaschte's original sugarcane field with Blender 2.59 Internal."""
import argparse
import hashlib
import os
import sys

import bpy

ROOT = 'external/uh-gfx'
# Fit leaf and stalk lengths to the shipped poses. The last work pose keeps
# their mature lengths but lowers them slightly below the flowering height.
GROWTH = (
    (.24, .24, 0),
    (.34, .24, 0),
    (.40, .27, 0),
    (.58, .46, 0),
    (1, 1, .05),
    (1, 1, 0),
)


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
    require_blob(bpy.data.filepath, '60809db4c511b43f887457a61f26968c37feb34d')
    textures = (
        ('earth.png', 'pioneer-static/earth.png', '1fb8340acc2b078e5f2c604d927768bcd1202cb4'),
        ('grass_4.png', 'pioneer-static/grass_4.png', '2a638344f1e050fe0d29f5a7da2416f02ea1ff93'),
    )
    for name, relative, blob in textures:
        path = os.path.abspath(os.path.join(ROOT, relative))
        require_blob(path, blob)
        image = bpy.data.images[name]
        image.filepath = path
        image.reload()

    scene = bpy.context.scene
    render = scene.render
    assert (render.resolution_x, render.resolution_y, render.resolution_percentage) == (192, 192, 100)
    assert render.engine == 'BLENDER_RENDER' and render.alpha_mode == 'PREMUL'
    scene.layers = [index in (0, 4) for index in range(20)]
    for layer in render.layers:
        layer.layers = list(scene.layers)
    render.file_format = 'PNG'
    render.color_mode = 'RGBA'

    leaves = scene.objects['Plane.002']
    stalks = scene.objects['Plane.004']
    flowers = scene.objects['Plane.005']
    if not args.probe:
        render.resolution_x = render.resolution_y = 384
        for emitter in (leaves, stalks, flowers):
            strand = emitter.data.materials[0].strand
            assert not strand.use_blender_units
            strand.root_size *= 2
            strand.tip_size *= 2

    output = os.path.abspath(os.path.join(ROOT, 'sugar-field', 'reference' if args.probe else 'native'))
    os.makedirs(output, exist_ok=True)
    scene.frame_set(1)
    scene.update()
    # The shipped graphics show frame 1 in every heading.
    plants = []
    for emitter in (leaves, stalks):
        emitter.animation_data_clear()
        system = emitter.particle_systems[0]
        strands = [[key.co_hair_space.copy() for key in particle.hair_keys] for particle in system.particles]
        assert len(strands) == 1000 and all(strands)
        plants.append((emitter, emitter.location.z, system, strands))

    for stage, (leaf_length, stalk_length, depth) in enumerate(GROWTH):
        flowers.hide_render = stage != len(GROWTH) - 1
        for (emitter, height, system, strands), factor in zip(plants, (leaf_length, stalk_length)):
            emitter.location.z = height - depth
            for particle, positions in zip(system.particles, strands):
                root = positions[0]
                for key, position in zip(particle.hair_keys, positions):
                    key.co_hair_space = root + (position - root) * factor
        scene.update()
        bpy.ops.render.render()
        path = os.path.join(output, '{}.png'.format(stage))
        bpy.data.images['Render Result'].save_render(path)


if __name__ == '__main__':
    main()
