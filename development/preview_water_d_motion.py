#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Bake a bounded animated D review scene, without replacing installed water.

The sea shares one10-cell periodic sprite animation; shoreline sprites sample
the same field at their actual positions. Only the demonstrated45 degree view
is supported. This is an optional review bundle, not a production terrain system.
"""

import hashlib
import json
import re
from functools import lru_cache
from pathlib import Path

import numpy as np
import preview_water_styles as preview
from make_hd_water import guides
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'dist/hd-buildings/water-d-preview'
FRAMES = 32
DURATION = 8000
PERIOD = 10


def basis(x, y):
    """Six temporal Fourier bases for the shared wind-wave spectrum."""
    rng = np.random.default_rng(27011)
    fields = np.zeros((3, 2, 3, *x.shape), dtype=np.float32)
    wx = x + .045 * np.sin(2 * np.pi / PERIOD * (3 * x + 3 * y))
    wy = y + .035 * np.sin(2 * np.pi / PERIOD * (4 * x - 2 * y))
    for index in range(30):
        angle = rng.uniform(0, np.pi * 2)
        length = np.exp(rng.uniform(np.log(.10), np.log(2.2)))
        kx = round(np.cos(angle) * PERIOD / length) * 2 * np.pi / PERIOD
        ky = round(np.sin(angle) * PERIOD / length) * 2 * np.pi / PERIOD
        theta = kx * wx + ky * wy + rng.uniform(0, 2 * np.pi)
        weight = .65 / np.sqrt(30) * (length / 2.2) ** .18
        c, s = np.cos(theta) * weight, np.sin(theta) * weight
        group = index % 3
        fields[group, 0, 0] += c * np.cos(angle)
        fields[group, 1, 0] += s * np.cos(angle)
        fields[group, 0, 1] += c * np.sin(angle)
        fields[group, 1, 1] += s * np.sin(angle)
        fields[group, 0, 2] += s
        fields[group, 1, 2] -= c
    return fields


def evaluate(fields, phase):
    result = np.zeros_like(fields[0, 0])
    for group in range(3):
        result += fields[group, 0] * np.cos((group + 1) * phase)
        result += fields[group, 1] * np.sin((group + 1) * phase)
    return result


@lru_cache(maxsize=20)
def guide(name, shape, rotation):
    source = 'ts_beach-shallow0' if name == 'ts_beach-shallow-waves0' else name
    return guides(preview.GUIDES / source / shape / str(rotation) / '0.png')


def bake(name, shape, rotation, x, y, key):
    depth, broad, paint, alpha = guide(name, shape, rotation)
    wx, wy = preview.coordinates(alpha.width, alpha.height, x, y)
    fields = basis(wx, wy)
    wet = np.clip((1.78 - depth) / .28, 0, 1)[..., None]
    destination = OUT / 'frames' / key
    destination.mkdir(parents=True, exist_ok=True)
    first = last = None
    max_step = 0
    for frame in range(FRAMES):
        phase = frame * 2 * np.pi / FRAMES
        wave = evaluate(fields, phase)
        water, height = preview.material('photoreal', wx, wy, depth, broad, phase, wave)
        pixels = paint * (1 - wet) + water * wet
        if name == 'ts_beach-shallow-waves0':
            # A slower beach surge over the same smoothly advancing wind ripples.
            crest = 1.36 + .035 * np.sin(phase) + .025 * np.tanh(height)
            band = np.exp(-((depth - crest) / .060) ** 2)
            broken = np.clip(.43 + .33 * height, .07, .85)
            foam = (band * broken * .62)[..., None]
            pixels = pixels * (1 - foam) + np.array((226, 234, 220)) * foam
        pixels = np.rint(pixels).clip(0, 255).astype('uint8')
        if last is not None:
            max_step = max(max_step, float(np.abs(pixels.astype(float) - last).mean()))
        if first is None:
            first = pixels.astype(float)
        last = pixels.astype(float)
        rgba = np.dstack((pixels, np.asarray(alpha)))
        Image.fromarray(rgba).save(destination / f'{frame}@2x.png')
    wrap = float(np.abs(first - last).mean())
    assert wrap <= max_step * 1.5 + .05, (key, wrap, max_step)
    return {'key': key, 'dimensions': [alpha.width, alpha.height],
            'max_step': max_step, 'wrap_step': wrap}


def main():
    pattern = re.compile(r'^(ts_[\w-]+)-(straight|curve_in|curve_out)-(\d+)-(-?\d+)-(-?\d+)-0\.000@2x.png$')
    records, animations = [], {}
    for path in sorted((preview.OUT / 'tiles/photoreal').glob('*.png')):
        match = pattern.match(path.name)
        assert match, path
        name, shape, rotation, x, y = match.groups()
        rotation, x, y = int(rotation), int(x), int(y)
        key = f'{name}_{shape}_{rotation}_{x % PERIOD}_{y % PERIOD}'
        records.append({'name': name, 'shape': shape, 'rotation': rotation,
                        'x': x, 'y': y, 'key': key})
        if key not in animations:
            animations[key] = (name, shape, rotation, x % PERIOD, y % PERIOD)
    checks = []
    for index, (key, args) in enumerate(animations.items()):
        checks.append(bake(*args, key))
        if index % 10 == 0:
            print(f'Baked {index + 1}/{len(animations)} animations', flush=True)
    manifest = {'camera': 45, 'center': [67, 36], 'frames': FRAMES,
                'duration_ms': DURATION, 'period_cells': PERIOD,
                'records': records, 'animations': checks, 'preview_only': True,
                'source_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (OUT / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(f'Complete: {len(animations)} shared animations, {len(records)} instances', flush=True)


if __name__ == '__main__':
    main()
