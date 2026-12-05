# SPDX-License-Identifier: GPL-2.0-or-later
"""Install native-HD ships rendered from their original Blender scenes.

	uv run --no-project --with numpy --with pillow python -m development.install_hd_ships SHIP RENDERED

SHIP is frigate, pirate, fisher or trader; RENDERED the output of development/render_hd_<ship>.py
(idle/<r>/0@2x.png and the ship's animations). Idle and move are the same still image where
the SD set has one move frame; the sinking is made from the idle image by make_sink_frames.
The SD frames are kept, with their hashes, under external/uh-gfx/<set>/original-sd
(UH_EXTERNAL= another external/ folder). Timing folders (tm_*) stay as they are.
"""
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from development.make_sink_frames import DURATION_MS, sink_frames

ROOT = Path(__file__).resolve().parents[1]
SHIPS = ROOT / 'content/gfx/units/ships'
EXTERNAL = Path(os.environ.get('UH_EXTERNAL', ROOT / 'external'))
ROTATIONS = range(0, 360, 45)

# set -> (folder, native size, {action: frame names}); 'move' None: the idle image
SETS = {
	'frigate': {'as_frigate0': ('frigate', 512, {
		'fire_left': ['%02d' % i for i in range(42)], 'fire_right': ['%02d' % i for i in range(42)]})},
	'pirate': {s: ('pirates', 448, {'move': ['%04d' % i for i in range(16)]}) for s in ('as_pirate0', 'as_pirate1')},
	'fisher': {'as_fisher0': ('fishers', 128, {})},
	'trader': {'as_trader0': ('freetraders', 528, {})},
}


def digest(path):
	return hashlib.sha256(path.read_bytes()).hexdigest()


def install(set_id, folder, size, actions, source, rng):
	target = SHIPS / folder / set_id
	archive = EXTERNAL / 'uh-gfx' / set_id / 'original-sd'
	if not archive.exists():
		assert all('@2x' not in p.name for p in target.rglob('*.png')), 'already HD'
		shutil.copytree(target, archive / set_id)
		hashes = {str(p.relative_to(archive)): digest(p) for p in sorted((archive / set_id).rglob('*.png'))}
		(archive / 'original-hashes.json').write_text(json.dumps(hashes, indent=2) + '\n')
	staged = ROOT / 'build/hd-ships-staged' / set_id
	shutil.rmtree(staged, ignore_errors=True)
	count = 0

	def put(image, action, rotation, name):
		nonlocal count
		folder = staged / action / str(rotation)
		folder.mkdir(parents=True, exist_ok=True)
		image.save(folder / (name + '@2x.png'), optimize=True)
		count += 1

	for rotation in ROTATIONS:
		base = Image.open(source / 'idle' / str(rotation) / '0@2x.png').convert('RGBA')
		assert base.size == (size, size), base.size
		assert base.getchannel('A').getbbox(), (set_id, rotation)  # (the SD crop is kept, edges included)
		put(base, 'idle', rotation, '0')
		if 'move' not in actions:
			put(base, 'move', rotation, '0')
		for action, names in actions.items():
			for name in names:
				with Image.open(source / action / str(rotation) / (name + '@2x.png')) as frame:
					assert frame.size == (size, size) and frame.mode == 'RGBA'
					put(frame, action, rotation, name)
		for index, frame in enumerate(sink_frames(base, rng)):
			put(frame, 'sink', rotation, '%02d' % index)
	for action in {p.parent.parent.name for p in staged.rglob('*.png')}:  # only the actions made here
		for path in (target / action).rglob('*.png'):
			path.unlink()
	shutil.copytree(staged, target, dirs_exist_ok=True)
	assert (target / 'sink' / f'tm_{DURATION_MS}').exists()
	shutil.rmtree(staged)
	print('%s: installed %d native HD frames (%dx%d)' % (set_id, count, size, size))


def main(ship, source):
	rng = np.random.default_rng(11)
	for set_id, (folder, size, actions) in SETS[ship].items():
		install(set_id, folder, size, actions, source / set_id if len(SETS[ship]) > 1 else source, rng)
	shutil.rmtree(ROOT / 'build/hd-ships-staged', ignore_errors=True)


if __name__ == '__main__':
	main(sys.argv[1], Path(sys.argv[2]))
