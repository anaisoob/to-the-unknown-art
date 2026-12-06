# SPDX-License-Identifier: GPL-2.0-or-later
"""Install the CC0-based HD people, storage cart and wind gusts.

People: external/uh-gfx/people-cc0-set/frames/<set> replace the SD frames of the same set;
the SD originals are kept in external/uh-gfx/people-cc0-set/original-sd/<set>. A walk lasts
as long as the figure needs for its stride at the units' speed (12 ticks a tile), so the feet
do not slide; work lasts as long as its Blender action.

Wind: <tree set>/gust from external/uh-gfx/{maple,tree}-wind-review becomes a new action
"gust" of the installed tree set (1760 ms). FIFE does not play it; the Godot game does.
"""
import hashlib
import shutil
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
GFX = ROOT / 'content/gfx'
PEOPLE = ROOT / 'external/uh-gfx/people-cc0-set'

# one walk cycle in ms, from the stance speed of each figure's Walk action (people-cc0-set/scenes)
WALK_MS = {
	'as_carrier0': 571, 'as_farmer0': 571, 'as_herder0': 571,
	'as_hunterunit0': 523, 'as_lumberjackunit0': 535,
	'as_male': 532, 'as_male2': 532, 'as_male3': 532, 'as_pioneermale0': 532,
	'as_settlermale0': 532, 'as_citizenmale0': 532,
	'as_female': 520, 'as_female2': 520, 'as_pioneerfemale0': 520,
	'as_settlerfemale0': 520, 'as_citizenfemale0': 520,
}
WORK_MS = {'as_hunterunit0': 1583, 'as_lumberjackunit0': 1000}  # Interact, Sword_Slash at 30 fps
CART = ROOT / 'external/uh-gfx/carrier-review/frames/as_cart_trial'
CART_ACTIONS = {'idle': 1, 'idle_full': 1, 'move': 18, 'move_full': 18}
CART_MS = 500
GUST_MS = 1760
WIND = [ROOT / 'external/uh-gfx/maple-wind-review/as_maple0']
WIND += sorted(p.parent for p in (ROOT / 'external/uh-gfx/tree-wind-review').glob('*/as_*/gust'))


def digest(path):
	return hashlib.sha256(path.read_bytes()).hexdigest()


def timing(action_dir, ms):
	keep = action_dir / f'tm_{ms}' / '.keepme'
	keep.parent.mkdir(parents=True, exist_ok=True)
	keep.write_text('')


def install_people():
	count = 0
	for name in sorted(WALK_MS):
		source = PEOPLE / 'frames' / name
		target = next(GFX.glob(f'units/**/{name}'))
		assert sorted(p.name for p in source.iterdir()) == sorted(p.name for p in target.iterdir()), name
		backup = PEOPLE / 'original-sd' / name
		if not backup.exists():
			assert not list(target.rglob('*@2x.png')), target
			shutil.copytree(target, backup)
		for action in sorted(source.iterdir()):
			for rotation in sorted(action.iterdir()):
				files = sorted(rotation.glob('*@2x.png'))
				assert files, rotation
				for f in files:
					with Image.open(f) as image:
						assert image.mode == 'RGBA', f
			shutil.rmtree(target / action.name)
			shutil.copytree(action, target / action.name)
			count += len(list((target / action.name).rglob('*.png')))
			if action.name.startswith('move'):
				timing(target / action.name, WALK_MS[name])
			elif action.name == 'work':
				timing(target / action.name, WORK_MS[name])
	return count


def install_cart():
	target = GFX / 'units/carrier' / CART.name
	files = []
	for action, count in CART_ACTIONS.items():
		for heading in range(0, 360, 45):
			rotation = CART / action / str(heading)
			expected = [rotation / f'{i:02d}@2x.png' for i in range(count)]
			assert sorted(rotation.glob('*.png')) == expected, rotation
			for path in expected:
				with Image.open(path) as image:
					assert image.mode == 'RGBA' and image.size == (192, 160), path
			files.extend(expected)
	for path in files:
		dest = target / path.relative_to(CART)
		dest.parent.mkdir(parents=True, exist_ok=True)
		shutil.copy2(path, dest)
	for action in CART_ACTIONS:
		timing(target / action, CART_MS)
	return len(files)


def install_wind():
	count = 0
	for source in WIND:
		target = next(GFX.glob(f'terrain/trees/{source.name}'))
		gust = target / 'gust'
		if gust.exists():
			shutil.rmtree(gust)
		for rotation in sorted(p for p in (source / 'gust').iterdir() if p.is_dir()):
			files = sorted(rotation.glob('*@2x.png'))
			assert len(files) == 22, rotation
			(gust / rotation.name).mkdir(parents=True)
			for f in files:
				shutil.copy2(f, gust / rotation.name / f.name)
			count += len(files)
		timing(gust, GUST_MS)
	return count


def main():
	people = install_people()
	cart = install_cart()
	wind = install_wind()
	print(f'Installed {people} HD people frames (16 sets, SD kept in original-sd) plus {cart} cart frames and {wind} gust frames ({len(WIND)} trees)')


if __name__ == '__main__':
	main()
