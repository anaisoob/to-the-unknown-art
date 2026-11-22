# SPDX-License-Identifier: GPL-2.0-or-later

"""Render an Unknown Horizons building again from its Blender source, with new materials.

The sources are in https://github.com/unknown-horizons/gfx (CC-BY-SA 3.0 per artist
folder); the .blend files are downloaded into external/uh-gfx/<building>/, the CC0 Poly
Haven textures by development/get_polyhaven.py --texture into external/polyhaven/.
Runs inside Blender 4.5 LTS:

  external/blender-4.5.16-linux-x64/blender -b --factory-startup --disable-autoexec \\
      external/uh-gfx/storagetent/storage_tent-BLENDER_v247.blend \\
      --python development/render_uh_building.py -- --building storagetent \
      [--look modern] [--hd] [--preview DIR]

The old files use Blender Internal materials, which Blender 4.5 cannot show (their
procedural textures are lost): BUILDINGS maps each old material name to a new one, an
image texture (box projected in object space, with its normal and roughness map) and a
tint. Camera, sun and shadow catcher are those of development/render_tree.py, so
buildings and trees share one light. Images: the game's size (tile centre at
(width / 2, height - width / 4)), rendered 4x larger and scaled down.

--look faithful (default) stays close to the old image; --look modern adds what a
modern render has: a warmer sun and more contrast (AgX "Punchy"), wrinkles on cloth
(the objects in 'wrinkles') and grime towards the ground (the materials in 'grime').
Each look has its own action set ('out'). --hd writes the images at twice the size as
0@2x.png, which the game draws at half their pixels (horizons/util/loaders/
sqliteanimationloader.py place_image), sharp when zoomed in; --preview DIR also writes
the 2x images there.
"""

import argparse
import math
import os
import struct
import sys

import bpy
from mathutils import Euler, Vector

ROTATIONS = (45, 135, 225, 315)
SUPERSAMPLE = 4
ORTHO_HEIGHT = 16.9 # Blender units shown by 128 pixels (one tile is 6x6 units)
CAMERA_ROTATION = (math.radians(60), 0, math.radians(45))
SUN_ROTATION = (0.02, -0.549, 2.051)
TEXTURES = 'external/polyhaven'

# material: (texture, scale (repeats per unit of the old file), tint (r, g, b), saturation
# of the texture before the tint (1 keeps its colours)); None hides the objects using it
BUILDINGS = {
	'warehouse': {
		# Faithful is selected for the game; modern remains a comparison render.
		'out': {
			'faithful': 'content/gfx/buildings/sailors/warehouse/as_warehouse_faithful0/idle',
			'modern': 'dist/previews/warehouse/modern',
		},
		'image': (192, 192),
		'unit': 9.0,
		# The removed grass plane was at z=0.1002, above the shadow-catching floor.
		# Keep dock cargo on its planks; only yard cargo needs snapping to that plane.
		'ground_z': 0.1002,
		'ground_groups': (
			('Cylinder.026', 'Cylinder.027'),
			('Cylinder.029', 'Cylinder.028'),
			('Cylinder.033', 'Cylinder.032'),
			*((name,) for name in ('Cube.222', 'Cube.223', 'Cube.224', 'Cube.225',
			                       'Cube.241', 'Cube.242', 'Cube.246', 'Cube.261')),
		),
		'skip_collections': (),
		'remove_particles': True,
		'wrinkles': ('Plane.009', 'Cube.206'),
		'grime': ('sail',),
		'materials': {
			**{name: ('weathered_planks', 2.0, (0.85, 0.66, 0.44), 0.65)
			   for name in ('Holz1', 'Holz1.001', 'Holz2', 'Holz2.001', 'Material.004',
			                'Material.008', 'Material.009', 'Material.010', 'Material.011',
			                'Material.012', 'Material.013')},
			**{name: ('medieval_wood', 2.0, (0.68, 0.49, 0.32), 0.65)
			   for name in ('Holz3', 'Holz3.010', 'Material.015', 'Material.021',
			                'Material.025', 'Material.027', 'Material.028', 'Material.031',
			                'Material.032', 'Material.035')},
			**{name: (None, 1.0, (0.23, 0.24, 0.25), 1.0)
			   for name in ('Material.001', 'Material.017', 'Material.026', 'Material.029',
			                'Material.030', 'Material.033', 'Material.034')},
			'Material': ('hessian_230', 3.0, (0.92, 0.79, 0.57), 0.5),
			'Material.020': ('rough_linen', 3.0, (0.9, 0.85, 0.72), 0.0),
			'sail': ('rough_linen', 3.0, (0.86, 0.79, 0.65), 0.0),
			'rope': ('hessian_230', 4.0, (0.53, 0.43, 0.28), 0.4),
			'Grass': None,
			'Material.002': None,
		},
	},
	'storagetent': {
		'out': {
			'faithful': 'content/gfx/buildings/sailors/storagetent/as_storagetent_new0/idle',
			'modern': 'content/gfx/buildings/sailors/storagetent/as_storagetent_modern0/idle',
		},
		'wrinkles': ('Cube',), # the tent
		'grime': ('sail',),
		'image': (128, 128),
		'unit': 3.0, # Blender units of our scene per unit of the old file (a tile was 2)
		'skip_collections': ('Collection 3',),
		'materials': {
			'sail': ('rough_linen', 1.5, (0.86, 0.79, 0.65), 0.0),
			'Material': ('hessian_230', 2.0, (0.9, 0.8, 0.65), 1.0),
			'Material.001': ('medieval_wood', 1.0, (0.55, 0.42, 0.32), 1.0),
			'Material.003': ('weathered_planks', 1.2, (0.8, 0.58, 0.4), 1.0),
			'Material.010': ('weathered_planks', 1.2, (0.8, 0.58, 0.4), 1.0),
			'Material.011': ('weathered_planks', 1.0, (0.72, 0.52, 0.36), 1.0),
			'Material.005': ('medieval_wood', 1.5, (0.75, 0.7, 0.68), 1.0),
			'Material.006': ('medieval_wood', 1.5, (0.95, 0.8, 0.6), 1.0),
			'Material.007': ('rough_linen', 2.5, (1.15, 1.13, 1.08), 0.0), # white bales
			# the plate under it: patches of trodden earth, the tile's grass between them
			'Material.008': ('dirt_floor', 0.5, (0.95, 0.85, 0.7), 1.0, 'patches'),
		},
	},
}


def parse_args():
	argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
	parser = argparse.ArgumentParser(prog='render_uh_building.py')
	parser.add_argument('--building', required=True, choices=sorted(BUILDINGS))
	parser.add_argument('--look', choices=('faithful', 'modern'), default='faithful')
	parser.add_argument('--hd', action='store_true', help='write 2x images (0@2x.png) for the game')
	parser.add_argument('--preview', help='also write 2x images into this directory')
	parser.add_argument('--output-dir', help='override output directory (e.g. for comparison renders)')
	parser.add_argument('--samples', type=int, default=24)
	parser.add_argument('--sun', type=float, help='sun strength (faithful 4, modern 4.5)')
	parser.add_argument('--sky', type=float, help='sky strength (faithful 0.35, modern 0.3)')
	parser.add_argument('--turn', type=float, default=0.0, help='turn of rotation 45, degrees')
	return parser.parse_args(argv)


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


def texture_image(name, kind, colour):
	path = os.path.abspath(os.path.join(TEXTURES, name, f'{name}_{kind}_2k.png'))
	image = bpy.data.images.load(path, check_existing=True)
	if not colour:
		image.colorspace_settings.name = 'Non-Color'
	return image


def new_material(name, texture, scale, tint, saturation, kind='solid'):
	material = bpy.data.materials.new(f'new_{name}')
	material.use_nodes = True
	nodes, links = material.node_tree.nodes, material.node_tree.links
	bsdf = nodes['Principled BSDF']
	if texture is None:
		bsdf.inputs['Base Color'].default_value = (*tint, 1.0)
		bsdf.inputs['Roughness'].default_value = 0.7
		return material
	coords = nodes.new('ShaderNodeTexCoord')
	mapping = nodes.new('ShaderNodeMapping')
	mapping.inputs['Scale'].default_value = (scale, scale, scale)
	links.new(coords.outputs['Object'], mapping.inputs['Vector'])

	def image_node(kind, colour):
		node = nodes.new('ShaderNodeTexImage')
		node.image = texture_image(texture, kind, colour)
		node.projection = 'BOX'
		node.projection_blend = 0.25
		links.new(mapping.outputs['Vector'], node.inputs['Vector'])
		return node

	diffuse = image_node('diff', True)
	hsv = nodes.new('ShaderNodeHueSaturation')
	hsv.inputs['Saturation'].default_value = saturation
	links.new(diffuse.outputs['Color'], hsv.inputs['Color'])
	multiply = nodes.new('ShaderNodeMix')
	multiply.data_type = 'RGBA'
	multiply.blend_type = 'MULTIPLY'
	multiply.inputs['Factor'].default_value = 1.0
	multiply.inputs[7].default_value = (*tint, 1.0) # B of the colour mix
	links.new(hsv.outputs['Color'], multiply.inputs[6]) # A of the colour mix
	links.new(multiply.outputs[2], bsdf.inputs['Base Color'])
	normal = nodes.new('ShaderNodeNormalMap')
	normal.inputs['Strength'].default_value = 0.7
	links.new(image_node('nor_gl', False).outputs['Color'], normal.inputs['Color'])
	links.new(normal.outputs['Normal'], bsdf.inputs['Normal'])
	links.new(image_node('rough', False).outputs['Color'], bsdf.inputs['Roughness'])
	if kind == 'patches':
		# soft-edged patches: noise decides where the earth shows, elsewhere transparent
		noise = nodes.new('ShaderNodeTexNoise')
		noise.inputs['Scale'].default_value = 1.6
		noise.inputs['Detail'].default_value = 6
		links.new(coords.outputs['Object'], noise.inputs['Vector'])
		ramp = nodes.new('ShaderNodeValToRGB')
		ramp.color_ramp.elements[0].position = 0.4
		ramp.color_ramp.elements[1].position = 0.52
		links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
		# distance from the middle of the plate: generated coordinates are 0..1 over it
		centred = nodes.new('ShaderNodeVectorMath')
		centred.operation = 'MULTIPLY_ADD'
		centred.inputs[1].default_value = (2, 2, 0)
		centred.inputs[2].default_value = (-1, -1, 0)
		links.new(coords.outputs['Generated'], centred.inputs[0])
		gradient = nodes.new('ShaderNodeTexGradient')
		gradient.gradient_type = 'SPHERICAL'
		links.new(centred.outputs['Vector'], gradient.inputs['Vector'])
		edge = nodes.new('ShaderNodeMath')
		edge.operation = 'MULTIPLY'
		links.new(ramp.outputs['Color'], edge.inputs[0])
		edge_ramp = nodes.new('ShaderNodeValToRGB') # fade out towards the plate's border
		edge_ramp.color_ramp.elements[0].position = 0.0
		edge_ramp.color_ramp.elements[1].position = 0.3
		links.new(gradient.outputs['Fac'], edge_ramp.inputs['Fac'])
		links.new(edge_ramp.outputs['Color'], edge.inputs[1])
		transparent = nodes.new('ShaderNodeBsdfTransparent')
		mix = nodes.new('ShaderNodeMixShader')
		links.new(edge.outputs['Value'], mix.inputs['Fac'])
		links.new(transparent.outputs['BSDF'], mix.inputs[1])
		links.new(bsdf.outputs['BSDF'], mix.inputs[2])
		links.new(mix.outputs['Shader'], nodes['Material Output'].inputs['Surface'])
	return material


def setup_scene(args, width, height):
	scene = bpy.context.scene
	for obj in list(bpy.data.objects):
		if obj.type in ('CAMERA', 'LIGHT'):
			bpy.data.objects.remove(obj)

	camera_data = bpy.data.cameras.new('camera')
	camera_data.type = 'ORTHO'
	camera_data.ortho_scale = ORTHO_HEIGHT * height / 128
	camera_data.sensor_fit = 'VERTICAL'
	camera_data.clip_end = 300
	camera = bpy.data.objects.new('camera', camera_data)
	scene.collection.objects.link(camera)
	camera.rotation_euler = CAMERA_ROTATION
	matrix = camera.rotation_euler.to_matrix()
	anchor_y = height - width / 4
	camera.location = (-80 * (matrix @ Vector((0, 0, -1)))
	                   + (anchor_y - height / 2) / 128 * ORTHO_HEIGHT * (matrix @ Vector((0, 1, 0))))
	scene.camera = camera

	sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
	sun.data.energy = args.sun
	sun.data.angle = math.radians(2)
	sun.rotation_euler = Euler(SUN_ROTATION)
	scene.collection.objects.link(sun)

	bpy.ops.mesh.primitive_plane_add(size=120, location=(0, 0, -0.02))
	bpy.context.active_object.is_shadow_catcher = True

	world = bpy.data.worlds.new('sky')
	world.use_nodes = True
	background = world.node_tree.nodes['Background']
	background.inputs['Color'].default_value = (0.62, 0.7, 0.85, 1)
	background.inputs['Strength'].default_value = args.sky
	scene.world = world

	render = scene.render
	render.engine = 'CYCLES'
	render.resolution_x, render.resolution_y = width * SUPERSAMPLE, height * SUPERSAMPLE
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


def prepare_building(config):
	"""Hide what the old file did not render, give the rest new materials, hang it on
	a pivot at the centre of the footprint."""
	pivot = bpy.data.objects.new('pivot', None)
	bpy.context.scene.collection.objects.link(pivot)
	ground_z = config.get('ground_z', 0.0)
	for names in config.get('ground_groups', ()):
		# A barrel's hoops and body must move together. The first object is its base.
		base = bpy.data.objects[names[0]]
		bottom = min((base.matrix_world @ Vector(corner)).z for corner in base.bound_box)
		for name in names:
			obj = bpy.data.objects[name]
			matrix = obj.matrix_world.copy()
			matrix.translation.z += ground_z - bottom
			obj.matrix_world = matrix
	made = {}
	for obj in bpy.data.objects:
		if obj.type != 'MESH' or obj.is_shadow_catcher:
			continue
		if config.get('remove_particles'):
			for modifier in list(obj.modifiers):
				if modifier.type == 'PARTICLE_SYSTEM':
					obj.modifiers.remove(modifier)
		if any(c.name in config['skip_collections'] for c in obj.users_collection):
			obj.hide_render = True
			continue
		if any(slot.material and config['materials'].get(slot.material.name, 0) is None
		       for slot in obj.material_slots):
			obj.hide_render = True
			continue
		for slot in obj.material_slots:
			if slot.material and slot.material.name in config['materials']:
				name = slot.material.name
				if name not in made:
					made[name] = new_material(name, *config['materials'][name])
				slot.material = made[name]
		obj.parent = pivot
	pivot.scale = (config['unit'],) * 3
	pivot.location.z = -ground_z * config['unit']
	return pivot


def modernise(config):
	"""The modern look: warmer light, more contrast, cloth wrinkles, grime."""
	scene = bpy.context.scene
	scene.view_settings.view_transform = 'AgX'
	scene.view_settings.look = 'AgX - Punchy'
	bpy.data.objects['sun'].data.color = (1.0, 0.92, 0.8)
	texture = bpy.data.textures.new('wrinkles', 'CLOUDS')
	texture.noise_scale = 0.35
	for name in config.get('wrinkles', ()):
		obj = bpy.data.objects[name]
		subsurf = obj.modifiers.new('subdivide', 'SUBSURF')
		subsurf.levels = subsurf.render_levels = 2
		displace = obj.modifiers.new('wrinkles', 'DISPLACE')
		displace.texture = texture
		displace.strength = 0.06
		displace.mid_level = 0.5
	for name in config.get('grime', ()):
		material = bpy.data.materials[f'new_{name}']
		nodes, links = material.node_tree.nodes, material.node_tree.links
		bsdf = nodes['Principled BSDF']
		colour = bsdf.inputs['Base Color'].links[0].from_socket
		height = nodes.new('ShaderNodeSeparateXYZ')
		links.new(nodes.new('ShaderNodeNewGeometry').outputs['Position'], height.inputs[0])
		low = nodes.new('ShaderNodeMapRange') # 1 at the ground, 0 from 0.85 * 2.5 units up
		low.inputs['From Min'].default_value = 0.0
		low.inputs['From Max'].default_value = 2.5
		links.new(height.outputs['Z'], low.inputs['Value'])
		amount = nodes.new('ShaderNodeMath')
		amount.operation = 'SUBTRACT'
		amount.use_clamp = True
		amount.inputs[0].default_value = 0.85
		links.new(low.outputs['Result'], amount.inputs[1])
		dirty = nodes.new('ShaderNodeMix')
		dirty.data_type = 'RGBA'
		dirty.inputs[7].default_value = (0.42, 0.34, 0.24, 1)
		links.new(colour, dirty.inputs[6])
		links.new(amount.outputs['Value'], dirty.inputs['Factor'])
		links.new(dirty.outputs[2], bsdf.inputs['Base Color'])


def save(scene, path, sizes):
	"""Render once, write the image scaled to each (path, width, height) of sizes."""
	tmp = os.path.join(bpy.app.tempdir, 'render.png')
	scene.render.filepath = tmp
	bpy.ops.render.render(write_still=True)
	for out, width, height in sizes:
		os.makedirs(os.path.dirname(out), exist_ok=True)
		image = bpy.data.images.load(tmp)
		image.scale(width, height)
		image.filepath_raw = out
		image.save()
		bpy.data.images.remove(image)
		strip_png_text(out)


def main():
	args = parse_args()
	config = BUILDINGS[args.building]
	width, height = config['image']
	scene = bpy.context.scene
	modern = args.look == 'modern'
	if args.sun is None:
		args.sun = 4.5 if modern else 4.0
	if args.sky is None:
		args.sky = 0.3 if modern else 0.35
	setup_scene(args, width, height)
	pivot = prepare_building(config)
	if modern:
		modernise(config)
	out = args.output_dir or config['out'][args.look]
	for index, rotation in enumerate(ROTATIONS):
		pivot.rotation_euler = (0, 0, math.radians(args.turn + 90 * index))
		if args.hd:
			sizes = [(os.path.join(out, str(rotation), '0@2x.png'), 2 * width, 2 * height)]
		else:
			sizes = [(os.path.join(out, str(rotation), '0.png'), width, height)]
		if args.preview:
			sizes.append((os.path.join(args.preview, str(rotation), '0.png'), 2 * width, 2 * height))
		save(scene, sizes[0][0], sizes)


if __name__ == '__main__':
	main()
