#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later

"""Validate HD tree growth assets and make a labelled native-pixel growth sheet."""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

TREES = (('Fir', 'fir_ph_a_hd', 'fir'), ('Pine', 'pine_ph_a_hd', 'pine'),
	     ('Broadleaf', 'broadleaf_ph1_hd', 'broadleaf'),
	     ('Fuller fir', 'fir_ph_b_fuller_hd', 'fir-fuller'))
ROTATIONS = (45, 135, 225, 315)
ROOT = Path('content/gfx/terrain/trees')
OUT = Path('dist/hd-buildings/screenshots')


def main():
	checks = []
	font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 22)
	sheet = Image.new('RGB', (1100, 90 + len(TREES) * 330), '#202a27')
	draw = ImageDraw.Draw(sheet)
	draw.text((20, 14), 'HD TREES / Four growth stages and mature tree / Native pixels at zoom 2x', font=font, fill='white')
	for row, (label, name, report_name) in enumerate(TREES):
		base = ROOT / f'as_{name}'
		assert (base / 'work/tm_120000').exists()
		geometry = json.loads((OUT / f'{report_name}-growth-checks.json').read_text())
		assert len(geometry) == 20
		assert all(abs(frame['ground_z']) < 0.001 for frame in geometry)
		y = 65 + row * 330
		draw.rectangle((15, y, 1085, y + 315), fill='#536a3e', outline='#81936e')
		draw.text((25, y + 8), label, font=font, fill='white')
		for action, count in (('work', 4), ('idle_full', 1)):
			for rotation in ROTATIONS:
				files = list((base / action / str(rotation)).glob('*.png'))
				assert len(files) == count
				for stage in range(count):
					path = base / action / str(rotation) / f'{stage}@2x.png'
					with Image.open(path) as image:
						assert image.size == (192, 256)
						bounds = image.getchannel('A').point(lambda a:255 if a > 32 else 0).getbbox()
						assert bounds is not None and 0 < bounds[0] < bounds[2] < 192 and 0 < bounds[1] < bounds[3] < 256, (path, bounds)
						checks.append({'path': str(path), 'pixels': list(image.size), 'visible_bounds': bounds})
						if rotation == 45:
							column = stage if action == 'work' else 4
							x = 110 + column * 215
							sheet.paste(image, (x - 96, y + 45), image)
							draw.text((x - 60, y + 282), f'Stage {stage + 1}' if action == 'work' else 'Mature', font=font, fill='white')
	(OUT / 'hd-tree-assets.json').write_text(json.dumps({'frames': checks, 'grounded_frames': len(checks)}, indent=2) + '\n')
	sheet.save(OUT / 'hd-tree-growth.png')
	print(f'PASS: {len(checks)} HD frames, four growth stages, all roots grounded, no clipped opaque pixels')


if __name__ == '__main__':
	main()
