#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later

"""Validate and install native HD mushrooms, preserving action IDs for old saves."""

import hashlib
import json
from pathlib import Path

from PIL import Image

PREVIEW = Path('dist/previews/hd-mushrooms')
BASE = Path('content/gfx/terrain/ambient')
OUT = Path('dist/hd-buildings/screenshots/hd-mushrooms')


def main():
	manifest = json.loads((PREVIEW / 'rendered/manifest.json').read_text())
	assert len(manifest['frames']) == 24
	checked = []
	for variant in range(6):
		for rotation in (45, 135, 225, 315):
			relative = Path(f'as_mushroom{variant}/idle/{rotation}')
			new_path = PREVIEW / 'rendered' / relative / '0@2x.png'
			old_path = BASE / relative / '000.png'
			backup = PREVIEW / 'originals' / relative / '000.png'
			if not old_path.exists():
				old_path = backup
			with Image.open(new_path) as image, Image.open(old_path) as original:
				assert image.size == (128, 128) and original.size == (64, 64)
				bounds = image.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
				old_bounds = original.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
				assert bounds and old_bounds
				assert 0 < bounds[0] < bounds[2] < 128 and 0 < bounds[1] < bounds[3] < 128
				# This also catches swapping clockwise/counterclockwise view labels
				# for the asymmetric multi-mushroom clusters.
				error = max(abs(a / 2 - b) for a, b in zip(bounds, old_bounds))
				assert error <= 3, (relative, bounds, old_bounds, error)
			checked.append({'relative': str(relative), 'bounds': bounds,
			                'logical_bounds_error': error, 'old_path': str(old_path),
			                'sha256': hashlib.sha256(new_path.read_bytes()).hexdigest()})
	# All rotations are checked before any runtime frame is replaced.
	for frame in checked:
		relative = Path(frame['relative'])
		backup = PREVIEW / 'originals' / relative / '000.png'
		backup.parent.mkdir(parents=True, exist_ok=True)
		backup.write_bytes(Path(frame['old_path']).read_bytes())
		(BASE / relative / '0@2x.png').write_bytes((PREVIEW / 'rendered' / relative / '0@2x.png').read_bytes())
		old = BASE / relative / '000.png'
		if old.exists():
			old.unlink()
		assert len(list((BASE / relative).glob('*.png'))) == 1
	OUT.mkdir(parents=True, exist_ok=True)
	(OUT / 'assets.json').write_text(json.dumps({'frames': checked, 'native_pixels': [128, 128],
	                                           'display_scale': 0.35, 'logical_canvas': [45, 45],
	                                           'action_set_ids_preserved': True,
	                                           'source': manifest['source'],
	                                           'source_sha256': manifest['source_sha256']}, indent=2) + '\n')
	print('PASS: 24 native HD frames installed, original view directions and smaller footprint preserved.')


if __name__ == '__main__':
	main()
