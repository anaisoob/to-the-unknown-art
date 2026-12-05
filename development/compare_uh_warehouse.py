#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later

"""Make a labelled warehouse contact sheet without changing game assets.

Render each look with render_uh_building.py --building warehouse --hd
--look LOOK --output-dir dist/previews/warehouse/LOOK.
Run this script from the repository root. The external model is a credited
reference thumbnail, not an in-game render or an imported asset.
"""

import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path('dist/previews/warehouse')
SOURCE = Path('external/uh-gfx/warehouse/warehouse-BLENDER_v247.blend')
REFERENCE = Path('external/uh-gfx/warehouse/timowes-medieval-warehouse-reference.jpeg')
MODEL_URL = 'https://sketchfab.com/3d-models/medieval-warehouse-570438bab7f94bbba71fb86b8a89bde6'
ROTATIONS = (45, 135, 225, 315)


def main():
	font_path = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
	font = ImageFont.truetype(font_path, 19)
	small = ImageFont.truetype(font_path, 15)
	sheet = Image.new('RGB', (1660, 2160), '#202a27')
	draw = ImageDraw.Draw(sheet)
	draw.text((25, 16), 'WAREHOUSE / HD comparison — A: original, B: faithful, C: modern', font=font, fill='white')
	draw.text((25, 48), 'Same map scale. Each row: 2x zoom above, 1x zoom below. Four game rotations.', font=small, fill='#ccd6cd')
	draw.text((1220, 90), 'D / External reference', font=font, fill='white')
	ref = ImageOps.contain(Image.open(REFERENCE).convert('RGB'), (410, 350))
	sheet.paste(ref, (1220, 130))
	for index, line in enumerate((
		'Medieval Warehouse — timowes', 'CC BY 4.0 / Sketchfab',
		'Author thumbnail; different camera/light.', 'Not imported or rendered for the game.',
		'A larger medieval building; would need', 'a dock and adaptation to the footprint.',
	)):
		draw.text((1220, 495 + index * 25), line, font=small, fill='#ccd6cd')
	checks = []
	for row, rotation in enumerate(ROTATIONS):
		y = 90 + row * 500
		for column, (label, path, hd) in enumerate((
			('A / Original', Path(f'content/gfx/buildings/sailors/warehouse/as_warehouse0/idle/{rotation}/0.png'), False),
			('B / Faithful HD', ROOT / f'faithful/{rotation}/0@2x.png', True),
			('C / Modern HD', ROOT / f'modern/{rotation}/0@2x.png', True),
		)):
			x = 12 + column * 400
			image = Image.open(path).convert('RGBA')
			expected = (384, 384) if hd else (192, 128 if rotation == 45 else 192)
			assert image.size == expected, (path, image.size)
			bounds = image.getchannel('A').point(lambda alpha: 255 if alpha > 32 else 0).getbbox()
			assert bounds is not None
			if hd:
				assert 0 < bounds[0] < bounds[2] < image.width and 0 < bounds[1] < bounds[3] < image.height, (path, bounds)
			checks.append({'path': str(path), 'size': list(image.size), 'visible_bounds': bounds,
			               'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
			draw.rectangle((x, y, x + 394, y + 490), fill='#536a3e', outline='#81936e')
			draw.text((x + 12, y + 8), f'{label} / {rotation} deg', font=font, fill='white')
			# Align the map anchor, allowing the original 45-degree image's shorter canvas.
			for zoom, anchor in ((2, y + 245), (1, y + 425)):
				scale = zoom / 2 if hd else zoom
				resample = Image.Resampling.LANCZOS if hd else Image.Resampling.NEAREST
				visible = image.resize((round(image.width * scale), round(image.height * scale)), resample)
				left = x + 197 - visible.width // 2
				top = round(anchor + visible.width / 4 - visible.height)
				sheet.paste(visible, (left, top), visible)
			draw.text((x + 8, y + 406), '1x', font=small, fill='#e2e6d4')
	draw.text((25, 2110), 'UH model: Dauerflucher / CC BY-SA 3.0. New materials: Poly Haven / CC0. Source details: comparison.json.', font=small, fill='#ccd6cd')
	ROOT.mkdir(parents=True, exist_ok=True)
	sheet.save(ROOT / 'comparison.png')
	metadata = {
		'source': str(SOURCE), 'source_sha256': hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
		'source_url': 'https://github.com/unknown-horizons/gfx/blob/master/dauerflucher/buildings/warehouse-BLENDER_v247.blend',
		'license': 'CC BY-SA 3.0, Unknown Horizons audiovisual content (doc/LICENSE)',
		'render_commands': [
			'external/blender-4.5.16-linux-x64/blender -b --factory-startup --disable-autoexec '
			f'{SOURCE} --python development/render_uh_building.py -- --building warehouse --look {look} --hd --samples 32 --output-dir dist/previews/warehouse/{look}'
			for look in ('faithful', 'modern')
		],
		'external_reference': {'url': MODEL_URL, 'author': 'timowes', 'license': 'CC BY 4.0',
		                       'usage': 'Author thumbnail only; not integrated into the game.'},
		'images': checks,
	}
	(ROOT / 'comparison.json').write_text(json.dumps(metadata, indent=2) + '\n')
	print(ROOT / 'comparison.png')


if __name__ == '__main__':
	main()
