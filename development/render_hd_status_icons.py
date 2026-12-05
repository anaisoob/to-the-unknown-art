# SPDX-License-Identifier: GPL-2.0-or-later
"""Rebuild the status icons over buildings in native HD.

Daniel Stephens rendered the shipped icons (content/gfx/misc/status_icons) in 2012; their
Blender scenes are not in the gfx repository, so each icon is modelled again here, with
the same animation length and frame count. Run in Blender 4.5 from the repository root:
  blender -b --factory-startup --disable-autoexec --python development/render_hd_status_icons.py -- --icon attention
Output: external/uh-gfx/hd-status-icons/native/<set>/idle/45/NNN@2x.png
(128x128, logical 64x64). The camera is fitted once so that the first frame covers the
silhouette of the first SD frame at twice the size; the animation then moves in the scene.
"""
import argparse
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'development'))
from render_uh_building import new_material, strip_png_text, texture_image

ASSETS = ROOT / 'external/uh-gfx/hd-status-icons'
OUT = ASSETS / 'native'
SD = ASSETS / 'original-sd'
SIZE = 128
ELEVATION = math.radians(30)


def plain(name, color, roughness=.6, metallic=0., alpha=1.):
	mat = bpy.data.materials.new(name)
	mat.use_nodes = True
	bsdf = mat.node_tree.nodes['Principled BSDF']
	bsdf.inputs['Base Color'].default_value = (*color, 1)
	bsdf.inputs['Roughness'].default_value = roughness
	bsdf.inputs['Metallic'].default_value = metallic
	bsdf.inputs['Alpha'].default_value = alpha
	return mat


def put(obj, mat, parent=None, smooth=True):
	obj.data.materials.clear()
	obj.data.materials.append(mat)
	if smooth and obj.type == 'MESH':
		for poly in obj.data.polygons:
			poly.use_smooth = True
	if parent is not None:
		obj.parent = parent
	return obj


def empty(name):
	obj = bpy.data.objects.new(name, None)
	bpy.context.scene.collection.objects.link(obj)
	return obj


def lathe(name, profile, segments=48):
	"""A round object from (radius, z) points, bottom to top."""
	mesh = bpy.data.meshes.new(name)
	bm = bmesh.new()
	rings = []
	for r, z in profile:
		rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / segments),
		                            r * math.sin(2 * math.pi * i / segments), z)) for i in range(segments)])
	for a, b in zip(rings, rings[1:]):
		for i in range(segments):
			j = (i + 1) % segments
			bm.faces.new((a[i], a[j], b[j], b[i]))
	bm.faces.new(list(reversed(rings[0])))
	bm.faces.new(rings[-1])
	bm.normal_update()
	bm.to_mesh(mesh)
	obj = bpy.data.objects.new(name, mesh)
	bpy.context.scene.collection.objects.link(obj)
	return obj


# --- the icons: build(root) makes the objects, pose(objects, t) sets time t in [0, 1)

def attention_build(root):
	red = plain('red lacquer', (.17, .012, .01), .38)
	bar = lathe('bar', [(0, .5), (.1, .51), (.14, .64), (.23, 1.19), (.29, 1.6), (.285, 1.73),
	                    (.235, 1.85), (.13, 1.93), (0, 1.95)])
	put(bar, red, root)
	bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=.23, location=(0, 0, .23))
	put(bpy.context.active_object, red, root)
	return {'root': root}


def attention_pose(objects, t, px):
	# a slow hop: up by 4 SD pixels and back
	objects['root'].location.z = 8 * px / math.cos(ELEVATION) * (1 - math.cos(2 * math.pi * t)) / 2


ZZZ = 4


def z_curve(name):
	"""A rounded 'z' as a tube, as in the 2012 icon: a curl up at the start, the top
	stroke, the diagonal and the bottom stroke ending in a curl down."""
	curve = bpy.data.curves.new(name, 'CURVE')
	curve.dimensions = '3D'
	curve.bevel_depth = .095
	curve.bevel_resolution = 6
	curve.resolution_u = 16
	curve.use_fill_caps = True
	spline = curve.splines.new('NURBS')
	points = [(-.3, .24), (-.27, .35), (-.05, .32), (.15, .36), (.31, .35), (.31, .35), (.31, .31),
	          (-.31, -.31), (-.31, -.35), (-.31, -.35), (-.15, -.36), (.05, -.32), (.27, -.35), (.3, -.24)]
	spline.points.add(len(points) - 1)
	for point, (x, y) in zip(spline.points, points):
		point.co = (x, y, 0, 1)
	spline.order_u = 3
	spline.use_endpoint_u = True
	obj = bpy.data.objects.new(name, curve)
	bpy.context.scene.collection.objects.link(obj)
	return obj


def zzz_build(root):
	letters = []
	for i in range(ZZZ):
		obj = z_curve(f'z{i}')
		mat = plain(f'z{i}', (.16, .165, .17), .45, 0, alpha=1)
		mat.blend_method = 'BLEND'
		put(obj, mat, root, smooth=False)
		letters.append(obj)
	return {'root': root, 'letters': letters}


def zzz_pose(objects, t, px):
	for i, obj in enumerate(objects['letters']):
		# one place on in a whole loop, as the 2012 icon (each letter takes ZZZ loops)
		p = ((t + i) / ZZZ) % 1
		x, z = -.8 + 1.7 * p, -.1 + .85 * p
		# drifting like breath: a little sway and rock, two in a letter's way up
		phase = 2 * math.pi * (t + i) / ZZZ * 2
		x += .05 * math.sin(phase)
		tilt = .22 * math.sin(phase + 1)
		obj.location = (x, 0, z)
		obj.rotation_mode = 'ZXY'  # the tilt in the letter's own plane, then towards the camera
		obj.rotation_euler = (math.radians(90) - ELEVATION, 0, tilt - .15)
		obj.scale = (.24 + .42 * p,) * 3
		fade = min(1, p / .2) * min(1, (1 - p) / .25)
		obj.active_material.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = fade


def barrel(name, mats, parent):
	wood, iron = mats
	profile = [(.25, 0), (.29, .12), (.31, .37), (.29, .62), (.25, .74)]
	body = put(lathe(name, profile), wood, parent)
	for z, r in ((.07, .275), (.2, .303), (.54, .303), (.67, .275)):
		bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=.012, location=(0, 0, z))
		hoop = put(bpy.context.active_object, iron, body)
		hoop.scale = (1, 1, 1.6)
	return body


def crate(name, size, mats, parent):
	planks, frame = mats
	bpy.ops.mesh.primitive_cube_add(size=size)
	box = put(bpy.context.active_object, planks, parent, smooth=False)
	box.name = name
	h = size / 2
	for axis in range(3):
		for a in (-1, 1):
			for b in (-1, 1):
				dims = [.05 * size] * 3
				dims[axis] = size * 1.02
				# the twelve edge battens
				pos = [0, 0, 0]
				others = [k for k in range(3) if k != axis]
				pos[others[0]], pos[others[1]] = a * h, b * h
				bpy.ops.mesh.primitive_cube_add(size=1, location=pos)
				edge = put(bpy.context.active_object, frame, box, smooth=False)
				edge.scale = dims
	return box


def sack(name, mat, parent, scale):
	bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=.5)
	obj = put(bpy.context.active_object, mat, parent)
	obj.name = name
	obj.scale = scale
	mesh = obj.data
	for v in mesh.vertices:  # a flat bottom and a tied neck
		if v.co.z < -.25:
			v.co.z = -.25 - (v.co.z + .25) * .2
		if v.co.z > .38:
			v.co.x *= .55
			v.co.y *= .55
	return obj


def inventory_build(root):
	planks = new_material('crate planks', 'weathered_planks', 2.2, (1.25, 1.0, .78), .45)
	frame = new_material('crate battens', 'weathered_planks', 2.2, (.85, .66, .48), .45)
	staves = new_material('barrel staves', 'medieval_wood', 2.5, (.55, .45, .4), .25)
	iron = plain('barrel hoops', (.06, .06, .065), .45, .8)
	burlap = new_material('sack burlap', 'hessian_230', 3, (1.25, 1.0, .62), .9)
	turn = empty('turn')
	turn.parent = root
	big = crate('crate big', .62, (planks, frame), turn)
	big.location = (.12, .18, .31)
	small = crate('crate small', .46, (planks, frame), turn)
	small.location = (-.3, -.25, .23)
	small.rotation_euler.z = math.radians(25)
	b = barrel('barrel', (staves, iron), turn)
	b.location = (-.32, .38, 0)
	# two sacks lying on their sides, necks out
	s1 = sack('sack a', burlap, turn, (.32, .29, .62))
	s1.location = (.45, -.2, .14)
	s1.rotation_euler = (0, math.radians(84), math.radians(-35))
	s2 = sack('sack b', burlap, turn, (.3, .27, .58))
	s2.location = (-.08, -.58, .13)
	s2.rotation_euler = (0, math.radians(-82), math.radians(20))
	return {'root': root, 'turn': turn}


def inventory_pose(objects, t, px):
	objects['turn'].rotation_euler.z = 2 * math.pi * t


def tent(parent, loc, turn, canvas, size=.13):
	"""A small white ridge tent."""
	mesh = bpy.data.meshes.new('tent')
	w, l, h = size, size * 1.4, size * 1.05
	verts = [(-w, -l, 0), (w, -l, 0), (0, -l, h), (-w, l, 0), (w, l, 0), (0, l, h)]
	faces = [(0, 1, 2), (3, 5, 4), (0, 2, 5, 3), (1, 4, 5, 2)]
	mesh.from_pydata(verts, [], faces)
	obj = bpy.data.objects.new('tent', mesh)
	bpy.context.scene.collection.objects.link(obj)
	put(obj, canvas, parent, smooth=False)
	obj.location = loc
	obj.rotation_euler.z = turn
	return obj


def house(parent, loc, turn, walls, roof, size=.12):
	bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, size * .5))
	body = put(bpy.context.active_object, walls, parent, smooth=False)
	body.scale = (size * 1.6, size, size)
	body.location = (loc[0], loc[1], size * .5 + loc[2])
	body.rotation_euler.z = turn
	mesh = bpy.data.meshes.new('roof')
	w, l, h = .62, .55, .55
	mesh.from_pydata([(-w, -l, 0), (w, -l, 0), (w, 0, h), (-w, 0, h), (-w, l, 0), (w, l, 0)], [],
	                 [(0, 1, 2, 3), (3, 2, 5, 4), (0, 3, 4), (1, 5, 2)])
	top = bpy.data.objects.new('roof', mesh)
	bpy.context.scene.collection.objects.link(top)
	put(top, roof, body, smooth=False)
	top.location = (0, 0, .5)
	return body


def village_ground():
	"""Dirt with patches of grass, its edge frayed into nothing (no visible disc)."""
	mat = bpy.data.materials.new('village ground')
	mat.use_nodes = True
	nodes, links = mat.node_tree.nodes, mat.node_tree.links
	bsdf = nodes['Principled BSDF']
	bsdf.inputs['Roughness'].default_value = .9
	coords = nodes.new('ShaderNodeTexCoord')
	mapping = nodes.new('ShaderNodeMapping')
	mapping.inputs['Scale'].default_value = (1.2, 1.2, 1.2)
	links.new(coords.outputs['Object'], mapping.inputs['Vector'])
	textures = []
	for name in ('dirt', 'grass_ground'):
		tex = nodes.new('ShaderNodeTexImage')
		tex.image = texture_image(name, 'diff', True)
		links.new(mapping.outputs['Vector'], tex.inputs['Vector'])
		textures.append(tex)
	patches = nodes.new('ShaderNodeTexNoise')
	patches.inputs['Scale'].default_value = 3.5
	links.new(coords.outputs['Object'], patches.inputs['Vector'])
	which = nodes.new('ShaderNodeMapRange')
	which.inputs['From Min'].default_value = .45
	which.inputs['From Max'].default_value = .6
	links.new(patches.outputs['Fac'], which.inputs['Value'])
	mix = nodes.new('ShaderNodeMix')
	mix.data_type = 'RGBA'
	links.new(which.outputs['Result'], mix.inputs['Factor'])
	links.new(textures[0].outputs['Color'], mix.inputs[6])
	links.new(textures[1].outputs['Color'], mix.inputs[7])
	warm = nodes.new('ShaderNodeMix')  # the sunny ochre of the SD village
	warm.data_type = 'RGBA'
	warm.blend_type = 'MULTIPLY'
	warm.inputs['Factor'].default_value = 1
	warm.inputs[7].default_value = (1.9, 1.6, .85, 1)
	links.new(mix.outputs[2], warm.inputs[6])
	links.new(warm.outputs[2], bsdf.inputs['Base Color'])
	radius = nodes.new('ShaderNodeVectorMath')
	radius.operation = 'LENGTH'
	links.new(coords.outputs['Object'], radius.inputs[0])
	fray = nodes.new('ShaderNodeMath')
	fray.operation = 'MULTIPLY_ADD'
	fray.inputs[1].default_value = .25
	links.new(patches.outputs['Fac'], fray.inputs[0])
	links.new(radius.outputs['Value'], fray.inputs[2])
	edge = nodes.new('ShaderNodeMapRange')
	edge.inputs['From Min'].default_value = .88
	edge.inputs['From Max'].default_value = 1.02
	edge.inputs['To Min'].default_value = 1
	edge.inputs['To Max'].default_value = 0
	links.new(fray.outputs['Value'], edge.inputs['Value'])
	links.new(edge.outputs['Result'], bsdf.inputs['Alpha'])
	return mat


def mainsquare_build(root):
	canvas = plain('tent canvas', (.5, .48, .44), .85)
	blue = plain('wagon cloth', (.03, .09, .4), .7)
	walls = new_material('house planks', 'weathered_planks', 3, (1.1, .9, .7), .6)
	roof = plain('house roof', (.2, .1, .06), .8)
	dark = plain('dark timber', (.04, .035, .03), .8)
	leaves = plain('tree leaves', (.03, .08, .02), .8)
	red = plain('sign red', (.16, .002, .004), .6)
	red.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .12
	# the village turns inside a still no-entry sign; the ground has no visible edge
	turn = empty('village')
	turn.parent = root
	bpy.ops.mesh.primitive_plane_add(size=2, location=(0, 0, 0))
	ground = put(bpy.context.active_object, village_ground(), turn, smooth=False)
	ground.scale = (.92, .92, 1)
	for x, y, a in ((-.42, .3, 20), (-.55, -.12, 75), (.48, .38, -15), (.4, -.4, 40), (-.25, -.5, 5)):
		tent(turn, (x, y, 0), math.radians(a), canvas, .075)
	house(turn, (.22, .2, 0), math.radians(12), walls, roof, .1)
	house(turn, (-.1, -.25, 0), math.radians(102), walls, roof, .09)
	for x, y, a in ((.05, .02, 30), (-.45, .05, -20), (.3, -.18, 70)):  # covered wagons
		bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, .05))
		wagon = put(bpy.context.active_object, blue, turn, smooth=False)
		wagon.scale = (.13, .08, .08)
		wagon.rotation_euler.z = math.radians(a)
	for x, y in ((.0, .45), (.5, -.15)):  # dark sheds
		bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, .04))
		shed = put(bpy.context.active_object, dark, turn, smooth=False)
		shed.scale = (.12, .1, .08)
	for x, y in ((.66, -.3), (-.62, .45), (.18, .7), (-.35, -.68), (.7, .35)):
		bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=.06, depth=.16, location=(x, y, .08))
		put(bpy.context.active_object, leaves, turn)
	# the sign stands upright, facing the viewer; the ground cuts through it
	sign = empty('sign')
	sign.parent = root
	sign.rotation_euler.x = math.radians(90) - ELEVATION
	bpy.ops.mesh.primitive_torus_add(major_radius=.9, minor_radius=.14, major_segments=96, minor_segments=24)
	put(bpy.context.active_object, red, sign)
	# the bar runs behind the village (as in the SD frames): pushed back, lowered to keep its
	# place on the screen
	back = .55
	bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=.12, depth=1.8)
	bar = put(bpy.context.active_object, red, root)
	bar.rotation_euler = sign.rotation_euler.copy()
	bar.rotation_euler.rotate_axis('Z', 0)
	holder = empty('bar')
	holder.parent = root
	holder.location = (0, back, -back * math.tan(ELEVATION))
	holder.rotation_euler.x = sign.rotation_euler.x
	bar.parent = holder
	bar.rotation_euler = (0, math.radians(90), math.radians(45))
	return {'root': root, 'turn': turn}


def mainsquare_pose(objects, t, px):
	objects['turn'].rotation_euler.z = 2 * math.pi * t


def plague_cloud():
	"""Flat green, opaque in the middle and fading to the rim, with dark specks."""
	mat = bpy.data.materials.new('plague cloud')
	mat.use_nodes = True
	nodes, links = mat.node_tree.nodes, mat.node_tree.links
	nodes.clear()
	out = nodes.new('ShaderNodeOutputMaterial')
	weight = nodes.new('ShaderNodeLayerWeight')
	weight.inputs['Blend'].default_value = .5
	fade = nodes.new('ShaderNodeMapRange')  # facing the viewer: opaque; the rim: clear
	fade.inputs['From Min'].default_value = .2
	fade.inputs['From Max'].default_value = .95
	fade.inputs['To Min'].default_value = .78
	fade.inputs['To Max'].default_value = 0
	links.new(weight.outputs['Facing'], fade.inputs['Value'])
	coords = nodes.new('ShaderNodeTexCoord')
	specks = nodes.new('ShaderNodeTexNoise')
	specks.inputs['Scale'].default_value = 9
	specks.inputs['Detail'].default_value = 2
	links.new(coords.outputs['Object'], specks.inputs['Vector'])
	dots = nodes.new('ShaderNodeMapRange')
	dots.inputs['From Min'].default_value = .62
	dots.inputs['From Max'].default_value = .68
	links.new(specks.outputs['Fac'], dots.inputs['Value'])
	# specks only on the outer side, the one seen when the cloud passes in front of the skull
	side = nodes.new('ShaderNodeSeparateXYZ')
	links.new(coords.outputs['Object'], side.inputs[0])
	outer = nodes.new('ShaderNodeMapRange')
	outer.inputs['From Min'].default_value = -.1
	outer.inputs['From Max'].default_value = .4
	links.new(side.outputs['Y'], outer.inputs['Value'])
	only = nodes.new('ShaderNodeMath')
	only.operation = 'MULTIPLY'
	links.new(dots.outputs['Result'], only.inputs[0])
	links.new(outer.outputs['Result'], only.inputs[1])
	colour = nodes.new('ShaderNodeMix')
	colour.data_type = 'RGBA'
	colour.inputs[6].default_value = (.12, .25, .13, 1)
	colour.inputs[7].default_value = (.02, .06, .025, 1)
	links.new(only.outputs['Value'], colour.inputs['Factor'])
	glow = nodes.new('ShaderNodeEmission')
	links.new(colour.outputs[2], glow.inputs['Color'])
	clear = nodes.new('ShaderNodeBsdfTransparent')
	both = nodes.new('ShaderNodeMixShader')
	links.new(fade.outputs['Result'], both.inputs['Fac'])
	links.new(clear.outputs[0], both.inputs[1])
	links.new(glow.outputs[0], both.inputs[2])
	links.new(both.outputs[0], out.inputs['Surface'])
	return mat


def pestilence_build(root):
	bpy.ops.import_scene.gltf(filepath=str(ASSETS / 'skull.glb'))
	parts = [o for o in bpy.context.selected_objects if o.type == 'MESH']
	bone = plain('bone', (.66, .58, .4), .35)
	spin = empty('spin')
	spin.parent = root
	holder = empty('skull')
	holder.parent = spin
	# skull003 lies face down: stand it up, face to -Y (the viewer at t=0)
	upright = empty('upright')
	upright.parent = spin
	upright.rotation_euler.x = math.radians(-85)
	holder.parent = upright
	for obj in bpy.context.selected_objects:
		if obj.parent is None:
			obj.parent = holder
	for obj in parts:
		obj.data.materials.clear()
		obj.data.materials.append(bone)
		for poly in obj.data.polygons:
			poly.use_smooth = True
	bpy.context.view_layer.update()
	# centre and scale in the skull's own space (the holder still has no transform)
	inverse = holder.matrix_world.inverted()
	pts = [inverse @ o.matrix_world @ v.co for o in parts for v in o.data.vertices]
	lo = Vector([min(p[i] for p in pts) for i in range(3)])
	hi = Vector([max(p[i] for p in pts) for i in range(3)])
	k = 1 / max(hi - lo)
	holder.scale = (k,) * 3
	holder.location = -k * (lo + hi) / 2
	upright.location = (0, 0, .55)
	# green breath of the plague at the back of the head: a soft, flat blob with dark specks
	bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1)
	cloud = put(bpy.context.active_object, plague_cloud(), spin)
	cloud.location = (-.08, .52, .7)
	cloud.scale = (.55, .4, .55)
	return {'root': root, 'spin': spin}


def pestilence_pose(objects, t, px):
	objects['spin'].rotation_euler.z = 2 * math.pi * t

def question_build(root):
	"""An enamel question mark like the other attention symbols."""
	typeface = bpy.data.curves.new('question', 'FONT')
	typeface.body = '?'
	typeface.align_x = 'CENTER'
	typeface.align_y = 'CENTER'
	typeface.size = 2.15
	typeface.extrude = .105
	typeface.bevel_depth = .050
	typeface.bevel_resolution = 4
	typeface.materials.append(plain('question enamel', (.24, .017, .011), .38))
	mark = bpy.data.objects.new('question mark', typeface)
	bpy.context.scene.collection.objects.link(mark)
	mark.parent = root
	mark.location.z = .98
	mark.rotation_euler.x = math.pi / 2
	mark.scale.x = 1.8
	return root


def question_pose(root, t, px):
	root.rotation_euler.z = math.tau * t
	root.location.z = .065 * math.sin(math.tau * t)


def block(name, dimensions, center, mat, parent, bevel=.015):
	obj = bpy.data.objects.new(name, bpy.data.meshes.new(name))
	bpy.context.scene.collection.objects.link(obj)
	hx, hy, hz = (d / 2 for d in dimensions)
	vertices = [(x, y, z) for z in (-hz, hz)
	            for x, y in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy))]
	obj.data.from_pydata(vertices, [],
	                     ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5),
	                      (2, 3, 7, 6), (3, 0, 4, 7)))
	obj.data.materials.append(mat)
	obj.parent = parent
	obj.location = center
	if bevel:
		edge = obj.modifiers.new('soft edges', 'BEVEL')
		edge.width = bevel
		edge.segments = 2
	return obj


def mine_build(root):
	wood = new_material('mine cart planks', 'weathered_planks', 2, (.68, .47, .28), .55)
	iron = plain('mine cart iron', (.067, .055, .047), .47, .58)
	gold = plain('gold ore', (.57, .29, .065), .43, .52)
	handle = plain('pick handle', (.27, .14, .065), .63)
	cart = empty('mine cart')
	cart.parent = root
	block('cart floor', (1.24, .85, .14), (0, 0, .35), wood, cart)
	for direction in (-1, 1):
		side = block('long plank side', (1.28, .105, .48), (0, .46 * direction, .56), wood, cart)
		side.rotation_euler.x = -.13 * direction
		end = block('short plank side', (.12, .91, .49), (.65 * direction, 0, .56), wood, cart)
		end.rotation_euler.y = .12 * direction
		block('top iron rail', (1.38, .073, .067), (0, .51 * direction, .79), iron, cart)
		for x in (-.43, .43):
			block('strapping', (.085, .06, .48), (x, .50 * direction, .54), iron, cart)
			bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=.22, depth=.11,
			                                    location=(x, .49 * direction, .22),
			                                    rotation=(math.pi / 2, 0, 0))
			put(bpy.context.active_object, iron, cart, smooth=False)
			bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=.075, depth=.14,
			                                    location=(x, .52 * direction, .22),
			                                    rotation=(math.pi / 2, 0, 0))
			put(bpy.context.active_object, wood, cart)
	for x, y, z, size in ((-.37, -.18, .62, .24), (-.03, .15, .66, .28), (.30, -.15, .64, .25),
	                      (-.37, .19, .64, .18), (.31, .23, .62, .21), (.06, -.22, .58, .2)):
		bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=size, location=(x, y, z))
		chunk = put(bpy.context.active_object, gold, cart, smooth=False)
		chunk.rotation_euler = (x + .4, y * 2, z)
		chunk.scale = (1, .9, .74)
	pick = empty('pick')
	pick.parent = cart
	pick.location = (-.59, -.62, .38)
	pick.rotation_euler = (.63, .32, -.18)
	block('pick handle', (.062, .069, .78), (0, 0, 0), handle, pick)
	block('pick head', (.49, .08, .08), (0, 0, -.38), iron, pick, bevel=.025)
	return cart


def mine_pose(cart, t, px):
	cart.rotation_euler.z = math.radians(24) + math.tau * t


def book_build(root):
	paper = plain('parchment', (.62, .53, .36), .87)
	edge = plain('page edges', (.49, .41, .27), .88)
	leather = plain('brown book leather', (.13, .043, .020), .66)
	gold = plain('binding corners', (.42, .24, .073), .47, .38)
	ink = plain('faded ink', (.24, .20, .15), .9)
	root.rotation_euler.z = math.radians(36)
	left = empty('left cover hinge')
	left.parent = root
	right = empty('right board')
	right.parent = root
	page = empty('turning leaf')
	page.parent = root
	for side, parent in ((-1, left), (1, right)):
		block('leather cover', (.67, .98, .075), (.335 * side, 0, 0), leather, parent)
		block('page block', (.612, .914, .084), (.319 * side, 0, .073), edge, parent)
		block('open page', (.597, .908, .012), (.308 * side, 0, .118), paper, parent, bevel=.003)
		for y in (-.43, .43):
			block('cover corner', (.084, .089, .026), (.606 * side, y, .039), gold, parent)
		for i in range(7):
			block('writing', (.36 - .09 * (i % 3 == 2), .008, .002),
			      (.283 * side, .27 - i * .082, .125), ink, parent, bevel=0)
	spine = bpy.data.objects.new('book spine', bpy.data.meshes.new('book spine'))
	bpy.context.scene.collection.objects.link(spine)
	spine.data.materials.append(leather)
	spine.parent = root
	block('turning parchment', (.592, .905, .009), (.298, 0, 0), paper, page, bevel=.002)
	return root, left, page, spine


BOOK_HINGE = .138  # the left half turns about a line this high over the covers' middle
BOOK_COVER = .075  # cover thickness


def book_spine(spine, angle):
	"""The leather between the two covers: an arc about the hinge from the right cover's
	inner edge to the left one's, flat while the book lies open, half round when shut."""
	steps = 12
	ring = []
	for i in range(steps + 1):
		a = max(angle, 1e-3) * i / steps
		for r in (BOOK_HINGE - BOOK_COVER / 2, BOOK_HINGE + BOOK_COVER / 2):
			# rotation about y as Blender turns the left half: (0, -r) about the hinge
			ring.append((-r * math.sin(a), BOOK_HINGE - r * math.cos(a)))
	vertices = [(x, y, z) for y in (-.49, .49) for x, z in ring]
	n = len(ring)
	faces = []
	for i in range(steps):
		k = 2 * i
		for off in (0, n):  # the two ends
			faces.append((off + k, off + k + 2, off + k + 3, off + k + 1)[::1 if off else -1])
		faces.append((k, k + 2, n + k + 2, n + k))  # inside
		faces.append((k + 1, n + k + 1, n + k + 3, k + 3))  # outside
	faces.append((0, 1, n + 1, n))
	faces.append((n - 2, n + n - 2, n + n - 1, n - 1))
	mesh = spine.data
	mesh.clear_geometry()
	mesh.from_pydata(vertices, [], faces)
	mesh.update()
	for poly in mesh.polygons:
		poly.use_smooth = True


def book_pose(objects, t, mode):
	root, left, page, spine = objects
	phase = min(1.0, t / .9)
	progress = phase * phase * (3 - 2 * phase)
	if mode == 'open':
		left.rotation_euler.y = math.pi * (1 - progress)
	elif mode == 'close':
		left.rotation_euler.y = math.pi * progress
	else:
		left.rotation_euler.y = 0
	angle = left.rotation_euler.y
	hinge_height = BOOK_HINGE
	book_spine(spine, angle)
	left.location.x = -hinge_height * math.sin(angle)
	left.location.z = hinge_height * (1 - math.cos(angle))
	root.rotation_euler.y = .36 * angle / math.pi
	page.location.z = .129
	page.hide_render = mode != 'flip' or phase in (0, 1)
	for obj in page.children:
		obj.hide_render = page.hide_render
	page.rotation_euler.y = -math.pi * progress


# Degrees the camera looks down.
ELEVATIONS = {'mainsquare': 20, 'pestilence': 15, 'question': 12, 'mine': 37,
              'book_open': 36, 'book_close': 36, 'book_flip': 36}
# icons whose camera is fitted to the whole turn, not only to the first frame
FIT_OVER = {'pestilence': (0, .25, .5, .75)}
FIT_OVER.update({key: (0, .3, .6, .9) for key in ('book_open', 'book_close', 'book_flip')})
ICONS = {
	# icon: (set, build, pose)
	'attention': ('as_attention_please', attention_build, attention_pose),
	'zzz': ('as_decommissioned', zzz_build, zzz_pose),
	'inventory': ('as_inventory_full', inventory_build, inventory_pose),
	'mainsquare': ('as_mainsquare_access', mainsquare_build, mainsquare_pose),
	'pestilence': ('as_pestilence', pestilence_build, pestilence_pose),
	'question': ('as_question_mark', question_build, question_pose),
	'mine': ('as_mine_gold', mine_build, mine_pose),
	'book_open': ('as_book_open', book_build, lambda obj, t, px: book_pose(obj, t, 'open')),
	'book_close': ('as_book_close', book_build, lambda obj, t, px: book_pose(obj, t, 'close')),
	'book_flip': ('as_book_flip', book_build, lambda obj, t, px: book_pose(obj, t, 'flip')),
}


def setup(samples):
	scene = bpy.context.scene
	scene.render.engine = 'CYCLES'
	scene.cycles.device = 'CPU'
	scene.cycles.samples = samples
	scene.cycles.use_denoising = False
	scene.cycles.filter_width = 1.0
	scene.render.film_transparent = True
	scene.render.resolution_x = scene.render.resolution_y = SIZE
	scene.render.image_settings.color_mode = 'RGBA'
	scene.render.threads_mode = 'FIXED'
	scene.render.threads = 8
	scene.view_settings.view_transform = 'Standard'
	scene.view_settings.look = 'Medium High Contrast'
	world = bpy.data.worlds.new('sky')
	world.use_nodes = True
	world.node_tree.nodes['Background'].inputs['Color'].default_value = (.75, .8, .9, 1)
	scene.world = world
	sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
	sun.data.energy = 2.8
	sun.data.angle = math.radians(15)
	sun.rotation_euler = Vector((0.8, 1.2, -3.5)).to_track_quat('-Z', 'Y').to_euler()
	scene.collection.objects.link(sun)
	camera = bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
	camera.data.type = 'ORTHO'
	camera.location = Vector((0, 0, .7)) + 10 * Vector((0, -math.cos(ELEVATION), math.sin(ELEVATION)))
	camera.rotation_euler = (math.radians(90) - ELEVATION, 0, 0)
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
	return min(cols), h - 1 - max(rows), max(cols) + 1, h - min(rows)


def union(boxes):
	return [min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)]


def sd_box(set_id, samples):
	"""Alpha box of the SD frames at the sample times (the first frame alone for icons that
	were fitted that way), read without Pillow (Blender has none)."""
	files = sorted((SD / set_id / 'idle/45').glob('*.png'))
	boxes = [alpha_box(files[int(t * len(files))]) for t in samples]
	return [2 * v for v in union(boxes)], len(files), files[0].stem


def main():
	parser = argparse.ArgumentParser()
	parser.add_argument('--icon', choices=ICONS, required=True)
	parser.add_argument('--samples', type=int, default=96)
	args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
	global ELEVATION
	ELEVATION = math.radians(ELEVATIONS.get(args.icon, 30))
	set_id, build, pose = ICONS[args.icon]
	bpy.ops.wm.read_factory_settings(use_empty=True)
	scene, camera = setup(args.samples)
	root = empty('icon')
	objects = build(root)
	fit_icons = ('book_open', 'book_flip', 'book_close') if args.icon.startswith('book_') else (args.icon,)
	targets = [sd_box(ICONS[key][0], FIT_OVER.get(key, (0,))) for key in fit_icons]
	want = union([box for box, _, _ in targets])
	_, frames, first = targets[fit_icons.index(args.icon)]
	camera.data.ortho_scale = 3.0
	probe = OUT.parent / f'probe-{args.icon}.png'
	probe.parent.mkdir(parents=True, exist_ok=True)
	for _ in range(4):
		boxes = []
		for key in fit_icons:
			for t in FIT_OVER.get(key, (0,)):
				ICONS[key][2](objects, t, camera.data.ortho_scale / SIZE)
				scene.render.filepath = str(probe)
				bpy.ops.render.render(write_still=True)
				boxes.append(alpha_box(probe))
		box = union(boxes)
		camera.data.ortho_scale *= max((box[3] - box[1]) / (want[3] - want[1]), (box[2] - box[0]) / (want[2] - want[0]))
		px = camera.data.ortho_scale / SIZE
		camera.data.shift_x += ((box[0] + box[2]) - (want[0] + want[2])) / 2 * px / camera.data.ortho_scale
		camera.data.shift_y -= ((box[1] + box[3]) - (want[1] + want[3])) / 2 * px / camera.data.ortho_scale
		print('HD ICON box', box, 'want', want, flush=True)
	probe.unlink()
	folder = OUT / set_id / 'idle/45'
	folder.mkdir(parents=True, exist_ok=True)
	for timing in (SD / set_id / 'idle').glob('tm_*'):  # an empty file here, not a folder
		(OUT / set_id / 'idle' / timing.name).touch()
	# frame names as in the SD set (most start at 000, the fire at 001)
	start = int(first)
	for i in range(frames):
		pose(objects, i / frames, camera.data.ortho_scale / SIZE)
		path = folder / ('%03d@2x.png' % (start + i))
		scene.render.filepath = str(path)
		bpy.ops.render.render(write_still=True)
		strip_png_text(str(path))
	print('HD ICON done', set_id, frames, 'first box', alpha_box(folder / ('%03d@2x.png' % start)), 'want', want, flush=True)


if __name__ == '__main__':
	main()
