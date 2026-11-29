# SPDX-License-Identifier: GPL-2.0-or-later
"""Render the original starting chapel and wooden defense tower in Blender 2.79.

Run with --factory-startup -noaudio --disable-autoexec and the chosen source
file. Native renders and source-resolution proofs remain outside game content.
The tower intentionally retains the original shared view for all four headings.
"""
import argparse
import hashlib
import json
import os
import sys

import bpy


def digest(path):
    with open(path, 'rb') as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--asset', choices=('chapel', 'tower'), required=True)
    parser.add_argument('--scale', type=int, choices=(1, 2), default=2)
    parser.add_argument('--out', required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    assert bpy.app.version[:2] == (2, 79)
    scene = bpy.context.scene
    assert scene.render.engine == 'BLENDER_RENDER'
    scale = args.scale
    resources = []
    if args.asset == 'chapel':
        assert os.path.basename(bpy.data.filepath) == 'source.blend'
        for image in bpy.data.images:
            if image.source != 'FILE' or image.packed_file:
                continue
            filename = os.path.basename(image.filepath)
            # Keep the source's named dirt map, also used by other original UH
            # models. The archive's alternative dirt_texture2 is preserved too.
            if filename == 'dirt_texture1.png':
                path = 'external/uh-gfx/sunsail/resources/dirt_texture1.png'
            else:
                path = 'external/uh-gfx/chapel/' + filename
            path = os.path.abspath(path)
            assert os.path.isfile(path), path
            image.filepath = path
            image.reload()
            resources.append({'path': path, 'sha256': digest(path)})
        name = 'as_sunsail0'
        logical = [128, 128]
        for material in bpy.data.materials:
            if not material.strand.use_blender_units:
                material.strand.root_size *= scale
                material.strand.tip_size *= scale
    else:
        assert os.path.basename(bpy.data.filepath) == 'woodentower.blend'
        assert all(image.packed_file for image in bpy.data.images
                   if image.source == 'FILE')
        name = 'as_woodentower0'
        logical = [128, 208]
    scene.render.resolution_x = 128 * scale
    scene.render.resolution_y = (128 if args.asset == 'chapel' else 256) * scale
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.alpha_mode = 'TRANSPARENT'
    scene.render.use_stamp = False
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 4
    report = {'asset': args.asset, 'action_set': name,
              'source': bpy.data.filepath, 'source_sha256': digest(bpy.data.filepath),
              'logical_pixels': logical, 'scale': scale, 'resources': resources,
              'shared_heading': args.asset == 'tower', 'frames': []}
    for index, angle in enumerate((45, 135, 225, 315)):
        # Tower SD files are byte-identical: frame 1 is their actual source.
        # Chapel's original four-frame object rotation keeps lighting fixed.
        frame = index + 1 if args.asset == 'chapel' else 1
        scene.frame_set(frame)
        filename = '0@2x.png' if scale == 2 else '0.png'
        path = os.path.abspath(os.path.join(args.out, name, 'idle', str(angle), filename))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        report['frames'].append({'rotation': angle, 'source_frame': frame,
                                 'raw_path': path, 'raw_sha256': digest(path)})
    os.makedirs(args.out, exist_ok=True)
    with open(os.path.join(args.out, name + '-render.json'), 'w') as handle:
        json.dump(report, handle, indent=2)
        handle.write('\n')


if __name__ == '__main__':
    main()
