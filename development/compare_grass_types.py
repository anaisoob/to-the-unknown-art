#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later

"""Label native in-engine grass captures in one sheet, keeping the same map crop."""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SOURCE = Path('dist/hd-buildings/screenshots/grass-types')
OUT = Path('dist/previews/grass-types')
LABELS = (
	('original', 'A / Current grass'),
	('fresh', 'B / Fresh grass'),
	('dry', 'C / Dry grass'),
	('flowers', 'D / Flower meadow'),
	('forest', 'E / Forest litter and moss'),
	('mixed', 'F / Mixed habitats'),
)


def main():
	font_path = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
	font = ImageFont.truetype(font_path, 25)
	small = ImageFont.truetype(font_path, 19)
	for zoom in (1, 2):
		sheet = Image.new('RGB', (2460, 1320), '#202a27')
		draw = ImageDraw.Draw(sheet)
		draw.text((20, 15), f'GRASS / Candidate materials beside the HD buildings / Zoom {zoom}x', font=font, fill='white')
		draw.text((20, 51), 'Same map and camera. A captured separately; B-F share a paused scene. Preview candidates only.', font=small, fill='#ccd6cd')
		for index, (name, label) in enumerate(LABELS):
			image = Image.open(SOURCE / f'{name}-zoom{zoom}.png').convert('RGB')
			# Window sizes may differ between test runs. Recenter the viewport before
			# taking the identical map area; preserve original screenshot pixels.
			left, top = (image.width - 1024) // 2, (image.height - 768) // 2
			image = image.crop((left + 150, top + 190, left + 950, top + 730))
			x, y = 20 + (index % 3) * 820, 100 + (index // 3) * 595
			draw.text((x, y), label, font=font, fill='white')
			sheet.paste(image, (x, y + 38))
		draw.text((20, 1290), 'F combines grass types in broad patches and places forest litter near actual trees. Tree graphics are unchanged.', font=small, fill='#ccd6cd')
		sheet.save(OUT / f'comparison-zoom{zoom}.png')
	manifest_path = OUT / 'manifest.json'
	manifest = json.loads(manifest_path.read_text())
	manifest['screenshots'] = [{'style': name, 'zoom': zoom, 'path': str(SOURCE / f'{name}-zoom{zoom}.png')}
	                           for name, _ in LABELS for zoom in (1, 2)]
	manifest['mixed'] = 'World-space blends of fresh/dry/flowers; forest litter follows existing tree locations.'
	manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')
	print(OUT / 'comparison-zoom2.png')


if __name__ == '__main__':
	main()
