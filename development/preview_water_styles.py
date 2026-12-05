#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""World-space water appearance candidates; never installs game assets.

Used by the retained GUI harness in dist/hd-buildings/screenshots/water-styles.
Original coastline/depth guides retain their footprint and dry sand. New surface
detail is evaluated at native @2x pixel centres across tile boundaries. The
photoreal candidate is an illustrative procedural normal/reflection material,
not a photograph or a complete physically based water renderer.
"""

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_hd_water import guides
from make_water import interpolate

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'dist/hd-buildings/screenshots/water-styles'
GUIDES = ROOT / 'external/uh-gfx/water/original-36c33abf8'
LABELS = (
    ('old', 'A / Previous sea (SD)'),
    ('current', 'B / Current HD sea'),
    ('natural', 'C / Softer natural HD'),
    ('photoreal', 'D / Realistic reflections HD'),
)
PALETTES = {
    'natural': [(0, (43, 99, 135)), (.6, (49, 122, 148)),
                (1, (90, 164, 161)), (1.35, (155, 188, 166)),
                (1.75, (194, 181, 144))],
    'photoreal': [(0, (24, 73, 99)), (.6, (35, 109, 127)),
                  (1, (72, 144, 141)), (1.35, (148, 178, 151)),
                  (1.75, (194, 181, 144))],
}


def coordinates(width, height, x, y):
    """45 degree camera inverse; image offsets match place_image()."""
    py, px = np.indices((height, width), dtype=float)
    sx = (px + .5 - width / 2) / 2
    shift = (width / 2) / 4 - (height / 2) / 2
    sy = (py + .5 - height / 2) / 2 + shift
    return x + sx / 64 - sy / 32, y + sx / 64 + sy / 32


def waves(x, y, phase=0):
    """Deterministic broad-band wind ripples without a one-cell repeat."""
    rng = np.random.default_rng(27011)
    a, b, height = np.zeros_like(x), np.zeros_like(x), np.zeros_like(x)
    # Weak coordinate warping breaks long straight crests; all tiles share it.
    wx = x + .045 * np.sin(1.7 * x + 2.1 * y)
    wy = y + .035 * np.sin(2.3 * x - 1.3 * y)
    for index in range(30):
        angle = rng.uniform(0, np.pi * 2)
        length = np.exp(rng.uniform(np.log(.10), np.log(2.2)))
        kx, ky = np.cos(angle) * 2 * np.pi / length, np.sin(angle) * 2 * np.pi / length
        offset = rng.uniform(0, 2 * np.pi)
        theta = kx * wx + ky * wy + offset - phase * (1 + index % 3)
        weight = .65 / np.sqrt(30) * (length / 2.2) ** .18
        a += weight * np.cos(theta) * np.cos(angle)
        b += weight * np.cos(theta) * np.sin(angle)
        height += weight * np.sin(theta)
    return a, b, height


def material(style, x, y, depth, broad, phase=0, wave_fields=None):
    a, b, height = waves(x, y, phase) if wave_fields is None else wave_fields
    palette = interpolate(PALETTES[style], depth)
    if style == 'natural':
        light = 5.5 * a + 3 * b + 2 * height
        crest = 7 * np.maximum(a + .45 * b - .40, 0) ** 1.7
        water = palette + (light + crest)[..., None] * np.array((.65, .9, 1.0))
    else:
        # Approximate Schlick Fresnel and a broad sun lobe on procedural normals.
        nx, ny = -.38 * a, -.38 * b
        norm = np.sqrt(nx * nx + ny * ny + 1)
        nx, ny, nz = nx / norm, ny / norm, 1 / norm
        dot = np.clip(-.82 * ny + .572 * nz, 0, 1)
        fresnel = .02 + .98 * (1 - dot) ** 5
        horizon = np.clip(.5 + 1.9 * ny, 0, 1)
        sky = np.stack((78 + 60 * horizon, 130 + 47 * horizon, 165 + 34 * horizon), axis=-1)
        reflection = np.minimum(.62, .12 + fresnel * 2)
        water = palette * (1 - reflection[..., None]) + sky * reflection[..., None]
        half_dot = np.clip(.20 * nx - .31 * ny + .929 * nz, 0, 1)
        sun = 95 * half_dot ** 110
        water += sun[..., None] * np.array((1, .98, .88))
        water += (4 * height + 6 * a)[..., None] * np.array((.55, .85, 1))
    # A little original broad colour avoids a synthetic uniform shoreline.
    residual = broad - interpolate([(0, (49, 105, 139)), (1, (126, 152, 143)),
                                     (2, (194, 181, 144))], depth)
    return water + residual * .18, height


def render(style, name, shape, rotation, x, y, phase=0):
    source_name = 'ts_beach-shallow0' if name == 'ts_beach-shallow-waves0' else name
    depth, broad, paint, alpha = guides(GUIDES / source_name / shape / str(rotation) / '0.png')
    wx, wy = coordinates(alpha.width, alpha.height, x, y)
    water, height = material(style, wx, wy, depth, broad, phase)
    wet = np.clip((1.78 - depth) / .28, 0, 1)[..., None]
    result = paint * (1 - wet) + water * wet
    if name == 'ts_beach-shallow-waves0':
        # Irregular, translucent lace near the beach, rather than a solid rim.
        crest = 1.36 + .035 * np.sin(phase) + .025 * np.tanh(height)
        band = np.exp(-((depth - crest) / .060) ** 2)
        broken = np.clip(.43 + .33 * height, .07, .85)
        foam = (band * broken * (.48 if style == 'natural' else .62))[..., None]
        result = result * (1 - foam) + np.array((226, 234, 220)) * foam
    pixels = np.dstack((np.rint(result).clip(0, 255).astype('uint8'), np.asarray(alpha)))
    path = OUT / 'tiles' / style / f'{name}-{shape}-{rotation}-{x}-{y}-{phase:.3f}@2x.png'
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(pixels).save(path)
    return path


def sheets():
    font_path = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    font = ImageFont.truetype(font_path, 25)
    small = ImageFont.truetype(font_path, 18)
    for zoom in (1, 2):
        sheet = Image.new('RGB', (2080, 1650), '#19252b')
        draw = ImageDraw.Draw(sheet)
        draw.text((20, 12), f'SEA / Same paused scene / Zoom {zoom}x', font=font, fill='white')
        for index, (name, label) in enumerate(LABELS):
            capture = Image.open(OUT / f'{name}-zoom{zoom}.png').convert('RGB')
            left, top = (capture.width - 1024) // 2, (capture.height - 768) // 2
            capture = capture.crop((left, top + 30, left + 1024, top + 768))
            x, y = 12 + index % 2 * 1040, 57 + index // 2 * 780
            draw.text((x, y), label, font=font, fill='white')
            sheet.paste(capture, (x, y + 35))
        draw.text((15, 1624), 'C and D: procedural native HD candidates, shown in the engine. D illustrates a more photographic material.', font=small, fill='#cbd8df')
        sheet.save(OUT / f'comparison-zoom{zoom}.png')
    detail = Image.new('RGB', (1200, 750), '#19252b')
    draw = ImageDraw.Draw(detail)
    draw.text((15, 10), 'SEA / Surface detail / Same native screenshot pixels', font=font, fill='white')
    for index, (name, label) in enumerate(LABELS):
        capture = Image.open(OUT / f'{name}-zoom2.png').convert('RGB')
        x, y = 12 + index % 2 * 600, 60 + index // 2 * 345
        draw.text((x, y), label, font=small, fill='white')
        detail.paste(capture.crop((400, 35, 980, 335)), (x, y + 30))
    detail.save(OUT / 'surface-detail.png')
    manifest = {'preview_only': True, 'styles': dict(LABELS),
                'projection': '45 degree only', 'open_water_animation_installed': False,
                'generator_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (OUT / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')


if __name__ == '__main__':
    sheets()
