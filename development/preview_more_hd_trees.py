#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later

"""Render the five remaining Poly Haven tree candidates from the donor branch.

Original CC0 meshes/materials, native HD; previews only, no tree weights changed.
"""

import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path('dist/previews/hd-trees-next')
BLENDER = 'external/blender-4.5.16-linux-x64/blender'
CANDIDATES = (
	('A / Fir B', 'fir_ph_b_hd', 'fir_tree_01/fir_tree_01_b_LOD0:11'),
	('B / Fir C', 'fir_ph_c_hd', 'fir_tree_01/fir_tree_01_c_LOD0:11'),
	('C / Pine B', 'pine_ph_b_hd', 'pine_tree_01/pine_tree_01_b_LOD0:11'),
	('D / Island Tree 01', 'broadleaf_ph0_hd', 'island_tree_01/island_tree_01_LOD0:7'),
	('E / Tree Small 02', 'broadleaf_ph2_hd', 'tree_small_02/tree_small_02_LOD0:7'),
)


def main():
	OUT.mkdir(parents=True, exist_ok=True)
	checks = []
	commands = []
	for label, name, spec in CANDIDATES:
		command = [BLENDER, '-b', '-t', '4', '--factory-startup', '--disable-autoexec',
		           '--python', 'development/render_polyhaven_tree.py', '--',
		           '--name', name, '--tree', spec, '--still', '--hd', '--sun', '3',
		           '--sky', '0.5', '--samples', '24', '--out', str(OUT),
		           '--report', str(OUT / f'{name}-geometry.json')]
		with (OUT / f'{name}.log').open('w') as log:
			subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)
		commands.append(command)
		geometry = json.loads((OUT / f'{name}-geometry.json').read_text())
		assert len(geometry) == 4 and all(abs(f['ground_z']) < 0.001 for f in geometry)
		for rotation in (45, 135, 225, 315):
			path = OUT / f'as_{name}/idle/{rotation}/0@2x.png'
			with Image.open(path) as image:
				assert image.size == (192, 256)
				bounds = image.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
				assert bounds and 0 < bounds[0] < bounds[2] < 192 and 0 < bounds[1] < bounds[3] < 256, (path, bounds)
				checks.append({'path': str(path), 'bounds': bounds, 'grounded': True})
		print(f'Rendered {label}', flush=True)
	font_path = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
	font = ImageFont.truetype(font_path, 24)
	small = ImageFont.truetype(font_path, 18)
	sheet = Image.new('RGB', (1100, 1740), '#202a27')
	draw = ImageDraw.Draw(sheet)
	draw.text((20, 15), 'HD TREES / Five remaining Poly Haven candidates / Native 2x pixels', font=font, fill='white')
	draw.text((20, 50), 'Original meshes and materials, same camera and lighting as installed HD trees.', font=small, fill='#ccd6cd')
	for row, (label, name, _) in enumerate(CANDIDATES):
		y = 90 + row * 320
		draw.rectangle((15, y, 1085, y + 305), fill='#536a3e')
		draw.text((30, y + 8), label, font=font, fill='white')
		for col, rotation in enumerate((45, 135, 225, 315)):
			with Image.open(OUT / f'as_{name}/idle/{rotation}/0@2x.png') as image:
				sheet.paste(image, (100 + col * 245, y + 38), image)
	draw.text((20, 1704), 'CC0: Poly Haven (Rob Tuytel / Rico Cilliers). Preview only; existing tree mixture unchanged.', font=small, fill='#ccd6cd')
	sheet.save(OUT / 'comparison.png')
	(OUT / 'checks.json').write_text(json.dumps({'frames': checks, 'commands': commands,
	                                           'preview_only': True}, indent=2) + '\n')
	print(OUT / 'comparison.png')


if __name__ == '__main__':
	main()
