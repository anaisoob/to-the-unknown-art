# SPDX-License-Identifier: GPL-2.0-or-later
"""Reconstruct Janexx's pastry shop and render four native isometric views."""

import math
import random
from pathlib import Path

import bpy
from mathutils import Vector

ASSETS = Path(__file__).resolve().parents[1] / "external/uh-gfx/pastry-shop"
HEADINGS = (45, 135, 225, 315)
X0, X1 = -0.87, 0.43
Y0, Y1 = -0.72, 0.76
EAVE, RIDGE = 0.97, 1.59
CHIMNEY = (-0.24, 0.81, 1.69)


def material(name, color, size=0, contrast=0.22):
	mat = bpy.data.materials.new(name)
	mat.diffuse_color = color
	mat.diffuse_intensity = 0.83
	mat.specular_intensity = 0.06
	mat.ambient = 0.83
	if size:
		texture = bpy.data.textures.new(name + " grain", type="CLOUDS")
		texture.noise_scale = size
		texture.noise_depth = 2
		slot = mat.texture_slots.add()
		slot.texture = texture
		slot.texture_coords = "GLOBAL"
		slot.color = tuple(0.38 * channel for channel in color)
		slot.diffuse_color_factor = contrast
		slot.use_map_normal = True
		slot.normal_factor = 0.24
	return mat


def mesh(name, verts, faces, materials):
	data = bpy.data.meshes.new(name)
	data.from_pydata(verts, [], faces)
	data.update()
	obj = bpy.data.objects.new(name, data)
	bpy.context.scene.objects.link(obj)
	for mat in materials:
		data.materials.append(mat)
	return obj


def box(name, p, size, material, bevel=0.006, angle=0):
	bpy.ops.mesh.primitive_cube_add(location=p)
	obj = bpy.context.object
	obj.name = name
	obj.dimensions = size
	bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
	obj.rotation_euler.z = angle
	obj.data.materials.append(material)
	if bevel:
		rounding = obj.modifiers.new("Worn edges", "BEVEL")
		rounding.width = bevel
		rounding.segments = 2
	return obj


def beam(name, start, end, width, material):
	a, b = Vector(start), Vector(end)
	obj = box(name, (a + b) / 2, (width, width, (b - a).length), material, 0.004)
	obj.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()


def roof(tiles, timber):
	ridge_x = (X0 + X1) / 2
	span = (X1 - X0) / 2 + 0.066
	y0, y1 = Y0 - 0.059, Y1 + 0.057
	rng = random.Random(1351)
	vertices, faces, colors = [], [], []
	for side in (-1, 1):
		for row in range(13):
			shoulder = span * row / 13
			far_edge = span * (row + 1.22) / 13
			for col in range(27):
				start = y0 + (y1 - y0) * (col + 0.045 + 0.13 * (row % 2)) / 27
				stop = min(y1, start + 0.97 * (y1 - y0) / 27)
				bend = rng.uniform(-0.003, 0.003)
				first = len(vertices)
				for distance, lap in ((shoulder, 0.006), (far_edge, 0.024)):
					for step in range(5):
						u = step / 4
						bump = math.sin(math.pi * u) * 0.016 + bend + lap
						vertices.append(
							(
								ridge_x + side * distance,
								start + u * (stop - start),
								RIDGE - (RIDGE - EAVE) * distance / span + bump,
							)
						)
				color = rng.randrange(len(tiles))
				for i in range(4):
					face = (first + i, first + 5 + i, first + 6 + i, first + 1 + i)
					faces.append(face if side > 0 else tuple(reversed(face)))
					colors.append(color)
	surface = mesh("Overlapping curved terracotta tiles", vertices, faces, tiles)
	for face, color in zip(surface.data.polygons, colors):
		face.material_index = color
		face.use_smooth = True

	# Individual half-round ridge tiles retain the scale of the field tiles.
	for index in range(23):
		y = y0 + (index + 0.5) * (y1 - y0) / 23
		bpy.ops.mesh.primitive_uv_sphere_add(
			segments=12, ring_count=6, location=(ridge_x, y, RIDGE + 0.016)
		)
		cap = bpy.context.object
		cap.name = "Ridge tile"
		cap.scale = (0.028, 0.039, 0.026)
		cap.data.materials.append(tiles[index % len(tiles)])
	for y in (y0, y1):
		for x in (ridge_x - span, ridge_x + span):
			beam(
				"Gable bargeboard", (x, y, EAVE - 0.014), (ridge_x, y, RIDGE - 0.023), 0.044, timber
			)
	for x in (ridge_x - span, ridge_x + span):
		beam("Eaves", (x, y0, EAVE - 0.009), (x, y1, EAVE - 0.009), 0.04, timber)


def body(cream, timber, stone, window):
	ridge_x = (X0 + X1) / 2
	verts = [(x, y, z) for z in (0.035, EAVE) for y in (Y0, Y1) for x in (X0, X1)]
	verts += [(ridge_x, Y0, RIDGE), (ridge_x, Y1, RIDGE)]
	mesh(
		"Plaster and gables",
		verts,
		[
			(0, 2, 3, 1),
			(0, 1, 5, 8, 4),
			(3, 2, 6, 9, 7),
			(0, 4, 6, 2),
			(1, 3, 7, 5),
			(4, 8, 9, 6),
			(8, 5, 7, 9),
		],
		[cream],
	)
	for x in (X0, X1):
		for y in (Y0, Y1):
			box("Corner timber", (x, y, EAVE / 2), (0.07, 0.075, EAVE + 0.025), timber)
		box(
			"Eave timber", (x, (Y0 + Y1) / 2, EAVE - 0.028), (0.058, Y1 - Y0 + 0.052, 0.075), timber
		)
	for y in (Y0, Y1):
		box("Gable tie", ((X0 + X1) / 2, y, EAVE - 0.028), (X1 - X0 + 0.068, 0.059, 0.076), timber)
	box(
		"Foundation",
		((X0 + X1) / 2, (Y0 + Y1) / 2, 0.039),
		(X1 - X0 + 0.017, Y1 - Y0 + 0.018, 0.078),
		stone,
		0.013,
	)

	for y in (-0.37, 0.30):
		z = 0.61
		box("Side window", (X0 - 0.014, y, z), (0.043, 0.28, 0.287), timber)
		box("Glass opening", (X0 - 0.04, y, z), (0.024, 0.173, 0.223), window)
		for side in (-1, 1):
			box(
				"Open shutter",
				(X0 - 0.046, y + 0.155 * side, z),
				(0.026, 0.092, 0.259),
				timber,
				0.004,
				0.08 * side,
			)
		box("Window sill", (X0 - 0.042, y, z - 0.147), (0.14, 0.32, 0.034), timber)
		box("Window mullion", (X0 - 0.058, y, z), (0.017, 0.018, 0.221), timber, 0.002)

	door_x = -0.59
	box("Door frame", (door_x, Y0 - 0.015, 0.391), (0.272, 0.042, 0.723), timber)
	box("Glazed door", (door_x, Y0 - 0.043, 0.389), (0.193, 0.028, 0.647), window)
	for x in (door_x - 0.061, door_x + 0.061):
		box("Door stile", (x, Y0 - 0.064, 0.39), (0.024, 0.031, 0.647), timber)
	for z in (0.13, 0.36, 0.56, 0.705):
		box("Door rail", (door_x, Y0 - 0.066, z), (0.203, 0.032, 0.035), timber, 0.003)
	for i in range(3):
		box(
			"Stone step",
			(door_x, Y0 - 0.075 - i * 0.049, 0.095 - i * 0.026),
			(0.40 + i * 0.016, 0.23 - i * 0.02, 0.077 - i * 0.015),
			stone,
			0.012,
		)
	for x in (door_x - 0.176, door_x + 0.176):
		for y, z in ((Y0 - 0.09, 0.21), (Y0 - 0.26, 0.14)):
			beam("Porch railing post", (x, y, 0.04), (x, y, z), 0.023, timber)
		beam("Porch handrail", (x, Y0 - 0.075, 0.225), (x, Y0 - 0.27, 0.146), 0.025, timber)

	box("Shop display frame", (0.002, Y0 - 0.014, 0.549), (0.532, 0.051, 0.451), timber)
	box("Recessed display", (0.002, Y0 - 0.043, 0.549), (0.451, 0.027, 0.369), window)
	box("Display ledge", (0.002, Y0 - 0.077, 0.365), (0.531, 0.177, 0.042), timber)
	box("Display mullion", (0.130, Y0 - 0.066, 0.553), (0.025, 0.027, 0.366), timber)


def store(timber, cream, red, linen, food):
	edge = X1 + 0.376
	high, low = 0.872, 0.638
	start, end = -0.674, 0.651
	vertices, faces = [], []
	for row in range(9):
		t = row / 8
		for col in range(17):
			u = col / 16
			scallop = 0.015 * math.cos(16 * math.pi * u) * t**8
			sag = -0.033 * math.sin(math.pi * t)
			vertices.append(
				(
					X1 + 0.023 + t * (edge - X1 - 0.023),
					start + (end - start) * u,
					high + (low - high) * t + sag + scallop,
				)
			)
	for row in range(8):
		for col in range(16):
			i = row * 17 + col
			faces.append((i, i + 17, i + 18, i + 1))
	canvas = mesh("Striped canvas canopy", vertices, faces, [linen, red])
	for poly in canvas.data.polygons:
		poly.material_index = poly.index % 2
		poly.use_smooth = True
	solidify = canvas.modifiers.new("Canvas thickness", "SOLIDIFY")
	solidify.thickness = 0.004
	for y in (start, end):
		beam("Canopy brace", (X1 + 0.025, y, 0.866), (edge + 0.009, y, 0.632), 0.026, timber)
		beam("Canopy support", (X1 + 0.017, y, 0.49), (edge + 0.009, y, 0.632), 0.022, timber)
	beam("Canopy rail", (edge, start, 0.633), (edge, end, 0.633), 0.024, timber)
	box("Serving recess", (X1 + 0.014, -0.02, 0.512), (0.043, 1.08, 0.369), timber)
	for y in (-0.345, 0.287):
		box("Counter top", (X1 + 0.207, y, 0.329), (0.375, 0.53, 0.051), timber, 0.008)
		for x in (X1 + 0.089, X1 + 0.330):
			for d in (-0.215, 0.215):
				box("Counter leg", (x, y + d, 0.164), (0.037, 0.045, 0.295), timber)
	rng = random.Random(102)
	for idx in range(16):
		x = X1 + 0.09 + 0.069 * (idx % 4)
		y = -0.523 + 0.11 * (idx // 4)
		bpy.ops.mesh.primitive_uv_sphere_add(
			segments=10, ring_count=6, location=(x, y, 0.377 + rng.uniform(-0.008, 0.009))
		)
		bite = bpy.context.object
		bite.name = "Pastry"
		bite.scale = (0.039, 0.039, 0.028)
		bite.data.materials.append(food[idx % 2])
	for r, h, m in ((0.110, 0.355, cream), (0.081, 0.385, food[2]), (0.066, 0.415, cream)):
		bpy.ops.mesh.primitive_cylinder_add(
			vertices=24, radius=r, depth=0.027, location=(X1 + 0.209, 0.288, h)
		)
		obj = bpy.context.object
		obj.name = "Tiered cake and platter"
		obj.data.materials.append(m)
	bpy.ops.mesh.primitive_uv_sphere_add(
		segments=10, ring_count=6, location=(X1 + 0.209, 0.288, 0.448)
	)
	bpy.context.object.scale = (0.018, 0.018, 0.021)
	bpy.context.object.data.materials.append(red)


def chimney(stone, cap, hollow):
	x, y, z = CHIMNEY
	for name, bottom, top, y_offset, width, depth in (
		("Chimney base", 0, 0.27, 0, 0.33, 0.23),
		("Chimney stack", 0.20, 0.95, 0, 0.255, 0.219),
		("Upper flue", 0.77, 1.56, -0.031, 0.192, 0.192),
	):
		box(name, (x, y + y_offset, (top + bottom) / 2), (width, depth, top - bottom), stone, 0.029)
	box("Chimney cap base", (x, y - 0.031, z - 0.112), (0.221, 0.206, 0.055), cap, 0.015)
	box("Flue recess", (x, y - 0.031, z - 0.070), (0.165, 0.154, 0.034), hollow, 0.004)
	for side in (-1, 1):
		box("Cap rim", (x + side * 0.084, y - 0.031, z - 0.061), (0.035, 0.203, 0.065), cap, 0.010)
		box("Cap rim", (x, y - 0.031 + side * 0.085, z - 0.061), (0.165, 0.032, 0.065), cap, 0.009)


def setup_render(scene):
	scene.render.engine = "BLENDER_RENDER"
	scene.render.resolution_x = scene.render.resolution_y = 256
	scene.render.resolution_percentage = 100
	scene.render.image_settings.file_format = "PNG"
	scene.render.image_settings.color_mode = "RGBA"
	scene.render.alpha_mode = "TRANSPARENT"
	scene.render.use_antialiasing = True
	scene.render.antialiasing_samples = "16"
	scene.render.use_compositing = False
	scene.view_settings.exposure = -0.14

	world = bpy.data.worlds.new("Pastry shop world")
	scene.world = world
	world.light_settings.use_ambient_occlusion = True
	world.light_settings.ao_blend_type = "ADD"
	world.light_settings.ao_factor = 0.12
	world.light_settings.distance = 0.40
	world.light_settings.samples = 12
	world.ambient_color = (0, 0, 0)
	for kind, coords, energy in (
		("SUN", (1, -4, 7), 0.50),
		("SUN", (2, -3, 7), 0.20),
		("HEMI", (-1, 3, 6), 0.49),
	):
		lamp = bpy.data.lamps.new(kind, kind)
		lamp.energy = energy
		if kind == "SUN":
			lamp.color = (1, 0.965, 0.89)
			lamp.shadow_method = "RAY_SHADOW"
		obj = bpy.data.objects.new(kind, lamp)
		scene.objects.link(obj)
		obj.location = coords
		obj.rotation_euler = (-obj.location).to_track_quat("-Z", "Y").to_euler()
	data = bpy.data.cameras.new("Isometric camera")
	data.type = "ORTHO"
	data.ortho_scale = math.sqrt(8)
	data.shift_y = 0.25
	camera = bpy.data.objects.new("Isometric camera", data)
	scene.objects.link(camera)
	scene.camera = camera
	return camera


def main():
	scene = bpy.context.scene
	for obj in list(scene.objects):
		scene.objects.unlink(obj)
	plaster = material("Warm lime plaster", (0.85, 0.76, 0.53), 0.065, 0.14)
	plaster.emit = 0.13
	timber = material("Stained oak", (0.20, 0.082, 0.030), 0.039, 0.24)
	stone = material("Chimney sandstone", (0.65, 0.55, 0.42), 0.052, 0.24)
	stone.emit = 0.07
	cap = material("Dressed cap stones", (0.77, 0.69, 0.53), 0.035, 0.25)
	steps = material("Grey sandstone steps", (0.32, 0.306, 0.267), 0.081, 0.32)
	window = material("Muted glass shadow", (0.16, 0.135, 0.083), 0.035, 0.17)
	tiles = [
		material("Baked clay tile", (red, red * 0.246, red * 0.100), 0.044, 0.11)
		for red in (0.53, 0.55, 0.60, 0.64, 0.57, 0.54, 0.65, 0.60, 0.62, 0.57)
	]
	for tile in tiles:
		tile.texture_slots[0].normal_factor = 0.10
	linen = material("Warm linen awning", (0.81, 0.758, 0.633), 0.035, 0.17)
	red = material("Red stripe", (0.55, 0.088, 0.045), 0.035, 0.13)
	food = (
		material("Golden buns", (0.68, 0.365, 0.105)),
		material("Dark pastries", (0.40, 0.171, 0.067)),
		material("Berry icing", (0.44, 0.203, 0.345)),
	)
	roof(tiles, timber)
	body(plaster, timber, steps, window)
	store(timber, cap, red, linen, food)
	chimney(stone, cap, window)
	camera = setup_render(scene)
	out = ASSETS / "native"
	out.mkdir(exist_ok=True)
	for index, angle in enumerate(HEADINGS):
		a = math.radians(-45 - index * 90)
		camera.location = (math.cos(a) * 8, math.sin(a) * 8, 8 / math.sqrt(3))
		camera.rotation_euler = (-camera.location).to_track_quat("-Z", "Y").to_euler()
		scene.update()
		scene.render.filepath = str(out / "{}.png".format(angle))
		bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
	main()
