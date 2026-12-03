# SPDX-License-Identifier: GPL-2.0-or-later
"""Native-HD frigate (as_frigate0) from its original Blender scene.

The source, external/uh-gfx/huker/frigate-BLENDER-v258.blend (Werner Hoehrer, GPL 2+ or
CC BY-SA), is the scene the shipped SD sprites were rendered from: its camera turns on the
empty "rot", keyed on frames 1-8 (game rotation = (270 - 45 * frame) % 360), and its silhouettes
match every shipped heading. Rendered here with the same camera at twice the pixels.

The broadsides: the cannons are keyed on frames 9-50 (one side, fire_left) and 52-93 (the
other, fire_right), their powder smoke is the scene's smoke simulation, simulated anew
(Blender 2.79b) and thinned to the shipped look (density scale 0.58 -> 0.15, fitted against
the alpha of the shipped frames).

	blender-2.79b -b frigate-BLENDER-v258.blend --python development/render_hd_frigate.py -- OUT ROTATION...
writes OUT/idle/<r>/0@2x.png and OUT/fire_left|fire_right/<r>/NN@2x.png.
"""
import os
import sys

import bpy

FIRE = {'fire_left': 9, 'fire_right': 52}
FRAMES = 42
SMOKE_DENSITY = 0.15


def main(out, rotations):
	scene = bpy.context.scene
	scene.render.resolution_x *= 2
	scene.render.resolution_y *= 2
	scene.render.resolution_percentage = 100
	scene.render.image_settings.file_format = 'PNG'
	scene.render.image_settings.color_mode = 'RGBA'
	scene.render.alpha_mode = 'TRANSPARENT'
	domain = bpy.data.objects['smoke_domain']
	domain.material_slots[0].material.volume.density_scale = SMOKE_DENSITY
	rot = bpy.data.objects['rot']
	angles = {}
	for frame in range(1, 9):
		scene.frame_set(frame)
		angles[(270 - 45 * frame) % 360] = (frame, rot.rotation_euler[2])
	rot.animation_data_clear()

	def render(path):
		os.makedirs(os.path.dirname(path), exist_ok=True)
		scene.render.filepath = path
		bpy.ops.render.render(write_still=True)

	for rotation in rotations:
		frame, angle = angles[rotation]
		rot.rotation_euler[2] = angle
		scene.frame_set(frame)
		render(os.path.join(out, 'idle', str(rotation), '0@2x.png'))
		# the smoke simulation runs frame by frame from its start
		cache = domain.modifiers['Smoke'].domain_settings.point_cache
		scene.frame_set(cache.frame_start)
		for current in range(cache.frame_start, 95):
			scene.frame_set(current)
		for action, start in sorted(FIRE.items()):
			for index in range(FRAMES):
				scene.frame_set(start + index)
				render(os.path.join(out, action, str(rotation), '%02d@2x.png' % index))


if __name__ == '__main__':
	args = sys.argv[sys.argv.index('--') + 1:]
	main(args[0], [int(r) for r in args[1:]])
