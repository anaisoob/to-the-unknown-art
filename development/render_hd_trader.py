# SPDX-License-Identifier: GPL-2.0-or-later
"""Native-HD reconstruction of the free trader (as_trader0), a two-masted brig.

Dauerflucher rendered the shipped trader frames in 2009; their Blender scene is lost. This
builds the brig anew on the hull and fittings of his pirate sloop
(dauerflucher/units/uh_sloop_pirate-BLENDER_v249.blend, CC BY-SA 3.0, like the HD Huker),
lengthened, with a green wale and a new rig referenced to the eight shipped views.

    blender-4.5 -b uh_sloop_pirate-BLENDER_v249.blend --python development/render_hd_trader.py -- --out OUT
writes OUT/idle/<r>/0@2x.png (528x528, logical 264x264).
"""
import argparse
import math
import os
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'development'))
from render_uh_building import new_material, strip_png_text


def line(name, points, radius, mat, parent):
    curve = bpy.data.curves.new(name, 'CURVE')
    curve.dimensions = '3D'
    curve.resolution_u = 1
    curve.bevel_depth = radius
    curve.bevel_resolution = 2
    spline = curve.splines.new('POLY')
    spline.points.add(len(points) - 1)
    for target, point in zip(spline.points, points):
        target.co = (*point, 1)
    obj = bpy.data.objects.new(name, curve)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    obj.parent = parent
    return obj


def spar(name, a, b, radius, mat, parent):
    delta = Vector(b) - Vector(a)
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=radius, depth=delta.length,
                                      location=(Vector(a) + Vector(b)) / 2)
    obj = bpy.context.object
    obj.name = name
    obj.rotation_euler = delta.to_track_quat('Z', 'Y').to_euler()
    obj.data.materials.append(mat)
    obj.parent = parent
    return obj


def surface(name, point, mat, thread, parent, reverse=False):
    nx, nz = 36, 28
    vertices = [point(i / nx, j / nz) for j in range(nz + 1) for i in range(nx + 1)]
    faces = []
    for j in range(nz):
        for i in range(nx):
            k = j * (nx + 1) + i
            faces.append((k, k + 1, k + nx + 2, k + nx + 1))
    if reverse:
        faces = [tuple(reversed(face)) for face in faces]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    obj.data.materials.append(mat)
    for face in mesh.polygons:
        face.use_smooth = True
    # Raised seams and perimeter bolt ropes are geometry, not painted pixels.
    for u in [i / 10 for i in range(1, 10)]:
        line(name + ' seam', [point(u, j / nz) for j in range(nz + 1)], 0.003, thread, parent)
    for u in (0, 1):
        line(name + ' edge', [point(u, j / nz) for j in range(nz + 1)], 0.009, thread, parent)
    for v in (0, 1):
        line(name + ' edge', [point(i / nx, v) for i in range(nx + 1)], 0.009, thread, parent)
    return obj


SIZE = 528          # native pixels (logical 264)
STERN, STEM = -3.15, 2.38   # the hull's ends (bow +y)
BEAM = 0.74                 # half the breadth
RAIL, DECK = 0.88, 0.66      # heights of the rail and of the deck (waterline 0)
FORE_Y, MAIN_Y = 1.47, -0.89


def cloth_material():
    """Weathered canvas: low-contrast stains along the cloth, a darker back (as the Huker's)."""
    cloth = new_material('weathered canvas', 'rough_linen', 3, (0.62, 0.56, 0.44), 0)
    nodes, links = cloth.node_tree.nodes, cloth.node_tree.links
    bsdf = nodes['Principled BSDF']
    clean = bsdf.inputs['Base Color'].links[0].from_socket
    coords = nodes.new('ShaderNodeTexCoord')
    stretch = nodes.new('ShaderNodeVectorMath')
    stretch.operation = 'MULTIPLY'
    stretch.inputs[1].default_value = (2.5, 0.6, 0.8)
    links.new(coords.outputs['Object'], stretch.inputs[0])
    stains = nodes.new('ShaderNodeTexNoise')
    stains.inputs['Scale'].default_value = 1.5
    stains.inputs['Detail'].default_value = 3
    stains.inputs['Roughness'].default_value = 0.7
    links.new(stretch.outputs[0], stains.inputs['Vector'])
    tint = nodes.new('ShaderNodeValToRGB')
    tint.color_ramp.elements[0].position = 0.2
    tint.color_ramp.elements[0].color = (0.36, 0.28, 0.17, 1)
    tint.color_ramp.elements[1].position = 0.76
    tint.color_ramp.elements[1].color = (1, 0.97, 0.88, 1)
    tint.color_ramp.elements.new(0.48).color = (0.81, 0.75, 0.61, 1)
    links.new(stains.outputs['Fac'], tint.inputs[0])
    patina = nodes.new('ShaderNodeMixRGB')
    patina.blend_type = 'MULTIPLY'
    patina.inputs[0].default_value = 0.8
    links.new(clean, patina.inputs[1])
    links.new(tint.outputs[0], patina.inputs[2])
    dim = nodes.new('ShaderNodeMixRGB')
    dim.blend_type = 'MULTIPLY'
    dim.inputs[0].default_value = 1
    dim.inputs[2].default_value = (0.38, 0.37, 0.35, 1)
    links.new(patina.outputs[0], dim.inputs[1])
    sides = nodes.new('ShaderNodeMixRGB')
    links.new(nodes.new('ShaderNodeNewGeometry').outputs['Backfacing'], sides.inputs[0])
    links.new(patina.outputs[0], sides.inputs[1])
    links.new(dim.outputs[0], sides.inputs[2])
    links.new(sides.outputs[0], bsdf.inputs['Base Color'])
    return cloth


def painted_hull():
    """Dark planking below, a cream line, the green wale, light topsides: by height."""
    hull = new_material('painted hull', 'weathered_planks', 1.8, (1, 1, 1), 0.6)
    nodes, links = hull.node_tree.nodes, hull.node_tree.links
    bsdf = nodes['Principled BSDF']
    planks = bsdf.inputs['Base Color'].links[0].from_socket
    height = nodes.new('ShaderNodeSeparateXYZ')
    links.new(nodes.new('ShaderNodeTexCoord').outputs['Object'], height.inputs[0])
    scaled = nodes.new('ShaderNodeMath')
    scaled.operation = 'DIVIDE'
    scaled.inputs[1].default_value = RAIL  # bands by height / rail
    links.new(height.outputs['Z'], scaled.inputs[0])
    bands = nodes.new('ShaderNodeValToRGB')
    ramp = bands.color_ramp
    ramp.interpolation = 'CONSTANT'
    # (linear colours: sRGB dark brown, cream, bottle green, warm tan)
    stops = ((0.0, (0.10, 0.05, 0.027)), (0.40, (0.69, 0.64, 0.48)), (0.45, (0.02, 0.10, 0.035)),
             (0.77, (0.80, 0.40, 0.18)))
    ramp.elements[0].position, ramp.elements[0].color = stops[0][0], (*stops[0][1], 1)
    ramp.elements[1].position, ramp.elements[1].color = stops[1][0], (*stops[1][1], 1)
    for position, color in stops[2:]:
        ramp.elements.new(position).color = (*color, 1)
    links.new(scaled.outputs[0], bands.inputs[0])
    mix = nodes.new('ShaderNodeMixRGB')
    mix.blend_type = 'MULTIPLY'
    mix.inputs[0].default_value = 1
    links.new(bands.outputs[0], mix.inputs[1])
    links.new(planks, mix.inputs[2])
    bright = nodes.new('ShaderNodeMath')  # (the plank texture darkens: lift it back)
    gain = nodes.new('ShaderNodeMixRGB')
    gain.blend_type = 'MULTIPLY'
    gain.inputs[0].default_value = 1
    gain.inputs[2].default_value = (2.8, 2.8, 2.8, 1)
    links.new(mix.outputs[0], gain.inputs[1])
    links.new(gain.outputs[0], bsdf.inputs['Base Color'])
    nodes.remove(bright)
    return hull


def half_breadth(t):
    """Half the breadth at the rail along the hull, t 0 at the transom, 1 at the stem."""
    if t < 0.62:
        return BEAM * (0.68 + 0.32 * math.sin(math.pi / 2 * min(1.0, t / 0.35)))
    return BEAM * math.sqrt(max(0.0, 1 - ((t - 0.62) / 0.38) ** 2)) ** 0.9


def sheer(t):
    return RAIL + 0.07 * (2 * t - 1) ** 2 + 0.04 * t


SECTION = ((-0.5, 0.3), (-0.15, 0.6), (0.15, 0.82), (0.45, 0.95), (0.75, 1.0), (1.0, 0.96))  # (z / rail, breadth)


def build_hull(pivot, painted, deck_mat, inner_mat, wood, dark, green, cream):
    """A lofted brig hull: straight sheer, bulwarks, a flat transom with windows, a deck."""
    n = 48
    rows = []
    for i in range(n + 1):
        t = i / n
        y = STERN + (STEM - STERN) * t
        b, top = half_breadth(t), sheer(t)
        rise = 1.0 * max(0.0, (t - 0.62) / 0.38) ** 2 + 0.6 * max(0.0, (0.22 - t) / 0.22) ** 2
        rows.append([(b * w, y, top * f + rise * (1 - max(0.0, f))) for f, w in SECTION])
    verts, faces = [], []
    m = len(SECTION)
    for side in (1, -1):
        base = len(verts)
        for row in rows:
            verts += [(side * x, y, z) for x, y, z in row]
        for i in range(n):
            for j in range(m - 1):
                k = base + i * m + j
                face = (k, k + m, k + m + 1, k + 1)
                faces.append(face if side > 0 else tuple(reversed(face)))
    # keel line closes the bottom
    for i in range(n):
        a, b = i * m, (n + 1) * m + i * m
        faces.append((a, b, b + m, a + m))
    # transom: the stern rows of both sides
    faces.append(tuple(range(m)) + tuple(range((n + 1) * m + m - 1, (n + 1) * m - 1, -1)))
    mesh = bpy.data.meshes.new('hull')
    mesh.from_pydata(verts, [], faces)
    obj = bpy.data.objects.new('hull', mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(painted)
    obj.parent = pivot
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces),
                           plane_co=(0, 0, 0), plane_no=(0, 0, 1), clear_inner=True)
    bm.to_mesh(mesh)
    bm.free()
    # inside of the bulwarks and the deck
    inset = 0.07
    outline = [(max(0.02, half_breadth(i / n) - inset), STERN + inset + (STEM - STERN - 2 * inset) * i / n) for i in range(n + 1)]
    deck_verts = [(x, y, DECK) for x, y in outline] + [(-x, y, DECK) for x, y in reversed(outline)]
    mesh = bpy.data.meshes.new('deck')
    mesh.from_pydata(deck_verts, [], [tuple(range(len(deck_verts)))])
    deck = bpy.data.objects.new('deck', mesh)
    bpy.context.scene.collection.objects.link(deck)
    deck.data.materials.append(deck_mat)
    deck.parent = pivot
    wall_verts, wall_faces = [], []
    for side in (1, -1):
        base = len(wall_verts)
        for i, (x, y) in enumerate(outline):
            top = sheer(i / n) + 0.02
            wall_verts += [(side * x, y, DECK - 0.01), (side * x, y, top)]
        for i in range(n):
            k = base + 2 * i
            wall_faces.append((k, k + 1, k + 3, k + 2) if side < 0 else (k, k + 2, k + 3, k + 1))
    base = len(wall_verts)  # the transom's inside
    wall_verts += [(-outline[0][0], outline[0][1], DECK - 0.01), (outline[0][0], outline[0][1], DECK - 0.01),
                   (outline[0][0], outline[0][1], sheer(0) + 0.02), (-outline[0][0], outline[0][1], sheer(0) + 0.02)]
    wall_faces.append((base, base + 1, base + 2, base + 3))
    mesh = bpy.data.meshes.new('bulwarks')
    mesh.from_pydata(wall_verts, [], wall_faces)
    wall = bpy.data.objects.new('bulwarks', mesh)
    bpy.context.scene.collection.objects.link(wall)
    wall.data.materials.append(inner_mat)
    wall.parent = pivot
    # rail cap
    for side in (1, -1):
        line('rail', [(side * (half_breadth(i / n) - inset / 2), STERN + (STEM - STERN) * i / n, sheer(i / n) + 0.025)
                      for i in range(n + 1)], 0.04, wood, pivot)
    line('taffrail', [(-half_breadth(0) + 0.03, STERN, sheer(0) + 0.025), (half_breadth(0) - 0.03, STERN, sheer(0) + 0.025)], 0.04, wood, pivot)
    # deck furniture: hatches with gratings, a small cabin skylight, a capstan, crates and barrels
    def box(name, centre, size, mat):
        bpy.ops.mesh.primitive_cube_add(size=1, location=centre)
        o = bpy.context.object
        o.name = name
        o.scale = size
        o.data.materials.append(mat)
        o.parent = pivot
        return o
    for y, length in ((0.3, 0.75), (-1.75, 0.55)):
        box('hatch coaming', (0, y, DECK + 0.07), (0.85, length, 0.14), wood)
        for k in range(5):
            box('grating', (0, y - length / 2 + 0.08 + k * (length - 0.16) / 4, DECK + 0.145), (0.75, 0.03, 0.01), dark)
    box('skylight', (0, -2.45, DECK + 0.12), (0.55, 0.45, 0.24), inner_mat)
    box('skylight glass', (0, -2.45, DECK + 0.245), (0.45, 0.35, 0.01), dark)
    for x, y in ((0.45, -0.25), (-0.5, 0.95), (0.4, 1.0), (-0.45, -1.15)):
        box('crate', (x, y, DECK + 0.11), (0.24, 0.24, 0.22), inner_mat)
    for x, y in ((0.55, -0.55), (0.55, -0.75), (-0.55, 0.6)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.1, depth=0.24, location=(x, y, DECK + 0.12))
        o = bpy.context.object
        o.data.materials.append(wood)
        o.parent = pivot
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.12, depth=0.3, location=(0, 1.75, DECK + 0.15))
    bpy.context.object.data.materials.append(wood)
    bpy.context.object.parent = pivot
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.03, depth=0.4, location=(0, -2.85, DECK + 0.32))
    bpy.context.object.data.materials.append(wood)  # (the wheel's post)
    bpy.context.object.parent = pivot
    # stern windows and the rudder
    for k in range(5):
        x = (k - 2) * 0.2
        box('stern window', (x, STERN - 0.012, RAIL - 0.22), (0.15, 0.02, 0.16), dark)
    box('rudder', (0, STERN - 0.08, 0.35), (0.08, 0.16, 0.7), wood)
    # the head: a curved cutwater under the bowsprit, head rails and a small carved figure
    cut = [(0, STEM - 0.1 + 0.36 * k / 8 + 0.06 * math.sin(math.pi * k / 8), 0.4 + (RAIL - 0.45) * k / 8) for k in range(9)]
    line('cutwater', cut, 0.05, wood, pivot)
    for side in (1, -1):
        line('head rail', [(side * 0.22, STEM - 0.45, RAIL - 0.08), (side * 0.12, STEM + 0.05, RAIL - 0.12), (side * 0.02, STEM + 0.3, RAIL - 0.04)], 0.022, cream, pivot)
        line('cathead', [(side * 0.3, STEM - 0.6, RAIL + 0.02), (side * 0.48, STEM - 0.35, RAIL + 0.04)], 0.03, wood, pivot)
        line('anchor', [(side * 0.47, STEM - 0.35, RAIL - 0.02), (side * 0.5, STEM - 0.4, RAIL - 0.45), (side * 0.5, STEM - 0.15, RAIL - 0.42)], 0.025, dark, pivot)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.06, location=(0, STEM + 0.28, RAIL - 0.04))
    bpy.context.object.data.materials.append(wood)
    bpy.context.object.parent = pivot
    # quarter: a lantern on the taffrail; rails of pins at the masts
    line('lantern post', [(0, STERN + 0.05, RAIL + 0.02), (0, STERN - 0.02, RAIL + 0.3)], 0.012, dark, pivot)
    box('lantern', (0, STERN - 0.03, RAIL + 0.34), (0.07, 0.07, 0.1), dark)
    for y in (FORE_Y, MAIN_Y):
        box('fife rail', (0, y + 0.25, DECK + 0.25), (0.5, 0.04, 0.04), wood)
        for x in (-0.22, 0.22):
            box('fife post', (x, y + 0.25, DECK + 0.12), (0.04, 0.04, 0.25), wood)
    # a row of small ports along the topsides
    for side in (1, -1):
        for k in range(7):
            t = 0.2 + k * 0.085
            y = STERN + (STEM - STERN) * t
            box('port', (side * (half_breadth(t) + 0.004), y, RAIL - 0.2), (0.02, 0.13, 0.1), dark)
    # the wale's channels for the shrouds
    for y in (FORE_Y, MAIN_Y):
        for side in (1, -1):
            box('channel', (side * (BEAM + 0.05), y - 0.15, RAIL - 0.12), (0.1, 0.8, 0.05), wood)


BRACE = math.radians(float(os.environ.get('TRADER_BRACE', '18')))  # the yards braced round


def braced(p, mast_y):
    x, y, z = p
    c, s = math.cos(BRACE), math.sin(BRACE)
    return (x * c - (y - mast_y) * s, mast_y + x * s + (y - mast_y) * c, z)


def square_sail(name, mast_y, width_bottom, width_top, bottom, top, belly, cloth, thread, wood, running, pivot):
    def point(u, v):
        return braced(flat(u, v), mast_y)

    def flat(u, v):
        width = width_bottom + (width_top - width_bottom) * v
        x = (u - 0.5) * width
        y = mast_y + 0.08 + belly * math.sin(math.pi * u) ** 0.8 * math.sin(math.pi * v) ** 0.85
        y += 0.015 * math.sin(u * math.pi * 18) * math.sin(math.pi * v)
        z = bottom + (top - bottom) * v - 0.06 * math.sin(math.pi * u) * (1 - v)
        return (x, y, z)
    surface(name, point, cloth, thread, pivot)
    spar(name + ' yard', braced((-width_top * 0.56, mast_y + 0.05, top), mast_y), braced((width_top * 0.56, mast_y + 0.05, top), mast_y), 0.022, wood, pivot)
    for side in (-1, 1):
        line(name + ' sheet', [point(0 if side < 0 else 1, 0), (side * 0.55, mast_y - 0.5, 0.95)], 0.006, running, pivot)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', required=True)
    parser.add_argument('--samples', type=int, default=48)
    parser.add_argument('--rotations', default='0,45,90,135,180,225,270,315')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    scene = bpy.context.scene
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    pivot = bpy.data.objects.new('trader brig', None)
    scene.collection.objects.link(pivot)
    wood = new_material('brown hull planks', 'weathered_planks', 1.8, (0.35, 0.17, 0.08), 0.8)
    deck = new_material('pale deck', 'medieval_wood', 1.5, (1.5, 0.80, 0.40), 1.0)
    green = new_material('green wale', None, 1, (0.035, 0.11, 0.055), 0.6)
    cream = new_material('cream moulding', None, 1, (0.75, 0.72, 0.62), 0.6)
    spars = new_material('spar wood', None, 1, (0.16, 0.08, 0.035), 0.7)
    iron = new_material('worn iron', None, 1, (0.07, 0.075, 0.08), 1)
    painted = painted_hull()
    cloth = cloth_material()
    thread = new_material('canvas seams', None, 1, (0.45, 0.41, 0.32), 1)
    rope = new_material('tarred shrouds', None, 1, (0.04, 0.035, 0.03), 1)
    running = new_material('hemp lines', None, 1, (0.25, 0.21, 0.14), 1)
    inner = new_material('bulwark inside', 'weathered_planks', 1.8, (1.4, 0.75, 0.38), 1.0)
    dark = new_material('hatch shadow', None, 1, (0.05, 0.04, 0.03), 1)
    build_hull(pivot, painted, deck, inner, wood, dark, green, cream)
    # Two masts, each lower mast + topmast + topgallant, and a long bowsprit with jib-boom.
    masts = {FORE_Y: 5.4, MAIN_Y: 6.2}
    for y, top in masts.items():
        low, high = (3.15, 4.75) if y == FORE_Y else (3.4, 5.1)
        spar('lower mast', (0, y, 0.6), (0, y, low + 0.1), 0.055, spars, pivot)
        spar('topmast', (0, y - 0.03, low - 0.2), (0, y - 0.03, high + 0.1), 0.036, spars, pivot)
        spar('topgallant mast', (0, y - 0.05, high - 0.15), (0, y - 0.05, top), 0.024, spars, pivot)
        for z in (low, high):
            spar('top', (-0.3, y, z), (0.3, y, z), 0.02, spars, pivot)
    stem, tip = STEM, 4.62
    spar('bowsprit', (0, stem - 0.8, RAIL - 0.02), (0, stem + 1.2, 1.45), 0.042, spars, pivot)
    spar('jib-boom', (0, stem + 0.8, 1.38), (0, tip, 1.62), 0.022, spars, pivot)
    # Square sails: course, topsail, topgallant on both masts.
    for y, top in masts.items():
        low, high = (3.15, 4.75) if y == FORE_Y else (3.4, 5.1)
        k = 1.0 if y == FORE_Y else 1.06
        if y == FORE_Y:  # (the main course is furled: the spanker shows)
            square_sail('course', y, 1.95 * k, 1.8 * k, 1.6, low - 0.05, 0.22, cloth, thread, spars, running, pivot)
        square_sail('topsail', y, 1.65 * k, 1.35 * k, low + 0.12, high - 0.08, 0.2, cloth, thread, spars, running, pivot)
        square_sail('topgallant', y, 1.28 * k, 1.0 * k, high + 0.08, top - 0.25, 0.15, cloth, thread, spars, running, pivot)

    # Gaff spanker abaft the main mast, its boom out to the stern.
    def spanker(u, v):
        y = MAIN_Y - 0.12 - u * (2.15 - 0.7 * v)
        z = 1.5 + v * (1.25 + 0.55 * u)
        x = -0.04 - 0.22 * math.sin(math.pi * u) * math.sin(math.pi * v)
        return (x, y, z)
    surface('spanker', spanker, cloth, thread, pivot)
    spar('spanker gaff', spanker(0, 1), spanker(1, 1), 0.022, spars, pivot)
    spar('spanker boom', spanker(0, 0), spanker(1, 0), 0.026, spars, pivot)

    # Staysail between the masts and three headsails out to the jib-boom.
    def triangle(name, a, b, c, belly):
        a, b, c = Vector(a), Vector(b), Vector(c)

        def point(u, v):
            p = b.lerp(c, u).lerp(a, v)
            p.x -= belly * math.sin(math.pi * u) * math.sin(math.pi * v)
            return tuple(p)
        surface(name, point, cloth, thread, pivot, reverse=True)
        line(name + ' stay', [tuple(a), tuple(c)], 0.007, rope, pivot)
    triangle('main staysail', (0, MAIN_Y + 0.05, 3.5), (0, MAIN_Y + 0.25, 1.45), (0, FORE_Y - 0.35, 1.55), 0.2)
    for index, (a, b, c) in enumerate((
            ((0, FORE_Y + 0.05, 3.7), (0, FORE_Y + 0.15, 1.55), (0, stem + 0.3, 1.3)),
            ((0, FORE_Y + 0.5, 3.45), (0, FORE_Y + 0.6, 1.6), (0, stem + 1.1, 1.48)),
            ((0, FORE_Y + 0.95, 3.2), (0, FORE_Y + 1.2, 1.7), (0, tip - 0.15, 1.6)))):
        triangle('jib %d' % index, a, b, c, 0.2)
    # Shrouds with ratlines, topmast shrouds, stays and backstays.
    for y, top in masts.items():
        low, high = (3.15, 4.75) if y == FORE_Y else (3.4, 5.1)
        for side in (-1, 1):
            for dy in (-0.45, -0.25, -0.05, 0.15):
                line('shroud', [(side * (BEAM + 0.08), y + dy, RAIL - 0.1), (side * 0.05, y, low)], 0.008, rope, pivot)
            for index in range(1, 12):
                t = index / 13
                x = side * ((BEAM + 0.08) * (1 - t) + 0.05 * t)
                z = RAIL - 0.1 + (low - RAIL + 0.1) * t
                line('ratline', [(x, y - 0.45 * (1 - t), z), (x, y + 0.15 * (1 - t), z)], 0.004, rope, pivot)
            line('topmast shroud', [(side * 0.3, y, low), (side * 0.03, y, high)], 0.006, rope, pivot)
            line('backstay', [(side * (BEAM + 0.08), y - 0.8, RAIL - 0.1), (0, y - 0.05, top)], 0.007, rope, pivot)
    line('main stay', [(0, MAIN_Y, 3.4), (0, FORE_Y, 1.25)], 0.009, rope, pivot)
    line('main topmast stay', [(0, MAIN_Y, 5.1), (0, FORE_Y, 3.15)], 0.007, rope, pivot)
    line('main topgallant stay', [(0, MAIN_Y, 6.1), (0, FORE_Y, 4.75)], 0.006, rope, pivot)
    line('fore stay', [(0, FORE_Y, 3.15), (0, stem + 0.3, 1.25)], 0.009, rope, pivot)
    line('fore topmast stay', [(0, FORE_Y, 4.75), (0, tip, 1.62)], 0.007, rope, pivot)
    line('fore topgallant stay', [(0, FORE_Y, 5.35), (0, tip, 1.62)], 0.006, rope, pivot)
    line('martingale', [(0, tip, 1.62), (0, stem + 0.9, 0.95), (0, stem - 0.3, 1.0)], 0.006, rope, pivot)

    camera_data = bpy.data.cameras.new('camera')
    camera_data.type = 'ORTHO'
    camera_data.ortho_scale = float(os.environ.get('TRADER_ORTHO', '9.6'))
    camera = bpy.data.objects.new('camera', camera_data)
    scene.collection.objects.link(camera)
    camera.rotation_euler = (math.radians(60), 0, math.radians(45))
    camera.location = camera.rotation_euler.to_matrix() @ Vector((0, camera_data.ortho_scale / 4, 40))
    scene.camera = camera
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    scene.collection.objects.link(sun)
    sun.rotation_euler = (0.02, -0.549, 2.051)
    sun.data.energy = 3.0
    sun.data.color = (1, 0.94, 0.84)
    sun.data.angle = math.radians(5)
    world = bpy.data.worlds.new('sky')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (0.65, 0.72, 0.85, 1)
    world.node_tree.nodes['Background'].inputs[1].default_value = 0.4
    scene.world = world
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = False
    scene.render.resolution_x = scene.render.resolution_y = SIZE * 2
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.use_stamp = False
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    out = Path(args.out)
    for rotation in map(int, args.rotations.split(',')):
        pivot.rotation_euler.z = math.radians(rotation - 45)
        path = out / 'idle' / str(rotation) / '0@2x.png'
        path.parent.mkdir(parents=True, exist_ok=True)
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(str(path))
        image.scale(SIZE, SIZE)
        image.save()
        bpy.data.images.remove(image)
        strip_png_text(str(path))


if __name__ == '__main__':
    main()
