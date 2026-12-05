#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later

"""Compare original trees, the Poly Haven branch and genuine 2x rerenders."""

import io
import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path('dist/previews/hd-trees')
ROTATIONS = (45, 135, 225, 315)
TREES = (
	('Fir', 'as_spruce0', 'as_fir_ph_a', 'as_fir_ph_a_hd', 'fir_tree_01/fir_tree_01_a_LOD0:11'),
	('Pine', 'as_spruce1', 'as_pine_ph_a', 'as_pine_ph_a_hd', 'pine_tree_01/pine_tree_01_a_LOD0:11'),
	('Broadleaf', 'as_tupelo0', 'as_broadleaf_ph1', 'as_broadleaf_ph1_hd', 'island_tree_02/island_tree_02_LOD0:5.6'),
)


def source_tree(action_set):
	path = f'content/gfx/terrain/trees/{action_set}/idle_full/45/0.png'
	if Path(path).exists():
		return Image.open(path).convert('RGBA')
	data = subprocess.run(['git', 'show', f'polyhaven-trees:{path}'], check=True, capture_output=True).stdout
	return Image.open(io.BytesIO(data)).convert('RGBA')


def main():
	font_path = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
	font = ImageFont.truetype(font_path, 23)
	small = ImageFont.truetype(font_path, 16)
	sheet = Image.new('RGB', (1420, 1240), '#202a27')
	draw = ImageDraw.Draw(sheet)
	draw.text((20, 15), 'TREES / Native HD candidates at game zoom 2x', font=font, fill='white')
	draw.text((20, 52), 'Grown-tree previews. Old and branch images enlarged 2x; HD columns use native pixels. No trees replaced yet.', font=small, fill='#d6dfd0')
	for x, title in ((20, 'A / Current'), (225, 'B / Poly Haven branch'), (470, 'C / Native HD — four rotations')):
		draw.text((x, 95), title, font=small, fill='white')
	checks = []
	for row, (label, original, branch, hd, spec) in enumerate(TREES):
		y = 135 + row * 350
		draw.rectangle((15, y, 1405, y + 330), fill='#536a3e', outline='#81936e')
		draw.text((25, y + 9), label, font=font, fill='white')
		images = [(source_tree(original), 2, 110), (source_tree(branch), 2, 330)]
		for index, rotation in enumerate(ROTATIONS):
			path = OUT / hd / f'idle/{rotation}/0@2x.png'
			image = Image.open(path).convert('RGBA')
			assert image.size == (192, 256)
			bounds = image.getchannel('A').point(lambda a:255 if a > 32 else 0).getbbox()
			assert bounds is not None and bounds[0] > 0 and bounds[2] < image.width and bounds[1] > 0 and bounds[3] < image.height, (path, bounds)
			images.append((image, 1, 555 + index * 235))
			checks.append({'path': str(path), 'pixels': list(image.size), 'visible_bounds': bounds})
			draw.text((510 + index * 235, y + 39), f'{rotation} deg', font=small, fill='#d6dfd0')
		for image, scale, center in images:
			image = image.resize((image.width * scale, image.height * scale), Image.Resampling.NEAREST)
			anchor = y + 292
			sheet.paste(image, (center - image.width // 2, round(anchor - image.height + image.width / 4)), image)
	draw.text((20, 1200), 'Poly Haven models: CC0, Rob Tuytel and Rico Cilliers. Same render scale and lighting as the branch; native @2x output.', font=small, fill='#d6dfd0')
	sheet.save(OUT / 'comparison.png')
	(OUT / 'checks.json').write_text(json.dumps({'images': checks, 'specs': [spec for _, _, _, _, spec in TREES],
	                                           'note': 'Preview only; growth stages and game selection unchanged.'}, indent=2) + '\n')
	print(OUT / 'comparison.png')


if __name__ == '__main__':
	main()
