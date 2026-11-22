# SPDX-License-Identifier: GPL-2.0-or-later

"""Native HD comparison from the original UH grass, using Blender 2.79 Internal.

Source: janexx/tiles/grasstiles_unknownscribe_remake-BLENDER_v277.blend in
unknown-horizons/gfx, CC BY-SA 3.0 (Jana Weigel, based on Unknownscribe).
Blender 2.79 preserves original strands and procedural colour ramps; Blender 4.5
discards the old hair data. This script deliberately supports Python 3.5.
The original camera, lighting, materials and particle settings are retained.

blender -noaudio -b --factory-startup --disable-autoexec <source.blend>
  --python development/render_classic_grass.py -- --samples 16
"""

import argparse
import json
import math
import os
import sys

import bpy


def main():
	parser = argparse.ArgumentParser()
	parser.add_argument('--out', default='dist/previews/classic-grass')
	parser.add_argument('--samples', type=int, default=16)
	parser.add_argument('--variants', type=int, default=6)
	args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
	if bpy.app.version >= (2, 80, 0):
		raise RuntimeError('Use Blender 2.79 to preserve the original grass materials and hair')
	scene = bpy.context.scene
	scene.render.engine = 'BLENDER_RENDER'
	ground = bpy.data.objects['grass plane']
	scene.layers = [index in (0, 1) for index in range(20)]
	for layer in scene.render.layers:
		layer.layers = [index in (0, 1) for index in range(20)]
		layer.layers_exclude = [False] * 20
	ground.hide_render = False
	ground.hide = False
	ground.layers = [True] + [False] * 19
	for obj in scene.objects:
		if obj.type == 'MESH' and obj.name != ground.name:
			obj.hide_render = True
	for name in ('blueflower', 'redflower'):
		bpy.data.objects[name].hide_render = False
		bpy.data.objects[name].layers = [False] * 19 + [True]
	scene.render.resolution_x = scene.render.resolution_y = 256
	scene.render.resolution_percentage = 100
	scene.render.alpha_mode = 'TRANSPARENT'
	scene.render.image_settings.file_format = 'PNG'
	scene.render.image_settings.color_mode = 'RGBA'
	scene.render.use_stamp = False
	scene.render.use_antialiasing = True
	scene.render.antialiasing_samples = str(args.samples)
	# Internal stores these strand widths in screen pixels. Scale them with the
	# 64->256 render size so supersampling does not turn the meadow into thin hair.
	for material in ground.data.materials:
		if material is not None and not material.strand.use_blender_units:
			material.strand.root_size *= 4
			material.strand.tip_size *= 4
			material.strand.size_min *= 4
	seeds = [system.seed for system in ground.particle_systems]
	flower_counts = [system.settings.count for system in ground.particle_systems]
	report = {'source': bpy.data.filepath, 'renderer': bpy.app.version_string,
	          'native_pixels': [128, 128], 'logical_pixels': [64, 64],
	          'original_materials_preserved': True, 'pixel_strand_width_multiplier': 4, 'frames': []}
	scene.frame_set(1)
	for variant in range(args.variants):
		for index, system in enumerate(ground.particle_systems):
			system.seed = seeds[index] + 31 * variant
			if system.name.startswith('flowers'):
				system.settings.count = flower_counts[index] if variant % 3 else 0
		for modifier in ground.modifiers:
			if modifier.type == 'PARTICLE_SYSTEM':
				modifier.show_render = True
		for index, rotation in enumerate((45, 135, 225, 315)):
			ground.rotation_euler.z = index * math.pi / 2
			scene.frame_set(2)
			scene.frame_set(1)
			path = os.path.join(args.out, 'ts_classic_hd' + str(variant),
			                    'straight', str(rotation), '0@2x.png')
			os.makedirs(os.path.dirname(path), exist_ok=True)
			scene.render.filepath = path
			bpy.ops.render.render(write_still=True)
			image = bpy.data.images.load(path)
			image.scale(128, 128)
			image.save()
			bpy.data.images.remove(image)
			report['frames'].append(path)
	with open(os.path.join(args.out, 'render-manifest.json'), 'w') as output:
		json.dump(report, output, indent=2)


if __name__ == '__main__':
	main()
