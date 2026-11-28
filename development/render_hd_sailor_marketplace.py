# SPDX-License-Identifier: GPL-2.0-or-later
"""Render the original sailors Main Square and its archived gamma-cross fire loop.

Run in Blender 2.79 with mainsquare-sailors.blend. Outputs native 768x448
frames; preserves the original 26-frame loop and all geometry/materials.
"""
import hashlib
import math
import os

import bpy

ROOT = os.path.abspath('external/uh-gfx/pioneer-static')
OUT = os.path.join(ROOT, 'mainsquare-sailors-native')


def verify(path, blob):
    data = open(path, 'rb').read()
    assert hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest() == blob


def main():
    verify(bpy.data.filepath, '734c4a3d3367bb792715ac3e61cbfe0307f0409a')
    resources = {
        'dirt_texture2.png': 'e4aa1749daba7c7365649dea1a7225c00aaa1ab1',
        'marktstand_Cube.tga': '0da1ef087952bd2081c01d61a4d042fa38d62323',
        'marktstand_Plane.tga': '3dcd3178d0caa3b5f2a89ffa17bb85d68e0c6c60',
        'Unbenannt-1.jpg': 'd050a188e454599b66cdb33a94e7bc1c8e31164e',
    }
    for name, blob in resources.items():
        verify(os.path.join(ROOT, 'mainsquare-sailors-resources', name), blob)
    scene = bpy.context.scene
    for image in bpy.data.images:
        if image.source == 'FILE' and not image.packed_file:
            # The archived datablock is dirt2 but its saved author-local path
            # points at dirt1. Dirt2 reproduces the shipped plaza and paths.
            name = 'dirt_texture2.png' if image.name == 'dirt_texture2.png' else os.path.basename(image.filepath)
            image.filepath = os.path.join(ROOT, 'mainsquare-sailors-resources', name)
            assert os.path.isfile(image.filepath), name
            image.reload()
    for material in bpy.data.materials:
        for index, slot in enumerate(material.texture_slots):
            if slot and material.use_textures[index] and slot.texture and slot.texture.type == 'IMAGE':
                assert slot.texture.image and os.path.isfile(bpy.path.abspath(slot.texture.image.filepath)), material.name
        if not material.strand.use_blender_units:
            material.strand.root_size *= 2
            material.strand.tip_size *= 2
    scene.render.resolution_x, scene.render.resolution_y = 768, 448
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.alpha_mode = 'TRANSPARENT'
    scene.render.use_stamp = False
    scene.render.use_antialiasing = True
    scene.render.antialiasing_samples = '16'
    scene.render.threads_mode, scene.render.threads = 'FIXED', 4
    # All four shipped views have a measured 6.5-logical-pixel vertical offset
    # from the saved source composition. Align via projection, without scaling.
    scene.camera.data.shift_y += 13 / 768
    rig = scene.camera.parent
    rotation = rig.rotation_euler.z
    for angle in (45, 135, 225, 315):
        rig.rotation_euler.z = rotation - math.radians(angle - 45)
        for frame in range(60):
            scene.frame_set(frame)
            scene.update()
            if frame >= 31:
                scene.render.filepath = os.path.join(OUT, 'raw', str(angle), '{}.png'.format(frame - 30))
                bpy.ops.render.render(write_still=True)
        # The embedded original render.py renders the saved frame first,
        # before setting source31..59. Saved frame59 is retained as raw0.
        with open(os.path.join(OUT, 'raw', str(angle), '0.png'), 'wb') as handle:
            handle.write(open(os.path.join(OUT, 'raw', str(angle), '29.png'), 'rb').read())
    loop = os.path.join(ROOT, 'mainsquare-sailors-master-loop.blend')
    verify(loop, '002cd1f1d3870ddd957cc07cb47e4ca29ba09270')
    bpy.ops.wm.open_mainfile(filepath=loop)
    scene = bpy.context.scene
    # Archived editor uses square output; retain rectangular source composition
    # instead of stretching the building vertically in the sequence editor.
    scene.render.resolution_x, scene.render.resolution_y = 768, 448
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.use_stamp = False
    for angle in (45, 135, 225, 315):
        for strip in scene.sequence_editor.sequences_all:
            if strip.type == 'IMAGE':
                strip.directory = os.path.join(OUT, 'raw', str(angle)) + '/'
        for frame in range(26):
            scene.frame_set(frame)
            scene.render.filepath = os.path.join(OUT, 'as_mainsquare0', 'work', str(angle), '{:03d}@2x.png'.format(frame))
            bpy.ops.render.render(write_still=True)
    print('PASS: 104 native sailors marketplace frames rendered')


if __name__ == '__main__':
    main()
