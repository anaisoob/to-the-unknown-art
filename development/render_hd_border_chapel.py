# SPDX-License-Identifier: GPL-2.0-or-later
"""Render Border town chapel (zahir1372, CC BY) with other textures for the citizens.

The source's own Textures.com images are not used: every material is replaced.
Variant d (installed): light stone blocks. c: the stone of the citizens' house.
blender -b --factory-startup --disable-autoexec <blend> --python development/render_hd_border_chapel.py -- [c|d] [out dir]
"""
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'external/uh-gfx/higher-tier-churches/border-town-chapel'
args = sys.argv[sys.argv.index('--')+1:]
variant = args[0] if args else 'd'
out = Path(args[1]) if len(args) > 1 else SOURCE / 'native'
out.mkdir(parents=True, exist_ok=True)
wall, wsize = {
    'c': (ROOT / 'external/uh-gfx/pioneer-static/citizen-house0-resources/stone1512.jpg', 5.0),
    'd': (SOURCE / 'textures/white_sandstone_blocks_02_diff_1k.jpg', 6.0)}[variant]
roof, rsize = SOURCE / 'textures/clay_roof_tiles_03_diff_1k.jpg', 5.0
planks = ROOT / 'external/polyhaven/medieval_wood/medieval_wood_diff_2k.png'
NAVE = .62   # length of the nave, of the source's
TILES = 2.4  # the longer side of the ground plan
PLANK = {'Cube.120', 'Cube.121', 'Cube.122', 'Cube.123', 'Cube.124', 'Cube.126', 'Cube.129'}
sc = bpy.context.scene
sc.use_nodes = False
for o in list(bpy.data.objects):
    if o.type != 'MESH' or o.name.startswith('Cylinder') or o.name in PLANK or o.name == 'Plane':
        bpy.data.objects.remove(o)
meshes = [o for o in bpy.data.objects if o.type == 'MESH']


def material(nm, path, value=1.0, sat=1.0, gamma=1.0, tint=(1, 1, 1)):
    m = bpy.data.materials.new(nm)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = next(x for x in n if x.type == 'BSDF_PRINCIPLED')
    b.inputs['Roughness'].default_value = .9
    t = n.new('ShaderNodeTexImage')
    t.image = bpy.data.images.load(str(path))
    h = n.new('ShaderNodeHueSaturation')
    h.inputs['Value'].default_value = value
    h.inputs['Saturation'].default_value = sat
    g = n.new('ShaderNodeGamma')
    g.inputs[1].default_value = gamma
    k = n.new('ShaderNodeMix')
    k.data_type = 'RGBA'
    k.blend_type = 'MULTIPLY'
    k.inputs[0].default_value = 1
    k.inputs[7].default_value = (*tint, 1)
    bump = n.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .6
    bump.inputs['Distance'].default_value = .02
    l.new(t.outputs[0], g.inputs[0])
    l.new(g.outputs[0], h.inputs['Color'])
    l.new(h.outputs[0], k.inputs[6])
    l.new(k.outputs[2], b.inputs['Base Color'])
    l.new(t.outputs[0], bump.inputs['Height'])
    l.new(bump.outputs[0], b.inputs['Normal'])
    return m


W = material('W', wall, *((.98, .9, 1.25, (1.0, .96, .88)) if variant == 'd' else (1.0, .9, 1.0)))
R = material('R', roof, .9, 1.15, 1.2, (1, .72, .62))
P = material('P', planks)
size = {'Stone': wsize, 'Saqf': rsize}
for o in meshes:
    me = o.data = o.data.copy()
    me.transform(o.matrix_world)
    o.parent = None
    o.matrix_world = Matrix.Identity(4)
    for v in me.vertices:  # a shorter nave
        if v.co.x < .5:
            v.co.x = .5+(v.co.x-.5)*NAVE
    uv = me.uv_layers.new(name='box')
    me.uv_layers.active = uv
    uv.active_render = True
    names = [s.material.name if s.material else '' for s in o.material_slots]
    for p in me.polygons:
        n = p.normal
        u = Vector((0, 0, 1)).cross(n)
        u = u.normalized() if u.length > .05 else Vector((1, 0, 0))
        v = n.cross(u)
        s = size.get(names[p.material_index], 2.0)
        for i in p.loop_indices:
            c = me.vertices[me.loops[i].vertex_index].co
            uv.data[i].uv = (c.dot(u)/s, c.dot(v)/s)
    for s in o.material_slots:
        s.material = {'Stone': W, 'Saqf': R}.get(s.material.name, P)
pts = [v.co for o in meshes for v in o.data.vertices]
lo = Vector([min(p[i] for p in pts) for i in range(3)])
hi = Vector([max(p[i] for p in pts) for i in range(3)])
f = TILES/max(hi.x-lo.x, hi.y-lo.y)
norm = Matrix.Scale(f, 4) @ Matrix.Translation(-Vector(((lo.x+hi.x)/2, (lo.y+hi.y)/2, 0)))
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = 48
sc.cycles.use_denoising = False
sc.cycles.seed = 42
sc.cycles.filter_width = 1.0
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 512, 640, 100
sc.render.film_transparent = True
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA'
sc.render.image_settings.color_depth = '8'
sc.render.image_settings.compression = 90
sc.view_settings.view_transform = 'Standard'
sc.view_settings.look = 'None'
sc.view_settings.exposure = .15
sc.view_settings.gamma = 1
world = bpy.data.worlds.new('sky')
sc.world = world
world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (.78, .8, .84, 1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value = .7
sd = bpy.data.lights.new('sun', 'SUN')
sd.energy, sd.angle = 2.4, .12
sun = bpy.data.objects.new('sun', sd)
sc.collection.objects.link(sun)
sun.rotation_euler = (math.radians(25), math.radians(-25), math.radians(-35))
cd = bpy.data.cameras.new('cam')
cam = bpy.data.objects.new('cam', cd)
sc.collection.objects.link(cam)
sc.camera = cam
cam.location = (8, -8, 6.531972647)
cam.rotation_euler = (-cam.location).to_track_quat('-Z', 'Y').to_euler()
cd.type, cd.ortho_scale, cd.shift_y = 'ORTHO', 640/(64*math.sqrt(2)), .3
bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, -.003))
bpy.context.object.is_shadow_catcher = True
frames = {}
for i, a in enumerate((45, 135, 225, 315)):
    for o in meshes:
        o.matrix_world = Matrix.Rotation(math.radians(90*i), 4, 'Z') @ norm
    sc.render.filepath = str(out / ('%d@2x.png' % a))
    bpy.ops.render.render(write_still=True)
    frames[a] = hashlib.sha256((out / ('%d@2x.png' % a)).read_bytes()).hexdigest()
sources = [Path(bpy.data.filepath), wall, roof, planks]
(out / 'manifest.json').write_text(json.dumps({
    'variant': variant, 'tiles': TILES, 'nave': NAVE, 'frames': frames,
    'sources': {str(p.resolve().relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sources}}, indent=2)+'\n')
