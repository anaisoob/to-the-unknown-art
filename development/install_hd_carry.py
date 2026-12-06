# SPDX-License-Identifier: GPL-2.0-or-later
"""Install what the hunter and the lumberjack carry home (the user's choice, 2026-12-06).

The lumberjack carries a log balanced on his left shoulder, held by his left hand; the hunter
a roe across his shoulders, both hands at its legs, or a hare in his still right hand.
Rendered by development/art-sources-scripts/people-cc0-set/render.py (its copy in
external/uh-gfx/people-cc0-set) with the other actions of the two figures; only the carrying
actions are taken here, the others stay as installed by install_hd_people_wind.py. The walk
timings (tm_* folders) are kept.
"""
import shutil
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
FRAMES = ROOT / 'external/uh-gfx/people-cc0-set/frames'
SETS = {
	'units/lumberjack/as_lumberjackunit0': ('idle_full', 'move_full'),
	'units/hunter/as_hunterunit0': ('idle_full', 'move_full', 'idle_full_rabbit', 'move_full_rabbit'),
}


def main():
	count = 0
	for folder, actions in SETS.items():
		target = ROOT / 'content/gfx' / folder
		for action in actions:
			source = FRAMES / target.name / action
			for rotation in sorted(p for p in (target / action).iterdir() if not p.name.startswith('tm_')):
				new = sorted((source / rotation.name).glob('*@2x.png'))
				old = sorted(rotation.glob('*@2x.png'))
				assert [p.name for p in new] == [p.name for p in old], (rotation, len(new), len(old))
				for f in new:
					with Image.open(f) as image:
						assert image.mode == 'RGBA' and image.size == (64, 84), f
				shutil.rmtree(rotation)
				shutil.copytree(source / rotation.name, rotation)
				count += len(new)
	print('PASS: %d carrying frames installed' % count)


if __name__ == '__main__':
	main()
