"""Render a static 3D bird (glTF/GLB) into a flying action set with flapping wings.

Runs inside Blender 4.5 LTS (development/get_blender.sh downloads it to external/):

  external/blender-4.5.16-linux-x64/blender -b --factory-startup \\
      --python development/render_bird.py -- \\
      --model development/models/seagull.glb --name seagull0 --hd

The model has no rig, so the wings are flapped here: vertices away from the body
are turned around the body's long axis, more towards the tips. Output, like
development/render_unit.py: content/gfx/units/birds/as_<name>/<action>/<rotation>/<frame>.png
with the actions "fly" (one flap) and "glide" (wings still). 8 rotations, 0 = flying
to screen right, counter-clockwise.

With --hd, render native double-resolution frames named <frame>@2x.png.
Size, wingspan and altitude arguments remain logical pixels; the game draws
these images at half scale, preserving their footprint and flight height.

The image is centred on the ground point under the bird: the bird is drawn
--altitude-px above it and its shadow falls on the ground (the game's camera,
orthographic, 30 degrees above the ground; light from the upper left).
"""

import argparse
import math
import os
import struct
import sys

import bpy
from mathutils import Matrix, Vector

ROTATIONS = (0, 45, 90, 135, 180, 225, 270, 315)
CAMERA_ELEVATION = 30 # degrees above the ground; the game's camera tilt is -60
SUN_DIRECTION = Vector((0.8, 1.2, -1.8)) # as in render_unit.py


def parse_args():
	argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
	parser = argparse.ArgumentParser(prog='render_bird.py')
	parser.add_argument('--model', required=True, help='glTF/GLB file of a bird with spread wings')
	parser.add_argument('--name', required=True, help='action set name without as_, e.g. seagull0')
	parser.add_argument('--out', default='content/gfx/units/birds', help='parent folder of the action set')
	parser.add_argument('--hd', action='store_true', help='render at twice the resolution with @2x names')
	parser.add_argument('--size', type=int, default=128, help='image width and height in pixels')
	parser.add_argument('--wingspan-px', type=float, default=22, help='wingspan seen from above, in pixels')
	parser.add_argument('--altitude-px', type=float, default=40,
	                    help='how far above its ground point the bird is drawn, in pixels')
	parser.add_argument('--frames', type=int, default=8, help='frames of one flap')
	parser.add_argument('--flap-ms', type=int, default=640, help='duration of one flap')
	parser.add_argument('--turn', type=float, default=0,
	                    help='degrees to turn the model so that it flies along +X (the gull already does)')
	parser.add_argument('--neck', type=float, default=1.0,
	                    help='scale of the part in front of the wings (neck and head) along the body')
	parser.add_argument('--samples', type=int, default=64)
	parser.add_argument('--rotations', default=','.join(map(str, ROTATIONS)),
	                    help='only these rotations, for quick tries')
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


def shorten_neck(mesh, factor):
	"""Scale what is in front of the wings' leading edge towards it (neck and head)."""
	wing_front = max(v.co.x for v in mesh.vertices if abs(v.co.y) > 0.15)
	for v in mesh.vertices:
		if v.co.x > wing_front:
			v.co.x = wing_front + (v.co.x - wing_front) * factor


def import_bird(path, turn):
	"""The bird as one mesh: wingspan 1 along Y, flying along +X, body centred on the origin."""
	bpy.ops.wm.read_factory_settings(use_empty=True)
	bpy.ops.import_scene.gltf(filepath=path)
	meshes = [o for o in bpy.data.objects if o.type == 'MESH']
	for obj in meshes:
		obj.data.transform(obj.matrix_world)
		obj.matrix_world = Matrix()
		obj.parent = None
	if len(meshes) > 1:
		bpy.context.view_layer.objects.active = meshes[0]
		for obj in meshes:
			obj.select_set(True)
		bpy.ops.object.join()
	bird = meshes[0]
	mesh = bird.data
	mesh.transform(Matrix.Rotation(math.radians(turn), 4, 'Z'))
	ys = [v.co.y for v in mesh.vertices]
	scale = 1 / (max(ys) - min(ys))
	mesh.transform(Matrix.Scale(scale, 4))
	# the body: vertices close to the middle line between the wings
	cy = (max(v.co.y for v in mesh.vertices) + min(v.co.y for v in mesh.vertices)) / 2
	body = [v.co for v in mesh.vertices if abs(v.co.y - cy) < 0.08]
	centre = Vector((sum(p.x for p in body) / len(body), cy, sum(p.z for p in body) / len(body)))
	mesh.transform(Matrix.Translation(-centre))
	return bird


def flap_pose(base, phase):
	"""Vertex positions at *phase* (0..1) of a flap; phase None: gliding, wings level."""
	if phase is None:
		lift = -math.radians(28) # from the raised wings of the model to about level
		tip = 0.0
	else:
		wave = math.cos(2 * math.pi * phase) # 1: wings up, -1: wings down
		lift = -math.radians(30) + math.radians(38) * wave
		# the tips trail behind the arm
		tip = math.radians(18) * math.sin(2 * math.pi * phase)
	out = []
	for co in base:
		side = 1 if co.y > 0 else -1
		reach = abs(co.y)
		arm = min(max((reach - 0.06) / 0.14, 0), 1)
		arm = arm * arm * (3 - 2 * arm) # smooth start at the shoulder
		hand = min(max((reach - 0.28) / 0.18, 0), 1)
		angle = side * (lift * arm + tip * hand)
		out.append(Matrix.Rotation(angle, 3, 'X') @ co)
	return out


def setup_scene(args, altitude):
	scene = bpy.context.scene
	scene.render.engine = 'CYCLES'
	scene.cycles.device = 'CPU'
	scene.cycles.samples = args.samples
	scene.cycles.use_denoising = False
	scene.cycles.filter_width = 1.0
	scene.render.film_transparent = True
	scene.render.resolution_x = scene.render.resolution_y = args.size * (2 if args.hd else 1)
	scene.render.resolution_percentage = 100
	scene.render.image_settings.file_format = 'PNG'
	scene.render.image_settings.color_mode = 'RGBA'
	for option in dir(scene.render):
		if option.startswith('use_stamp'):
			setattr(scene.render, option, False)
	scene.view_settings.view_transform = 'Standard'
	scene.view_settings.look = 'Medium High Contrast'

	world = bpy.data.worlds.new('sky')
	world.use_nodes = True
	world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.75, 0.8, 0.9, 1)
	world.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0
	scene.world = world

	sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
	sun.data.energy = 2.2
	sun.data.angle = math.radians(4) # the bird is high above the ground: a sharper shadow
	sun.rotation_euler = SUN_DIRECTION.to_track_quat('-Z', 'Y').to_euler()
	scene.collection.objects.link(sun)

	# the ground is the bird's altitude below it: it catches the shadow
	bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, -altitude))
	bpy.context.active_object.is_shadow_catcher = True

	camera = bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
	camera.data.type = 'ORTHO'
	camera.data.ortho_scale = args.size / args.wingspan_px # the wingspan is 1
	elevation = math.radians(CAMERA_ELEVATION)
	# the image centre is the ground point under the bird
	target = Vector((0, 0, -altitude))
	camera.location = target + 30 * Vector((0, -math.cos(elevation), math.sin(elevation)))
	camera.rotation_euler = (math.radians(90) - elevation, 0, 0)
	scene.collection.objects.link(camera)
	scene.camera = camera


def render(args, bird):
	scene = bpy.context.scene
	base = [v.co.copy() for v in bird.data.vertices]
	pivot = bpy.data.objects.new('pivot', None)
	scene.collection.objects.link(pivot)
	bird.parent = pivot
	set_dir = os.path.join(args.out, 'as_' + args.name)
	actions = {
		'fly': ([i / args.frames for i in range(args.frames)], args.flap_ms),
		'glide': ([None], None),
	}
	for action, (phases, length_ms) in actions.items():
		action_dir = os.path.join(set_dir, action)
		if length_ms:
			os.makedirs(os.path.join(action_dir, 'tm_{:d}'.format(length_ms)), exist_ok=True)
			open(os.path.join(action_dir, 'tm_{:d}'.format(length_ms), '.keepme'), 'w').close()
		for rotation in [int(r) for r in args.rotations.split(',')]:
			pivot.rotation_euler.z = math.radians(rotation)
			rot_dir = os.path.join(action_dir, str(rotation))
			os.makedirs(rot_dir, exist_ok=True)
			for i, phase in enumerate(phases):
				for vertex, co in zip(bird.data.vertices, flap_pose(base, phase)):
					vertex.co = co
				bird.data.update()
				suffix = '@2x' if args.hd else ''
				scene.render.filepath = os.path.join(rot_dir, f'{i}{suffix}.png')
				bpy.ops.render.render(write_still=True)
				strip_png_text(scene.render.filepath)
			print('rendered', action, rotation, flush=True)


def main():
	args = parse_args()
	bird = import_bird(args.model, args.turn)
	shorten_neck(bird.data, args.neck)
	# a vertical distance h shows as h * cos(elevation) on the screen
	altitude = args.altitude_px / (args.wingspan_px * math.cos(math.radians(CAMERA_ELEVATION)))
	setup_scene(args, altitude)
	render(args, bird)


main()
