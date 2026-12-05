# SPDX-License-Identifier: GPL-2.0-or-later
"""Render approved native HD farm B with Blender 2.79 Internal.

Open external/uh-gfx/pioneer-static/farm-v249.blend. Preserve original geometry,
straw/hay particles and dirt patch; reconstruct missing local photo materials
procedurally as approved. Stage native frames outside game content.
"""

import argparse
import hashlib
import json
import math
import os
import sys

import bpy
from mathutils import Matrix


def main():
	parser = argparse.ArgumentParser()
	parser.add_argument("--out", default="external/uh-gfx/pioneer-static/farm-native")
	args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
	assert bpy.app.version < (2, 80, 0)
	assert os.path.basename(bpy.data.filepath) == "farm-v249.blend"
	s = bpy.context.scene
	assert s.render.engine == "BLENDER_RENDER"
	for im in bpy.data.images:
		if im.name in ("earth.png", "grass_4.png"):
			im.filepath = os.path.abspath("external/uh-gfx/pioneer-static/" + im.name)
			im.reload()
		if im.name.startswith("dirt_texture1.png"):
			im.filepath = os.path.abspath("external/uh-gfx/lumberjack/dirt_texture1.png")
			im.reload()
		if im.name.startswith("Unbenannt-1.jpg"):
			im.filepath = os.path.abspath("external/uh-gfx/lumberjack/Unbenannt-1.jpg")
			im.reload()
	# The archived revision references unavailable artist-local wood/thatch/brick
	# photos. Restore their palette procedurally from the installed SD reference;
	# keep geometry, straw strands, packed moss and original dirt textures intact.
	restored = {
		"straw": (0.52, 0.46, 0.26),
		"Material.002": (0.32, 0.27, 0.19),
		"Material.001": (0.48, 0.46, 0.38),
	}
	for name, color in restored.items():
		m = bpy.data.materials.get(name)
		if not m:
			continue
		m.diffuse_color = color
		for i, t in enumerate(m.texture_slots):
			if (
				t
				and t.texture
				and t.texture.type == "IMAGE"
				and t.texture.image
				and not t.texture.image.packed_file
				and not os.path.isfile(bpy.path.abspath(t.texture.image.filepath))
			):
				m.use_textures[i] = False
		# Strand width is in screen pixels: double it at native2x resolution.
		if not m.strand.use_blender_units:
			m.strand.root_size *= 2
			m.strand.tip_size *= 2
	# Procedural colour variation restores the lost thatch photograph without
	# enlarging SD pixels or introducing a new external texture dependency.
	m = bpy.data.materials["straw"]
	m.diffuse_color = (1, 1, 1)
	m.strand.root_size = 0.8
	m.strand.tip_size = 0.2
	tex = bpy.data.textures.new("Restored straw colour variation", type="CLOUDS")
	tex.noise_scale = 0.07
	tex.noise_depth = 2
	tex.use_color_ramp = True
	tex.color_ramp.elements[0].position = 0.2
	tex.color_ramp.elements[0].color = (0.23, 0.17, 0.06, 1)
	tex.color_ramp.elements[1].position = 0.8
	tex.color_ramp.elements[1].color = (0.82, 0.73, 0.44, 1)
	slot = m.texture_slots.add()
	slot.texture = tex
	slot.texture_coords = "GLOBAL"
	slot.use_map_color_diffuse = True
	slot.diffuse_color_factor = 1
	for ob in s.objects:
		for mod in list(ob.modifiers):
			if (
				mod.type == "PARTICLE_SYSTEM"
				and mod.particle_system.settings.type == "HAIR"
				and ob.name in ("grass", "maddow_grass", "maddow_addgras")
			):
				ob.modifiers.remove(mod)
				if ob.name in ("grass", "maddow_grass", "maddow_addgras"):
					ob.hide_render = True
	s.layers = [i in (0, 1) for i in range(20)]
	for layer in s.render.layers:
		layer.layers = list(s.layers)
	s.camera.data.sensor_fit = "VERTICAL"
	s.camera.data.ortho_scale *= 224 / 192
	s.camera.data.shift_y *= 192 / 224
	s.render.resolution_x, s.render.resolution_y = 512, 448
	s.render.resolution_percentage = 100
	s.render.image_settings.file_format = "PNG"
	s.render.image_settings.color_mode = "RGBA"
	s.render.alpha_mode = "TRANSPARENT"
	s.render.use_stamp = False
	s.render.use_antialiasing = True
	s.render.antialiasing_samples = "16"
	s.render.threads_mode = "FIXED"
	s.render.threads = 4
	objs = [o for o in s.objects if o.type in ("MESH", "CURVE")]
	orig = {o.name: o.matrix_world.copy() for o in objs}
	for o in objs:
		o.parent = None
		o.matrix_world = orig[o.name]

	# Full source canvas plus symmetric padding keeps all rotations at their
	# original world position, including the old45 crop (192x128).
	report = {
		"source": bpy.data.filepath,
		"source_sha256": hashlib.sha256(open(bpy.data.filepath, "rb").read()).hexdigest(),
		"action_set": "as_farm0",
		"native_pixels": [512, 448],
		"logical_pixels": [256, 224],
		"frames": [],
	}
	for index, angle in enumerate((45, 135, 225, 315)):
		turn = Matrix.Rotation(math.radians(index * 90), 4, "Z")
		for obj in objs:
			obj.matrix_world = turn * orig[obj.name]
		path = os.path.abspath(os.path.join(args.out, "as_farm0", "idle", str(angle), "0@2x.png"))
		os.makedirs(os.path.dirname(path), exist_ok=True)
		s.render.filepath = path
		bpy.ops.render.render(write_still=True)
		report["frames"].append(
			{
				"rotation": angle,
				"path": path,
				"sha256": hashlib.sha256(open(path, "rb").read()).hexdigest(),
			}
		)
	with open(os.path.join(args.out, "as_farm0", "manifest.json"), "w") as handle:
		handle.write(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
	main()
