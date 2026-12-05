# SPDX-License-Identifier: GPL-2.0-or-later
"""Render the original thin wooden signal fire in Blender 2.79 Internal.

Restore the legacy material HALO particle sizes before sequential warmup.
The installer retains the original PNGs' premultiplied colour convention.
"""
import argparse
import hashlib
import json
import os
import sys

import bpy

ROOT = 'external/uh-gfx/signalfire'


def blob(data):
    return hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', default=ROOT + '/raw-native')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    assert bpy.app.version < (2, 80, 0)
    source = open(bpy.data.filepath, 'rb').read()
    assert blob(source) == 'fdf5a6206d32a2961cc74866367636ad65b13943'
    resources = {'dirt_texture1.png': '501a68b1b16f864906d8034b74b0aec5e1e92968',
                 'planks_a.png': '56709e3ce7725924d7a1abc4bea0d5dfb7e2e7c2',
                 'stones.png': '765454198fbf1bb562f75d3859c6c4afa67104d0',
                 'stones_bump.png': 'd75c5c57e4d8a7594aceadd0eb23e3638786dff1'}
    for image in bpy.data.images:
        if image.source == 'FILE' and not image.packed_file:
            name = os.path.basename(image.filepath)
            path = os.path.abspath(ROOT + '/resources/' + name)
            assert name in resources and blob(open(path, 'rb').read()) == resources[name]
            image.filepath = path
            image.reload()
    scene = bpy.context.scene
    assert scene.render.engine == 'BLENDER_RENDER'
    assert (scene.render.resolution_x, scene.render.resolution_y) == (64, 128)
    halos = []
    for obj in scene.objects:
        for particles in obj.particle_systems:
            settings = particles.settings
            material = obj.data.materials[settings.material - 1]
            assert settings.render_type == 'HALO' and material.type == 'HALO'
            assert settings.particle_size == 1
            settings.particle_size = material.halo.size
            halos.append({'object': obj.name, 'legacy_halo_size': material.halo.size,
                          'seed': particles.seed, 'count': settings.count})
    assert len(halos) == 2
    scene.render.resolution_x, scene.render.resolution_y = 128, 256
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.alpha_mode = 'TRANSPARENT'
    scene.render.use_stamp = False
    scene.render.threads_mode, scene.render.threads = 'FIXED', 4
    rig = scene.camera.parent
    assert abs(rig.rotation_euler.z) < .00001
    report = {'action_set': 'as_signalfire_wooden0', 'source': bpy.data.filepath,
              'source_sha256': hashlib.sha256(source).hexdigest(), 'resources': resources,
              'native_pixels': [128, 256], 'logical_pixels': [64, 128],
              'nominal_duration_ms': 1400, 'halos': halos, 'frames': []}
    # Every original SD heading contains the same sixteen byte-identical frames.
    # Preserve the original billboard rather than introducing new model views.
    for angle in (45,):
        scene.frame_set(0)
        for frame in range(1, 136):
            scene.frame_set(frame)
            scene.update()
            if frame < 60 or frame % 5:
                continue
            path = os.path.abspath(os.path.join(args.out, 'as_signalfire_wooden0', 'idle',
                                                str(angle), '{:04d}.png'.format(frame)))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            scene.render.filepath = path
            bpy.ops.render.render(write_still=True)
            report['frames'].append({'rotation': angle, 'source_frame': frame, 'path': path,
                                     'sha256': hashlib.sha256(open(path, 'rb').read()).hexdigest()})
    originals = list(report['frames'])
    for angle in (135, 225, 315):
        for frame in originals:
            path = os.path.abspath(os.path.join(args.out, 'as_signalfire_wooden0', 'idle',
                                                str(angle), '{:04d}.png'.format(frame['source_frame'])))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'wb') as handle:
                handle.write(open(frame['path'], 'rb').read())
            entry = dict(frame)
            entry.update(rotation=angle, path=path)
            report['frames'].append(entry)
    with open(os.path.join(args.out, 'manifest.json'), 'w') as handle:
        handle.write(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
