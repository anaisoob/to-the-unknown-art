#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Install the four approved-for-trial CC0 broadleaf candidates with growth."""
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path('dist/hd-buildings/screenshots/tupelo-candidates')
BASE = Path('content/gfx/terrain/trees')
TREES = (
	('A / European beech', 'european-beech', 'as_tupelo0'),
	('B / Horse chestnut', 'horse-chestnut', 'as_tupelo1'),
	('C / Sugar maple', 'sugar-maple', 'as_tupelo2'),
	('D / Grey alder', 'grey-alder', 'as_alder_tevy_hd'),
)


def sha(path):
	return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
	catalog = json.loads(Path('external/tevy/catalog-selected.json').read_text())
	frames = []
	for label, model, action_set in TREES:
		metadata = next(item for item in catalog if item['slug'] == model)
		assert metadata['license'] == 'CC0-1.0'
		assert sha(Path('external/tevy') / (model + '-v1.glb')) == metadata['files'][0]['sha256']
		geometry = json.loads((OUT / 'growth' / (model + '-geometry.json')).read_text())
		assert sha(Path(geometry['model'])) == geometry['model_sha256']
		assert len(geometry['geometry']) == 20
		assert all(abs(frame['ground_z']) < 0.001 for frame in geometry['geometry'])
		for action, count in (('work', 4), ('idle_full', 1)):
			for rotation in (45, 135, 225, 315):
				for stage in range(count):
					relative = Path(action) / str(rotation) / (str(stage) + '@2x.png')
					source = OUT / 'growth' / ('as_' + model) / relative
					with Image.open(source) as image:
						assert image.mode == 'RGBA' and image.size == (256, 288)
						bounds = image.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
						assert bounds and 0 < bounds[0] < bounds[2] < 256 and 0 < bounds[1] < bounds[3] < 288, (source, bounds)
					frames.append({'set': action_set, 'model': model, 'relative': str(relative),
					               'source': str(source), 'sha256': sha(source), 'visible_bounds': bounds})
	# Validate all candidates before replacing any active graphics.
	for frame in frames:
		path = BASE / frame['set'] / frame['relative']
		path.parent.mkdir(parents=True, exist_ok=True)
		path.write_bytes(Path(frame['source']).read_bytes())
		# Preserve original SD art in the existing hash-backed backup; avoid mixing
		# it into the new growth animation as additional frames.
		old = path.with_name(path.name.replace('@2x', ''))
		if old.exists():
			backup = Path('dist/hd-buildings/screenshots/remaining-trees/originals') / frame['set'] / frame['relative'].replace('@2x', '')
			assert backup.read_bytes() == old.read_bytes()
			old.unlink()
	for _, _, action_set in TREES:
		(BASE / action_set / 'work/tm_120000').touch()
		for action, count in (('work', 4), ('idle_full', 1)):
			for rotation in (45, 135, 225, 315):
				assert len(list((BASE / action_set / action / str(rotation)).glob('*.png'))) == count
	(OUT / 'installed-assets.json').write_text(json.dumps({'frames': frames, 'native_pixels': [256, 288],
	                                                    'scale': 0.5, 'yshift': -40,
	                                                    'mapping': list(TREES), 'trial_all_four_authorized': True}, indent=2) + '\n')
	font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 20)
	sheet = Image.new('RGB', (1430, 4 * 340 + 60), '#202a27')
	draw = ImageDraw.Draw(sheet)
	draw.text((15, 15), 'FOUR INSTALLED HD BROADLEAF TREES / Growth stages and mature tree', font=font, fill='white')
	for row, (label, _, action_set) in enumerate(TREES):
		y = 55 + row * 340
		draw.rectangle((5, y, 1425, y + 330), fill='#536a3e')
		draw.text((15, y + 5), label, font=font, fill='white')
		for col in range(5):
			relative = f'work/45/{col}@2x.png' if col < 4 else 'idle_full/45/0@2x.png'
			with Image.open(BASE / action_set / relative) as image:
				sheet.paste(image, (15 + col * 285, y + 35), image)
	sheet.save(OUT / 'installed-growth.png')
	print('PASS: 80 native HD frames installed; all four candidates, four growth stages, original three save IDs retained.')


if __name__ == '__main__':
	main()
