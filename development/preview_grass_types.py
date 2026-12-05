#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later

"""Generate native 2x grass candidates for in-engine comparison, outside game assets.

Sources: rubberduck's CC0 Stylized Grassland Tileset (external/oga-grass),
Poly Haven's CC0 Grass Ground and Forest Ground 04 (external/polyhaven).
The patch-noise and coastline algorithms come from polyhaven-trees at ccdc3894c.
Run from the repository root; outputs and provenance go to dist/previews/grass-types.
The GUI capture harness installs these textures temporarily; no savegame or game
terrain definition is changed before the user chooses an appearance.
"""

import hashlib
import io
import json
import random
import subprocess
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageStat

OUT = Path('dist/previews/grass-types')
DONOR = 'ccdc3894c'
SIZE = 1024
CELL = 64
STYLES = ('fresh', 'dry', 'flowers', 'forest')
ROTATIONS = (45, 135, 225, 315)
SOURCES = (
	Path('external/oga-grass/ground_grasses.png'),
	Path('external/polyhaven/grass_ground/grass_ground_diff_2k.png'),
	Path('external/polyhaven/forest_ground_04/forest_ground_04_diff_2k.png'),
)


def donor_tools():
	code = subprocess.run(['git', 'show', f'{DONOR}:development/make_grass.py'],
	                      check=True, capture_output=True).stdout
	namespace = {'__name__': '_grass_donor'}
	exec(compile(code, 'polyhaven-trees/development/make_grass.py', 'exec'), namespace)
	return namespace


def hash01(x, y, seed=0):
	"""Same deterministic spatial hash as polyhaven-trees' grass patches."""
	h = (x * 374761393 + y * 668265263 + seed * 2147483647) & 0xffffffff
	h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
	return (h ^ (h >> 16)) / 2 ** 32


def patch_noise(x, y, cell=14):
	fx, fy = x / cell, y / cell
	gx, gy = int(fx // 1), int(fy // 1)
	tx, ty = fx - gx, fy - gy
	tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
	top = hash01(gx, gy) * (1 - tx) + hash01(gx + 1, gy) * tx
	bottom = hash01(gx, gy + 1) * (1 - tx) + hash01(gx + 1, gy + 1) * tx
	return top * (1 - ty) + bottom * ty


def recolor(image, target):
	means = ImageStat.Stat(image).mean
	bands = [band.point(lambda value, gain=t / max(mean, 1): min(255, round(value * gain)))
	         for band, mean, t in zip(image.split(), means, target)]
	return Image.merge('RGB', bands)


def repeat(image, size=SIZE):
	out = Image.new('RGB', (size, size))
	for y in range(0, size, image.height):
		for x in range(0, size, image.width):
			out.paste(image, (x, y))
	return out


def noise_mask(seed, cell=90):
	rng = random.Random(seed)
	coarse = Image.new('L', (SIZE // cell + 2, SIZE // cell + 2))
	coarse.putdata([rng.randrange(256) for _ in range(coarse.width * coarse.height)])
	return coarse.resize((SIZE, SIZE), Image.Resampling.BICUBIC)


def materials():
	"""Keep source detail at native resolution, rather than enlarging old 64px tiles."""
	rng = random.Random(734)
	sheet = Image.open(SOURCES[0]).convert('RGBA')
	meadow = Image.new('RGB', (SIZE, SIZE))
	for y in range(SIZE // CELL):
		for x in range(SIZE // CELL):
			index = rng.randrange(16)
			# Bottom style is plain grass. Unproject its original 128x64 diamond.
			iso = sheet.crop(((index % 8) * 128, (6 + index // 8) * 64,
			                  (index % 8 + 1) * 128, (7 + index // 8) * 64))
			square = iso.transform((CELL, CELL), Image.Transform.AFFINE,
			                       (1, -1, 64, 0.5, 0.5, 0), Image.Resampling.BILINEAR)
			filled = Image.new('RGB', square.size, (64, 82, 34))
			filled.paste(square, mask=square.getchannel('A'))
			meadow.paste(recolor(filled, (64, 83, 37)), (x * CELL, y * CELL))
	fresh = meadow.copy()
	soil = repeat(Image.open(SOURCES[1]).convert('RGB').resize((512, 512), Image.Resampling.LANCZOS))
	dry = Image.blend(recolor(meadow, (113, 104, 64)), recolor(soil, (107, 97, 62)), 0.35)
	flowers = meadow.copy()
	leaves = repeat(Image.open(SOURCES[2]).convert('RGB').resize((256, 256), Image.Resampling.LANCZOS))
	forest = Image.composite(recolor(leaves, (77, 68, 48)),
	                         recolor(meadow, (56, 70, 35)), noise_mask(942))
	for style, image, count, palette in (
		('fresh', fresh, 36000, ((70, 92, 39), (82, 103, 48), (48, 72, 29))),
		('dry', dry, 22000, ((127, 116, 70), (139, 127, 79), (91, 90, 49))),
		('flowers', flowers, 28000, ((70, 92, 39), (82, 103, 48), (48, 72, 29))),
	):
		draw = ImageDraw.Draw(image)
		rng = random.Random(734)
		for _ in range(count):
			x, y = rng.randrange(SIZE), rng.randrange(SIZE)
			draw.line((x, y, x + rng.choice((-1, 0, 1)), y - rng.choice((1, 2, 3))),
			          fill=rng.choice(palette))
		if style == 'flowers':
			for _ in range(2000):
				x, y = rng.randrange(SIZE), rng.randrange(SIZE)
				if patch_noise(x / CELL + 11, y / CELL - 6, cell=3) < 0.52:
					continue
				draw.line((x, y + 1, x, y - 1), fill=(46, 73, 30))
				draw.ellipse((x - 1, y - 2, x + 1, y),
				             fill=rng.choice(((220, 215, 175), (205, 177, 84), (174, 146, 160))))
	draw = ImageDraw.Draw(forest)
	rng = random.Random(572)
	for _ in range(2200):
		x, y = rng.randrange(SIZE), rng.randrange(SIZE)
		draw.ellipse((x, y, x + 3, y + 1), fill=rng.choice(((104, 85, 49), (90, 77, 43), (118, 95, 58))))
	for _ in range(140):
		x, y = rng.randrange(SIZE), rng.randrange(SIZE)
		draw.line((x, y, x + rng.randrange(3, 7), y + 2), fill=(55, 48, 33))
	return dict(zip(STYLES, (fresh, dry, flowers, forest)))


def tile_texture(material, x, y, rotation=45, tint=True):
	"""Project a continuous world-space material onto the game's native 2x diamond."""
	local = Image.new('RGB', (CELL * 3, CELL * 3))
	for dy in range(-1, 2):
		for dx in range(-1, 2):
			sx, sy = ((x + dx) * CELL) % material.width, ((y + dy) * CELL) % material.height
			local.paste(material.crop((sx, sy, sx + CELL, sy + CELL)),
			            ((dx + 1) * CELL, (dy + 1) * CELL))
	ax, ay, bx, by = {45: (0.5, -1, 0.5, 1), 135: (-0.5, -1, 0.5, -1),
	                  225: (-0.5, 1, -0.5, -1), 315: (0.5, 1, -0.5, 1)}[rotation]
	image = local.transform((128, 128), Image.Transform.AFFINE,
	                        (ax, ay, 96 - ax * 64 - ay * 94,
	                         bx, by, 96 - bx * 64 - by * 94), Image.Resampling.BILINEAR)
	# Reuse the broad, smooth spatial variation of the donor branch.
	brightness = 0.92 + 0.17 * patch_noise(x, y) if tint else 1.0
	return image.point(lambda value: round(value * brightness))


def coast_mask(tools, shape, rotation):
	path = f'content/gfx/base/moderate/ts_grass-beach0/{shape}/{rotation}/0.png'
	original = subprocess.run(['git', 'show', f'ad16f17e8:{path}'], check=True, capture_output=True).stdout
	corners = tools['grass_corners'](Image.open(io.BytesIO(original)))
	mask = tools['diamond_mask']()
	return tools['soft_grass'](corners, mask, Image.new('RGBA', (64, 64), 'white'),
	                           random.Random(42 + rotation)).resize((128, 128), Image.Resampling.NEAREST)


def mixed_texture(materials_by_style, x, y, tree_positions):
	"""Preview continuous habitat transitions; forest litter follows actual trees."""
	images = {style: tile_texture(material, x, y) for style, material in materials_by_style.items()}
	masks = {name: Image.new('L', (17, 17)) for name in ('dry', 'flowers', 'forest')}
	for row in range(17):
		for col in range(17):
			px, py = col * 8, row * 8
			wx = x + (0.5 * px - py + 62) / 64
			wy = y + (0.5 * px + py - 126) / 64
			dry = min(1, max(0, (patch_noise(wx + 7, wy - 5, cell=6) - 0.43) * 4))
			flowers = min(0.8, max(0, (patch_noise(wx - 9, wy + 3, cell=4) - 0.48) * 5))
			distance = min(((wx - tx) ** 2 + (wy - ty) ** 2) ** 0.5
			               for tx, ty in tree_positions) if tree_positions else 99
			forest = min(0.95, max(0, (2.6 - distance) / 1.7))
			for name, value in (('dry', dry), ('flowers', flowers), ('forest', forest)):
				masks[name].putpixel((col, row), round(value * 255))
	image = images['fresh']
	for name in ('dry', 'flowers', 'forest'):
		# Sixteen intervals of eight pixels preserve world-space coordinates at edges.
		mask = masks[name].resize((136, 136), Image.Resampling.BILINEAR).crop((0, 0, 128, 128))
		image = Image.composite(images[name], image, mask)
	return image


def save_tile(material, style, x, y, mask, coast=None, rotation=45, texture=None):
	path = OUT / 'tiles' / style / f'{x}_{y}_{rotation}.png'
	path.parent.mkdir(parents=True, exist_ok=True)
	image = texture.copy() if texture is not None else tile_texture(material, x, y)
	if coast is None:
		image.putalpha(mask)
	else:
		shape_mask, beach = coast
		image = ImageChops.multiply(image, shape_mask.convert('RGB')).convert('RGBA')
		image.putalpha(shape_mask.getchannel('A'))
		image = Image.alpha_composite(beach, image)
	image.save(path)
	return path


def main():
	OUT.mkdir(parents=True, exist_ok=True)
	for name, image in materials().items():
		image.save(OUT / f'{name}-material.png')
	manifest = {
		'donor_commit': DONOR,
		'license': 'CC0 source textures, GPL-2.0-or-later generator',
		'sources': [{'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()} for path in SOURCES],
		'styles': list(STYLES), 'tile_pixels': [128, 128], 'logical_size': [64, 64],
		'note': 'Preview candidates only. Coast shape reuses donor geometry at its original resolution; grass detail is native 2x.',
		'source_urls': ['https://opengameart.org/content/stylized-grassland-tileset',
		                'https://polyhaven.com/a/grass_ground', 'https://polyhaven.com/a/forest_ground_04'],
	}
	(OUT / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
	print(OUT)


if __name__ == '__main__':
	main()
