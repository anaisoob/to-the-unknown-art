# SPDX-License-Identifier: GPL-2.0-or-later
"""Render the as_stonehouse1 and as_stonehouse4 Citizens residences."""

import random
from math import cos, radians, sin, sqrt
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1] / "external/uh-gfx/citizen-house1-review"
HEADINGS = (45, 135, 225, 315)
# Outward normal and facade horizontal axes for the four walls.
WALLS = ((1, 0), (0, -1), (-1, 0), (0, 1))


def material(name, color, grain=0):
	mat = bpy.data.materials.new(name)
	mat.use_nodes = True
	shader = mat.node_tree.nodes["Principled BSDF"]
	shader.inputs["Base Color"].default_value = (*color, 1)
	shader.inputs["Roughness"].default_value = 0.78
	if grain:
		nodes = mat.node_tree.nodes
		link = mat.node_tree.links.new
		noise = nodes.new("ShaderNodeTexNoise")
		noise.inputs["Scale"].default_value = grain
		noise.inputs["Roughness"].default_value = 0.72
		coords = nodes.new("ShaderNodeTexCoord")
		link(coords.outputs["Object"], noise.inputs["Vector"])
		bump = nodes.new("ShaderNodeBump")
		bump.inputs["Strength"].default_value = 0.27
		bump.inputs["Distance"].default_value = 0.017
		link(noise.outputs["Fac"], bump.inputs["Height"])
		link(bump.outputs["Normal"], shader.inputs["Normal"])
	return mat


class Mesh:
	def __init__(self):
		self.vertices = []
		self.faces = []

	def face(self, points, shade):
		first = len(self.vertices)
		self.vertices.extend(points)
		self.faces.append((tuple(range(first, len(self.vertices))), shade))

	def box(self, lo, hi, shade, project=lambda x, y, z: (x, y, z)):
		start = len(self.vertices)
		self.vertices.extend(
			project(x, y, z)
			for z in (lo[2], hi[2])
			for x, y in ((lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1]))
		)
		for sides in (
			(3, 2, 1, 0),
			(4, 5, 6, 7),
			(0, 1, 5, 4),
			(1, 2, 6, 5),
			(2, 3, 7, 6),
			(3, 0, 4, 7),
		):
			self.faces.append((tuple(start + i for i in sides), shade))

	def stone(self, left, right, bottom, top, depth, shade, project, rng):
		rise = min((top - bottom) / 3, (right - left) / 4)
		cuts = [rise * rng.uniform(0.28, 1.05) for _ in range(8)]
		rim = (
			(left + cuts[0], bottom),
			(right - cuts[1], bottom),
			(right, bottom + cuts[2]),
			(right, top - cuts[3]),
			(right - cuts[4], top),
			(left + cuts[5], top),
			(left, top - cuts[6]),
			(left, bottom + cuts[7]),
		)
		for index in range(len(rim)):
			u, v = rim[index]
			x, z = rim[(index + 1) % len(rim)]
			self.face(
				(
					project(u, -0.025, v),
					project(x, -0.025, z),
					project(x, depth, z),
					project(u, depth, v),
				),
				shade,
			)
		self.face(tuple(project(u, depth, v) for u, v in reversed(rim)), shade)

	def create(self, name, materials, bevel=0):
		data = bpy.data.meshes.new(name)
		data.from_pydata(self.vertices, [], [face for face, _ in self.faces])
		data.update()
		for mat in materials:
			data.materials.append(mat)
		for polygon, (_, shade) in zip(data.polygons, self.faces):
			polygon.material_index = shade
		obj = bpy.data.objects.new(name, data)
		bpy.context.scene.collection.objects.link(obj)
		if bevel:
			modifier = obj.modifiers.new("Rounded stone edges", "BEVEL")
			modifier.width = bevel
			modifier.segments = 2
		return obj


def facade_project(side, offset):
	nx, ny = WALLS[side]

	def project(h, depth, z):
		return nx * (offset + depth) + ny * h, ny * (offset + depth) - nx * h, z

	return project


def masonry(mesh, project, length, eave, openings, rng, shade_count, gable=0):
	row_height = 0.079
	for row in range(int((eave + gable) / row_height) + 1):
		bottom = row * row_height + 0.003
		top = bottom + row_height - 0.007
		if bottom >= eave and not gable:
			break
		half = length / 2
		if top > eave and gable:
			half *= max(0, 1 - (top - eave) / gable)
		if half < 0.02:
			continue
		top = min(top, eave + gable)
		left = -half
		for width in ([0.086] if row % 2 else []) + [rng.uniform(0.118, 0.225) for _ in range(18)]:
			right = min(half, left + width)
			intervals = [(left + 0.004, right - 0.004)]
			for center, opening_width, low, high, _ in openings:
				if max(bottom, low) >= min(top, high):
					continue
				start = center - opening_width / 2
				end = center + opening_width / 2
				intervals = [
					part
					for a, b in intervals
					for part in ((a, min(b, start)), (max(a, end), b))
					if part[1] - part[0] > 0.013
				]
			for a, b in intervals:
				depth = rng.uniform(0.013, 0.032)
				mesh.stone(a, b, bottom, top, depth, rng.randrange(shade_count), project, rng)
			left = right
			if left >= half:
				break


def trim_opening(trim, glass, timber, project, opening):
	h, width, lo, hi, door = opening
	x0, x1 = h - width / 2, h + width / 2
	border = 0.036 if door else 0.025
	glass.box((x0, -0.02, lo), (x1, 0.003, hi), 0, project)
	for x in (x0, x1):
		trim.box((x - border, -0.012, lo), (x + 0.005, 0.045, hi), 0, project)
	trim.box((x0 - border, -0.018, hi - 0.008), (x1 + border, 0.054, hi + 0.042), 1, project)
	if door:
		timber.box((x0 + 0.028, 0.004, lo + 0.014), (x1 - 0.028, 0.015, hi - 0.038), 0, project)
		for z in (lo + 0.085, hi - 0.14):
			timber.box((x0 + 0.032, 0.016, z), (x1 - 0.032, 0.027, z + 0.022), 1, project)
		for i in range(3):
			size = 0.091 * (i + 1)
			trim.box(
				(x0 - 0.055, 0.0, i * 0.003), (x1 + 0.055, size, 0.072 - i * 0.022), 0, project
			)
	else:
		trim.box((x0 - 0.043, -0.011, lo - 0.032), (x1 + 0.043, 0.070, lo + 0.008), 0, project)
		timber.box((h - 0.010, 0.007, lo + 0.013), (h + 0.010, 0.020, hi - 0.009), 1, project)
		mid = (lo + hi) / 2
		timber.box((x0 + 0.013, 0.007, mid - 0.009), (x1 - 0.013, 0.020, mid + 0.009), 1, project)


def slate_roof(ax, ay, eave, rise, hip, materials, rng, shift=(0, 0, 0)):
	sx, sy, sz = shift

	def surface(u, v, side, end):
		if end:
			return sx + (2 * v - 1) * ax * (1 - u), sy + side * (ay - hip * u), sz + eave + rise * u
		extent = ay - hip * u
		return sx + side * ax * (1 - u), sy + (2 * v - 1) * extent, sz + eave + rise * u

	roof = Mesh()
	for end in (False, True) if hip else (False,):
		for side in (-1, 1):
			roof.face(
				tuple(surface(u, v, side, end) for u, v in ((0, 0), (0, 1), (1, 1), (1, 0))), 0
			)
			rows = 12 if not end else 10
			for row in range(rows):
				start, stop = row / rows, min(0.999, (row + 1.17) / rows)
				columns = max(3, round(2 * (ax * (1 - start) if end else ay - hip * start) / 0.084))
				edges = [0] + [(i + 0.43 * (row % 2)) / columns for i in range(1, columns)] + [1]
				for left, right in zip(edges, edges[1:]):
					relief = rng.uniform(0.006, 0.012)
					corners = []
					for u, v in (
						(start, left + 0.004),
						(start, right - 0.004),
						(stop, right - 0.004),
						(stop, left + 0.004),
					):
						x, y, z = surface(u, v, side, end)
						corners.append((x, y, z + relief + (0.008 if u == start else 0)))
					roof.face(corners, rng.randrange(1, len(materials)))
	for i in range(14):
		half = ay - hip
		y = sy - half + i * (2 * half / 14)
		roof.box(
			(sx - 0.031, y, sz + eave + rise),
			(sx + 0.031, y + 2 * half / 14 - 0.002, sz + eave + rise + 0.026),
			3,
		)
	roof.create("Overlapping grey slate courses", materials)


def add_ivy(scene):
	"""Lay small ivy leaves over the cottage's south-facing stone gable."""
	rng = random.Random(901)
	bpy.context.view_layer.update()
	depsgraph = bpy.context.evaluated_depsgraph_get()
	direction = Vector((0, 1, 0))
	vertices, faces, shades = [], [], []
	outline = (
		(0, -0.75),
		(-0.52, -0.61),
		(-0.80, -0.28),
		(-0.59, 0.14),
		(-0.50, 0.38),
		(0, 0.95),
		(0.50, 0.38),
		(0.59, 0.14),
		(0.80, -0.28),
		(0.52, -0.61),
	)
	for center, height, spread, count in ((-0.37, 0.88, 0.16, 280), (-0.03, 0.59, 0.15, 170)):
		for _ in range(count):
			z = rng.uniform(0.035, height)
			x = center + 0.08 * sin(15 * z) + rng.gauss(0, spread * (1 - 0.45 * z / height))
			found, hit, normal, *_ = scene.ray_cast(
				depsgraph, Vector((x, -2, z)), direction, distance=1.95
			)
			if not found or normal.y > -0.45:
				continue
			y = hit.y - rng.uniform(0.014, 0.042)
			angle = rng.uniform(-3.14, 3.14)
			size = rng.uniform(0.015, 0.038)
			start = len(vertices)
			vertices.extend(
				(
					x + size * (u * cos(angle) - v * sin(angle)),
					y - 0.008 * (1 - abs(v)),
					z + size * (u * sin(angle) + v * cos(angle)),
				)
				for u, v in outline
			)
			faces.append(tuple(range(start, start + len(outline))))
			shades.append(rng.choices(range(5), (1, 4, 5, 3, 1))[0])

	mesh = bpy.data.meshes.new("Climbing ivy leaves")
	mesh.from_pydata(vertices, [], faces)
	mesh.update()
	for shade, color in enumerate(
		(
			(0.048, 0.090, 0.025),
			(0.069, 0.129, 0.034),
			(0.086, 0.171, 0.045),
			(0.122, 0.222, 0.060),
			(0.183, 0.265, 0.095),
		)
	):
		material = bpy.data.materials.new(f"Ivy foliage {shade}")
		material.use_nodes = True
		shader = material.node_tree.nodes["Principled BSDF"]
		shader.inputs["Base Color"].default_value = (*color, 1)
		shader.inputs["Roughness"].default_value = 0.72
		mesh.materials.append(material)
	for polygon, shade in zip(mesh.polygons, shades):
		polygon.material_index = shade
	ivy = bpy.data.objects.new("Climbing ivy", mesh)
	scene.collection.objects.link(ivy)


def place_house_ivy(variant):

	# The roof and masonry have been created before projecting leaves onto the gable.
	add_ivy(bpy.context.scene)
	if variant == "E":
		ivy = bpy.data.objects["Climbing ivy"]
		ivy.scale.x = 0.78


def plant_border(x, y, rng):
	foliage = [
		material("Mossy ground foliage", (0.071, 0.115, 0.034)),
		material("Olive ground foliage", (0.117, 0.185, 0.052)),
		material("Pale field flowers", (0.610, 0.480, 0.154)),
	]
	plants = Mesh()
	for wall_y in (-y, y):
		for _ in range(175):
			side = 1 if wall_y > 0 else -1
			px = rng.uniform(-x - 0.035, x + 0.035)
			py = wall_y + side * rng.uniform(0.018, 0.095)
			height = rng.uniform(0.014, 0.069)
			spread = rng.uniform(0.008, 0.016)
			dx = rng.uniform(-0.020, 0.020)
			plants.face(
				(
					(px - spread, py, 0.007),
					(px + spread, py, 0.003),
					(px + dx, py + side * 0.017, height),
				),
				rng.randrange(2),
			)
			if rng.random() < 0.045:
				top = height + 0.014
				plants.face(
					(
						(px + dx - 0.012, py, height),
						(px + dx, py + 0.01, top),
						(px + dx + 0.012, py, height),
						(px + dx, py - 0.01, top),
					),
					2,
				)
	plants.create("Small plants at the base of the walls", foliage)


def house(choice):
	rng = random.Random(1381 if choice == "D" else 1408)
	hip = 0.35 if choice == "D" else 0
	x, y = (0.72, 0.68) if hip else (0.68, 0.73)
	eave = 1.13 if hip else 1.17
	rise = 0.49 if hip else 0.54
	stones = [
		material(f"Weathered masonry {i}", color, 82)
		for i, color in enumerate(
			(
				(0.250, 0.226, 0.188),
				(0.298, 0.274, 0.233),
				(0.322, 0.286, 0.225),
				(0.207, 0.212, 0.194),
				(0.348, 0.313, 0.247),
				(0.266, 0.237, 0.196),
				(0.257, 0.251, 0.234),
			)
		)
	]
	trim_materials = [
		material("Dressed sandy limestone", (0.445, 0.404, 0.325), 65),
		material("Dressed lintels", (0.490, 0.448, 0.360), 65),
	]
	slate_materials = [
		material(f"Slate shade {i}", color, 100)
		for i, color in enumerate(
			(
				(0.145, 0.156, 0.158),
				(0.206, 0.224, 0.226),
				(0.235, 0.253, 0.259),
				(0.268, 0.282, 0.281),
				(0.197, 0.214, 0.216),
				(0.219, 0.236, 0.241),
				(0.248, 0.263, 0.276),
			)
		)
	]
	timber_materials = [
		material("Weathered oak door", (0.139, 0.078, 0.041), 70),
		material("Dark stained framing", (0.095, 0.070, 0.045), 80),
	]
	panes = [material("Dark glazed recess", (0.039, 0.049, 0.053))]
	core_material = [material("Mortar and lintel recesses", (0.200, 0.183, 0.157), 56)]
	wall, trim, glass, timber, core = Mesh(), Mesh(), Mesh(), Mesh(), Mesh()
	core.box((-x + 0.035, -y + 0.035, 0), (x - 0.035, y - 0.035, eave - 0.006), 0)
	if not hip:
		for yy in (-y + 0.012, y - 0.012):
			core.face(
				(
					(-x + 0.014, yy, eave - 0.012),
					(x - 0.014, yy, eave - 0.012),
					(0, yy, eave + rise + 0.015),
				),
				0,
			)
	entry = -0.23 if hip else 0.34
	front = [(entry, 0.245, 0.023, 0.47, True), (0.29 if hip else -0.26, 0.204, 0.19, 0.40, False)]
	front += [
		(-0.42, 0.192, 0.70, 0.94, False),
		(0.05, 0.215, 0.65, 0.95, False),
		(0.47, 0.173, 0.72, 0.93, False),
	]
	side = [(0.23, 0.155, 0.74, 0.96, False), (0.27, 0.158, 0.22, 0.41, False)]
	rear = [
		(-0.32, 0.19, 0.72, 0.95, False),
		(0.24, 0.21, 0.69, 0.95, False),
		(0.24, 0.18, 0.18, 0.39, False),
	]
	north = [
		(-0.27, 0.176, 0.72, 0.96, False),
		(0.24, 0.176, 0.67, 0.91, False),
		(-0.27, 0.17, 0.22, 0.43, False),
	]
	for i, (offset, length, openings) in enumerate(
		((x, 2 * y, front), (y, 2 * x, side), (x, 2 * y, rear), (y, 2 * x, north))
	):
		project = facade_project(i, offset)
		gable = (rise - 0.056) if i % 2 and not hip else 0
		masonry(wall, project, length, eave, openings, rng, len(stones), gable)
		for opening in openings:
			trim_opening(trim, glass, timber, project, opening)
		trim.box(
			(-length / 2 - 0.022, -0.03, eave - 0.046),
			(length / 2 + 0.022, 0.053, eave + 0.014),
			0,
			project,
		)
		if hip:
			trim.box((-length / 2, -0.012, 0.54), (length / 2, 0.035, 0.568), 0, project)
	core.create("Mortared wall core", core_material)
	wall.create("Individual masonry courses", stones, 0.008)

	if not hip:
		# A small projecting stone porch marks the corner entrance.
		timber.box((x - 0.013, -0.61, 0.075), (x + 0.235, -0.57, 0.54), 0)
		timber.box((x - 0.013, -0.11, 0.075), (x + 0.235, -0.07, 0.54), 0)
		for py in (-0.60, -0.08):
			trim.box((x + 0.198, py - 0.025, 0.04), (x + 0.245, py + 0.025, 0.575), 0)
		slate_roof(0.286, 0.305, 0.54, 0.205, 0, slate_materials, rng, (x + 0.065, -0.34, 0))

	chimney_y = 0.39 if hip else -0.38
	trim.box((-0.31, chimney_y - 0.105, 1.30), (-0.13, chimney_y + 0.105, 1.785), 0)
	trim.box((-0.337, chimney_y - 0.130, 1.77), (-0.106, chimney_y + 0.130, 1.813), 1)
	for edge in (-1, 1):
		cx = -0.224 + edge * 0.078
		trim.box((cx - 0.023, chimney_y - 0.105, 1.811), (cx + 0.023, chimney_y + 0.105, 1.842), 0)
		cy = chimney_y + edge * 0.085
		trim.box((-0.277, cy - 0.021, 1.811), (-0.169, cy + 0.021, 1.842), 0)
	glass.box((-0.278, chimney_y - 0.065, 1.808), (-0.167, chimney_y + 0.065, 1.813), 0)
	glass.create("Glazing and shaded flue", panes)
	trim.create("Recessed lintels and stone trim", trim_materials, 0.008)
	timber.create("Door and wooden fittings", timber_materials, 0.003)
	slate_roof(x + 0.066, y + 0.061, eave + 0.027, rise, hip, slate_materials, rng)
	place_house_ivy(choice)
	plant_border(x, y, rng)


def lighting(scene):
	scene.world = bpy.data.worlds.new("Sky")
	scene.world.use_nodes = True
	background = scene.world.node_tree.nodes["Background"]
	background.inputs["Color"].default_value = (0.50, 0.60, 0.75, 1)
	background.inputs["Strength"].default_value = 0.44
	data = bpy.data.lights.new("Sun", "SUN")
	data.energy = 2.6
	data.angle = radians(16)
	data.color = (1, 0.92, 0.80)
	sun = bpy.data.objects.new("Sun", data)
	scene.collection.objects.link(sun)
	sun.rotation_euler = Vector((-2, 4, -7)).to_track_quat("-Z", "Y").to_euler()


def render(choice):
	bpy.ops.object.select_all(action="SELECT")
	bpy.ops.object.delete(use_global=False)
	scene = bpy.context.scene
	house(choice)

	lighting(scene)
	scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.58
	scene.render.engine = "CYCLES"
	scene.cycles.samples = 32
	scene.cycles.use_denoising = True
	scene.render.resolution_x = scene.render.resolution_y = 256
	scene.render.resolution_percentage = 100
	scene.render.image_settings.color_mode = "RGBA"
	scene.render.film_transparent = True
	scene.view_settings.view_transform = "AgX"
	scene.view_settings.look = "AgX - Medium High Contrast"
	data = bpy.data.cameras.new("Isometric")
	data.type = "ORTHO"
	data.ortho_scale = sqrt(8) / 1.075
	data.shift_y = 0.25
	camera = bpy.data.objects.new("Isometric", data)
	scene.collection.objects.link(camera)
	scene.camera = camera
	output = ROOT / f"townhouse-{choice.lower()}"
	output.mkdir(exist_ok=True)
	for index, angle in enumerate(HEADINGS):
		a = radians(-45 - 90 * index)
		camera.location = (8 * cos(a), 8 * sin(a), 8 / sqrt(3))
		camera.rotation_euler = (-camera.location).to_track_quat("-Z", "Y").to_euler()
		scene.render.filepath = str(output / f"{angle}.png")
		bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
	render("D")
	render("E")
