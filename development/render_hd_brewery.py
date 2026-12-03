# SPDX-License-Identifier: GPL-2.0-or-later
"""Reconstruct UnknownScribe's brewery as native 2x isometric artwork."""

import math
import random
from pathlib import Path

import bpy
from mathutils import Vector

ASSETS = Path(__file__).resolve().parents[1] / "external/uh-gfx/brewery"
POLY = ASSETS.parents[1] / "polyhaven"
HEADINGS = (45, 135, 225, 315)
rng = random.Random(22632)


def material(name, color, specular=0.09):
	mat = bpy.data.materials.new(name)
	mat.diffuse_color = color
	mat.diffuse_intensity = 0.80
	mat.specular_intensity = specular
	mat.specular_hardness = 35
	mat.ambient = 0.62
	return mat


def mapped(mat, path, factor, scale=(1, 1, 1)):
	tex = bpy.data.textures.new(mat.name + " diffuse", type="IMAGE")
	tex.image = bpy.data.images.load(str(path), check_existing=True)
	slot = mat.texture_slots.add()
	slot.texture = tex
	slot.texture_coords = "UV"
	slot.scale = scale
	slot.diffuse_color_factor = factor
	return mat


def grain(mat, amount, size):
	tex = bpy.data.textures.new(mat.name + " grain", type="CLOUDS")
	tex.noise_scale = size
	tex.noise_depth = 2
	slot = mat.texture_slots.add()
	slot.texture = tex
	slot.texture_coords = "GLOBAL"
	slot.use_map_color_diffuse = False
	slot.use_map_normal = True
	slot.normal_factor = amount


def box(name, loc, size, mat, bevel=0, angle=0, tilt=0):
	bpy.ops.mesh.primitive_cube_add(location=loc)
	ob = bpy.context.object
	ob.name = name
	ob.dimensions = size
	bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
	ob.rotation_euler = (0, tilt, angle)
	ob.data.materials.append(mat)
	if bevel:
		rounding = ob.modifiers.new("Worn edges", "BEVEL")
		rounding.width = bevel
		rounding.segments = 2
	return ob


def lathe(name, origin, profile, mat, segments=32):
	verts, faces = [], []
	for rad, z in profile:
		verts.extend(
			(
				rad * math.cos(2 * math.pi * i / segments),
				rad * math.sin(2 * math.pi * i / segments),
				z,
			)
			for i in range(segments)
		)
	for j in range(len(profile) - 1):
		for i in range(segments):
			n = (i + 1) % segments
			faces.append(
				(j * segments + i, j * segments + n, (j + 1) * segments + n, (j + 1) * segments + i)
			)
	faces.append(tuple(reversed(range(segments))))
	faces.append(tuple((len(profile) - 1) * segments + i for i in range(segments)))
	me = bpy.data.meshes.new(name)
	me.from_pydata(verts, [], faces)
	me.update()
	ob = bpy.data.objects.new(name, me)
	bpy.context.scene.objects.link(ob)
	ob.location = origin
	me.materials.append(mat)
	for p in list(me.polygons)[:-2]:
		p.use_smooth = True
	return ob


def barrel(source, name, x, y, z, diameter, height, angle=0, lying=False):
	dup = source.copy()
	dup.data = source.data
	dup.animation_data_clear()
	dup.parent = None
	bpy.context.scene.objects.link(dup)
	dup.name = name
	positions = [v.co for v in dup.data.vertices]
	minimum = Vector(tuple(min(v[i] for v in positions) for i in range(3)))
	maximum = Vector(tuple(max(v[i] for v in positions) for i in range(3)))
	span = maximum - minimum
	dup.scale = (diameter / span.x, diameter / span.y, height / span.z)
	dup.rotation_euler = (0, math.pi / 2 if lying else 0, angle)
	dup.material_slots[0].link = "OBJECT"
	dup.material_slots[0].material = bpy.data.materials[
		"Brewery cask " + str(int(abs(angle) * 100) % 3)
	]
	basis = dup.rotation_euler.to_matrix()
	center = (maximum + minimum) / 2
	if not lying:
		center.z = minimum.z
	offset = basis * Vector(tuple(center[i] * dup.scale[i] for i in range(3)))
	dup.location = Vector((x, y, z + (diameter / 2 if lying else 0))) - offset
	dup.hide_render = False


def wall(axis, fixed, start, stop, palette):
	for course in range(5):
		step = 0.135 + course * 0.003
		left = start
		right = min(stop, start + step * (0.55 if course % 2 else 1))
		while left < stop - 0.001:
			center = (left + right) / 2
			z = 0.03 + course * 0.052 + rng.uniform(-0.004, 0.003)
			dims = (
				max(0.012, right - left - 0.004),
				rng.uniform(0.087, 0.117),
				rng.uniform(0.047, 0.054),
			)
			pos = (center, fixed, z) if axis == "x" else (fixed, center, z)
			angle = (0 if axis == "x" else math.pi / 2) + rng.uniform(-0.025, 0.025)
			box("Wall stone", pos, dims, rng.choice(palette), 0.008, angle)
			left = right
			right = min(stop, left + step * rng.uniform(0.79, 1.27))


def create_brewery():
	scene = bpy.context.scene
	original = scene.objects["barrel"]
	for ob in list(scene.objects):
		scene.objects.unlink(ob)
	for img in bpy.data.images:
		if img.name.startswith("mini_"):
			img.filepath = str(ASSETS / img.name.split(".tga")[0]) + ".tga"
			img.reload()

	barrel_material = original.data.materials[0]
	for i, c in enumerate(((0.25, 0.182, 0.095), (0.24, 0.205, 0.117), (0.19, 0.21, 0.115))):
		mat = barrel_material.copy()
		mat.name = "Brewery cask " + str(i)
		mat.diffuse_color = c
		mat.diffuse_intensity = 0.81
		mat.ambient = 0.90
		mat.emit = 0.19
		mat.texture_slots[0].blend_type = "MIX"
		mat.texture_slots[0].diffuse_color_factor = 0.62

	wood_map = POLY / "medieval_wood" / "medieval_wood_diff_2k.png"
	planks = []
	for i, c in enumerate((0.19, 0.25, 0.31, 0.405, 0.49, 0.56, 0.64)):
		shades = (c * 1.14, 0.80 * c, 0.42 * c)
		planks.append(
			mapped(material("Roof board " + str(i), shades, 0.022), wood_map, 0.35, (1, 0.70, 1))
		)
	timber = mapped(material("Oak posts", (0.154, 0.101, 0.061)), wood_map, 0.32)
	stone_map = POLY / "cobblestone_floor_08" / "cobblestone_floor_08_diff_2k.png"
	stones = []
	for c in (0.115, 0.145, 0.175, 0.21, 0.24, 0.28):
		mat = mapped(material("Wall stone", (c, c * 0.91, c * 0.82)), stone_map, 0.31)
		grain(mat, 0.35, 0.035)
		stones.append(mat)

	# Roof follows the measured four-view projection: one plane, higher
	# toward the open front, with boards running across its slope.
	x_low, x_high = -0.77, 0.40
	y_low, y_high = -1.09, 0.79
	roof_x = (x_low + x_high) / 2
	roof_z = 0.935 + 0.17
	for i in range(21):
		u = (i + 0.5) / 21
		y = y_low + (y_high - y_low) * u
		box(
			"Roof plank",
			(roof_x + rng.uniform(-0.013, 0.018), y, roof_z + rng.uniform(-0.013, 0.011)),
			(rng.uniform(1.233, 1.303), rng.uniform(0.082, 0.091), rng.uniform(0.023, 0.037)),
			rng.choice(planks),
			0.004,
			rng.uniform(-0.014, 0.014),
			-math.atan(0.34 / (x_high - x_low)),
		)

	for x, y, z in (
		(x_low + 0.044, y_low + 0.051, 0.91),
		(x_low + 0.045, y_high - 0.052, 0.91),
		(x_high - 0.045, y_low + 0.048, 1.23),
		(x_high - 0.045, y_high - 0.052, 1.23),
	):
		box("Roof post", (x, y, z / 2), (0.065, 0.065, z), timber, 0.004)
	for x, z in ((x_low + 0.08, 0.893), (x_high - 0.086, 1.187)):
		box(
			"Long roof beam",
			(x, (y_low + y_high) / 2, z),
			(0.068, y_high - y_low - 0.083, 0.068),
			timber,
			0.005,
		)
	for y in (y_low + 0.058, y_high - 0.057):
		box(
			"Cross roof beam",
			(roof_x, y, 1.045),
			(1.205, 0.064, 0.057),
			timber,
			0.004,
			0,
			-math.atan(0.34 / (x_high - x_low)),
		)
	wall("y", x_low + 0.05, y_low + 0.041, y_high - 0.044, stones)
	for y in (y_low + 0.055, y_high - 0.056):
		wall("x", y, x_low + 0.09, x_high - 0.045, stones)

	copper = material("Oxidized copper", (0.46, 0.19, 0.075), 0.24)
	copper.emit = 0.14
	grain(copper, 0.24, 0.072)
	rim = material("Copper seams", (0.25, 0.095, 0.032), 0.18)
	iron = material("Iron", (0.072, 0.059, 0.045), 0.28)
	vat_positions = ((-0.15, -0.75, 0.224, 0.71), (-0.21, -0.135, 0.145, 0.56))
	for x, y, r, h in vat_positions:
		lathe(
			"Copper vessel",
			(x, y, 0.11),
			[
				(r * 0.72, 0),
				(r * 0.94, 0.077),
				(r, 0.155),
				(r * 0.98, h * 0.75),
				(r * 0.89, h * 0.9),
				(r * 0.79, h * 0.94),
				(r * 0.73, h * 0.96),
			],
			copper,
		)
		for z, rad in (
			(0.13, r * 0.97),
			(0.11 + h * 0.87, r * 0.915),
			(0.11 + h * 0.961, r * 0.76),
		):
			lathe(
				"Copper rim",
				(x, y, z),
				[(rad * 0.96, -0.007), (rad, 0.003), (rad * 0.99, 0.014)],
				rim,
			)
		lathe("Iron firebox", (x, y, 0), [(r * 0.9, 0), (r * 0.93, 0.12)], iron)
	box("Brewing bench", (-0.34, -0.03, 0.14), (0.35, 0.68, 0.058), timber, 0.004)
	for x, y in ((0.065, -0.88), (0.075, -0.824), (0.039, -0.926)):
		box("Stoking wood", (x, y, 0.039), (0.22, 0.035, 0.038), timber, 0.007, -0.44)
	glow = material("Embers", (0.93, 0.22, 0.025), 0)
	glow.emit = 0.4
	for i in range(8):
		x = 0.067 + rng.uniform(-0.065, 0.044)
		y = -0.849 + rng.uniform(-0.058, 0.039)
		box("Ember", (x, y, 0.047), (0.026, 0.031, 0.019), glow, 0.005, rng.random())

	for spec in (
		(0.083, 0.252, 0, 0.323, 0.34, 0.19, False),
		(0.083, 0.252, 0.34, 0.30, 0.336, -0.12, False),
		(0.336, 0.30, 0, 0.21, 0.259, 0.26, False),
		(0.17, 0.61, 0, 0.247, 0.305, 0.21, False),
		(0.46, 0.71, 0, 0.22, 0.25, 0.49, False),
		(0.55, 0.744, 0, 0.213, 0.25, 0.33, True),
		(0.78, 0.87, 0, 0.217, 0.27, -0.11, False),
		(0.78, 0.87, 0.27, 0.198, 0.237, 0.27, False),
		(0.60, -0.63, 0, 0.197, 0.237, 0.45, False),
		(0.78, -0.52, 0, 0.234, 0.272, 0.62, False),
		(0.74, -0.87, 0, 0.185, 0.217, -0.30, False),
		(-0.52, 0.62, 0, 0.252, 0.34, 0.18, False),
		(-0.49, 0.34, 0, 0.21, 0.25, -0.27, False),
		(-0.39, -0.253, 0.175, 0.146, 0.178, 0.13, False),
	):
		barrel(original, "Brewery barrel", *spec)
	world = bpy.data.worlds.new("Brewery world")
	scene.world = world
	world.light_settings.use_ambient_occlusion = True
	world.light_settings.ao_factor = 0.28
	world.light_settings.ao_blend_type = "ADD"
	world.light_settings.distance = 0.34
	world.light_settings.samples = 12
	world.ambient_color = (0.25, 0.25, 0.25)
	for kind, location, energy in (
		("SUN", (-3, -4, 7), 0.36),
		("SUN", (-2.2, -4.8, 7.0), 0.18),
		("SUN", (-3.8, -3.2, 7.2), 0.18),
		("HEMI", (1, 2, 6), 0.44),
	):
		lamp = bpy.data.lamps.new(kind, kind)
		lamp.energy = energy
		if kind == "SUN":
			lamp.color = (1, 0.965, 0.89)
			lamp.shadow_method = "RAY_SHADOW"
		obj = bpy.data.objects.new(kind, lamp)
		scene.objects.link(obj)
		obj.location = location
		obj.rotation_euler = (-obj.location).to_track_quat("-Z", "Y").to_euler()
	data = bpy.data.cameras.new("Isometric camera")
	data.type = "ORTHO"
	data.ortho_scale = math.sqrt(8)
	data.shift_y = 0.25
	camera = bpy.data.objects.new("Isometric camera", data)
	scene.objects.link(camera)
	scene.camera = camera
	return camera


def steam_mask(scene, camera, frame, path):
	"""Project soft 3D puffs and stop each ray at the first piece of geometry."""
	if frame < 5:
		return
	size = 256
	age = (frame - 4) / 11
	puffs = []
	for i in range(5):
		phase = i * 1.14 + age * 3.2
		t = max(0, min(1, age * (1.14 - 0.113 * i) + 0.018 * i))
		center = Vector(
			(
				-0.14 - 0.24 * t + 0.052 * math.sin(phase),
				-0.74 + 0.14 * t + 0.049 * math.cos(phase),
				0.79 + 0.73 * t + 0.011 * i,
			)
		)
		radius = 0.045 + 0.082 * t + 0.005 * i
		strength = min(1, age * 3.1) * (0.185 - 0.010 * i) * (1 - 0.38 * t)
		puffs.append((center, radius, strength))
	corners = camera.data.view_frame(scene=scene)
	left, right = min(c.x for c in corners), max(c.x for c in corners)
	bottom, top = min(c.y for c in corners), max(c.y for c in corners)
	forward = (camera.matrix_world.to_quaternion() * Vector((0, 0, -1))).normalized()
	inverse = camera.matrix_world.inverted()
	projected = [(inverse * center, radius, strength) for center, radius, strength in puffs]
	data = bytearray(size * size)
	sqrt_two = math.sqrt(2)
	for y in range(size):
		py = top + (bottom - top) * (y + 0.5) / size
		for x in range(size):
			px = left + (right - left) * (x + 0.5) / size
			clouds = [
				(pos, r, s)
				for pos, r, s in projected
				if abs(pos.x - px) < 3 * r and abs(pos.y - py) < 3 * r
			]
			if not clouds:
				continue
			origin = camera.matrix_world * Vector((px, py, 0))
			hit, location, _, _, _, _ = scene.ray_cast(origin, forward)
			distance = (location - origin).dot(forward) if hit else 100
			alpha = 0
			for pos, radius, strength in clouds:
				distance_xy = ((pos.x - px) ** 2 + (pos.y - py) ** 2) / radius**2
				if distance_xy >= 9:
					continue
				visible = 0.5 * (1 + math.erf((distance + pos.z) / (radius * sqrt_two)))
				alpha += strength * math.exp(-0.5 * distance_xy) * visible
			curls = (
				0.83
				+ 0.11 * math.sin(48 * px + 32 * py + age * 7)
				+ 0.06 * math.cos(78 * px - 53 * py)
			)
			data[y * size + x] = round(255 * min(0.75, alpha * curls))
	path.write_bytes(b"P5\n256 256\n255\n" + data)


def main():
	scene = bpy.context.scene
	camera = create_brewery()
	scene.render.engine = "BLENDER_RENDER"
	scene.render.resolution_x = scene.render.resolution_y = 256
	scene.render.resolution_percentage = 100
	scene.render.image_settings.file_format = "PNG"
	scene.render.image_settings.color_mode = "RGBA"
	scene.render.alpha_mode = "TRANSPARENT"
	scene.render.use_file_extension = True
	scene.render.use_antialiasing = True
	scene.render.antialiasing_samples = "11"
	scene.render.use_compositing = False
	scene.render.use_stamp = False
	scene.view_settings.exposure = -0.34
	out = ASSETS / "native"
	out.mkdir(exist_ok=True)
	for index, heading in enumerate(HEADINGS):
		azimuth = math.radians(-45 - index * 90)
		camera.location = (math.cos(azimuth) * 8, math.sin(azimuth) * 8, 8 / math.sqrt(3))
		camera.rotation_euler = (-camera.location).to_track_quat("-Z", "Y").to_euler()
		scene.update()
		scene.render.filepath = str(out / "{:d}-000.png".format(heading))
		bpy.ops.render.render(write_still=True)
		for frame in range(5, 16):
			steam_mask(scene, camera, frame, out / "{}-{:03}-steam.pgm".format(heading, frame))


if __name__ == "__main__":
	main()
