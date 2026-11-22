#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later

"""Check installed terrain dimensions, shared borders and periodic atlas reuse."""

import json
import runpy
from pathlib import Path

from PIL import Image

_runtime = runpy.run_path('horizons/world/grass.py')
PERIOD = _runtime['PERIOD']
habitat_set = _runtime['habitat_set']

BASE = Path('content/gfx/base/moderate')
OUT = Path('dist/hd-buildings/screenshots/natural-grass-installed')
STEPS = {45: ((64, -32), (64, 32)), 135: ((-64, -32), (64, -32)),
         225: ((-64, 32), (-64, -32)), 315: ((64, 32), (-64, 32))}


def main():
	frames = pixels = edges = 0
	for index in range(PERIOD ** 2):
		for rotation in STEPS:
			paths = [(BASE / f'ts_habitat{index}/straight/{rotation}/0@2x.png', (128, 68))]
			for orientation in STEPS:
				paths.extend((BASE / f'ts_habitatcoast{index}_r{orientation}/{shape}/{rotation}/0@2x.png', (128, 80))
				             for shape in ('straight', 'curve_in', 'curve_out'))
			for path, size in paths:
				with Image.open(path) as image:
					assert image.size == size and image.getchannel('A').getbbox(), path
					pixels += image.width * image.height
					frames += 1
	for camera, steps in STEPS.items():
		images = {index: Image.open(BASE / f'ts_habitat{index}/straight/{camera}/0@2x.png').convert('RGB')
			      for index in range(PERIOD ** 2)}
		for x in range(PERIOD):
			for y in range(PERIOD):
				a = images[x * PERIOD + y]
				for (nx, ny), (dx, dy) in zip(((x + 1, y), (x, y + 1)), steps):
					b = images[(nx % PERIOD) * PERIOD + ny % PERIOD]
					pa, pb = (64 + dx // 2, 34 + dy // 2), (64 - dx // 2, 34 - dy // 2)
					error = max(abs(u - v) for u, v in zip(a.getpixel(pa), b.getpixel(pb)))
					assert error <= 2, (x, y, camera, nx, ny, error)
					assert habitat_set(nx, ny) == f'ts_habitat{(nx % PERIOD) * PERIOD + ny % PERIOD}'
					edges += 1
	OUT.mkdir(parents=True, exist_ok=True)
	(OUT / 'assets.json').write_text(json.dumps({
		'frames': frames, 'period': PERIOD, 'edge_checks': edges,
		'raw_rgba_mib': round(pixels * 4 / 1024 ** 2, 1),
		'land_yshift': -1, 'coast_yshift': -4,
	}, indent=2) + '\n')
	print(f'PASS: {frames} HD frames, {edges} shared borders including periodic reuse; {pixels * 4 / 1024 ** 2:.1f} MiB unpadded RGBA')


if __name__ == '__main__':
	main()
