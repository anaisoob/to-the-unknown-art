# SPDX-License-Identifier: GPL-2.0-or-later
"""Render the selected CC BY 4.0 churches with Blender 4.5 Cycles CPU."""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

parser = argparse.ArgumentParser()
parser.add_argument('--asset', choices=('citizens', 'merchants'), required=True)
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
root = Path(__file__).resolve().parents[1] / 'external/uh-gfx/higher-tier-churches'
folder = root / ('citizens-wip-church' if args.asset == 'citizens' else 'merchants-gothic-cathedral')
source = folder / 'gltf/scene.gltf'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(source))
scene = bpy.context.scene
meshes = [o for o in scene.objects if o.type == 'MESH']
assert meshes
corners = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
minimum = Vector([min(v[i] for v in corners) for i in range(3)])
maximum = Vector([max(v[i] for v in corners) for i in range(3)])
center = Vector(((minimum.x+maximum.x)/2, (minimum.y+maximum.y)/2, minimum.z))
# Retain the architectural proportions. Cathedral is visually broader at the
# later tier. The gameplay footprint remains the existing 2x2 pavilion.
ground_extent = 2.75 if args.asset == 'citizens' else 3.4
factor = ground_extent / max(maximum.x-minimum.x, maximum.y-minimum.y)
base_adaptation = None
base_meshes = []
if args.asset == 'citizens':
    # The source is mounted on a deep display pedestal. Keep its paving and
    # textures, but compress only those two primitives into a ground-level pad.
    # The church body keeps its original proportions and is lowered to the pad.
    base_names = {'Plane.010_Dirt_0', 'Plane.010_Wall_Stone_2_0'}
    base_meshes = [o for o in meshes if o.name in base_names]
    assert {o.name for o in base_meshes} == base_names
    base_corners = [o.matrix_world @ Vector(c) for o in base_meshes for c in o.bound_box]
    bottom = min(v.z for v in base_corners)
    top = max(v.z for v in base_corners)
    pad_height = .012
    original_height = (top-bottom)*factor
    assert original_height > pad_height
    center.z = top - pad_height/factor
    base_adaptation = {'objects': sorted(base_names), 'source_bottom': bottom,
                       'source_top': top, 'original_height_tile_units': original_height,
                       'flat_height_tile_units': pad_height,
                       'hidden_in_render': True,
                       'body_geometry_preserved': True}
    # the pad is not rendered: the body stands in the middle of the footprint
    body = [o.matrix_world @ Vector(c) for o in meshes if o not in base_meshes for c in o.bound_box]
    center.x = (min(v.x for v in body)+max(v.x for v in body))/2
    center.y = (min(v.y for v in body)+max(v.y for v in body))/2
normalise = Matrix.Scale(factor, 4) @ Matrix.Translation(-center)
originals = {o.name: o.matrix_world.copy() for o in meshes}
for o in meshes:
    o.parent = None
    o.matrix_world = normalise @ originals[o.name]
if base_adaptation:
    lower = (base_adaptation['source_bottom']-center.z)*factor
    compression = pad_height/original_height
    flatten = Matrix.Diagonal((1, 1, compression, 1))
    flatten.translation.z = -lower*compression
    for o in base_meshes:
        o.matrix_world = flatten @ o.matrix_world
transforms = {o.name: o.matrix_world.copy() for o in meshes}


def adapt(name, tint, value=1.0, saturation=1.0):
    """Multiply the base colour of a source material by a tint."""
    nodes, links = bpy.data.materials[name].node_tree.nodes, bpy.data.materials[name].node_tree.links
    colour = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color']
    hsv = nodes.new('ShaderNodeHueSaturation')
    hsv.inputs['Saturation'].default_value = saturation
    hsv.inputs['Value'].default_value = value
    if colour.links:
        links.new(colour.links[0].from_socket, hsv.inputs['Color'])
    else:
        hsv.inputs['Color'].default_value = colour.default_value
    mix = nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.blend_type = 'MULTIPLY'
    mix.inputs[0].default_value = 1
    links.new(hsv.outputs[0], mix.inputs[6])
    mix.inputs[7].default_value = (*tint, 1)
    links.new(mix.outputs[2], colour)


material_adaptation = None
if args.asset == 'citizens':
    # Approved variant C: warm stone and red roofs, as the houses around it, no pad.
    material_adaptation = {'Wall_Stone_2': ((1.0, .84, .62), 1.25, .5),
                           'Wall_Stone_1': ((1.0, .85, .65), 2.2, 1.0),
                           'Windows': ((1.0, .8, .5), 1.0, 1.0),
                           'Roof_Slate_1': ((.95, .30, .13), 2.4, 0.0),
                           'Roof_Slate_2': ((.95, .30, .13), 2.4, 0.0),
                           'Roof.001': ((.7, .4, .25), 1.2, 1.0)}
    for name, values in material_adaptation.items():
        adapt(name, *values)
    # The transepts' rose windows have every face twice in the same place, rendered black on one side:
    # keep one face of each pair.
    rose = bmesh.new()
    rose_mesh = bpy.data.objects['Plane.014_Rosace_0'].data
    rose.from_mesh(rose_mesh)
    kept, double = set(), []
    for face in rose.faces:
        key = tuple(round(v, 1) for v in face.calc_center_median())
        (double.append if key in kept else kept.add)(face if key in kept else key)
    assert len(double) == len(kept) == 4
    bmesh.ops.delete(rose, geom=double, context='FACES')
    rose.to_mesh(rose_mesh)
    rose.free()
    for o in base_meshes:
        o.hide_render = True
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 32
scene.cycles.use_denoising = True
scene.cycles.seed = 42
scene.render.threads_mode = 'FIXED'
scene.render.threads = 8
scene.render.resolution_x = 512
scene.render.resolution_y = 640
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'None'
scene.view_settings.exposure = .15 if args.asset == 'citizens' else 0
scene.view_settings.gamma = 1
world = bpy.data.worlds.new('Preview sky')
scene.world = world
world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (.72, .78, .88, 1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value = .7
sun_data = bpy.data.lights.new('Preview sun', 'SUN')
sun_data.energy = 2.2
sun_data.angle = .12
sun = bpy.data.objects.new('Preview sun', sun_data)
scene.collection.objects.link(sun)
sun.rotation_euler = (math.radians(25), math.radians(-25), math.radians(-35))
camera_data = bpy.data.cameras.new('Isometric camera')
camera = bpy.data.objects.new('Isometric camera', camera_data)
scene.collection.objects.link(camera)
scene.camera = camera
camera.location = (8, -8, 6.531972647)
camera.rotation_euler = (-camera.location).to_track_quat('-Z', 'Y').to_euler()
camera_data.type = 'ORTHO'
camera_data.ortho_scale = 640/(64*math.sqrt(2))
camera_data.shift_y = .3
bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, -.003))
plane = bpy.context.object
plane.name = 'Shadow catcher'
plane.is_shadow_catcher = True
out = folder / 'preview-native'
out.mkdir(exist_ok=True)
report = {'source': str(source), 'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
          'asset': args.asset, 'source_bounds': [list(minimum), list(maximum)],
          'normalisation_factor': factor, 'ground_long_axis_in_tile_units': ground_extent,
          'native_pixels': [512, 640], 'logical_pixels': [256, 320],
          'ground_anchor_pixels': [256, 512], 'materials_unchanged': material_adaptation is None,
          'material_adaptation': material_adaptation,
          'base_adaptation': base_adaptation,
          'frames': []}
for index, angle in enumerate((45, 135, 225, 315)):
    rotation = Matrix.Rotation(math.radians(90*index), 4, 'Z')
    for o in meshes:
        o.matrix_world = rotation @ transforms[o.name]
    path = out / (str(angle)+'@2x.png')
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    report['frames'].append({'rotation': angle, 'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
(folder/'preview-manifest.json').write_text(json.dumps(report, indent=2)+'\n')
