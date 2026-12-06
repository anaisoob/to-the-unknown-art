# SPDX-License-Identifier: GPL-2.0-or-later
"""Render "Medieval Tower" by Den (dfomenco), CC BY 4.0, as the settlers' defense tower.

blender -b --factory-startup --disable-autoexec --python development/render_hd_medieval_tower.py -- \
    [original|red] [height in tiles] [out dir] [ground: none|grass|square|rubble]
"""
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'external/uh-gfx/stone-tower-candidates/medieval-tower'
PLINTH = ROOT / 'external/uh-gfx/stone-tower-candidates/medieval-castle-tower/textures/stone_block_wall_diff_1k.jpg'
args = sys.argv[sys.argv.index('--')+1:]
roof = args[0] if args else 'red'
height = float(args[1]) if len(args) > 1 else 4.4
out = Path(args[2]) if len(args) > 2 else SOURCE / 'native'
out.mkdir(parents=True, exist_ok=True)
ground = args[3] if len(args) > 3 else 'rubble'
sys.path.insert(0, str(ROOT / 'development'))
import tower_base  # noqa: E402

gltf = SOURCE / 'gltf/scene.gltf'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(gltf))
scene = bpy.context.scene
meshes = [o for o in scene.objects if o.type == 'MESH']
corners = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
low = Vector([min(v[i] for v in corners) for i in range(3)])
high = Vector([max(v[i] for v in corners) for i in range(3)])
factor = height/(high.z-low.z)
norm = Matrix.Scale(factor, 4) @ Matrix.Translation(-Vector(((low.x+high.x)/2, (low.y+high.y)/2, low.z)))
base = {}
for o in meshes:
    world = o.matrix_world.copy()
    o.parent = None
    base[o.name] = norm @ world


def tint(name, colour, value, saturation):
    """Multiply the source's base colour."""
    tree = bpy.data.materials[name].node_tree
    socket = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color']
    hsv = tree.nodes.new('ShaderNodeHueSaturation')
    hsv.inputs['Saturation'].default_value = saturation
    hsv.inputs['Value'].default_value = value
    tree.links.new(socket.links[0].from_socket, hsv.inputs['Color'])
    mix = tree.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.blend_type = 'MULTIPLY'
    mix.inputs[0].default_value = 1
    tree.links.new(hsv.outputs[0], mix.inputs[6])
    mix.inputs[7].default_value = (*colour, 1)
    tree.links.new(mix.outputs[2], socket)


if roof == 'red':
    tint('Roof_MT', (.85, .27, .14), 2.2, .2)
# the ground round the foot (tower_base.py)
for o in tower_base.build(ground, tower_base.foot_radius(meshes, base), PLINTH, (.9, .88, .85)):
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
sources = sorted(p for p in (SOURCE / 'gltf').rglob('*') if p.is_file())
sources += tower_base.sources(ground, PLINTH)
(out / 'manifest.json').write_text(json.dumps({
    'ground': ground, 'roof': roof, 'height': height, 'frames': frames,
    'sources': {tower_base.relative(p): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sources}}, indent=2)+'\n')
