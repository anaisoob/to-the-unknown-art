# SPDX-License-Identifier: GPL-2.0-or-later
"""The ground round a defense tower's foot, so it does not stand bare on the grass.

Used by render_hd_medieval_tower.py and render_hd_castle_tower.py (Blender 4.5): build()
adds the objects round a tower that stands at the origin on z = 0, one unit = one tile,
inside its 2x2 tiles. Variants (the user chose rubble for both towers, 2026-12-06):
  grass   trodden earth round the foot, a ring of grass tufts, a few stones
  square  a low square stone plinth under the tower, grass along its edges
  rubble  a low round plinth, earth, scattered stones and grass towards the corners
Stones: Poly Haven rock_moss_set_01/02 (CC0); earth: Poly Haven dirt (CC0); plinth: the
stone image given by the caller. Fixed seeds: the same picture on every run.
"""
import math
import random
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
HAVEN = ROOT / 'external/polyhaven'
ROCKS = (HAVEN / 'rock_moss_set_01/rock_moss_set_01_1k.blend',
         HAVEN / 'rock_moss_set_02/rock_moss_set_02_1k.blend')
VARIANTS = ('none', 'grass', 'square', 'rubble')
EDGE = .94  # plinths and stones stay inside the 2x2 tiles
SOFT = 1.15  # earth fading out and grass may reach a little over their edge


def foot_radius(objects, matrices):
    """The tower's radius at its foot (vertices up to 0.15 above the ground)."""
    radius = 0
    for o in objects:
        m = matrices[o.name]
        for v in o.data.vertices:
            c = m @ v.co
            if c.z < .15:
                radius = max(radius, math.hypot(c.x, c.y))
    return radius


def _image_material(name, image, scale, value=1., colour=(1, 1, 1), alpha_attribute=None):
    """An image laid on the object from above and the sides (box projection)."""
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    shader.inputs['Roughness'].default_value = .95
    coords = nodes.new('ShaderNodeTexCoord')
    mapping = nodes.new('ShaderNodeMapping')
    mapping.inputs['Scale'].default_value = (scale, scale, scale)
    texture = nodes.new('ShaderNodeTexImage')
    texture.image = bpy.data.images.load(str(image), check_existing=True)
    texture.projection = 'BOX'
    texture.projection_blend = .3
    links.new(coords.outputs['Object'], mapping.inputs[0])
    links.new(mapping.outputs[0], texture.inputs[0])
    hsv = nodes.new('ShaderNodeHueSaturation')
    hsv.inputs['Value'].default_value = value
    mix = nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.blend_type = 'MULTIPLY'
    mix.inputs[0].default_value = 1
    mix.inputs[7].default_value = (*colour, 1)
    links.new(texture.outputs[0], hsv.inputs['Color'])
    links.new(hsv.outputs[0], mix.inputs[6])
    links.new(mix.outputs[2], shader.inputs['Base Color'])
    bump = nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .5
    bump.inputs['Distance'].default_value = .01
    links.new(texture.outputs[0], bump.inputs['Height'])
    links.new(bump.outputs[0], shader.inputs['Normal'])
    if alpha_attribute:
        fade = nodes.new('ShaderNodeAttribute')
        fade.attribute_name = alpha_attribute
        noise = nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 9
        ramp = nodes.new('ShaderNodeMath')
        ramp.operation = 'MULTIPLY'
        links.new(fade.outputs['Fac'], ramp.inputs[0])
        boost = nodes.new('ShaderNodeMath')
        boost.operation = 'MULTIPLY_ADD'
        boost.inputs[1].default_value = 1.6
        boost.inputs[2].default_value = -.15
        links.new(noise.outputs['Fac'], boost.inputs[0])
        links.new(boost.outputs[0], ramp.inputs[1])
        clamp = nodes.new('ShaderNodeClamp')
        links.new(ramp.outputs[0], clamp.inputs[0])
        links.new(clamp.outputs[0], shader.inputs['Alpha'])
    return material


def _link(name, mesh, material):
    o = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(o)
    mesh.materials.append(material)
    return o


def earth(rng, inner, outer, colour=(1, .93, .82)):
    """A patch of trodden earth: solid up to inner, fading out irregularly to outer."""
    bm = bmesh.new()
    layer = bm.verts.layers.float_color.new('fade')
    centre = bm.verts.new((0, 0, .004))
    rings = []
    count = 72
    wobble = [rng.uniform(.8, 1.15) for _ in range(9)]
    for radius, fade, edge in ((inner, 1., EDGE), (outer, 0., SOFT)):
        ring = []
        for i in range(count):
            a = 2*math.pi*i/count
            w = sum(wobble[k]*math.cos((k+2)*a+k) for k in range(len(wobble)))/len(wobble)
            r = radius*(1+.18*w)
            x, y = r*math.cos(a), r*math.sin(a)
            s = max(abs(x), abs(y))
            if s > edge:
                x, y = x*edge/s, y*edge/s
            v = bm.verts.new((x, y, .004))
            v[layer] = (fade, fade, fade, 1)
            ring.append(v)
        rings.append(ring)
    centre[layer] = (1, 1, 1, 1)
    for i in range(count):
        j = (i+1) % count
        bm.faces.new((centre, rings[0][i], rings[0][j]))
        bm.faces.new((rings[0][i], rings[1][i], rings[1][j], rings[0][j]))
    mesh = bpy.data.meshes.new('earth')
    bm.to_mesh(mesh)
    material = _image_material('earth', HAVEN / 'dirt/dirt_diff_2k.png', .9, .95, colour, 'fade')
    material.blend_method = 'BLEND'
    return _link('earth', mesh, material)


def grass(rng, spots, name='grass'):
    """Tufts of thin blades; spots: (x, y, height, blades)."""
    bm = bmesh.new()
    shade = bm.verts.layers.float_color.new('shade')
    for x, y, height, blades in spots:
        tone = rng.uniform(-.06, .06)
        for _ in range(blades):
            a = rng.uniform(0, 2*math.pi)
            spread = rng.uniform(0, .035)
            bx, by = x+spread*math.cos(a), y+spread*math.sin(a)
            lean = rng.uniform(.15, .6)*height
            h = height*rng.uniform(.6, 1.1)
            width = rng.uniform(.010, .018)
            side = Vector((-math.sin(a), math.cos(a), 0))*width
            tip = Vector((bx+lean*math.cos(a), by+lean*math.sin(a), h))
            g = .5+tone+rng.uniform(-.08, .08)
            low = (.12*g, .22*g, .05*g, 1)
            high = (.50*g, .70*g, .22*g, 1)
            v1 = bm.verts.new(Vector((bx, by, 0))-side)
            v2 = bm.verts.new(Vector((bx, by, 0))+side)
            v3 = bm.verts.new(tip)
            v1[shade] = v2[shade] = low
            v3[shade] = high
            bm.faces.new((v1, v2, v3))
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    shader.inputs['Roughness'].default_value = .7
    colour = nodes.new('ShaderNodeAttribute')
    colour.attribute_name = 'shade'
    links.new(colour.outputs['Color'], shader.inputs['Base Color'])
    return _link(name, mesh, material)


def ring_spots(rng, inner, outer, count, height=(.10, .20), blades=(9, 16), square=False):
    """Tuft positions between inner and outer (radius or, square, half side)."""
    spots = []
    while len(spots) < count:
        a = rng.uniform(0, 2*math.pi)
        r = inner+(outer-inner)*rng.random()**1.4
        if square:
            x, y = rng.uniform(-outer, outer), rng.uniform(-outer, outer)
            if max(abs(x), abs(y)) < inner:
                continue
        else:
            x, y = r*math.cos(a), r*math.sin(a)
        if max(abs(x), abs(y)) > SOFT-.05:
            continue
        spots.append((x, y, rng.uniform(*height), rng.randint(*blades)))
    return spots


def rocks(rng, places):
    """Poly Haven mossy rocks; places: (x, y, size)."""
    names = []
    for path in ROCKS:
        with bpy.data.libraries.load(str(path)) as (source, target):
            target.objects = list(source.objects)
        names += [o.name for o in target.objects]
    library = {o.name: o for o in bpy.data.objects if o.name in names}
    sources = sorted(library)
    made = []
    for i, (x, y, size) in enumerate(places):
        source = library[rng.choice(sources)]
        o = source.copy()
        o.data = source.data.copy()
        bpy.context.scene.collection.objects.link(o)
        o.matrix_world = Matrix.Identity(4)
        corners = [Vector(c) for c in source.bound_box]
        extent = max(max(c[k] for c in corners)-min(c[k] for c in corners) for k in range(3))
        low = min(c.z for c in corners)
        scale = size/extent
        o.data.transform(Matrix.Translation((x, y, -low*scale-size*.15))
                         @ Matrix.Rotation(rng.uniform(0, 2*math.pi), 4, 'Z')
                         @ Matrix.Scale(scale, 4))
        o.name = 'rock%d' % i
        made.append(o)
    for o in library.values():
        bpy.data.objects.remove(o)
    return made


def rock_places(rng, inner, outer, count, size=(.10, .20)):
    places = []
    while len(places) < count:
        a = rng.uniform(0, 2*math.pi)
        r = rng.uniform(inner, outer)
        x, y = r*math.cos(a), r*math.sin(a)
        if max(abs(x), abs(y)) > EDGE-.08:
            continue
        places.append((x, y, rng.uniform(*size)))
    return places


def plinth(shape, size, height, image, colour):
    """A low stone plinth: round (size = radius) or square (size = half side)."""
    if shape == 'round':
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=size, depth=height,
                                            location=(0, 0, height/2-.01))
    else:
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, height/2-.01))
        bpy.context.object.scale = (2*size, 2*size, height)
        bpy.ops.object.transform_apply(scale=True)
    o = bpy.context.object
    o.name = 'plinth'
    bevel = o.modifiers.new('bevel', 'BEVEL')
    bevel.width, bevel.segments = .025, 2
    o.data.materials.append(_image_material('plinth', image, 2.2, .9, colour))
    return o


def relative(path):
    """path relative to the repository root, also when external/ is a link elsewhere."""
    path = Path(path).resolve()
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return 'external/' + str(path.relative_to((ROOT / 'external').resolve()))


def sources(variant, stone_image):
    """The files a variant is made from (for the render's manifest)."""
    if variant in (None, '', 'none'):
        return []
    return [*ROCKS, HAVEN / 'dirt/dirt_diff_2k.png', Path(__file__)] + (
        [stone_image] if variant in ('square', 'rubble') else [])


def build(variant, radius, stone_image, stone_colour=(1, 1, 1), seed=7):
    """Add the variant's objects round a tower of foot radius `radius`; return them."""
    if variant in (None, '', 'none'):
        return []
    rng = random.Random(seed)
    print('tower foot radius', radius)
    made = []
    if variant == 'grass':
        made.append(earth(rng, radius+.06, SOFT+.1))
        made.append(grass(rng, ring_spots(rng, radius-.02, radius+.2, 60)
                          + ring_spots(rng, radius+.2, SOFT, 30, (.08, .14), (6, 10))))
        made += rocks(rng, rock_places(rng, radius+.02, radius+.12, 6, (.08, .16)))
    elif variant == 'square':
        half = EDGE-.04
        made.append(plinth('square', half, .16, stone_image, stone_colour))
        made.append(earth(rng, half+.01, SOFT+.1))
        made.append(grass(rng, ring_spots(rng, half-.02, SOFT, 70, square=True)))
        made += rocks(rng, [(s*(half+.02), t*(half+.02), rng.uniform(.1, .16))
                            for s, t in ((1, 1), (-1, 1), (1, -1), (-1, -1)) if rng.random() < .75])
    elif variant == 'rubble':
        made.append(plinth('round', min(radius+.1, EDGE), .12, stone_image, stone_colour))
        made.append(earth(rng, radius+.1, SOFT+.1))
        made += rocks(rng, rock_places(rng, radius+.1, radius+.3, 10))
        made.append(grass(rng, ring_spots(rng, radius+.08, SOFT, 80)))
    else:
        raise ValueError(variant)
    return made
