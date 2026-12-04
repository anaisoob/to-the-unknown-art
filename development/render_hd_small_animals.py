# SPDX-License-Identifier: GPL-2.0-or-later
"""Render the fox and the rabbit at native 2x resolution.

Run in Blender 4.5 from the repository root:
  blender -b --factory-startup --disable-autoexec --python development/render_hd_small_animals.py -- --species fox
Repeat with --species rabbit. Output is staged under dist/hd-buildings/screenshots/hd-small-animals/.

Same models, clips, timings, frame counts and framing as the SD sets made by
development/render_unit.py, only twice the pixels (N@2x.png, 64x64 for a 32x32 logical
image). Materials and light follow the installed HD deer: matte fur, a higher sun.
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

_helpers = {'__name__': 'small_animal_render_helpers'}
exec(Path('development/render_unit.py').read_text().rsplit('\nmain()', 1)[0], _helpers)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'dist/hd-buildings/screenshots/hd-small-animals'
# species -> (action set, model, SD length in px, {game action: (clip, duration ms)})
SPECIES = {
	'fox': ('as_fox0', 'fox.glb', 24, {'move': ('Walk', 700), 'idle': ('Idle', 3000)}),
	'rabbit': ('as_rabbit0', 'rabbit.glb', 14, {'move': ('Bunny_walk', 600), 'idle': ('Bunny_idle', 2400)}),
}
SD_SIZE = 32
SCALE = 2
FRAMES = 10


def fill_backfaces(material, mode):
	"""The models have gaps where the legs meet the body. Through them the camera sees the
	inside of the mesh, in the body's own shadow, and draws black slits. Shade the inside
	with the fur colour, unlit, instead ('debug' paints it magenta to find it)."""
	nodes, links = material.node_tree.nodes, material.node_tree.links
	output = next(n for n in nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
	if not output.inputs['Surface'].links:
		return
	surface = output.inputs['Surface'].links[0].from_socket
	inside = nodes.new('ShaderNodeEmission')
	principled = next((n for n in nodes if n.type == 'BSDF_PRINCIPLED'), None)
	if mode == 'debug':
		inside.inputs['Color'].default_value = (1, 0, 1, 1)
	elif principled and principled.inputs['Base Color'].links:
		links.new(principled.inputs['Base Color'].links[0].from_socket, inside.inputs['Color'])
	elif principled:
		inside.inputs['Color'].default_value = principled.inputs['Base Color'].default_value
	inside.inputs['Strength'].default_value = INSIDE_BRIGHTNESS
	geometry = nodes.new('ShaderNodeNewGeometry')
	mix = nodes.new('ShaderNodeMixShader')
	links.new(geometry.outputs['Backfacing'], mix.inputs['Fac'])
	links.new(surface, mix.inputs[1])
	links.new(inside.outputs[0], mix.inputs[2])
	links.new(mix.outputs[0], output.inputs['Surface'])


# the inside, unlit, about as bright as the fur in the body's shade
INSIDE_BRIGHTNESS = .45


def main():
	parser = argparse.ArgumentParser()
	parser.add_argument('--species', choices=SPECIES, required=True)
	parser.add_argument('--samples', type=int, default=64)
	parser.add_argument('--inside', choices=('fill', 'debug'), default='fill')
	parser.add_argument('--only', help='action/rotation to render alone, for a test, e.g. move/270')
	args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
	name, model_file, length, actions = SPECIES[args.species]
	source = ROOT / 'development/models' / model_file
	armature, meshes, pivot, model = _helpers['import_model'](str(source))
	first_clip = actions['move'][0]
	height = _helpers['normalize'](armature, meshes, model, _helpers['find_action'](first_clip), 0)
	for material in bpy.data.materials:
		if material.use_nodes:
			for node in material.node_tree.nodes:
				if node.type == 'BSDF_PRINCIPLED':
					node.inputs['Metallic'].default_value = 0
					node.inputs['Roughness'].default_value = 1
					node.inputs['Specular IOR Level'].default_value = .08
			fill_backfaces(material, args.inside)
	_helpers['SUN_DIRECTION'] = Vector((0.8, 1.2, -3.5))
	_helpers['setup_scene'](SimpleNamespace(size=SD_SIZE * SCALE, length_px=length * SCALE,
	                                        samples=args.samples, hang=0), height)
	scene = bpy.context.scene
	scene.render.threads_mode = 'FIXED'
	scene.render.threads = 4
	report = {'species': args.species, 'action_set': name, 'source_file': str(source.relative_to(ROOT)),
	          'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
	          'size': [SD_SIZE * SCALE] * 2, 'logical_size': [SD_SIZE] * 2, 'actions': {}, 'frames': []}
	for game_action, (clip, duration) in actions.items():
		report['actions'][game_action] = {'clip': clip, 'frames_per_heading': FRAMES, 'duration_ms': duration}
		action = _helpers['find_action'](clip)
		start, end = action.frame_range
		timing = OUT / 'native' / name / game_action / ('tm_' + str(duration))
		timing.mkdir(parents=True, exist_ok=True)
		(timing / '.keepme').touch()
		for rotation in range(0, 360, 45):
			if args.only and args.only != f'{game_action}/{rotation}':
				continue
			pivot.rotation_euler.z = math.radians(rotation)
			folder = OUT / 'native' / name / game_action / str(rotation)
			folder.mkdir(parents=True, exist_ok=True)
			for index in range(FRAMES):
				# the clips loop: the last frame equals the first, leave it out
				_helpers['set_pose'](armature, action, start + index * (end - start) / FRAMES)
				path = folder / (str(index) + '@2x.png')
				scene.render.filepath = str(path)
				bpy.ops.render.render(write_still=True)
				_helpers['strip_png_text'](str(path))
				report['frames'].append({'path': str(path.relative_to(OUT)),
				                         'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
			print('HD SMALL ANIMAL', name, game_action, rotation, flush=True)
	(OUT / (args.species + '-render.json')).write_text(json.dumps(report, indent=2) + '\n')
	print('HD SMALL ANIMAL COMPLETE', name, len(report['frames']), flush=True)


if __name__ == '__main__':
	main()
