# SPDX-License-Identifier: GPL-2.0-or-later

"""Render the six original mushroom variants at native 2x using Blender 2.79.

The source keeps its packed Yo Frankie!/Lamoot textures, Blender Internal
materials, camera, lights and shadow-only ground. Each mushroom family occupies
one of layers 1..6, corresponding to as_mushroom0..5. Python 3.5 compatible.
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
	parser.add_argument('--out', default='dist/previews/hd-mushrooms/rendered')
	args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
	if bpy.app.version >= (2, 80, 0):
		raise RuntimeError('Use Blender 2.79 to retain the source Internal materials')
	scene = bpy.context.scene
	assert scene.render.engine == 'BLENDER_RENDER'
	scene.render.resolution_x = scene.render.resolution_y = 256
	scene.render.resolution_percentage = 100
	scene.render.image_settings.file_format = 'PNG'
	scene.render.image_settings.color_mode = 'RGBA'
	scene.render.alpha_mode = 'TRANSPARENT'
	scene.render.use_antialiasing = True
	scene.render.antialiasing_samples = '16'
	scene.render.use_stamp = False
	meshes = [obj for obj in scene.objects if obj.type == 'MESH']
	originals = {obj.name: obj.matrix_world.copy() for obj in meshes}
	variants = {index: [obj.name for obj in meshes if obj.layers[index + 1]] for index in range(6)}
	assert all(variants.values())
	assert all(image.packed_file for image in bpy.data.images if image.type == 'IMAGE')
	report = {'source': bpy.data.filepath, 'source_sha256': hashlib.sha256(open(bpy.data.filepath, 'rb').read()).hexdigest(),
	          'renderer': bpy.app.version_string, 'native_pixels': [128, 128],
	          'logical_pixels_before_prop_scale': [64, 64], 'prop_scale': 0.7,
	          'materials_preserved': True, 'frames': []}
	for variant in range(6):
		layers = [index in (0, variant + 1) for index in range(20)]
		scene.layers = layers
		for layer in scene.render.layers:
			layer.layers = layers
			layer.layers_exclude = [False] * 20
		for obj in meshes:
			obj.hide_render = obj.name != 'Ground' and obj.name not in variants[variant]
		for index, rotation in enumerate((45, 135, 225, 315)):
			# The legacy export views turn clockwise relative to the source camera.
			turn = Matrix.Rotation(-index * math.pi / 2, 4, 'Z')
			for name in variants[variant]:
				bpy.data.objects[name].matrix_world = turn * originals[name]
			scene.update()
			path = os.path.join(args.out, 'as_mushroom' + str(variant), 'idle', str(rotation), '0@2x.png')
			os.makedirs(os.path.dirname(path), exist_ok=True)
			scene.render.filepath = path
			bpy.ops.render.render(write_still=True)
			image = bpy.data.images.load(path)
			image.scale(128, 128)
			image.save()
			bpy.data.images.remove(image)
			report['frames'].append({'path': path, 'set': 'as_mushroom' + str(variant),
			                         'rotation': rotation, 'objects': variants[variant]})
	os.makedirs(args.out, exist_ok=True)
	with open(os.path.join(args.out, 'manifest.json'), 'w') as output:
		json.dump(report, output, indent=2)


if __name__ == '__main__':
	main()
