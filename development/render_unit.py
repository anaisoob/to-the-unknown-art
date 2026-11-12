# ###################################################
# Copyright (C) 2008-2017 The Unknown Horizons Team
# team@unknown-horizons.org
# This file is part of Unknown Horizons.
#
# Unknown Horizons is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 2 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program; if not, write to the
# Free Software Foundation, Inc.,
# 51 Franklin St, Fifth Floor, Boston, MA  02110-1301  USA
# ###################################################

"""Render an animated 3D model (glTF/GLB) into a unit action set for the game.

Runs inside Blender 4.5 LTS (development/get_blender.sh downloads it to external/):

  external/blender-4.5.16-linux-x64/blender -b --factory-startup \\
      --python development/render_unit.py -- \\
      --model development/models/fox.glb --name fox0 \\
      --action move=Walk --action idle=Idle:3000 --length-px 20

Output: content/gfx/units/animals/as_<name>/<action>/<rotation>/<frame>.png, the
layout ActionSetLoader reads; 8 rotations, 0 = facing screen right, 90 = away
from the viewer, counter-clockwise. An action given as name=Clip:ms gets a
tm_<ms> folder (animation length), without it the game uses 500 ms.

The look follows the existing animals (as_reddeer0, as_fallowdeer0): the game's
camera (orthographic, 30 degrees above the ground, so tiles are 2:1), light from
the upper left with a soft shadow on the ground, transparent background, the
animal centred in a small square image.
"""

import argparse
import math
import os
import struct
import sys

import bpy
from mathutils import Vector

ROTATIONS = (0, 45, 90, 135, 180, 225, 270, 315)
CAMERA_ELEVATION = 30 # degrees above the ground; the game's camera tilt is -60
SUN_DIRECTION = Vector((0.8, 1.2, -1.8)) # direction the light travels in


def parse_args():
	argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
	parser = argparse.ArgumentParser(prog='render_unit.py')
	parser.add_argument('--model', required=True, help='glTF/GLB file with an armature and actions')
	parser.add_argument('--name', required=True, help='action set name without as_, e.g. fox0')
	parser.add_argument('--action', action='append', required=True, metavar='GAME=CLIP[:MS]',
	                    help='game action from a clip of the model, e.g. move=Walk or idle=Idle:3000')
	parser.add_argument('--out', default='content/gfx/units/animals', help='parent folder of the action set')
	parser.add_argument('--size', type=int, default=32, help='image width and height in pixels')
	parser.add_argument('--length-px', type=float, default=20,
	                    help='length of the animal seen from the side, in pixels')
	parser.add_argument('--frames', type=int, default=10, help='frames per action and rotation')
	parser.add_argument('--samples', type=int, default=64)
	parser.add_argument('--turn', type=float, default=0,
	                    help='extra degrees to turn the model if it does not face rotation 0 (screen right)')
	parser.add_argument('--rotations', default=','.join(map(str, ROTATIONS)),
	                    help='only these rotations, for quick tries')
	parser.add_argument('--hang', type=float, default=0,
	                    help='tilt the model nose down by this many degrees, without a ground '
	                         'shadow: game held in a hand (development/make_hunter_rabbit.py)')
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


def find_action(clip):
	for name in ('AnimalArmature|' + clip, clip):
		if name in bpy.data.actions:
			return bpy.data.actions[name]
	for action in bpy.data.actions:
		if action.name.split('|')[-1] == clip:
			return action
	raise SystemExit('clip {!r} not found, the model has: {}'.format(
		clip, sorted({a.name.split('|')[-1] for a in bpy.data.actions})))


def import_model(path):
	bpy.ops.wm.read_factory_settings(use_empty=True)
	bpy.ops.import_scene.gltf(filepath=path)
	armature = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
	# helper meshes that are not part of the rig (e.g. a sphere around the model)
	for obj in list(bpy.data.objects):
		if obj.type == 'MESH' and obj.find_armature() is None and obj.parent is not armature:
			bpy.data.objects.remove(obj)
	meshes = [o for o in bpy.data.objects if o.type == 'MESH']
	roots = [o for o in bpy.data.objects if o.parent is None]
	# pivot turns the model to each rotation around the origin; model scales and
	# centres it (see normalize)
	pivot = bpy.data.objects.new('pivot', None)
	model = bpy.data.objects.new('model', None)
	for obj in (pivot, model):
		bpy.context.scene.collection.objects.link(obj)
	model.parent = pivot
	for obj in roots:
		obj.parent = model
	return armature, meshes, pivot, model


def set_pose(armature, action, frame):
	if armature.animation_data is None:
		armature.animation_data_create()
	armature.animation_data.action = action
	# the glTF importer also puts the clips into NLA tracks; they would mix in
	for track in armature.animation_data.nla_tracks:
		track.mute = True
	bpy.context.scene.frame_set(int(frame), subframe=frame - int(frame))


def world_points(meshes):
	depsgraph = bpy.context.evaluated_depsgraph_get()
	points = []
	for obj in meshes:
		evaluated = obj.evaluated_get(depsgraph)
		mesh = evaluated.to_mesh()
		points.extend(evaluated.matrix_world @ v.co for v in mesh.vertices)
		evaluated.to_mesh_clear()
	return points


def bounds(points):
	lo = Vector((min(p.x for p in points), min(p.y for p in points), min(p.z for p in points)))
	hi = Vector((max(p.x for p in points), max(p.y for p in points), max(p.z for p in points)))
	return lo, hi


def head_position(armature):
	"""World position of the head bone (named head, Head, ...), or None."""
	for bone in armature.pose.bones:
		if bone.name.lower() == 'head':
			return armature.matrix_world @ bone.head
	return None


def normalize(armature, meshes, model, rest_action, extra_turn):
	"""Scale the model to length 1, feet on z=0, centred on the origin, facing +X."""
	set_pose(armature, rest_action, rest_action.frame_range[0])
	lo, hi = bounds(world_points(meshes))
	head = head_position(armature)
	centre = (lo + hi) / 2
	forward = (head - centre) if head is not None else Vector((1, 0, 0))
	if head is None:
		print('render_unit: no head bone, assuming the model faces +X (see --turn)', flush=True)
	forward.z = 0
	turn = -math.atan2(forward.y, forward.x) + math.radians(extra_turn)
	length = max(hi.x - lo.x, hi.y - lo.y)
	model.scale = (1 / length,) * 3
	model.rotation_euler = (0, 0, turn)
	bpy.context.view_layer.update()
	lo, hi = bounds(world_points(meshes))
	centre = (lo + hi) / 2
	model.location = (-centre.x, -centre.y, -lo.z)
	bpy.context.view_layer.update()
	lo, hi = bounds(world_points(meshes))
	return hi.z - lo.z


def hang(model, meshes, degrees):
	"""Tilt the normalized model nose down (it faces +X) and lift it off the ground."""
	holder = bpy.data.objects.new('hang', None)
	bpy.context.scene.collection.objects.link(holder)
	holder.parent = model.parent
	model.parent = holder
	holder.rotation_euler = (0, math.radians(degrees), 0)
	bpy.context.view_layer.update()
	lo, hi = bounds(world_points(meshes))
	holder.location.z = -lo.z
	bpy.context.view_layer.update()
	lo, hi = bounds(world_points(meshes))
	return hi.z - lo.z


def setup_scene(args, height):
	scene = bpy.context.scene
	scene.render.engine = 'CYCLES'
	scene.cycles.device = 'CPU'
	scene.cycles.samples = args.samples
	scene.cycles.use_denoising = False
	scene.cycles.filter_width = 1.0 # crisp at this small size
	scene.render.film_transparent = True
	scene.render.resolution_x = scene.render.resolution_y = args.size
	scene.render.resolution_percentage = 100
	scene.render.image_settings.file_format = 'PNG'
	scene.render.image_settings.color_mode = 'RGBA'
	# no date or file name in the PNGs (Cycles' render times: strip_png_text),
	# so a new render of the same model gives the same files
	for option in dir(scene.render):
		if option.startswith('use_stamp'):
			setattr(scene.render, option, False)
	scene.view_settings.view_transform = 'Standard'
	scene.view_settings.look = 'Medium High Contrast'

	# soft daylight from the sky, the sun casts the shadow
	world = bpy.data.worlds.new('sky')
	world.use_nodes = True
	world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.75, 0.8, 0.9, 1)
	world.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0
	scene.world = world

	sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
	sun.data.energy = 2.2
	sun.data.angle = math.radians(15)
	# from the left and a bit in front, high: a short shadow to the right and
	# away from the viewer, like the old renders
	sun.rotation_euler = SUN_DIRECTION.to_track_quat('-Z', 'Y').to_euler()
	scene.collection.objects.link(sun)

	if not args.hang:
		bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, 0))
		ground = bpy.context.active_object
		ground.is_shadow_catcher = True

	camera = bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
	camera.data.type = 'ORTHO'
	camera.data.ortho_scale = args.size / args.length_px # the model is 1 long
	elevation = math.radians(CAMERA_ELEVATION)
	target = Vector((0, 0, height / 2))
	camera.location = target + 10 * Vector((0, -math.cos(elevation), math.sin(elevation)))
	camera.rotation_euler = (math.radians(90) - elevation, 0, 0)
	scene.collection.objects.link(camera)
	scene.camera = camera


def render(args, armature, pivot):
	scene = bpy.context.scene
	rotations = [int(r) for r in args.rotations.split(',')]
	set_dir = os.path.join(args.out, 'as_' + args.name)
	for spec in args.action:
		game_action, clip = spec.split('=', 1)
		clip, _, length_ms = clip.partition(':')
		action = find_action(clip)
		start, end = action.frame_range
		action_dir = os.path.join(set_dir, game_action)
		if length_ms:
			os.makedirs(os.path.join(action_dir, 'tm_' + length_ms), exist_ok=True)
			open(os.path.join(action_dir, 'tm_' + length_ms, '.keepme'), 'w').close()
		for rotation in rotations:
			pivot.rotation_euler.z = math.radians(rotation)
			rot_dir = os.path.join(action_dir, str(rotation))
			os.makedirs(rot_dir, exist_ok=True)
			for i in range(args.frames):
				# the clips loop: the last frame equals the first, leave it out
				set_pose(armature, action, start + i * (end - start) / args.frames)
				scene.render.filepath = os.path.join(rot_dir, f'{i}.png')
				bpy.ops.render.render(write_still=True)
				strip_png_text(scene.render.filepath)
			print('rendered', game_action, rotation, flush=True)


def main():
	args = parse_args()
	armature, meshes, pivot, model = import_model(args.model)
	first_clip = args.action[0].split('=', 1)[1].partition(':')[0]
	height = normalize(armature, meshes, model, find_action(first_clip), args.turn)
	if args.hang:
		height = hang(model, meshes, args.hang)
	setup_scene(args, height)
	render(args, armature, pivot)


main()
