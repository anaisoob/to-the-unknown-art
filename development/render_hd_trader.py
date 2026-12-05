# SPDX-License-Identifier: GPL-2.0-or-later
"""Render the free trader's original procedural merchant brig in Blender.

blender -b --python development/render_hd_trader.py -- --out build/trader \
    --model-out /path/to/trader.blend
"""

import argparse
import sys
from math import cos, pi, radians, sin
from pathlib import Path
from random import Random

import bpy
from mathutils import Vector

HEADINGS = range(0, 360, 45)
STERN, BOW, HALF_BEAM = -3.1, 2.46, 0.79
FORE, MAIN = 1.16, -1.02
MASTS = {FORE: (5.47, 3.12), MAIN: (6.09, 3.54)}
RNG = Random(91061)


def material(name, color, grain=0, cloth=False):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    link = mat.node_tree.links.new
    shader = nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = .88 if cloth else .73
    if not grain:
        return mat
    coords = nodes.new("ShaderNodeTexCoord")
    stretch = nodes.new("ShaderNodeVectorMath")
    stretch.operation = "MULTIPLY"
    stretch.inputs[1].default_value = (1.25, 0.16, 1.05) if not cloth else (2.25, 1.30, 0.59)
    link(coords.outputs["Object"], stretch.inputs[0])
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = grain
    noise.inputs["Detail"].default_value = 3
    link(stretch.outputs[0], noise.inputs["Vector"])
    tone = nodes.new("ShaderNodeValToRGB")
    link(noise.outputs["Fac"], tone.inputs[0])
    tone.color_ramp.elements[0].color = (*(c * .66 for c in color), 1)
    tone.color_ramp.elements[1].color = (*(c * 1.22 for c in color), 1)
    output = tone.outputs[0]
    if cloth:
        wear = nodes.new("ShaderNodeTexNoise")
        wear.inputs["Scale"].default_value = 2.0
        wear.inputs["Detail"].default_value = 2.0
        wear.inputs["Roughness"].default_value = .58
        link(stretch.outputs[0], wear.inputs["Vector"])
        stain = nodes.new("ShaderNodeValToRGB")
        stain.color_ramp.elements[0].position = .27
        stain.color_ramp.elements[0].color = (.57, .51, .42, 1)
        stain.color_ramp.elements[1].position = .72
        stain.color_ramp.elements[1].color = (1, .98, .93, 1)
        link(wear.outputs["Fac"], stain.inputs[0])
        worn_canvas = nodes.new("ShaderNodeMixRGB")
        worn_canvas.blend_type = "MULTIPLY"
        worn_canvas.inputs[0].default_value = .62
        link(output, worn_canvas.inputs[1])
        link(stain.outputs[0], worn_canvas.inputs[2])
        output = worn_canvas.outputs[0]
        dark = nodes.new("ShaderNodeMixRGB")
        dark.blend_type = "MULTIPLY"
        dark.inputs[2].default_value = (.57, .54, .49, 1)
        link(nodes.new("ShaderNodeNewGeometry").outputs["Backfacing"], dark.inputs[0])
        link(output, dark.inputs[1])
        output = dark.outputs[0]
    link(output, shader.inputs["Base Color"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = .14 if cloth else .24
    bump.inputs["Distance"].default_value = .012
    if cloth:
        weave = nodes.new("ShaderNodeTexNoise")
        weave.inputs["Scale"].default_value = 110
        weave.inputs["Detail"].default_value = 1
        link(coords.outputs["Object"], weave.inputs["Vector"])
        bump.inputs["Distance"].default_value = .003
        link(weave.outputs["Fac"], bump.inputs["Height"])
        translucent = nodes.new("ShaderNodeBsdfTranslucent")
        link(worn_canvas.outputs[0], translucent.inputs["Color"])
        scattering = nodes.new("ShaderNodeMixShader")
        scattering.inputs[0].default_value = .085
        link(shader.outputs["BSDF"], scattering.inputs[1])
        link(translucent.outputs["BSDF"], scattering.inputs[2])
        link(scattering.outputs[0], nodes["Material Output"].inputs["Surface"])
    else:
        link(noise.outputs["Fac"], bump.inputs["Height"])
    link(bump.outputs["Normal"], shader.inputs["Normal"])
    return mat


def mesh(name, vertices, faces, materials, indices=None, smooth=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = hull_root
    for mat in materials:
        data.materials.append(mat)
    for face in data.polygons:
        face.use_smooth = smooth
        if indices is not None:
            face.material_index = indices[face.index]
    return obj


def tube(name, points, radius, mat):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.bevel_depth = radius
    data.bevel_resolution = 2
    spline = data.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for target, point in zip(spline.points, points):
        target.co = (*point, 1)
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = hull_root
    data.materials.append(mat)
    return obj


def box(name, pos, dimensions, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=pos)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.parent = hull_root
    obj.data.materials.append(mat)
    bevel = obj.modifiers.new("Soft edges", "BEVEL")
    bevel.width = .012
    bevel.segments = 2
    obj.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    return obj


def spar(name, a, b, rad_a, rad_b, mat, sides=12):
    delta = Vector(b) - Vector(a)
    bpy.ops.mesh.primitive_cone_add(
        vertices=sides, radius1=rad_a, radius2=rad_b, depth=delta.length,
        location=(Vector(a) + Vector(b)) / 2,
    )
    obj = bpy.context.object
    obj.name = name
    obj.rotation_euler = delta.to_track_quat("Z", "Y").to_euler()
    obj.parent = hull_root
    obj.data.materials.append(mat)
    for face in obj.data.polygons:
        face.use_smooth = len(face.vertices) == 4
    return obj


def station(t, height, side=1):
    """Plan and section of the hull at a station and a fractional height."""
    if t < .63:
        beam = HALF_BEAM * (.68 + .32 * sin(pi * min(t / .52, 1) / 2))
    else:
        beam = HALF_BEAM * max(0, 1 - ((t - .63) / .37) ** 2) ** .64
    z_top = .78 + .19 * (1 - t) ** 4 + .20 * t ** 5
    bottom = .015 + .21 * max(0, (t - .75) / .25) ** 2 + .08 * (1 - t) ** 8
    width = beam * (.55 + .49 * sin(pi * height * .74))
    y = STERN + (BOW - STERN) * t + (.13 * t ** 7 - .09 * (1 - t) ** 8) * height
    return side * width, y, bottom + (z_top - bottom) * height


def ship_body(m):
    courses = (0, .13, .29, .45, .56, .64, .75, .88, 1)
    skin = [*m["planks"], m["green"], m["cream"]]
    n = 48
    vertices, faces, colors = [], [], []
    for side in (-1, 1):
        for course, (low, high) in enumerate(zip(courses, courses[1:])):
            start = len(vertices)
            for i in range(n + 1):
                t = i / n
                vertices.extend((station(t, low, side), station(t, high, side)))
            for i in range(n):
                base = start + i * 2
                face = (base, base + 2, base + 3, base + 1)
                faces.append(face if side == 1 else tuple(reversed(face)))
                colors.append({4: 6, 5: 5}.get(course, (i // 12 + course) % 5))
    mesh("Oak hull with painted sheer strake", vertices, faces, skin, colors, smooth=True)
    for side in (-1, 1):
        for height, depth, mat in (
            (.56, .012, m["cream"]), (.75, .012, m["cream"]),
            (.39, .027, m["iron_wood"]), (1, .035, m["rail"]),
        ):
            tube("Wale and mouldings", [station(i / n, height, side) for i in range(n + 1)], depth, mat)
        for t in (.05, .13, .25, .35, .45, .55, .65, .75, .87, .94):
            top = Vector(station(t, 1, side))
            top.x *= .966
            spar("Bulwark timber", (top.x * .98, top.y, .62), top, .027, .023, m["rail"], 8)
    transom = [station(0, h, -1) for h in courses] + [station(0, h, 1) for h in reversed(courses)]
    mesh("Raked transom", transom, [tuple(range(len(transom)))], [m["planks"][1]])
    tube("Taffrail", [station(0, 1, -1), (0, STERN - .09, .995), station(0, 1)], .037, m["rail"])
    tube("Transom lower moulding", [station(0, .61, -1), station(0, .61)], .023, m["cream"])
    tube("Keel and stem", [(0, station(i / n, 0)[1], station(i / n, 0)[2]) for i in range(n + 1)]
         + [station(1, .42), station(1, .73), station(1, 1)], .039, m["iron_wood"])

    # A polygonal deck strip follows the inward face of the bulwark.
    rim = []
    for i in range(n + 1):
        x, y, _ = station(i / n, .91)
        rim.append((max(0, x - .054), y, .61 + .085 * (1 - i / n) ** 5))
    deck_vertices = rim + [(-x, y, z) for x, y, z in reversed(rim)]
    mesh("Deck beneath plank seams", deck_vertices, [tuple(reversed(range(len(deck_vertices))))], [m["rail"]])
    # Longitudinal planks with staggered butt joints and tapered outer edges.
    planks, plank_faces, shades = [], [], []
    for lane in range(-6, 7):
        left = lane * .123 - .058
        right = lane * .123 + .058
        for start in range(-16 + 4 * (lane % 3), n, 16):
            first, last = max(0, start), min(n, start + 16)
            if first >= last:
                continue
            base = len(planks)
            for i in range(first, last + 1):
                width, y, z = rim[i]
                lo = max(-width, min(width, left))
                hi = max(-width, min(width, right))
                planks.extend(((lo, y, z + .009), (hi, y, z + .009)))
            shade = RNG.randrange(len(m["deck"]))
            for i in range(last - first):
                a = base + 2 * i
                if planks[a][0] == planks[a + 1][0] and planks[a + 2][0] == planks[a + 3][0]:
                    continue
                plank_faces.append((a, a + 1, a + 3, a + 2))
                shades.append(shade)
    mesh("Longitudinal deck planks", planks, plank_faces, m["deck"], shades)

    for x in (-.31, -.105, .105, .31):
        pos_y = STERN - .074
        box("Glazed stern light frame", (x, pos_y, .73), (.166, .058, .162), m["cream"])
        box("Blue-grey stern glass", (x, pos_y - .037, .73), (.117, .018, .112), m["glass"])
        box("Window mullion", (x, pos_y - .049, .73), (.014, .012, .115), m["rail"])
    blade = [(STERN - .18, .07), (STERN - .39, .13), (STERN - .36, .34),
             (STERN - .17, .45), (STERN - .14, .75), (STERN - .08, .74)]
    rudder = [(side * .045, y, z) for side in (-1, 1) for y, z in blade]
    faces = [(0, 1, 2, 3, 4, 5), (11, 10, 9, 8, 7, 6)]
    for i in range(6):
        nxt = (i + 1) % 6
        faces.append((i, nxt, nxt + 6, i + 6))
    mesh("Tapered stern rudder", rudder, faces, [m["iron_wood"]])
    for z in (.23, .42, .61):
        tube("Rudder pintle", [(-.042, STERN - .17, z), (0, STERN - .20, z),
                             (.042, STERN - .17, z)], .016, m["iron"])
    for side in (-1, 1):
        tube("Head rail", [station(.86, .94, side), (side * .26, BOW - .04, .94),
                          (side * .09, BOW + .39, 1.01)], .022, m["cream"])
        tube("Anchor stock and flukes", [(side * .57, 1.97, .87), (side * .61, 1.98, .36),
                                        (side * .59, 2.14, .38)], .024, m["iron"])
        tube("Anchor stock", [(side * .59, 1.81, .77), (side * .61, 2.13, .77)], .023, m["iron"])


def cargo(m):
    for y, length in ((.09, .83), (-1.95, .53)):
        box("Cargo hatch coaming", (0, y, .71), (.88, length, .15), m["rail"])
        box("Hatch recess", (0, y, .79), (.75, length - .09, .025), m["iron_wood"])
        for x in (-.31, -.19, -.07, .05, .17, .29):
            box("Hatch grating", (x, y, .811), (.037, length - .115, .022), m["planks"][3])
    for x, y in ((-.48, -.51), (.49, -.62), (.44, .75), (-.41, -.23)):
        box("Lashed cargo crate", (x, y, .75), (.26, .29, .24), m["deck"][1])
        for offset in (-.08, .08):
            tube("Cargo lashing", [(x + offset, y - .17, .64), (x + offset, y - .15, .875),
                                  (x + offset, y + .15, .875), (x + offset, y + .17, .64)], .009, m["hemp"])
    for x, y in ((.5, 1.41), (.47, 1.66), (-.47, 1.37), (.43, -1.71)):
        for za, zb, r0, r1 in ((.63, .73, .092, .112), (.73, .86, .112, .112), (.86, .93, .112, .089)):
            spar("Staved barrel", (x, y, za), (x, y, zb), r0, r1, m["planks"][2], 12)
        for z in (.724, .861):
            spar("Barrel hoop", (x, y, z - .012), (x, y, z + .012), .113, .113, m["iron"], 12)
    spar("Capstan", (0, .67, .64), (0, .67, .95), .13, .09, m["rail"])
    box("Companionway", (0, -2.57, .83), (.53, .42, .27), m["planks"][3])
    box("Low companionway roof", (0, -2.57, .985), (.59, .46, .06), m["rail"])
    box("Companionway door", (0, -2.34, .814), (.27, .02, .22), m["iron_wood"])
    spar("Tiller", (0, -3.03, .86), (0, -2.72, .87), .026, .019, m["rail"])
    spare = [(0.23 + radius * cos(a), -2.29 + radius * sin(a), .659 + i * .00020)
             for i in range(170) for a, radius in [(i * .17, .015 + i * .00057)]]
    tube("Coil of spare hemp", spare, .009, m["hemp"])


def sail(name, point, mat, thread, edge, flip=False):
    nu, nv = 48, 36
    vertices = [point(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]
    faces = []
    for j in range(nv):
        for i in range(nu):
            k = j * (nu + 1) + i
            face = (k, k + 1, k + nu + 2, k + nu + 1)
            faces.append(tuple(reversed(face)) if flip else face)
    mesh(name, vertices, faces, [mat], smooth=True)
    for i in range(1, 9):
        tube(name + " stitched canvas seam", [point(i / 9, j / nv) for j in range(nv + 1)], .0028, thread)
    for u in (0, 1):
        tube(name + " leech", [point(u, j / nv) for j in range(nv + 1)], .0068, edge)
    for v in (0, 1):
        tube(name + " bolt rope", [point(i / nu, v) for i in range(nu + 1)], .0068, edge)


def mast_axis(mast, z):
    top, hounds = MASTS[mast]
    for (low, fore), (high, aft) in zip(
        ((.55, 0), (hounds + .12, -.095), (top - .38, -.17)),
        ((hounds + .12, -.095), (top - .38, -.17), (top, -.20)),
    ):
        if z <= high:
            y = mast + fore + (aft - fore) * (z - low) / (high - low)
            return Vector((0, y, z))
    raise ValueError(f"No mast at {z}")


def deck_lead(name, origin, side, y, m):
    t = (y - STERN) / (BOW - STERN)
    x = side * (station(t, .91)[0] - .12)
    z = .619 + .085 * (1 - t) ** 5
    peg = Vector((x, y, z + .099))
    base = Vector((x, y, z))
    assert 0 < t < 1 and abs(x) > .27
    box("Belaying pin rack", (x, y, z + .044), (.125, .19, .09), m["rail"])
    spar("Belaying pin", base, peg, .012, .012, m["rail"], 8)
    tube(name, [origin, peg, peg + Vector((0, -.017, -.048))], .0065, m["hemp"])


def block_pendant(name, lower_attachment, upper_attachment, m):
    hook = Vector(lower_attachment)
    start = Vector(upper_attachment)
    block = hook.lerp(start, .08)
    box(name + " block", block, (.064, .052, .08), m["rail"])
    tube(name, [start, block, hook], .0065, m["hemp"])
    return block


def shroud_channel(side, y0, y1, m):
    def plate(y):
        t = (y - STERN) / (BOW - STERN)
        return Vector(station(t, .87, side))

    roots = [plate(y0 + (y1 - y0) * i / 5) for i in range(6)]
    tube("Hull-fitted shroud channel", [root + Vector((side * .036, 0, 0)) for root in roots],
         .049, m["rail"])
    anchors = []
    for root in roots:
        x, y, z = root
        outer = Vector((x + side * .065, y, z))
        base = root + Vector((-side * .025, 0, -.19))
        assert (outer - root).length < .07
        tube("Iron chainplate", [base, root, outer], .016, m["iron"])
        deadeye = outer + Vector((0, 0, .079))
        spar("Lanyard between deadeyes", outer, deadeye, .023, .017, m["tar"], 8)
        spar("Upper deadeye", deadeye - Vector((0, 0, .018)), deadeye + Vector((0, 0, .02)),
             .030, .026, m["rail"], 12)
        anchors.append(deadeye)
    return anchors


def squares(name, mast, courses, m):
    lower_yard = None
    for index, (bottom, top, lower, upper, depth) in enumerate(courses):
        brace = radians(16 + index * 2.5)
        c, s = cos(brace), sin(brace)

        def at(u, v):
            chord = sin(pi * u)
            height = sin(pi * v)
            asymmetry = 2 * u - 1
            course = 1 - index * .12
            trim = chord * (1 - v) ** 2
            width = lower + (upper - lower) * v - .18 * height
            x = (u - .5) * width + .075 * height * course
            # A square sail is held by the yard across its head and by
            # the sheets at its lower corners. Wind pushes the foot forward.
            camber = (1 - v) ** .86 * (.53 + 1.23 * height)
            belly = depth * camber * chord ** .82 * (1 + .38 * asymmetry)
            tension = height * (1 - v) ** .5
            diagonal = sin(pi * (9 * u - 4.2 * v + .35 * index))
            wrinkle = .037 * diagonal * tension * chord * (abs(asymmetry) + .17)
            foot = trim * (.014 * sin(5 * pi * u + index) - .006 * sin(9 * pi * u))
            y = .095 + belly + wrinkle + foot
            z = bottom + (top - bottom) * v + trim * (.118 + .080 * asymmetry) + foot * .55
            return c * x - s * y, mast + .053 * (top - z) + s * x + c * y, z

        title = f"{name} sail {index + 1}"
        sail(title, at, m["canvas"][index], m["seam"], m["edge"], flip=True)
        a, b = Vector(at(0, 1)), Vector(at(1, 1))
        extension = (b - a).normalized() * .14
        spar(title + " yard", a - extension, b + extension, .023, .017, m["rail"])
        center = a.lerp(b, .5)
        axis = mast_axis(mast, top)
        for side in (-1, 1):
            offset = Vector((side * .052, 0, 0))
            tube("Yard parrel", [center + offset, axis + offset, axis], .011, m["tar"])
            clew = Vector(at(0 if side < 0 else 1, 0))
            if lower_yard is None:
                deck_lead("Course sheet", clew, side, mast - .76, m)
            else:
                endpoint = lower_yard[0 if side < 0 else 1]
                block = block_pendant("Upper sail sheet", endpoint, clew, m)
                deck_lead("Sheet fall", block, side, mast - .41 + .16 * index, m)
        lower_yard = a - extension * .45, b + extension * .45


def staysail(name, stay_top, stay_foot, clew, head_fraction, tack_fraction, m, fullness=.17):
    stay_top, stay_foot = map(Vector, (stay_top, stay_foot))
    head = stay_top.lerp(stay_foot, head_fraction)
    tack = stay_top.lerp(stay_foot, tack_fraction)
    head, tack, clew = map(Vector, (head, tack, clew))

    def at(u, v):
        q = clew.lerp(tack, u).lerp(head, .998 * v)
        width = sin(pi * u)
        taper = (1 - v) ** .82
        pressure = width ** .90 * taper * (.39 + 1.20 * sin(pi * v))
        clew_folds = sin(pi * (10 * u - 4.2 * v)) * width * taper * (1 - u) ** 2
        q.x += fullness * pressure * (1.48 - .53 * u) + .030 * clew_folds
        q.z += .063 * width * (1 - v) ** 2
        return tuple(q)

    sail(name, at, m["canvas"][1], m["seam"], m["edge"])
    tube(name + " stay", [stay_top, stay_foot], .008, m["tar"])
    for u in (.19, .48, .77):
        point = head.lerp(tack, u)
        tube("Stay hank", [point + Vector((.018 * cos(a * pi / 6), 0, .018 * sin(a * pi / 6)))
                          for a in range(13)], .0045, m["iron"])
    deck_lead(name + " sheet", clew, 1, min(clew.y - .76, 1.86), m)


def rig(m):
    for mast, name in ((FORE, "Fore"), (MAIN, "Main")):
        top, hounds = MASTS[mast]
        spar(name + " lower mast", (0, mast, .55), (0, mast - .095, hounds + .12), .074, .041, m["rail"])
        spar(name + " topmast", (0, mast - .11, hounds - .26), (0, mast - .17, top - .38), .043, .025, m["rail"])
        spar(name + " cap", (0, mast - .17, top - .61), (0, mast - .20, top), .027, .012, m["rail"])
        spar(name + " fighting top", (0, mast - .085, hounds), (0, mast - .085, hounds + .054),
             .235, .235, m["iron_wood"], 12)
        for side in (-1, 1):
            anchors = shroud_channel(side, mast - .83, mast + .10, m)
            end = mast_axis(mast, hounds) + Vector((side * .045, 0, 0))
            for anchor in anchors[1:]:
                tube("Served shroud", [anchor, end], .0082, m["tar"])
            for row in range(1, 13):
                t = row / 14
                across = [anchor.lerp(end, t) for anchor in anchors[1:]]
                slack = across[2].lerp(across[3], .5)
                slack.z -= .016
                across.insert(3, slack)
                tube("Slightly sagged ratline", across, .0047, m["tar"])
            tube("Topmast backstay", [anchors[0], mast_axis(mast, top - .38)], .007, m["tar"])
            tube("Topmast shroud", [(side * .21, mast - .085, hounds + .026),
                                   mast_axis(mast, top - .43)], .006, m["tar"])

    squares("Fore", FORE, ((1.73, 2.91, 2.14, 1.87, .31), (3.08, 4.30, 1.86, 1.51, .28),
                          (4.45, 5.13, 1.38, 1.03, .22)), m)
    squares("Main", MAIN, ((1.85, 3.13, 2.24, 1.96, .37), (3.30, 4.65, 1.95, 1.62, .32),
                           (4.83, 5.73, 1.46, 1.09, .23)), m)
    tip = (0, 4.56, 1.54)
    spar("Bowsprit", (0, 1.79, .84), (0, 3.83, 1.39), .078, .052, m["rail"])
    spar("Jibboom", (0, 3.23, 1.28), tip, .047, .019, m["rail"])
    stem = Vector(station(1, .32))
    tube("Bobstay", [tip, stem], .009, m["tar"])
    for side in (-1, 1):
        collar = Vector(station(.91, .88, side))
        tube("Bowsprit shroud", [tip, collar], .008, m["tar"])
    boom_root = Vector((0, 3.23, 1.28))
    tip = Vector(tip)
    staysail("Inner jib", mast_axis(FORE, 3.52), boom_root.lerp(tip, .22),
             (0, 2.00, 1.57), .21, .94, m, .24)
    staysail("Flying jib", mast_axis(FORE, 5.34), tip,
             (0, 3.13, 1.87), .30, .95, m, .21)
    staysail("Main staysail", mast_axis(MAIN, 4.29), mast_axis(FORE, 1.12),
             (0, -.15, 1.48), .35, .89, m, .15)
    tube("Main topmast stay", [mast_axis(MAIN, 5.69), mast_axis(FORE, 3.38)], .008, m["tar"])

    def spanker(u, v):
        chord = sin(pi * u)
        height = sin(pi * v)
        belly = .31 * chord ** .81 * height ** .91 * (1.22 - .41 * u)
        folds = .038 * sin(pi * (8.2 * u - 4 * v)) * chord * height * u ** 1.5
        roach = .067 * u ** 5 * height
        y = mast_axis(MAIN, 1.30 + v * 1.29).y - u * (1.98 - .70 * v) - roach
        z = 1.30 + v * (1.29 + .61 * u)
        return belly + folds, y, z

    sail("Gaff spanker", spanker, m["canvas"][0], m["seam"], m["edge"])
    spar("Spanker boom", spanker(0, 0), spanker(1, 0), .039, .017, m["rail"])
    spar("Spanker gaff", spanker(0, 1), spanker(1, 1), .027, .012, m["rail"])
    tube("Gaff peak halyard", [mast_axis(MAIN, 4.04), spanker(.85, 1)], .008, m["tar"])
    tube("Gaff throat halyard", [mast_axis(MAIN, 3.44), spanker(.10, 1)], .007, m["tar"])
    deck_lead("Spanker sheet", spanker(.86, 0), -1, -2.80, m)


def setup():
    scene = bpy.context.scene
    camera_data = bpy.data.cameras.new("Isometric sprite camera")
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = 9.55
    camera = bpy.data.objects.new("Isometric sprite camera", camera_data)
    scene.collection.objects.link(camera)
    camera.rotation_euler = (radians(60), 0, radians(45))
    camera.location = camera.rotation_euler.to_matrix() @ Vector((0, 2.39, 40))
    scene.camera = camera
    sun = bpy.data.objects.new("Late morning sun", bpy.data.lights.new("Late morning sun", "SUN"))
    scene.collection.objects.link(sun)
    sun.rotation_euler = (.02, -.55, 2.05)
    sun.data.energy = 3.05
    sun.data.angle = radians(12)
    sun.data.color = (1, .95, .85)
    world = bpy.data.worlds.new("Pale maritime sky")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (.64, .73, .88, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = .52
    scene.world = world
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.resolution_x = scene.render.resolution_y = 528
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    return scene


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--samples", default=32, type=int)
    parser.add_argument("--rotations", default=",".join(map(str, HEADINGS)))
    parser.add_argument("--model-out", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])

    global hull_root
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    scene = setup()
    hull_root = bpy.data.objects.new("Merchant brig", None)
    scene.collection.objects.link(hull_root)
    m = {
        "planks": [material(f"Oak strake {i}", rgb, 12) for i, rgb in enumerate((
            (.10, .044, .017), (.15, .069, .027), (.21, .107, .042), (.28, .146, .057), (.17, .075, .027),
        ))],
        "deck": [material(f"Deck wood {i}", rgb, 14) for i, rgb in enumerate((
            (.28, .154, .066), (.34, .199, .094), (.27, .144, .064), (.38, .229, .103),
        ))],
        "rail": material("Dark oiled timber", (.154, .069, .026), 12),
        "green": material("Worn bottle-green paint", (.044, .12, .071), 15),
        "cream": material("Faded cream moulding", (.59, .51, .34), 21),
        "iron_wood": material("Tarred timber", (.056, .035, .022), 16),
        "iron": material("Blackened iron", (.058, .065, .067), 24),
        "glass": material("Blue-grey glazing", (.037, .072, .077), 19),
        "canvas": [material(f"Weathered canvas {i}", rgb, 5, cloth=True) for i, rgb in enumerate((
            (.63, .543, .414), (.69, .611, .482), (.727, .656, .535),
        ))],
        "seam": material("Canvas stitching", (.47, .402, .314)),
        "edge": material("Weathered bolt rope", (.46, .387, .280), 20),
        "tar": material("Tarred standing rigging", (.049, .034, .023), 33),
        "hemp": material("Bleached hemp running rigging", (.27, .196, .114), 33),
    }
    ship_body(m)
    cargo(m)
    rig(m)
    scene.cycles.samples = args.samples
    if args.model_out is not None:
        args.model_out.parent.mkdir(parents=True, exist_ok=True)
        scene.render.filepath = "//trader.png"
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(args.model_out.resolve()))
    for heading in map(int, args.rotations.split(",")):
        hull_root.rotation_euler.z = radians(heading - 45)
        output = args.out / "idle" / str(heading) / "0@2x.png"
        output.parent.mkdir(parents=True, exist_ok=True)
        scene.render.filepath = str(output.resolve())
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
