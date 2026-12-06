# SPDX-License-Identifier: GPL-2.0-or-later
"""Render "Medieval castle tower" by PineStudio (CC0) as the citizens' defense tower.

Only the tower's mesh is used; its brick image (cgtextures.com) is replaced.
blender -b --factory-startup --disable-autoexec <tower.blend> --python development/render_hd_castle_tower.py -- \
    [sandstone|house|blocks|slates] [height in tiles] [out dir] [ground: none|grass|square|rubble]
"""
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'external/uh-gfx/stone-tower-candidates/medieval-castle-tower'
args = sys.argv[sys.argv.index('--')+1:]
stone = args[0] if args else 'sandstone'
height = float(args[1]) if len(args) > 1 else 3.3
out = Path(args[2]) if len(args) > 2 else SOURCE / 'native'
out.mkdir(parents=True, exist_ok=True)
ground = args[3] if len(args) > 3 else 'rubble'
sys.path.insert(0, str(ROOT / 'development'))
import tower_base  # noqa: E402

# image, size of the image in units of the source (the tower is 3.5 high), value, saturation, gamma, tint
image, size, value, saturation, gamma, colour = {
    'sandstone': (SOURCE / 'textures/white_sandstone_blocks_02_diff_1k.jpg', 1.6, .98, .9, 1.25, (1, .96, .88)),
    'house': (ROOT / 'external/uh-gfx/pioneer-static/citizen-house0-resources/stone1512.jpg', 1.6, 1, .9, 1, (1, 1, 1)),
    'blocks': (SOURCE / 'textures/medieval_blocks_05_diff_1k.jpg', 1.6, 1.3, .6, 1, (1, .97, .92)),
    'slates': (SOURCE / 'textures/castle_wall_slates_diff_1k.jpg', 2.4, 1.3, .7, 1, (1, .97, .92))}[stone]
scene = bpy.context.scene
scene.use_nodes = False
for o in list(bpy.data.objects):
    if o.name != 'tower':
        bpy.data.objects.remove(o)
meshes = [bpy.data.objects['tower']]
meshes[0].data.transform(meshes[0].matrix_world)  # the object is scaled
meshes[0].matrix_world = Matrix.Identity(4)
corners = [v.co for o in meshes for v in o.data.vertices]
low = Vector([min(v[i] for v in corners) for i in range(3)])
high = Vector([max(v[i] for v in corners) for i in range(3)])
factor = height/(high.z-low.z)
# centred on its foot, not on its bounding box: the battlements lean out unevenly, and the
# plinth (tower_base.py) is centred on the origin
foot = [c for c in corners if (c.z-low.z)*factor < .15]
centre = [(min(c[i] for c in foot)+max(c[i] for c in foot))/2 for i in (0, 1)]
norm = Matrix.Scale(factor, 4) @ Matrix.Translation(-Vector((centre[0], centre[1], low.z)))
base = {o.name: norm for o in meshes}
# image round the axis and up the wall, flat on the horizontal faces
mesh = meshes[0].data
mean = [(min(v.co[i] for v in mesh.vertices)+max(v.co[i] for v in mesh.vertices))/2 for i in (0, 1)]
uv = mesh.uv_layers.new(name='stone')
mesh.uv_layers.active = uv
uv.active_render = True
round_count = max(1, round(2*math.pi*.8/size))  # the image closes round the wall
for p in mesh.polygons:
    first = None
    for i in p.loop_indices:
        c = mesh.vertices[mesh.loops[i].vertex_index].co
        if abs(p.normal.z) > .75:
            uv.data[i].uv = (c.x/size, c.y/size)
            continue
        turn = math.atan2(c.y-mean[1], c.x-mean[0])/(2*math.pi)
        if first is None:
            first = turn
        turn += round(first-turn)
        uv.data[i].uv = (turn*round_count, c.z/size)
material = bpy.data.materials.new('stone')
material.use_nodes = True
nodes, links = material.node_tree.nodes, material.node_tree.links
shader = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
shader.inputs['Roughness'].default_value = .9
texture = nodes.new('ShaderNodeTexImage')
texture.image = bpy.data.images.load(str(image))
power = nodes.new('ShaderNodeGamma')
power.inputs[1].default_value = gamma
hsv = nodes.new('ShaderNodeHueSaturation')
hsv.inputs['Saturation'].default_value = saturation
hsv.inputs['Value'].default_value = value
mix = nodes.new('ShaderNodeMix')
mix.data_type = 'RGBA'
mix.blend_type = 'MULTIPLY'
mix.inputs[0].default_value = 1
mix.inputs[7].default_value = (*colour, 1)
bump = nodes.new('ShaderNodeBump')
bump.inputs['Strength'].default_value = .6
bump.inputs['Distance'].default_value = .02
links.new(texture.outputs[0], power.inputs[0])
links.new(power.outputs[0], hsv.inputs['Color'])
links.new(hsv.outputs[0], mix.inputs[6])
links.new(mix.outputs[2], shader.inputs['Base Color'])
links.new(texture.outputs[0], bump.inputs['Height'])
links.new(bump.outputs[0], shader.inputs['Normal'])
mesh.materials.clear()
mesh.materials.append(material)
# the ground round the foot (tower_base.py)
for o in tower_base.build(ground, tower_base.foot_radius(meshes, base), image, colour):
    meshes.append(o)
    base[o.name] = o.matrix_world.copy()
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 64
scene.cycles.use_denoising = False
scene.cycles.seed = 42
scene.cycles.filter_width = 1.0
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 640, 896, 100
scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.render.image_settings.color_depth = '8'
scene.render.image_settings.compression = 90
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'None'
scene.view_settings.exposure = .15
scene.view_settings.gamma = 1
world = bpy.data.worlds.new('sky')
scene.world = world
world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (.78, .8, .84, 1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value = .7
sun_data = bpy.data.lights.new('sun', 'SUN')
sun_data.energy, sun_data.angle = 2.4, .12
sun = bpy.data.objects.new('sun', sun_data)
scene.collection.objects.link(sun)
sun.rotation_euler = (math.radians(25), math.radians(-25), math.radians(-35))
camera_data = bpy.data.cameras.new('camera')
camera = bpy.data.objects.new('camera', camera_data)
scene.collection.objects.link(camera)
scene.camera = camera
camera.location = (8, -8, 6.531972647)
camera.rotation_euler = (-camera.location).to_track_quat('-Z', 'Y').to_euler()
camera_data.type = 'ORTHO'
camera_data.ortho_scale = 896/(64*math.sqrt(2))
camera_data.shift_y = (896-640/4)/896-.5
bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, -.003))
bpy.context.object.is_shadow_catcher = True
frames = {}
for index, angle in enumerate((45, 135, 225, 315)):
    for o in meshes:
        o.matrix_world = Matrix.Rotation(math.radians(90*index), 4, 'Z') @ base[o.name]
    path = out / ('%d@2x.png' % angle)
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    frames[angle] = hashlib.sha256(path.read_bytes()).hexdigest()
sources = [Path(bpy.data.filepath).resolve(), image]
sources += tower_base.sources(ground, image)
(out / 'manifest.json').write_text(json.dumps({
    'ground': ground, 'stone': stone, 'height': height, 'frames': frames,
    'sources': {tower_base.relative(p): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sources}}, indent=2)+'\n')
