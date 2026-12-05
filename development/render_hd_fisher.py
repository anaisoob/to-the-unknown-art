# SPDX-License-Identifier: GPL-2.0-or-later
"""Native-HD fishing boat (as_fisher0) from its original Blender scene.

The source, oa_boat-BLENDER_v248.blend (Dauerflucher, OpenAnno; unknown-horizons/gfx
dauerflucher/units), renders the shipped 64x64 frames with its camera turned by the empty
"Empty" (game rotation = -empty), within one SD pixel of every shipped heading. Rendered here
at twice the pixels (128x128, logical 64x64); idle and move are the same still image.

	blender-2.79b -b oa_boat-BLENDER_v248.blend --python development/render_hd_fisher.py -- OUT
writes OUT/idle/<r>/0@2x.png.
"""
import math
import os
import sys

import bpy


def main(out):
	scene = bpy.context.scene
	scene.render.resolution_x *= 2
	scene.render.resolution_y *= 2
	scene.render.resolution_percentage = 100
	scene.render.image_settings.file_format = 'PNG'
	scene.render.image_settings.color_mode = 'RGBA'
	scene.render.alpha_mode = 'TRANSPARENT'
	empty = bpy.data.objects['Empty']
	scene.frame_set(1)
	for rotation in range(0, 360, 45):
		empty.rotation_euler[2] = math.radians((-rotation) % 360)
		path = os.path.join(out, 'idle', str(rotation), '0@2x.png')
		os.makedirs(os.path.dirname(path), exist_ok=True)
		scene.render.filepath = path
		bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
	main(sys.argv[sys.argv.index('--') + 1])
