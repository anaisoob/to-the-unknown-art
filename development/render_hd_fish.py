# SPDX-License-Identifier: GPL-2.0-or-later
"""Render the preserved Lamoot/WeaponGuy trout mesh into a native HD school.

Blender2.79 Internal retains the packed source texture. The original spare trout
is reused, with six independently meandering fish, subtle tail flex and
translucent underwater appearance. Uses a calm48-frame/8000ms visual loop,
128px logical canvas and four camera views. This adapts the school;
it does not claim to recover lmg's exact2011 arrangement of the original mesh.

blender -b -noaudio --disable-autoexec trout_school_anim_1.blend -t4
  -P development/render_hd_fish.py -- --out /tmp/ttu-hd-fish
"""
import argparse
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fish_motion import DURATION, FRAMES, pose


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    scene = bpy.context.scene
    assert bpy.app.version < (2, 80, 0)
    original = bpy.data.objects['Cylinder.001']
    mesh = original.data.copy()
    xs = [v.co.x for v in mesh.vertices]
    centre = (min(xs)+max(xs))/2
    length = max(xs)-min(xs)
    # Native mesh detail; no use of SD sprite pixels in the renderer.
    mesh.transform(Matrix.Scale(8.0/length, 4) * Matrix.Translation((-centre, 0, 0)))
    for obj in list(scene.objects):
        scene.objects.unlink(obj)
    fishes = []
    for index in range(6):
        fish = bpy.data.objects.new('trout_' + str(index), mesh.copy())
        scene.objects.link(fish)
        fish.layers = [i == 0 for i in range(20)]
        fishes.append(fish)
    base = [v.co.copy() for v in mesh.vertices]
    scene.layers = [i == 0 for i in range(20)]
    scene.world.horizon_color = (.45, .5, .55)
    scene.world.light_settings.use_environment_light = True
    scene.world.light_settings.environment_energy = .8
    lamp = bpy.data.lamps.new('sun', 'SUN')
    lamp.energy = .9
    sun = bpy.data.objects.new('sun', lamp)
    scene.objects.link(sun)
    sun.rotation_euler = (.4, -.6, -.8)
    camera = bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
    scene.objects.link(camera)
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = 128
    camera.data.shift_y = .0625
    camera.location = (0, -60*math.cos(math.pi/6), 60*math.sin(math.pi/6))
    camera.rotation_euler = (math.pi/3, 0, 0)
    scene.camera = camera
    scene.render.engine = 'BLENDER_RENDER'
    scene.render.resolution_x = scene.render.resolution_y = 256
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.alpha_mode = 'TRANSPARENT'
    scene.render.use_antialiasing = True
    scene.render.antialiasing_samples = '16'
    scene.render.use_stamp = False
    scene.view_settings.view_transform = 'Default'
    paths = []
    for rotation in (45, 135, 225, 315):
        view_angle = math.radians(rotation-45)
        view = Matrix.Rotation(view_angle, 4, 'Z')
        for frame in range(FRAMES):
            phase = 2*math.pi*frame/FRAMES
            for index, fish in enumerate(fishes):
                position, heading = pose(index, phase)
                fish.location = view * Vector(position)
                fish.rotation_euler.z = heading + view_angle
                for vertex, co in zip(fish.data.vertices, base):
                    vertex.co = co
                    tail = max(0, min(1, (-co.x+.5)/4))
                    vertex.co.y += .55*tail*tail*math.sin(phase*8 + index + tail*2)
                fish.data.update()
            scene.update()
            path = os.path.join(args.out, 'as_fish0', 'idle', str(rotation), '{:03d}@2x.png'.format(frame))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            scene.render.filepath = path
            bpy.ops.render.render(write_still=True)
            # Water tints/obscures the fish, as in the old translucent sprites.
            image = bpy.data.images.load(path)
            pixels = list(image.pixels)
            for offset in range(0, len(pixels), 4):
                pixels[offset] *= .42
                pixels[offset+1] *= .55
                pixels[offset+2] *= .65
                pixels[offset+3] *= .82
            image.pixels = pixels
            image.save()
            bpy.data.images.remove(image)
            paths.append(path)
    marker = os.path.join(args.out, 'as_fish0', 'idle', 'tm_' + str(DURATION))
    # The existing timing marker is a file, not a directory.
    with open(marker, 'w'):
        pass
    with open(os.path.join(args.out, 'manifest.json'), 'w') as output:
        json.dump({'source': bpy.data.filepath, 'native_size': [256, 256], 'logical_size': [128, 128], 'frames': paths, 'duration_ms': DURATION}, output, indent=2)


if __name__ == '__main__':
    main()
