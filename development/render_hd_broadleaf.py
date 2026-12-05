# SPDX-License-Identifier: GPL-2.0-or-later
"""Render licensed external broadleaf models with the game's HD tree camera."""
import argparse
import hashlib
import json
import math
import os
import sys
from types import SimpleNamespace

import bpy

sys.path.insert(0, os.path.dirname(__file__))
import render_polyhaven_tree as renderer


def main():
	parser = argparse.ArgumentParser()
	parser.add_argument('--model', required=True)
	parser.add_argument('--name', required=True)
	parser.add_argument('--height', type=float, default=10.5)
	parser.add_argument('--growth', action='store_true')
	parser.add_argument('--samples', type=int, default=24)
	parser.add_argument('--supersample', type=int, choices=(2, 4), default=2)
	parser.add_argument('--out', default='dist/hd-buildings/screenshots/tupelo-candidates/rendered')
	args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
	renderer.WIDTH, renderer.HEIGHT = 128, 144
	renderer.SUPERSAMPLE = args.supersample
	renderer.RENDER_CHECKS.clear()
	renderer.setup_scene(SimpleNamespace(sun=3, sky=0.5, samples=args.samples))
	scene = bpy.context.scene
	before = set(scene.objects)
	bpy.ops.import_scene.gltf(filepath=os.path.abspath(args.model))
	objects = [obj for obj in scene.objects if obj not in before and obj.type == 'MESH']
	assert objects
	bpy.ops.object.select_all(action='DESELECT')
	for obj in objects:
		matrix = obj.matrix_world.copy()
		obj.parent = None
		obj.matrix_world = matrix
		obj.select_set(True)
	bpy.context.view_layer.objects.active = objects[0]
	bpy.ops.object.join()
	tree = bpy.context.object
	# Bake import transforms before fitting/turning in the game's Z-up scene.
	bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
	tree.name = args.name
	base = os.path.join(args.out, 'as_' + args.name)
	for index, rotation in enumerate((45, 135, 225, 315)):
		tree.rotation_euler = (0, 0, math.radians(index * 90))
		factors = (1, 0.22, 0.4, 0.62, 0.83) if args.growth else (1,)
		for stage, factor in enumerate(factors):
			renderer.fit_height(tree, args.height * factor)
			action = 'idle_full' if args.growth and stage == 0 else 'work' if args.growth else 'idle'
			frame = max(0, stage - 1)
			renderer.render(scene, os.path.join(base, action, str(rotation), str(frame) + '.png'), hd=True)
	if args.growth:
		open(os.path.join(base, 'work', 'tm_120000'), 'w').close()
	report = {'model': args.model, 'model_sha256': hashlib.sha256(open(args.model, 'rb').read()).hexdigest(),
	          'samples': args.samples, 'supersample': args.supersample,
	          'renderer': bpy.app.version_string, 'height': args.height, 'native_pixels': [256, 288],
	          'geometry': renderer.RENDER_CHECKS}
	os.makedirs(args.out, exist_ok=True)
	with open(os.path.join(args.out, args.name + '-geometry.json'), 'w') as output:
		json.dump(report, output, indent=2)


if __name__ == '__main__':
	main()
