# SPDX-License-Identifier: GPL-2.0-or-later
"""Render the approved CC0 stone defense tower C with Blender 4.5 Cycles CPU."""
import hashlib
import json
import math
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

root = Path(__file__).resolve().parents[1] / 'external/uh-gfx/stone-tower-candidates'
source = Path(bpy.data.filepath)
assert source.name == 'Castles & Tiles.blend'
name = 'Cube.025'
label = 'Sam - battlement tower, stone material'
assert name in bpy.data.objects
original_body = bpy.data.objects[name]
assert not original_body.modifiers
matrix = original_body.matrix_world.copy()
mesh = original_body.data.copy()
# Use a fresh scene and object to avoid legacy Blender layer exclusions,
# compositor alpha settings and obsolete object visibility flags.
for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj, do_unlink=True)
scene = bpy.data.scenes.new('Stone tower candidate')
bpy.context.window.scene = scene
body = bpy.data.objects.new('Candidate stone tower', mesh)
scene.collection.objects.link(body)
body.matrix_world = matrix
corners = [body.matrix_world @ Vector(c) for c in body.bound_box]
minimum = Vector([min(v[i] for v in corners) for i in range(3)])
maximum = Vector([max(v[i] for v in corners) for i in range(3)])
factor = 4.0/(maximum.z-minimum.z)
center = Vector(((minimum.x+maximum.x)/2, (minimum.y+maximum.y)/2, minimum.z))
body.matrix_world = Matrix.Scale(factor, 4) @ Matrix.Translation(-center) @ body.matrix_world
original = body.matrix_world.copy()
resources = {}
# A box-projected CC0 stone surface gives the untextured source modules
# native detail while keeping their geometry, doors and roof colours.
path = root.parents[1]/'polyhaven/cobblestone_floor_13/cobblestone_floor_13_diff_2k.png'
stone = bpy.data.images.load(str(path), check_existing=True)
scales = body.matrix_world.to_scale()
for index, old in enumerate(list(body.data.materials)):
    color = tuple(old.diffuse_color)
    material = bpy.data.materials.new('Candidate '+old.name)
    material.use_nodes = True
    shader = material.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = color
    shader.inputs['Roughness'].default_value = .88
    if max(color[:3])-min(color[:3]) < .09:
        nodes = material.node_tree.nodes
        links = material.node_tree.links
        coord = nodes.new('ShaderNodeTexCoord')
        scale = nodes.new('ShaderNodeVectorMath')
        scale.operation = 'MULTIPLY'
        scale.inputs[1].default_value = tuple(v*.75 for v in scales)
        links.new(coord.outputs['Object'], scale.inputs[0])
        tex = nodes.new('ShaderNodeTexImage')
        tex.image = stone
        tex.projection = 'BOX'
        tex.projection_blend = .15
        links.new(scale.outputs['Vector'], tex.inputs['Vector'])
        links.new(tex.outputs['Color'], shader.inputs['Base Color'])
        bump = nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = .22
        bump.inputs['Distance'].default_value = .035
        links.new(tex.outputs['Color'], bump.inputs['Height'])
        links.new(bump.outputs['Normal'], shader.inputs['Normal'])
    body.data.materials[index] = material
resources[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 32
scene.cycles.use_denoising = True
scene.cycles.seed = 42
scene.render.threads_mode = 'FIXED'
scene.render.threads = 8
scene.render.resolution_x = 640
scene.render.resolution_y = 896
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'None'
scene.view_settings.exposure = 0
scene.view_settings.gamma = 1
world = bpy.data.worlds.new('Candidate sky')
world.use_nodes = True
scene.world = world
world.node_tree.nodes['Background'].inputs['Color'].default_value = (.72,.78,.88,1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value = .7
sun_data = bpy.data.lights.new('Candidate sun','SUN')
sun_data.energy = 2.2
sun_data.angle = .12
sun = bpy.data.objects.new('Candidate sun',sun_data)
scene.collection.objects.link(sun)
sun.rotation_euler = (math.radians(25),math.radians(-25),math.radians(-35))
camera_data = bpy.data.cameras.new('Isometric camera')
camera = bpy.data.objects.new('Isometric camera',camera_data)
scene.collection.objects.link(camera)
scene.camera = camera
camera.location = (8,-8,6.531972647)
camera.rotation_euler = (-camera.location).to_track_quat('-Z','Y').to_euler()
camera_data.type = 'ORTHO'
camera_data.sensor_fit = 'VERTICAL'
camera_data.ortho_scale = 896/(64*math.sqrt(2))
camera_data.shift_y = (896-640/4)/896-.5
bpy.ops.mesh.primitive_plane_add(size=20,location=(0,0,-.003))
plane = bpy.context.object
plane.is_shadow_catcher = True
out = root/'renders/C'
out.mkdir(parents=True,exist_ok=True)
report = {'candidate':'C','label':label,'source':str(source),
          'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
          'source_object':name,'source_bounds':[list(minimum),list(maximum)],
          'uniform_scale':factor,'height_tile_units':4.0,'native_pixels':[640,896],
          'ground_anchor_pixels':[320,736],'resources':resources,'frames':[]}
for index,angle in enumerate((45,135,225,315)):
    body.matrix_world = Matrix.Rotation(math.radians(index*90),4,'Z') @ original
    path = out/(str(angle)+'@2x.png')
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    report['frames'].append({'rotation':angle,'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
(out/'manifest.json').write_text(json.dumps(report,indent=2)+'\n')
