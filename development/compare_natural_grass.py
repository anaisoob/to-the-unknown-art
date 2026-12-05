#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later

"""Compare captured grass alternatives at native screenshot resolution."""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
CAPTURES = ROOT / 'dist/hd-buildings/screenshots/natural-grass'
OUT = ROOT / 'dist/previews/natural-grass'
STYLES = (('current', 'A / Current mixture'),
          ('balanced', 'B / Calm ground + sparse grass tufts'),
          ('meadow', 'C / Calm ground + denser grass tufts'))


def main():
	font_path = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
	font = ImageFont.truetype(font_path, 24)
	small = ImageFont.truetype(font_path, 18)
	sheet = Image.new('RGB', (2460, 1340), '#202a27')
	draw = ImageDraw.Draw(sheet)
	draw.text((20, 14), 'GRASS / Irregular dry ground and native HD grass tufts', font=font, fill='white')
	draw.text((20, 50), 'Same paused game scene. B and C share the ground; C has more tufts. Screenshot crops are not resized.', font=small, fill='#ccd6cd')
	for row, zoom in enumerate((2, 1)):
		for col, (name, label) in enumerate(STYLES):
			image = Image.open(CAPTURES / f'{name}-r45-zoom{zoom}.png').convert('RGB')
			left, top = (image.width - 1024) // 2, (image.height - 768) // 2
			image = image.crop((left + 150, top + 190, left + 950, top + 730))
			x, y = 20 + col * 820, 95 + row * 595
			draw.text((x, y), f'{label} / Zoom {zoom}x', font=font, fill='white')
			sheet.paste(image, (x, y + 38))
	draw.text((20, 1290), 'B/C: multiscale dry/soil patches, sparse flowers, world-anchored tufts. Existing sand/coast geometry and tree litter retained.', font=small, fill='#ccd6cd')
	draw.text((20, 1316), 'Preview only: installed grass remains A. Tufts: Jana Weigel / Unknownscribe, CC BY-SA 3.0; base textures: CC0.', font=small, fill='#ccd6cd')
	for destination in (OUT, CAPTURES):
		sheet.save(destination / 'comparison.png')
	(CAPTURES / 'comparison.json').write_text(json.dumps({
		'columns': dict(STYLES), 'rotation': 45, 'zooms': [2, 1],
		'screenshot_resized': False, 'preview_only': True,
		'derived_image_license': 'CC BY-SA 3.0',
	}, indent=2) + '\n')
	print(CAPTURES / 'comparison.png')


if __name__ == '__main__':
	main()
