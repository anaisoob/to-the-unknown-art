# SPDX-License-Identifier: GPL-2.0-or-later
"""Native-HD pirate ships (as_pirate0, as_pirate1) from their original Blender scene.

The source, uh_sloop_pirate-BLENDER_v277.blend (dauerflucher's sloop, Janexx's pirate version,
CC BY-SA 3.0; logo by Clue, CC0) with its texture textures/Clue-Calico-Jack-pirate-logo-800px.png
from unknown-horizons/gfx janexx/units/pirateships, reproduces the shipped SD frames pixel for
pixel at their size: scene layer 1 is as_pirate0 (white sails), layer 2 as_pirate1 (black),
the camera turns with the empty "Empty" (game rotation = (45 - empty) % 360), idle is frame 0,
the move action (the ship rolls) frames 0, 2, 3, ..., 16: the shipped animation skips frame 1. Rendered here at twice the pixels.

	blender-2.79b -b uh_sloop_pirate-BLENDER_v277.blend --python development/render_hd_pirate.py -- OUT SCALE
writes OUT/as_pirate<0|1>/idle/<r>/0@2x.png and move/<r>/00NN@2x.png (SCALE 2; 1 for checks,
without @2x).
"""
import math
import os
import sys

import bpy

VARIANTS = {'as_pirate0': 1, 'as_pirate1': 2}
MOVE_FRAMES = 16


def main(out, scale):
	scene = bpy.context.scene
	scene.render.resolution_x *= scale
	scene.render.resolution_y *= scale
	scene.render.resolution_percentage = 100
	scene.render.image_settings.file_format = 'PNG'
	scene.render.image_settings.color_mode = 'RGBA'
	scene.render.alpha_mode = 'TRANSPARENT'
	mark = '@2x' if scale == 2 else ''
	empty = bpy.data.objects['Empty']

	def render(path):
		os.makedirs(os.path.dirname(path), exist_ok=True)
		scene.render.filepath = path
		bpy.ops.render.render(write_still=True)

	for set_id, layer in sorted(VARIANTS.items()):
		scene.layers = [i in (0, layer) for i in range(20)]
		for rotation in range(0, 360, 45):
			empty.rotation_euler[2] = math.radians((45 - rotation) % 360)
			for index in range(MOVE_FRAMES):
				scene.frame_set(index + 1 if index else 0)
				render(os.path.join(out, set_id, 'move', str(rotation), '%04d%s.png' % (index, mark)))
			scene.frame_set(0)
			render(os.path.join(out, set_id, 'idle', str(rotation), '0%s.png' % mark))


if __name__ == '__main__':
	args = sys.argv[sys.argv.index('--') + 1:]
	main(args[0], int(args[1]))
