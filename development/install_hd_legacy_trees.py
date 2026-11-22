#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate/install native tree renders and preserve originals for comparison."""
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# The three reconstructed tupelo crowns were rejected; keep their original SD art.
NAMES = ('birch0', 'maple0', 'maple1', 'maple2', 'maple3', 'spruce0', 'spruce1')
ROTATIONS = (45, 135, 225, 315)
OUT = Path('dist/hd-buildings/screenshots/remaining-trees')
BASE = Path('content/gfx/terrain/trees')


def sha(path):
	return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
	checks = []
	for name in NAMES:
		report = json.loads((OUT / 'rendered' / (name + '.json')).read_text())
		assert len(report['frames']) == (24 if name == 'birch0' else 20)
		assert sha(Path(report['source'])) == report['source_sha256']
		for action, count in (('work', 5 if name == 'birch0' else 4), ('idle_full', 1)):
			for rotation in ROTATIONS:
				for stage in range(count):
					relative = Path('as_' + name) / action / str(rotation) / (str(stage) + '@2x.png')
					path = OUT / 'rendered' / relative
					old_relative = relative.with_name(str(stage) + '.png')
					old = BASE / old_relative
					backup = OUT / 'originals' / old_relative
					if not old.exists():
						old = backup
					with Image.open(path) as image, Image.open(old) as original:
						assert image.mode == 'RGBA' and image.size == (256, 320)
						assert original.size == (64, 128)
						bounds = image.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
						assert bounds and 0 < bounds[0] < bounds[2] < 256 and 0 < bounds[1] < bounds[3] < 320, (path, bounds)
					checks.append({'relative': str(relative), 'old_relative': str(old_relative),
					               'old_path': str(old), 'visible_bounds': bounds,
					               'sha256': sha(path), 'original_sha256': sha(old)})
	# Validate everything before touching runtime assets.
	for frame in checks:
		relative = Path(frame['relative'])
		backup = OUT / 'originals' / frame['old_relative']
		backup.parent.mkdir(parents=True, exist_ok=True)
		backup.write_bytes(Path(frame['old_path']).read_bytes())
		(BASE / relative).write_bytes((OUT / 'rendered' / relative).read_bytes())
		old = BASE / frame['old_relative']
		if old.exists():
			old.unlink()
	for name in NAMES:
		for rotation in ROTATIONS:
			for action, count in (('work', 5 if name == 'birch0' else 4), ('idle_full', 1)):
				assert len(list((BASE / ('as_' + name) / action / str(rotation)).glob('*.png'))) == count
		assert (BASE / ('as_' + name) / 'work/tm_120000').exists()
	(OUT / 'assets.json').write_text(json.dumps({'frames': checks, 'native_pixels': [256, 320],
	                                          'logical_pixels': [128, 160], 'display_scale': 0.5,
	                                          'action_ids_preserved': True,
	                                          'reconstructed_sets': []}, indent=2) + '\n')
	make_sheets()
	print('PASS: 144 native HD frames, seven preserved action IDs, original growth timing, no clipped opaque pixels.')


def make_sheets():
	font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 21)
	small = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 16)
	sheet = Image.new('RGB', (1510, 90 + len(NAMES) * 365), '#202a27')
	growth = Image.new('RGB', (1410, 60 + len(NAMES) * 355), '#202a27')
	draw, stages = ImageDraw.Draw(sheet), ImageDraw.Draw(growth)
	draw.text((20, 12), 'REMAINING TREES / Original SD and native HD / Four views', font=font, fill='white')
	draw.text((20, 45), 'Left: old pixels enlarged 2x. Right: native renders. Tupelo: reconstructed broadleaf crowns.', font=small, fill='#ccd6cd')
	stages.text((20, 12), 'HD TREES / Four original growth stages and mature tree', font=font, fill='white')
	for row, name in enumerate(NAMES):
		y = 85 + row * 365
		draw.rectangle((10, y, 1500, y + 355), fill='#536a3e')
		draw.text((20, y + 5), name + (' / reconstructed' if name.startswith('tupelo') else ''), font=small, fill='white')
		with Image.open(OUT / 'originals' / ('as_' + name) / 'idle_full/45/0.png') as original:
			image = original.resize((128, 256), Image.Resampling.NEAREST)
			sheet.paste(image, (64, y + 79), image)
		for col, rotation in enumerate(ROTATIONS):
			with Image.open(BASE / ('as_' + name) / 'idle_full' / str(rotation) / '0@2x.png') as image:
				sheet.paste(image, (350 + col * 285, y + 32), image)
				draw.text((440 + col * 285, y + 7), str(rotation), font=small, fill='white')
		y = 55 + row * 355
		stages.rectangle((10, y, 1400, y + 345), fill='#536a3e')
		stages.text((20, y + 3), name, font=small, fill='white')
		for col in range(5):
			relative = f'work/45/{col}@2x.png' if col < 4 else 'idle_full/45/0@2x.png'
			with Image.open(BASE / ('as_' + name) / relative) as image:
				growth.paste(image, (15 + col * 280, y + 20), image)
	sheet.save(OUT / 'comparison.png')
	growth.save(OUT / 'growth.png')


if __name__ == '__main__':
	main()
