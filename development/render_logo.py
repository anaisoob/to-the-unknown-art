# ###################################################
# Copyright (C) 2008-2026 The Unknown Horizons Team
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

"""Render the scene of the To The Unknown logo in Blender: a ship sailing away
towards the setting sun. development/make_logo.py frames it.

	external/blender-4.5.16-linux-x64/blender -b --factory-startup \\
		--python development/render_logo.py -- --out /tmp/logo-scene.png

The ship is "Sail Ship" by Quaternius (CC0), development/models/sailship.glb.
"""

import argparse
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))


def parse_args():
	parser = argparse.ArgumentParser()
	parser.add_argument('--out', required=True)
	parser.add_argument('--model', default=os.path.join(HERE, 'models', 'sailship.glb'))
	parser.add_argument('--size', type=int, default=640)
	parser.add_argument('--samples', type=int, default=64)
	return parser.parse_args(sys.argv[sys.argv.index('--') + 1:])


SUN_ELEVATION = 3.0    # degrees above the horizon
SUN_ROTATION = 180.0   # straight ahead of the ship, seen from behind
CAMERA = ((2.5, 9.0, 2.2), (0.0, -3.0, 2.0), 38)  # location, target, lens


def setup_render(scene, args):
	scene.render.engine = 'CYCLES'
	scene.cycles.device = 'CPU'
	scene.cycles.samples = args.samples
	scene.cycles.use_denoising = True
	scene.cycles.seed = 0
	scene.render.resolution_x = scene.render.resolution_y = args.size
	scene.view_settings.view_transform = 'AgX'
	scene.view_settings.look = 'AgX - Punchy'


def sky_and_sun(scene):
	world = bpy.data.worlds.new('sky')
	scene.world = world
	world.use_nodes = True
	nodes = world.node_tree.nodes
	sky = nodes.new('ShaderNodeTexSky')
	sky.sky_type = 'NISHITA'
	sky.sun_elevation = math.radians(SUN_ELEVATION)
	sky.sun_rotation = math.radians(SUN_ROTATION)
	sky.altitude = 50
	sky.air_density = 1.4
	sky.dust_density = 1.0
	world.node_tree.links.new(sky.outputs[0], nodes['Background'].inputs[0])
	nodes['Background'].inputs[1].default_value = 0.35

	light = bpy.data.lights.new('sun', 'SUN')
	light.energy = 3.5
	light.angle = math.radians(3)
	light.color = (1.0, 0.78, 0.55)
	sun = bpy.data.objects.new('sun', light)
	scene.collection.objects.link(sun)
	sun.rotation_euler = (math.radians(90 - SUN_ELEVATION), 0, math.radians(SUN_ROTATION + 90))


def sea():
	material = bpy.data.materials.new('sea')
	material.use_nodes = True
	bsdf = material.node_tree.nodes['Principled BSDF']
	bsdf.inputs['Base Color'].default_value = (0.01, 0.07, 0.12, 1)
	bsdf.inputs['Roughness'].default_value = 0.12
	bsdf.inputs['IOR'].default_value = 1.33

	# a large flat plane up to the horizon, waves near the ship
	bpy.ops.mesh.primitive_plane_add(size=200000, location=(0, 0, 0.2))
	bpy.context.object.data.materials.append(material)
	bpy.ops.mesh.primitive_plane_add(size=2)
	waves = bpy.context.object
	ocean = waves.modifiers.new('ocean', 'OCEAN')
	ocean.geometry_mode = 'GENERATE'
	ocean.repeat_x = ocean.repeat_y = 14
	ocean.spatial_size = 30
	ocean.resolution = 12
	ocean.wave_scale = 0.9
	ocean.choppiness = 1.4
	ocean.wind_velocity = 12
	ocean.wave_alignment = 0.3
	ocean.time = 3.0
	ocean.random_seed = 7
	waves.location.z = 0.32
	waves.data.materials.append(material)
	bpy.ops.object.shade_smooth()


def camera(scene):
	location, target, lens = CAMERA
	data = bpy.data.cameras.new('camera')
	data.lens = lens
	cam = bpy.data.objects.new('camera', data)
	scene.collection.objects.link(cam)
	scene.camera = cam
	cam.location = location
	cam.rotation_euler = (Vector(target) - Vector(location)).to_track_quat('-Z', 'Y').to_euler()


def main():
	args = parse_args()
	bpy.ops.wm.read_factory_settings(use_empty=True)
	scene = bpy.context.scene
	setup_render(scene, args)
	bpy.ops.import_scene.gltf(filepath=args.model)
	sky_and_sun(scene)
	sea()
	camera(scene)
	scene.render.filepath = os.path.abspath(args.out)
	bpy.ops.render.render(write_still=True)


main()
