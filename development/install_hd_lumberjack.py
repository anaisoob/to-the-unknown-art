#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate native lumberjack frames and install them under existing action IDs."""
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path('dist/hd-buildings/screenshots/hd-lumberjack')
ROOTS = {
	'as_lumberjack0': Path('content/gfx/buildings/sailors/lumberjack/as_lumberjack0'),
	'as_lumberjack_barrack0': Path('content/gfx/buildings/pioneers/lumberjack_barrack/as_lumberjack_barrack0'),
}


def sha(path):
	return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
	frames = []
	for name, base in ROOTS.items():
		manifest = json.loads((OUT / 'rendered' / (name + '-manifest.json')).read_text())
		assert len(manifest['frames']) == (24 if name == 'as_lumberjack0' else 72)
		assert sha(Path(manifest['source'])) == manifest['source_sha256']
		for frame in manifest['frames']:
			relative = Path(frame['action']) / str(frame['rotation']) / '0@2x.png'
			new = OUT / 'rendered' / name / relative
			old_relative = relative.with_name('0.png')
			old = base / old_relative
			if not old.exists():
				old = OUT / 'originals' / name / old_relative
			with Image.open(new) as image, Image.open(old) as original:
				assert image.mode == 'RGBA' and image.size == (384, 320)
				assert original.size == (128, 128)
				bounds = image.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
				assert bounds and 0 < bounds[0] < bounds[2] < 384 and 0 < bounds[1] < bounds[3] < 320, (new, bounds)
				frames.append({'set': name, 'relative': str(relative), 'old_relative': str(old_relative),
				               'old_path': str(old), 'visible_bounds': bounds,
				               'sha256': sha(new), 'original_sha256': sha(old),
				               'source': manifest['source'], 'source_sha256': manifest['source_sha256']})
	# Complete validation before replacing any runtime image.
	for frame in frames:
		name = frame['set']
		relative = Path(frame['relative'])
		backup = OUT / 'originals' / name / frame['old_relative']
		backup.parent.mkdir(parents=True, exist_ok=True)
		backup.write_bytes(Path(frame['old_path']).read_bytes())
		(ROOTS[name] / relative).write_bytes((OUT / 'rendered' / name / relative).read_bytes())
		(ROOTS[name] / frame['old_relative']).unlink(missing_ok=True)
		assert len(list((ROOTS[name] / relative.parent).glob('*.png'))) == 1
	(OUT / 'assets.json').write_text(json.dumps({'frames': frames, 'native_pixels': [384, 320],
	                                          'logical_pixels': [192, 160], 'scale': 0.5, 'yshift': -32,
	                                          'action_ids_preserved': True}, indent=2) + '\n')
	make_comparison()
	print('PASS: 96 native HD frames, original action IDs, all inventory levels, no clipped opaque pixels.')


def make_comparison():
	font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 20)
	small = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 16)
	sheet = Image.new('RGB', (2060, 820), '#202a27')
	draw = ImageDraw.Draw(sheet)
	draw.text((20, 12), 'LUMBERJACK / Original SD and faithful native HD / Four camera directions', font=font, fill='white')
	draw.text((20, 44), 'Original models, cloth/wood textures and inventory geometry. Same world size. Old pixels enlarged 2x at left.', font=small, fill='#ccd6cd')
	for row, (name, base) in enumerate(ROOTS.items()):
		y = 80 + row * 365
		draw.rectangle((10, y, 2050, y + 350), fill='#536a3e')
		draw.text((20, y + 5), 'Sailor tent' if row == 0 else 'Pioneer hut', font=font, fill='white')
		with Image.open(OUT / 'originals' / name / 'idle/45/0.png') as im:
			image = im.resize((256, 256), Image.Resampling.NEAREST)
			sheet.paste(image, (70, y + 65), image)
		for col, rotation in enumerate((45, 135, 225, 315)):
			with Image.open(base / 'idle' / str(rotation) / '0@2x.png') as image:
				sheet.paste(image, (390 + col * 415, y + 33), image)
				draw.text((530 + col * 415, y + 5), str(rotation), font=small, fill='white')
	sheet.save(OUT / 'comparison.png')
	# Composite the highest stocks over the base to show their actual alignment.
	inventory = Image.new('RGB', (1640, 740), '#536a3e')
	draw = ImageDraw.Draw(inventory)
	for row, (name, base) in enumerate(ROOTS.items()):
		for col, rotation in enumerate((45, 135, 225, 315)):
			with Image.open(base / 'idle' / str(rotation) / '0@2x.png') as image:
				composite = image.copy()
			for action in (('logs_5',) if row == 0 else ('logs_05', 'planks_12')):
				with Image.open(base / action / str(rotation) / '0@2x.png') as image:
					composite = Image.alpha_composite(composite, image)
			inventory.paste(composite, (col * 410 + 13, row * 365 + 35), composite)
			draw.text((col * 410 + 20, row * 365 + 10), f'{name} / {rotation}', font=small, fill='white')
	inventory.save(OUT / 'inventory.png')


if __name__ == '__main__':
	main()
