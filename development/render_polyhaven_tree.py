# SPDX-License-Identifier: GPL-2.0-or-later

"""Render a Poly Haven tree or rock (CC0, https://polyhaven.com) into an action set.

The models are downloaded by development/get_polyhaven.py into external/polyhaven/.
Runs inside Blender 4.5 LTS:

  external/blender-4.5.16-linux-x64/blender -b --factory-startup --disable-autoexec \\
      --python development/render_polyhaven_tree.py -- \\
      --name fir0 --tree fir_tree_01/fir_tree_01_a_LOD0:11 \\
      --stage fir_sapling/fir_sapling_a:2.2 --stage fir_sapling_medium/fir_sapling_medium_a_LOD0:4.5 \\
      --stage tree:0.62 --stage tree:0.82

--tree and --stage take <asset>/<object>:<height>: the mesh object of that asset's
.blend, scaled to <height> Blender units (one tile is 6x6 units). A stage given as
tree:<factor> is the grown tree scaled down. Four stages make the growth (work action),
shown while the tree grows; without --stage the grown tree is scaled like as_maple0.

Rocks and other still objects (content/gfx/terrain/ambient, action idle):

  ... -- --name rock_ph0 --still --footprint --image 96x80 \
      --tree boulder_01/boulder_01_LOD0:3.5 --out content/gfx/terrain/ambient

--footprint scales the object so its larger side on the ground is the given size
instead of its height; the object is centred on the tile.

The scene follows development/render_tree.py (the trees of "Isometric Trees"): the game's
camera (orthographic, 2:1), sun from the upper left, a shadow catcher, 96x128 images
(--image) with the tile centre at (width / 2, height - width / 4) where the game puts it,
the same scale for every image size (ORTHO_HEIGHT units per 128 pixels), rendered 4x
larger and scaled down, four rotations (the object turns by 90 degrees, the light stays).
"""

import argparse
import glob
import json
import math
import os
import struct
import sys

import bpy
from mathutils import Euler, Vector

ROTATIONS = (45, 135, 225, 315)
DEFAULT_GROWTH = (0.22, 0.4, 0.57, 0.83)
WIDTH, HEIGHT = 96, 128 # changed by --image
SUPERSAMPLE = 4
ORTHO_HEIGHT = 16.9 # Blender units shown by 128 pixels
CAMERA_ROTATION = (math.radians(60), 0, math.radians(45))
SUN_ROTATION = (0.02, -0.549, 2.051) # as in the .blend of "Isometric Trees"
GROW_TIME = 120000
RENDER_CHECKS = []


def parse_args():
	argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
	parser = argparse.ArgumentParser(prog='render_polyhaven_tree.py')
	parser.add_argument('--name', required=True, help='action set name without as_')
	parser.add_argument('--tree', required=True, help='<asset>/<object>:<height>')
	parser.add_argument('--stage', action='append', default=[], help='<asset>/<object>:<height> or tree:<factor>')
	parser.add_argument('--turn', type=float, default=0.0, help='extra turn in degrees')
	parser.add_argument('--samples', type=int, default=24)
	parser.add_argument('--hd', action='store_true', help='native 2x pixels at unchanged world size')
	parser.add_argument('--report', help='write per-frame geometry checks to this JSON file')
	parser.add_argument('--fuller-crown', action='store_true', help='preview two extra rotated foliage layers, keeping a single trunk')
	parser.add_argument('--sun', type=float, default=4.0, help='sun strength')
	parser.add_argument('--sky', type=float, default=0.9, help='strength of the light from the sky')
	parser.add_argument('--still', action='store_true', help='one idle image per rotation, no growth')
	parser.add_argument('--footprint', action='store_true', help='--tree gives the size on the ground')
	parser.add_argument('--image', default='96x128', help='image size WxH')
	parser.add_argument('--root', default='external/polyhaven')
	parser.add_argument('--out', default='content/gfx/terrain/trees')
	args = parser.parse_args(argv)
	if args.stage and (len(args.stage) != 4 or args.still):
		parser.error('give four --stage or none')
	return args


def strip_png_text(path):
	"""Remove text chunks (render times, dates) so equal images give equal files."""
	with open(path, 'rb') as f:
		data = f.read()
	out, pos = [data[:8]], 8
	while pos < len(data):
		length, kind = struct.unpack('>I4s', data[pos:pos + 8])
		end = pos + 12 + length
		if kind not in (b'tEXt', b'zTXt', b'iTXt'):
			out.append(data[pos:end])
		pos = end
	with open(path, 'wb') as f:
		f.write(b''.join(out))


def load_object(root, spec):
	"""Append the mesh object <asset>/<object> from external/polyhaven/<asset>/*.blend."""
	asset, name = spec.split('/')
	blend = glob.glob(os.path.join(root, asset, '*.blend'))[0]
	with bpy.data.libraries.load(blend, link=False) as (src, dst):
		dst.objects = [name]
	obj = dst.objects[0]
	bpy.context.scene.collection.objects.link(obj)
	obj.parent = None
	obj.location = (0, 0, 0)
	obj.rotation_euler = (0, 0, 0)
	obj.scale = (1, 1, 1)
	obj.location.z = 0
	bpy.context.view_layer.update()
	return obj


def fit_height(obj, height):
	"""Scale obj to height units, its lowest point on the ground."""
	obj.scale = (1, 1, 1)
	obj.location.z = 0
	bpy.context.view_layer.update()
	zs = [(obj.matrix_world @ Vector(corner)).z for corner in obj.bound_box]
	factor = height / (max(zs) - min(zs))
	obj.scale = (factor, factor, factor)
	obj.location.z = -min(zs) * factor
	return factor


def fuller_crown(obj):
	"""Keep the original trunk; add only foliage/twig geometry with original materials.

	Geometry nodes share the source mesh rather than copying a million-face tree
	through Python. This is an optional art-direction preview, never the default.
	"""
	slots = [i for i, material in enumerate(obj.data.materials)
	         if material and ('twig' in material.name.lower() or 'leaves' in material.name.lower())]
	if not slots:
		raise ValueError(f'{obj.name}: no foliage material found')
	group = bpy.data.node_groups.new('Fuller crown preview', 'GeometryNodeTree')
	group.interface.new_socket(name='Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
	group.interface.new_socket(name='Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
	nodes, links = group.nodes, group.links
	input_node = nodes.new('NodeGroupInput')
	output_node = nodes.new('NodeGroupOutput')
	index = nodes.new('GeometryNodeInputMaterialIndex')
	selection = None
	for slot in slots:
		compare = nodes.new('FunctionNodeCompare')
		compare.data_type = 'INT'
		compare.operation = 'EQUAL'
		links.new(index.outputs['Material Index'], compare.inputs[2])
		compare.inputs[3].default_value = slot
		if selection is None:
			selection = compare.outputs[0]
		else:
			union = nodes.new('FunctionNodeBooleanMath')
			union.operation = 'OR'
			links.new(selection, union.inputs[0])
			links.new(compare.outputs[0], union.inputs[1])
			selection = union.outputs[0]
	separate = nodes.new('GeometryNodeSeparateGeometry')
	separate.domain = 'FACE'
	links.new(input_node.outputs['Geometry'], separate.inputs['Geometry'])
	links.new(selection, separate.inputs['Selection'])
	join = nodes.new('GeometryNodeJoinGeometry')
	links.new(input_node.outputs['Geometry'], join.inputs['Geometry'])
	for angle in (-18, 18):
		transform = nodes.new('GeometryNodeTransform')
		transform.inputs['Rotation'].default_value = (0, 0, math.radians(angle))
		transform.inputs['Scale'].default_value = (0.97, 0.97, 1)
		links.new(separate.outputs['Selection'], transform.inputs['Geometry'])
		links.new(transform.outputs['Geometry'], join.inputs['Geometry'])
	links.new(join.outputs['Geometry'], output_node.inputs['Geometry'])
	modifier = obj.modifiers.new('Fuller crown preview', 'NODES')
	modifier.node_group = group


def fit_footprint(obj, size):
	"""Scale obj so its larger side on the ground is size units, centred, on the ground."""
	obj.scale = (1, 1, 1)
	obj.location = (0, 0, 0)
	bpy.context.view_layer.update()
	corners = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
	low = [min(c[i] for c in corners) for i in range(3)]
	high = [max(c[i] for c in corners) for i in range(3)]
	factor = size / max(high[0] - low[0], high[1] - low[1])
	obj.scale = (factor, factor, factor)
	obj.location = (-(low[0] + high[0]) / 2 * factor, -(low[1] + high[1]) / 2 * factor, -low[2] * factor)
	return factor


def setup_scene(args):
	scene = bpy.context.scene
	for obj in list(bpy.data.objects):
		bpy.data.objects.remove(obj)

	camera_data = bpy.data.cameras.new('camera')
	camera_data.type = 'ORTHO'
	camera_data.ortho_scale = ORTHO_HEIGHT * HEIGHT / 128
	camera_data.sensor_fit = 'VERTICAL'
	camera_data.clip_end = 200
	camera = bpy.data.objects.new('camera', camera_data)
	scene.collection.objects.link(camera)
	camera.rotation_euler = CAMERA_ROTATION
	bpy.context.view_layer.update()
	matrix = camera.rotation_euler.to_matrix()
	forward = matrix @ Vector((0, 0, -1))
	up = matrix @ Vector((0, 1, 0))
	anchor_y = HEIGHT - WIDTH / 4
	camera.location = -60 * forward + (anchor_y - HEIGHT / 2) / 128 * ORTHO_HEIGHT * up
	scene.camera = camera

	sun_data = bpy.data.lights.new('sun', 'SUN')
	sun_data.energy = args.sun
	sun_data.angle = math.radians(2)
	sun = bpy.data.objects.new('sun', sun_data)
	sun.rotation_euler = Euler(SUN_ROTATION)
	scene.collection.objects.link(sun)

	bpy.ops.mesh.primitive_plane_add(size=80)
	plane = bpy.context.active_object
	plane.is_shadow_catcher = True

	world = bpy.data.worlds.new('sky')
	world.use_nodes = True
	background = world.node_tree.nodes['Background']
	background.inputs['Color'].default_value = (0.62, 0.7, 0.85, 1)
	background.inputs['Strength'].default_value = args.sky
	scene.world = world

	render = scene.render
	render.engine = 'CYCLES'
	render.resolution_x, render.resolution_y = WIDTH * SUPERSAMPLE, HEIGHT * SUPERSAMPLE
	render.resolution_percentage = 100
	render.filter_size = 1.5 * SUPERSAMPLE / 2
	render.film_transparent = True
	render.image_settings.file_format = 'PNG'
	render.image_settings.color_mode = 'RGBA'
	render.use_stamp = False
	scene.view_settings.view_transform = 'Standard'
	scene.cycles.samples = args.samples
	scene.cycles.use_denoising = False
	scene.cycles.seed = 0
	scene.cycles.transparent_max_bounces = 64
	scene.cycles.max_bounces = 6


def render(scene, path, hd=False):
	if hd:
		stem, extension = os.path.splitext(path)
		path = stem + '@2x' + extension
	os.makedirs(os.path.dirname(path), exist_ok=True)
	bpy.context.view_layer.update()
	for obj in scene.objects:
		if obj.type == 'MESH' and not obj.hide_render and not obj.is_shadow_catcher:
			bottom = min((obj.matrix_world @ Vector(corner)).z for corner in obj.bound_box)
			assert abs(bottom) < 0.001, f'{path}: {obj.name} is not grounded ({bottom})'
			RENDER_CHECKS.append({'path': path, 'object': obj.name, 'ground_z': bottom})
	scene.render.filepath = path
	bpy.ops.render.render(write_still=True)
	image = bpy.data.images.load(path)
	image.scale(WIDTH * (2 if hd else 1), HEIGHT * (2 if hd else 1))
	image.save()
	bpy.data.images.remove(image)
	strip_png_text(path)


def split(spec):
	what, size = spec.rsplit(':', 1)
	return what, float(size)


def main():
	global WIDTH, HEIGHT
	args = parse_args()
	WIDTH, HEIGHT = (int(v) for v in args.image.split('x'))
	scene = bpy.context.scene
	setup_scene(args)

	tree_spec, tree_height = split(args.tree)
	tree = load_object(args.root, tree_spec)
	if args.fuller_crown:
		fuller_crown(tree)
	if args.footprint:
		tree_scale = fit_footprint(tree, tree_height)
	else:
		tree_scale = fit_height(tree, tree_height)
	tree_location = tuple(tree.location)
	if args.still:
		base = os.path.join(args.out, f'as_{args.name}')
		for index, rotation in enumerate(ROTATIONS):
			tree.rotation_euler = (0, 0, math.radians(args.turn + 90 * index))
			# turn about the tile centre: the centring offset turns along
			turn = math.radians(args.turn + 90 * index)
			x, y, z = tree_location
			tree.location = (x * math.cos(turn) - y * math.sin(turn), x * math.sin(turn) + y * math.cos(turn), z)
			render(scene, os.path.join(base, 'idle', str(rotation), '0.png'), args.hd)
		write_report(args.report)
		return
	stages = []
	for spec in args.stage or [f'tree:{f}' for f in DEFAULT_GROWTH]:
		what, size = split(spec)
		if what == 'tree':
			stages.append((tree, tree_height * size))
		else:
			obj = load_object(args.root, what)
			obj.hide_render = True
			stages.append((obj, size))
	tree_ground = tree.location.z

	base = os.path.join(args.out, f'as_{args.name}')
	for index, rotation in enumerate(ROTATIONS):
		turn = math.radians(args.turn + 90 * index)
		for obj in {tree} | {obj for obj, _ in stages}:
			obj.rotation_euler = (0, 0, turn)
			obj.hide_render = True
		tree.hide_render = False
		tree.scale = (tree_scale,) * 3
		tree.location.z = tree_ground
		render(scene, os.path.join(base, 'idle_full', str(rotation), '0.png'), args.hd)
		tree.hide_render = True
		for stage, (obj, height) in enumerate(stages):
			obj.hide_render = False
			fit_height(obj, height)
			obj.rotation_euler = (0, 0, turn)
			render(scene, os.path.join(base, 'work', str(rotation), f'{stage}.png'), args.hd)
			obj.hide_render = True
	open(os.path.join(base, 'work', f'tm_{GROW_TIME}'), 'w').close()
	write_report(args.report)


def write_report(path):
	if path:
		os.makedirs(os.path.dirname(path), exist_ok=True)
		with open(path, 'w') as report:
			json.dump(RENDER_CHECKS, report, indent=2)


if __name__ == '__main__':
	main()
