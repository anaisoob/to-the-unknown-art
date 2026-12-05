# SPDX-License-Identifier: GPL-2.0-or-later
"""Rebuild the buoy (as_buoy0, the move target of a selected ship) in native HD.

The 2009 frames have no Blender scene in the gfx repository, so the buoy is modelled
again: a round wooden float with an iron band, an iron pole, a red lamp ball and a thin
tip. Run in Blender 4.5 from the repository root:
  blender -b --factory-startup --disable-autoexec --python development/render_hd_buoy.py
Output: dist/hd-buildings/screenshots/hd-buoy/native/as_buoy0/idle/<r>/0@2x.png (64x64,
logical 32x32). The buoy is round, so all eight headings show the same image; it is
placed so its silhouette covers the SD one at twice the size.
"""
import math
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'dist/hd-buildings/screenshots/hd-buoy/native/as_buoy0/idle'
SIZE = 64
# SD silhouette (alpha > 32) in the 32x32 frames: left, top, right, bottom (exclusive)
SD_BOX = (11, 5, 21, 22)


def material(name, color, roughness=.8, metallic=0., emission=0.):
	mat = bpy.data.materials.new(name)
	mat.use_nodes = True
	bsdf = mat.node_tree.nodes['Principled BSDF']
	bsdf.inputs['Base Color'].default_value = (*color, 1)
	bsdf.inputs['Roughness'].default_value = roughness
	bsdf.inputs['Metallic'].default_value = metallic
	if emission:
		bsdf.inputs['Emission Color'].default_value = (*color, 1)
		bsdf.inputs['Emission Strength'].default_value = emission
	return mat


def add(obj, mat):
	obj.data.materials.append(mat)
	bpy.ops.object.shade_smooth()
	return obj


def build():
	wood = material('wood', (.11, .06, .035), .85)
	wood_dark = material('wood-dark', (.07, .04, .025), .9)
	iron = material('iron', (.16, .16, .17), .55, .7)
	red = material('lamp', (.42, .025, .02), .45)
	# the float: a round wooden dome sitting a little in the water, two iron bands
	bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=.5, location=(0, 0, .05))
	body = bpy.context.active_object
	body.scale = (1, 1, .82)
	add(body, wood)
	for z, r in ((.12, .497), (.33, .40)):
		bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=.028, location=(0, 0, z))
		add(bpy.context.active_object, iron)
	# the waterline
	bpy.ops.mesh.primitive_torus_add(major_radius=.5, minor_radius=.05, location=(0, 0, -.02))
	add(bpy.context.active_object, wood_dark)
	bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=.15, depth=.08, location=(0, 0, .46))
	add(bpy.context.active_object, iron)
	bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=.05, depth=1.0, location=(0, 0, .9))
	add(bpy.context.active_object, iron)
	bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=.24, location=(0, 0, 1.18))
	add(bpy.context.active_object, red)
	bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=.035, radius2=.008, depth=.55, location=(0, 0, 1.62))
	add(bpy.context.active_object, iron)


def setup():
	scene = bpy.context.scene
	scene.render.engine = 'CYCLES'
	scene.cycles.device = 'CPU'
	scene.cycles.samples = 128
	scene.cycles.use_denoising = False
	scene.cycles.filter_width = 1.0
	scene.render.film_transparent = True
	scene.render.resolution_x = scene.render.resolution_y = SIZE
	scene.render.image_settings.color_mode = 'RGBA'
	scene.view_settings.view_transform = 'Standard'
	scene.view_settings.look = 'Medium High Contrast'
	world = bpy.data.worlds.new('sky')
	world.use_nodes = True
	world.node_tree.nodes['Background'].inputs['Color'].default_value = (.75, .8, .9, 1)
	scene.world = world
	sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
	sun.data.energy = 2.6
	sun.data.angle = math.radians(15)
	sun.rotation_euler = Vector((0.8, 1.2, -3.5)).to_track_quat('-Z', 'Y').to_euler()
	scene.collection.objects.link(sun)
	camera = bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
	camera.data.type = 'ORTHO'
	elevation = math.radians(30)
	target = Vector((0, 0, .8))
	camera.location = target + 10 * Vector((0, -math.cos(elevation), math.sin(elevation)))
	camera.rotation_euler = (math.radians(90) - elevation, 0, 0)
	scene.collection.objects.link(camera)
	scene.camera = camera
	return scene, camera


def alpha_box(path):
	image = bpy.data.images.load(str(path))
	w, h = image.size
	alpha = list(image.pixels)[3::4]
	rows = [y for y in range(h) if any(alpha[y * w + x] > 32 / 255 for x in range(w))]
	cols = [x for x in range(w) if any(alpha[y * w + x] > 32 / 255 for y in range(h))]
	bpy.data.images.remove(image)
	# Blender rows run bottom up
	return min(cols), h - 1 - max(rows), max(cols) + 1, h - min(rows)


def main():
	bpy.ops.wm.read_factory_settings(use_empty=True)
	build()
	scene, camera = setup()
	want = [2 * v for v in SD_BOX]
	camera.data.ortho_scale = 3.6
	probe = OUT.parent.parent.parent / 'probe.png'
	probe.parent.mkdir(parents=True, exist_ok=True)
	for _ in range(4):
		scene.render.filepath = str(probe)
		bpy.ops.render.render(write_still=True)
		box = alpha_box(probe)
		height, want_height = box[3] - box[1], want[3] - want[1]
		camera.data.ortho_scale *= height / want_height
		px = camera.data.ortho_scale / SIZE
		camera.data.shift_x -= ((box[0] + box[2]) - (want[0] + want[2])) / 2 * px / camera.data.ortho_scale
		camera.data.shift_y -= ((box[1] + box[3]) - (want[1] + want[3])) / 2 * px / camera.data.ortho_scale
		print('HD BUOY box', box, 'want', want, flush=True)
	for rotation in range(0, 360, 45):
		folder = OUT / str(rotation)
		folder.mkdir(parents=True, exist_ok=True)
		scene.render.filepath = str(folder / '0@2x.png')
		bpy.ops.render.render(write_still=True)
	print('HD BUOY final box', alpha_box(OUT / '0' / '0@2x.png'), 'want', want, flush=True)


if __name__ == '__main__':
	main()
