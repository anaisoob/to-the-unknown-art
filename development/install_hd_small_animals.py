# SPDX-License-Identifier: GPL-2.0-or-later
"""Install the native-HD fox and rabbit made by development/render_hd_small_animals.py.

	uv run --no-project --with pillow python -m development.install_hd_small_animals

The SD frames are kept, with their hashes, under external/uh-gfx/<set>/original-sd
(UH_EXTERNAL= another external/ folder). Timing folders (tm_*) stay as they are.
The shadow catcher leaves an alpha of 1 to 3 over the whole frame, a faint square around
the animal on the map; the installed frames lose that floor.
"""
import hashlib
import json
import os
import shutil
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
RENDERED = ROOT / 'dist/hd-buildings/screenshots/hd-small-animals/native'
ANIMALS = ROOT / 'content/gfx/units/animals'
EXTERNAL = Path(os.environ.get('UH_EXTERNAL', ROOT / 'external'))
SETS = ('as_fox0', 'as_rabbit0')
# alpha up to this is the shadow catcher's haze, not the animal or its shadow
HAZE = 5


def digest(path):
	return hashlib.sha256(path.read_bytes()).hexdigest()


def check(set_id):
	source = RENDERED / set_id
	for action in ('idle', 'move'):
		for angle in range(0, 360, 45):
			folder = source / action / str(angle)
			assert {p.name for p in folder.glob('*.png')} == {f'{i}@2x.png' for i in range(10)}, folder
			for path in folder.glob('*.png'):
				with Image.open(path) as image:
					assert image.mode == 'RGBA' and image.size == (64, 64), path
					box = image.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
					assert box and box[0] > 0 and box[1] > 0 and box[2] < 64 and box[3] < 64, (path, box)


def install(set_id):
	target = ANIMALS / set_id
	archive = EXTERNAL / 'uh-gfx' / set_id / 'original-sd'
	if not archive.exists():
		assert all('@2x' not in p.name for p in target.rglob('*.png')), 'already HD'
		shutil.copytree(target, archive / set_id)
		hashes = {str(p.relative_to(archive)): digest(p) for p in sorted((archive / set_id).rglob('*.png'))}
		(archive / 'original-hashes.json').write_text(json.dumps(hashes, indent=2) + '\n')
	for path in target.rglob('*.png'):
		path.unlink()
	count = 0
	for path in sorted((RENDERED / set_id).rglob('*@2x.png')):
		destination = target / path.relative_to(RENDERED / set_id)
		destination.parent.mkdir(parents=True, exist_ok=True)
		with Image.open(path) as image:
			image = image.convert('RGBA')
		alpha = image.getchannel('A').point(lambda a: max(0, round((a - HAZE) * 255 / (255 - HAZE))))
		image.putalpha(alpha)
		image.save(destination, optimize=True)
		assert all(image.getpixel(corner)[3] == 0 for corner in ((0, 0), (63, 0), (0, 63), (63, 63))), destination
		count += 1
	print(set_id, count, 'HD frames')


def main():
	for set_id in SETS:
		check(set_id)
	for set_id in SETS:
		install(set_id)


if __name__ == '__main__':
	main()
