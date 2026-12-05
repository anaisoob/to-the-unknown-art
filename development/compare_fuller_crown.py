#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later

"""Compare the original fir scan against the optional fuller-crown preview."""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path('dist/previews/hd-trees-next')


def main():
	font_path = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
	font = ImageFont.truetype(font_path, 24)
	small = ImageFont.truetype(font_path, 18)
	sheet = Image.new('RGB', (1100, 790), '#202a27')
	draw = ImageDraw.Draw(sheet)
	draw.text((20, 14), 'HD FIR / Original scan and fuller crown / Native 2x pixels', font=font, fill='white')
	draw.text((20, 50), 'Same source tree, materials, camera, scale and light. Single trunk in both versions.', font=small, fill='#ccd6cd')
	checks = []
	for row, (name, label) in enumerate((('fir_ph_b_hd', 'A / Original Poly Haven Fir B'),
	                                   ('fir_ph_b_fuller_hd', 'B / Fuller crown: two extra foliage/twig layers'))):
		geometry = json.loads((OUT / f'{name}-geometry.json').read_text())
		assert len(geometry) == 4 and all(abs(f['ground_z']) < 0.001 for f in geometry)
		y = 90 + row * 320
		draw.rectangle((15, y, 1085, y + 305), fill='#536a3e')
		draw.text((30, y + 8), label, font=font, fill='white')
		for col, rotation in enumerate((45, 135, 225, 315)):
			path = OUT / f'as_{name}/idle/{rotation}/0@2x.png'
			with Image.open(path) as image:
				assert image.size == (192, 256)
				bounds = image.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
				assert bounds and 0 < bounds[0] < bounds[2] < 192 and 0 < bounds[1] < bounds[3] < 256, (path, bounds)
				checks.append({'path': str(path), 'bounds': bounds, 'grounded': True})
				sheet.paste(image, (100 + col * 245, y + 38), image)
	draw.text((20, 744), 'CC0 Poly Haven source. B rotates only twig/needle geometry by +/-18 degrees. Preview only.', font=small, fill='#ccd6cd')
	sheet.save(OUT / 'fuller-crown.png')
	(OUT / 'fuller-crown-checks.json').write_text(json.dumps({'frames': checks, 'preview_only': True}, indent=2) + '\n')
	print(OUT / 'fuller-crown.png')


if __name__ == '__main__':
	main()
