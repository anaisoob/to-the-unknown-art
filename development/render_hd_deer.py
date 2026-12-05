# SPDX-License-Identifier: GPL-2.0-or-later
"""Render approved B and C deer at native 2x resolution with grounded feet.

Run in Blender 4.5 from the repository root:
  blender -b --factory-startup --disable-autoexec --python development/render_hd_deer.py -- --species deer
Repeat with --species stag. Output is staged under dist/hd-buildings/screenshots/hd-deer/.
Retains game action IDs and eight headings. Idle lasts4s; movement keeps500ms.
"""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from types import SimpleNamespace

import bpy
from mathutils import Vector

# Reuse the existing unit renderer without invoking its command-line entry point.
_helpers = {'__name__': 'deer_render_helpers'}
exec(Path('development/render_unit.py').read_text().rsplit('\nmain()', 1)[0], _helpers)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'dist/hd-buildings/screenshots/hd-deer'
SPECIES = {'deer': ('as_fallowdeer0', 52), 'stag': ('as_reddeer0', 64),
           'cdoe': ('as_doe_cdmir_hd', 52), 'cstag': ('as_stag_cdmir_hd', 64)}


def import_legacy(path):
    """Restore the packed diffuse/normal maps discarded by old-material conversion."""
    bpy.ops.wm.open_mainfile(filepath=str(path))
    for obj in list(bpy.data.objects):
        if obj.type not in {'ARMATURE', 'MESH'} or obj.name.startswith('Plane'):
            bpy.data.objects.remove(obj, do_unlink=True)
    for mat in bpy.data.materials:
        mat.use_nodes = True
        nodes = mat.node_tree.nodes
        nodes.clear()
        shader = nodes.new('ShaderNodeBsdfPrincipled')
        shader.inputs['Roughness'].default_value = .85
        output = nodes.new('ShaderNodeOutputMaterial')
        mat.node_tree.links.new(shader.outputs['BSDF'], output.inputs['Surface'])
        images = {'body': 'doe-body', 'head': 'doe-head'} if path.name == 'doe.blend' else {
            'body': 'body', 'head': 'head', 'antlers': 'deer-antlers.png'}
        image_name = images.get(mat.name.lower())
        if image_name:
            tex = nodes.new('ShaderNodeTexImage')
            tex.image = bpy.data.images[image_name]
            mat.node_tree.links.new(tex.outputs['Color'], shader.inputs['Base Color'])
            normal_name = 'deer-' + mat.name.lower() + '-normal.png'
            if normal_name in bpy.data.images:
                tex = nodes.new('ShaderNodeTexImage')
                tex.image = bpy.data.images[normal_name]
                tex.image.colorspace_settings.name = 'Non-Color'
                normal = nodes.new('ShaderNodeNormalMap')
                mat.node_tree.links.new(tex.outputs['Color'], normal.inputs['Color'])
                mat.node_tree.links.new(normal.outputs['Normal'], shader.inputs['Normal'])
        else:
            shader.inputs['Base Color'].default_value = (.025, .025, .025, 1)
    armature = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    roots = [o for o in bpy.data.objects if o.parent is None]
    pivot = bpy.data.objects.new('deer-pivot', None)
    model = bpy.data.objects.new('deer-model', None)
    for obj in (pivot, model):
        bpy.context.scene.collection.objects.link(obj)
    model.parent = pivot
    for obj in roots:
        obj.parent = model
    return armature, meshes, pivot, model



class LegacyWalk:
    """Four-beat grounded walking on the original CDmir IK controls."""

    def __init__(self, armature):
        self.armature = armature
        self.base = {bone.name: bone.matrix_basis.copy() for bone in armature.pose.bones}

    def offset(self, bone_name, delta):
        pb = self.armature.pose.bones[bone_name]
        # All IK controls parent to the stationary Main bone. Convert armature-space
        # travel to each control's local rest axes; the original constraints solve knees.
        pb.location += pb.bone.matrix_local.to_3x3().inverted() @ Vector(delta)


    def apply(self, t):
        for p in self.armature.pose.bones:
            p.matrix_basis = self.base[p.name]
        front_left = 'IK-Frontleg_L' if 'IK-Frontleg_L' in self.armature.pose.bones else 'IK-Fronleg_L'
        phases = [('IK-Backleg_L', 0), (front_left, .75), ('IK-Backleg_R', .5), ('IK-Frontleg_R', .25)]
        for leg, phase in phases:
            u = (t + phase) % 1
            contact = .68
            stride = 1.6
            if u < contact:
                y = stride * (u / contact - .5)
                z = .06
            else:
                swing = (u - contact) / (1 - contact)
                smooth = swing * swing * (3 - 2 * swing)
                y = stride * (.5 - smooth)
                z = .06 + .30 * math.sin(math.pi * swing) ** 2
            self.offset(leg, (0, y, z))
        bob = -.10 + .015 * math.cos(4 * math.pi * t)
        self.offset('IK-Hip', (0, 0, bob))
        self.offset('IK-Backbone', (0, 0, bob))
        self.offset('IK-Head', (0, 0, bob + .025 * math.sin(2 * math.pi * t)))
        bpy.context.view_layer.update()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--species', choices=SPECIES, required=True)
    parser.add_argument('--samples', type=int, default=48)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    name, length = SPECIES[args.species]
    legacy = args.species.startswith('c')
    source = ROOT / 'external/uh-gfx/deer' / ({'cdoe': 'doe.blend', 'cstag': 'cdmir-male.blend'}.get(args.species, 'quaternius-' + args.species + '.glb'))
    armature, meshes, pivot, model = import_legacy(source) if legacy else _helpers['import_model'](str(source))
    idle_clip, move_clip = ('Idle.000', None) if legacy else ('Idle', 'Walk')
    height = _helpers['normalize'](armature, meshes, model, _helpers['find_action']('Stand' if legacy else idle_clip), 0)
    gait = LegacyWalk(armature) if legacy else None
    leg_rest = {bone.name: bone.matrix_basis.copy() for bone in armature.pose.bones if 'leg' in bone.name.lower()}
    if not legacy:
        for material in bpy.data.materials:
            if material.use_nodes:
                for node in material.node_tree.nodes:
                    if node.type == 'BSDF_PRINCIPLED':
                        node.inputs['Metallic'].default_value = 0
                        node.inputs['Roughness'].default_value = 1
                        node.inputs['Specular IOR Level'].default_value = .08
    _helpers['SUN_DIRECTION'] = Vector((0.8, 1.2, -3.5))
    _helpers['setup_scene'](SimpleNamespace(size=128, length_px=length, samples=args.samples, hang=0), height)
    scene = bpy.context.scene
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 4
    # place_image uses logical width/4-height/2: the origin is at 3/4 of
    # a square canvas. Project z=0 there for BOTH species, independently of height.
    target = Vector((0, 0, scene.camera.data.ortho_scale / (4 * math.cos(math.radians(30)))))
    scene.camera.location = target + 10 * Vector((0, -math.cos(math.radians(30)), .5))
    report = {'species': args.species, 'action_set': name, 'source_file': str(source.relative_to(ROOT)), 'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
              'size': [128, 128], 'logical_size': [64, 64], 'ground_pixel': [64, 96],
              'actions': {}, 'matte': not legacy, 'calm_idle': True, 'frames': []}
    for game_action, clip in (('idle', idle_clip), ('move', move_clip)):
        count = 16 if game_action == 'idle' or legacy else 10
        duration = 4000 if game_action == 'idle' else 500
        report['actions'][game_action] = {'frames_per_heading': count, 'duration_ms': duration}
        action = _helpers['find_action'](clip) if clip else None
        start, end = action.frame_range if action else (0, 1)
        if duration != 500:
            timing = OUT / 'native' / name / game_action / ('tm_' + str(duration))
            timing.mkdir(parents=True, exist_ok=True)
            (timing / '.keepme').touch()
        for rotation in range(0, 360, 45):
            pivot.rotation_euler.z = math.radians(rotation)
            folder = OUT / 'native' / name / game_action / str(rotation)
            folder.mkdir(parents=True, exist_ok=True)
            for index in range(count):
                if legacy and game_action == 'move':
                    armature.animation_data.action = None
                    gait.apply(index / count)
                else:
                    _helpers['set_pose'](armature, action, start + index * (end - start) / count)
                    if not legacy and game_action == 'idle':
                        for bone_name, matrix in leg_rest.items():
                            armature.pose.bones[bone_name].matrix_basis = matrix
                        bpy.context.view_layer.update()
                lo, hi = _helpers['bounds'](_helpers['world_points'](meshes))
                # No per-frame repositioning: preserve the rig's natural body motion.
                assert lo.z > -.04 and lo.z < .4, (game_action, rotation, index, lo.z)
                path = folder / (str(index) + '@2x.png')
                scene.render.filepath = str(path)
                bpy.ops.render.render(write_still=True)
                _helpers['strip_png_text'](str(path))
                report['frames'].append({'path': str(path.relative_to(OUT)), 'min_z': lo.z, 'max_z': hi.z,
                                         'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
            print('HD DEER', name, game_action, rotation, flush=True)
    if legacy:
        armature.animation_data.action = None
        gait.apply(0)
        first = _helpers['world_points'](meshes)
        gait.apply(1)
        last = _helpers['world_points'](meshes)
        report['walk_loop_max_vertex_delta'] = max((a-b).length for a,b in zip(first,last))
        assert report['walk_loop_max_vertex_delta'] < 1e-6
        report['minimum_supporting_legs'] = min(sum((t/100 + phase) % 1 < .68 for phase in (0,.75,.5,.25)) for t in range(100))
        assert report['minimum_supporting_legs'] >= 2
    (OUT / (args.species + '-render.json')).write_text(json.dumps(report, indent=2) + '\n')
    print('HD DEER COMPLETE', name, len(report['frames']), flush=True)


if __name__ == '__main__':
    main()
