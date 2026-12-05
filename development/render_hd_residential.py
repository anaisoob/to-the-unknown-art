# SPDX-License-Identifier: GPL-2.0-or-later
"""Native faithful residential tents, Blender2.79 Internal and original materials.

Open kaschte/uh_sailor_tent_01 or02-BLENDER-v257.blend and run with -- --variant 0. All frames are staged before installation.
"""
import argparse
import hashlib
import json
import math
import os
import sys

import bpy
from mathutils import Matrix


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--variant', choices=tuple(str(i) for i in range(6)), required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    assert bpy.app.version < (2, 80, 0)
    scene = bpy.context.scene
    assert scene.render.engine == 'BLENDER_RENDER'
    source = bpy.data.filepath
    # Keep original fire EMITTER systems; only broken legacy grass HAIR is removed.
    for obj in list(scene.objects):
        for modifier in list(obj.modifiers):
            if modifier.type == 'PARTICLE_SYSTEM' and modifier.particle_system.settings.type == 'HAIR':
                obj.modifiers.remove(modifier)
        if any(m and m.name in ('Material.002', 'Material.013') for m in getattr(obj.data, 'materials', [])):
            obj.hide_render = True
        if obj.type == 'MESH' and not len(obj.data.vertices):
            scene.objects.unlink(obj)
            bpy.data.objects.remove(obj)
    scene.layers = [i == 0 for i in range(20)]
    for layer in scene.render.layers:
        layer.layers = list(scene.layers)
        layer.layers_exclude = [False] * 20
    camera = scene.camera
    camera.data.ortho_scale = 4.2 * 160 / 128
    camera.data.sensor_fit = 'VERTICAL'
    camera.data.shift_x, camera.data.shift_y = 0, .2
    scene.render.resolution_x, scene.render.resolution_y = 384, 320
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.alpha_mode = 'TRANSPARENT'
    scene.render.use_antialiasing = True
    scene.render.antialiasing_samples = '16'
    scene.render.use_stamp = False
    scene.render.threads_mode, scene.render.threads = 'FIXED', 4
    objects = [o for o in scene.objects if o.type == 'MESH']
    originals = {o.name: o.matrix_world.copy() for o in objects}
    name = 'as_tent' + args.variant
    count = 25 if args.variant == '1' else 1
    report = {'action_set': name, 'source': source,
              'source_sha256': hashlib.sha256(open(source, 'rb').read()).hexdigest(),
              'native_pixels': [384, 320], 'logical_pixels': [192, 160],
              'duration_ms': 500 if count == 1 else 1000, 'frames_per_heading': count, 'frames': []}
    out = 'dist/hd-buildings/screenshots/hd-residential/native/' + name
    if count > 1:
        os.makedirs(out + '/idle', exist_ok=True)
        open(out + '/idle/tm_1000', 'a').close()
    for index, angle in enumerate((45, 135, 225, 315)):
        rotation = Matrix.Rotation(math.radians(index * 90), 4, 'Z')
        for obj in objects:
            obj.parent = None
            obj.matrix_world = rotation * originals[obj.name]
        # Warm the original particle fire up before taking a25-frame steady loop.
        # Restart cache after rotating emitters so each heading uses its own geometry.
        for particle in bpy.data.particles:
            if particle.type == 'EMITTER':
                particle.count = particle.count  # invalidate stale particle cache
        for frame in range(1, 51 if count > 1 else 2):
            scene.frame_set(frame)
        for frame in range(count):
            scene.frame_set(51 + frame if count > 1 else 1)
            filename = ('0' if count == 1 else '%04d' % (frame + 1)) + '@2x.png'
            path = out + '/idle/' + str(angle) + '/' + filename
            os.makedirs(os.path.dirname(path), exist_ok=True)
            scene.render.filepath = os.path.abspath(path)
            bpy.ops.render.render(write_still=True)
            report['frames'].append({'path': path, 'source_frame': scene.frame_current,
                                     'sha256': hashlib.sha256(open(path, 'rb').read()).hexdigest()})
        print('HD RESIDENTIAL', name, angle, count, flush=True)
    with open(out + '-manifest.json', 'w') as handle:
        handle.write(json.dumps(report, indent=2) + '\n')
    print('HD RESIDENTIAL COMPLETE', name, len(report['frames']), flush=True)


if __name__ == '__main__':
    main()
