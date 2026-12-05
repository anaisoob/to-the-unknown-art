# SPDX-License-Identifier: GPL-2.0-or-later
"""Native HD renders of Kaschte's original trees; run inside Blender 2.79.

Preserves Blender Internal materials and the five original growth meshes.
The canvas has symmetric padding so crowns and shadows are not cut off.
"""
import argparse
import hashlib
import json
import math
import os
import shutil
import sys

import bpy
from mathutils import Matrix, Vector


def main():
	parser = argparse.ArgumentParser()
	parser.add_argument('--name', required=True)
	parser.add_argument('--green-maple', action='store_true')
	parser.add_argument('--tupelo-variant', type=int, choices=(0, 1, 2))
	parser.add_argument('--out', default='dist/hd-buildings/screenshots/remaining-trees/rendered')
	args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
	assert bpy.app.version < (2, 80, 0)
	scene = bpy.context.scene
	assert scene.render.engine == 'BLENDER_RENDER'
	# Match source pixel density; add 32 logical pixels on each side and 16 above/below.
	scene.camera.data.ortho_scale *= 160 / 128
	scene.render.resolution_x, scene.render.resolution_y = 256, 320
	scene.render.resolution_percentage = 100
	scene.render.image_settings.file_format = 'PNG'
	scene.render.image_settings.color_mode = 'RGBA'
	scene.render.alpha_mode = 'TRANSPARENT'
	scene.render.use_antialiasing = True
	scene.render.antialiasing_samples = '16'
	scene.render.use_stamp = False
	for image in bpy.data.images:
		if image.name.startswith('dirt_texture3') and not image.packed_file:
			image.filepath = os.path.abspath('external/uh-gfx/trees/dirt_texture3.png')
			image.reload()
	if args.green_maple:
		bpy.data.materials['pmat8'].diffuse_color = (0.24, 0.49, 0.075)
		bpy.data.materials['pmat12'].diffuse_color = (0.32, 0.58, 0.09)
	if args.name == 'birch0':
		# The game toned down the original fluorescent birch in 2009.
		for name in ('pmat5', 'pmat7', 'pmat8.001'):
			material = bpy.data.materials[name]
			r, g, b = material.diffuse_color
			material.diffuse_color = (r * 0.85, g * 0.72, b * 0.85)
	meshes = [obj for obj in scene.objects if obj.type == 'MESH' and not obj.name.startswith('Plane')]
	if args.tupelo_variant is not None:
		# The historical tupelo sources are missing. Reconstruct their pointed
		# broadleaf crowns from the original maple's actual branches and leaves.
		variant = args.tupelo_variant
		for name, color in (('pmat8', (0.12, 0.25, 0.045)),
		                    ('pmat12', (0.16, 0.29, 0.065)),
		                    ('pmat15', (0.19, 0.32, 0.075))):
			bpy.data.materials[name].diffuse_color = color
		for stage in range(5):
			objects = [obj for obj in meshes if obj.layers[stage]]
			trunk = min(objects, key=lambda obj: obj.dimensions.x * obj.dimensions.y)
			points = [obj.matrix_world * vertex.co for obj in objects for vertex in obj.data.vertices]
			bottom, top = min(p.z for p in points), max(p.z for p in points)
			cx, cy = trunk.location.x, trunk.location.y
			for obj in objects:
				# Copies avoid changing another stage through a shared datablock.
				obj.data = obj.data.copy()
				inverse = obj.matrix_world.inverted()
				for vertex in obj.data.vertices:
					p = obj.matrix_world * vertex.co
					t = (p.z - bottom) / (top - bottom)
					taper = max(0.12, 1.08 - max(0, t - 0.40) * 1.55)
					if obj != trunk:
						p.x = cx + (p.x - cx) * taper * (1 - variant * 0.045)
						p.y = cy + (p.y - cy) * taper * (1 + variant * 0.025)
					p.z = bottom + (p.z - bottom) * (1.04 - variant * 0.035)
					vertex.co = inverse * p
				obj.data.update()
		bpy.context.scene.update()
	originals = {obj.name: obj.matrix_world.copy() for obj in meshes}
	# Each growth layer's trunk is the narrowest mesh. Rotate around its base.
	pivots = {}
	for stage in range(5):
		objects = [obj for obj in meshes if obj.layers[stage]]
		trunk = min(objects, key=lambda obj: obj.dimensions.x * obj.dimensions.y)
		corners = [trunk.matrix_world * Vector(c) for c in trunk.bound_box]
		pivots[stage] = Vector((trunk.location.x, trunk.location.y, min(c.z for c in corners)))
	# Old soil cards clip rotated shadows and overlap the new forest litter.
	# Replace them with one continuous, transparent shadow receiver at the roots.
	for obj in scene.objects:
		if obj.name.startswith('Plane'):
			obj.hide_render = True
	bpy.ops.mesh.primitive_plane_add(radius=12)
	ground = bpy.context.object
	ground.name = 'HD tree shadow receiver'
	ground.layers = [True] * 20
	shadow = bpy.data.materials.new('HD tree shadow')
	shadow.use_transparency = True
	shadow.use_only_shadow = True
	shadow.alpha = 0.35
	ground.data.materials.append(shadow)
	report = {'source': bpy.data.filepath,
	          'reconstructed_tupelo_variant': args.tupelo_variant,
	          'source_sha256': hashlib.sha256(open(bpy.data.filepath, 'rb').read()).hexdigest(),
	          'renderer': bpy.app.version_string, 'native_pixels': [256, 320],
	          'logical_pixels': [128, 160], 'frames': []}
	for stage in range(5):
		ground.location.z = pivots[stage].z
		layers = [index == stage for index in range(20)]
		scene.layers = layers
		for layer in scene.render.layers:
			layer.layers = layers
			layer.layers_exclude = [False] * 20
		for index, rotation in enumerate((45, 135, 225, 315)):
			pivot = pivots[stage]
			turn = Matrix.Translation(pivot) * Matrix.Rotation(-index * math.pi / 2, 4, 'Z') * Matrix.Translation(-pivot)
			for obj in meshes:
				obj.matrix_world = turn * originals[obj.name] if obj.layers[stage] else originals[obj.name]
			scene.update()
			action = 'idle_full' if stage == 4 else 'work'
			frame = 0 if stage == 4 else stage
			path = os.path.join(args.out, 'as_' + args.name, action, str(rotation), str(frame) + '@2x.png')
			os.makedirs(os.path.dirname(path), exist_ok=True)
			scene.render.filepath = path
			bpy.ops.render.render(write_still=True)
			report['frames'].append({'path': path, 'stage': stage, 'rotation': rotation,
			                         'pivot': list(pivot)})
	if args.name == 'birch0':
		# The legacy birch also holds its mature image as the fifth growth frame.
		for frame in list(report['frames']):
			if frame['stage'] == 4:
				path = frame['path'].replace('/idle_full/', '/work/').replace('/0@2x.png', '/4@2x.png')
				shutil.copyfile(frame['path'], path)
				extra = dict(frame)
				extra['path'] = path
				report['frames'].append(extra)
	with open(os.path.join(args.out, args.name + '.json'), 'w') as output:
		json.dump(report, output, indent=2)


if __name__ == '__main__':
	main()
