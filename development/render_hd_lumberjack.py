# SPDX-License-Identifier: GPL-2.0-or-later
"""Native 2x rerender of Kaschte's lumberjack tent in Blender 2.79.

Preserves the original Internal materials, packed geometry and inventory logs.
Run with the original uh_sailor_lumberjack-BLENDER_v248.blend opened.
"""
import argparse
import hashlib
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector


def main():
	parser = argparse.ArgumentParser()
	parser.add_argument('--out', default='dist/hd-buildings/screenshots/hd-lumberjack/rendered')
	parser.add_argument('--hut', action='store_true', help='render the pioneer hut and plank overlays')
	args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
	assert bpy.app.version < (2, 80, 0)
	scene = bpy.context.scene
	assert scene.render.engine == 'BLENDER_RENDER'
	for image in bpy.data.images:
		if image.type != 'IMAGE' or image.packed_file:
			continue
		name = 'dirt_texture1.png' if image.name.startswith('dirt_texture1') else 'Unbenannt-1.jpg'
		image.filepath = os.path.abspath('external/uh-gfx/lumberjack/' + name)
		image.reload()
	# Symmetric padding: logical128x128 ->192x160, same yshift(-32) and density.
	scene.camera.data.ortho_scale *= 160 / 128
	scene.camera.data.sensor_fit = 'VERTICAL'
	scene.render.resolution_x, scene.render.resolution_y = 768, 640
	scene.render.resolution_percentage = 100
	scene.render.image_settings.file_format = 'PNG'
	scene.render.image_settings.color_mode = 'RGBA'
	scene.render.alpha_mode = 'TRANSPARENT'
	scene.render.use_antialiasing = True
	scene.render.antialiasing_samples = '16'
	scene.render.use_stamp = False
	layers = [index in (0, 1) for index in range(20)]
	scene.layers = layers
	for layer in scene.render.layers:
		layer.layers = layers
		layer.layers_exclude = [False] * 20
		layer.use_pass_object_index = True
	scene.use_nodes = True
	nodes = scene.node_tree.nodes
	nodes.clear()
	rendered = nodes.new('CompositorNodeRLayers')
	mask = nodes.new('CompositorNodeIDMask')
	mask.index = 1
	mask.use_antialiasing = True
	alpha = nodes.new('CompositorNodeSetAlpha')
	output = nodes.new('CompositorNodeComposite')
	links = scene.node_tree.links
	links.new(rendered.outputs['IndexOB'], mask.inputs[0])
	links.new(rendered.outputs['Image'], alpha.inputs['Image'])
	links.new(mask.outputs['Alpha'], alpha.inputs['Alpha'])
	connection = None
	scene.update()
	planks = []
	if args.hut:
		# The source holds twelve separate planks in one mesh. Split loose parts
		# to preserve its actual geometry/materials at every inventory level.
		plank = bpy.data.objects['Cube.007']
		before = set(scene.objects)
		for obj in scene.objects:
			obj.select = False
		plank.select = True
		scene.objects.active = plank
		bpy.ops.object.mode_set(mode='EDIT')
		bpy.ops.mesh.select_all(action='SELECT')
		bpy.ops.mesh.separate(type='LOOSE')
		bpy.ops.object.mode_set(mode='OBJECT')
		planks = [plank] + list(set(scene.objects) - before)
		assert len(planks) == 12, len(planks)
		def plank_order(obj):
			center = sum((obj.matrix_world * Vector(c) for c in obj.bound_box), Vector()) / 8
			return round(center.z, 4), -center.x
		planks.sort(key=plank_order)
	meshes = [obj for obj in scene.objects if obj.type == 'MESH']
	originals = {obj.name: obj.matrix_world.copy() for obj in meshes}
	for obj in meshes:
		obj.parent = None
		obj.matrix_world = originals[obj.name]
	indices = (8, 26, 27, 28, 29) if args.hut else range(25, 30)
	logs = [bpy.data.objects['Cylinder.' + str(index).zfill(3)] for index in indices]
	# Cylinder.030 is the separate workbench log, kept in the base building.
	report = {'source': bpy.data.filepath,
	          'source_sha256': hashlib.sha256(open(bpy.data.filepath, 'rb').read()).hexdigest(),
	          'renderer': bpy.app.version_string, 'native_pixels': [384, 320],
	          'logical_pixels': [192, 160], 'frames': []}
	action_set = 'as_lumberjack_barrack0' if args.hut else 'as_lumberjack0'
	actions = ['idle'] + [('logs_%02d' if args.hut else 'logs_%d') % n for n in range(1, 6)]
	if args.hut:
		actions += ['planks_%02d' % n for n in range(1, 13)]
	for action in actions:
		count = 0 if action == 'idle' else int(action.split('_')[1])
		visible = planks[:count] if action.startswith('planks') else logs[:count]
		for obj in meshes:
			obj.hide_render = obj.layers[0] or (obj in logs + planks and (action == 'idle' or obj not in visible))
			obj.pass_index = 1 if obj in visible and action != 'idle' else 0
		# Render the complete scene for correct depth occlusion, then keep only
		# visible inventory pixels. Rear piles must not draw through the hut.
		if connection is not None:
			links.remove(connection)
		connection = links.new(rendered.outputs['Image'] if action == 'idle' else alpha.outputs['Image'], output.inputs['Image'])
		for index, rotation in enumerate((45, 135, 225, 315)):
			turn = Matrix.Rotation(index * math.pi / 2, 4, 'Z')
			for obj in meshes:
				obj.matrix_world = turn * originals[obj.name]
			scene.update()
			path = os.path.join(args.out, action_set, action, str(rotation), '0@2x.png')
			os.makedirs(os.path.dirname(path), exist_ok=True)
			scene.render.filepath = path
			bpy.ops.render.render(write_still=True)
			image = bpy.data.images.load(path)
			image.scale(384, 320)
			image.save()
			bpy.data.images.remove(image)
			report['frames'].append({'path': path, 'action': action, 'rotation': rotation,
			                         'inventory_logs': count})
	with open(os.path.join(args.out, action_set + '-manifest.json'), 'w') as output:
		json.dump(report, output, indent=2)


if __name__ == '__main__':
	main()
