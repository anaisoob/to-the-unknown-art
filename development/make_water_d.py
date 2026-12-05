#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Bake production D sea plus translucent depth/surf layers for every coastline.

One32-frame native sea animation serves every camera and map. Water portions of
the original shore guides become transmission/tint overlays: their depth colour
and dry sand remain, while the shared sea's moving reflections show through.
No coordinate-specific terrain libraries or runtime NumPy dependency are needed.
"""

import argparse
import json
from pathlib import Path

import numpy as np
import preview_water_styles as preview
from make_hd_sand import shared_beach
from make_hd_water import guides
from make_water import ORIGINAL, interpolate
from PIL import Image, ImageFilter, ImageOps
from preview_water_d_motion import DURATION, FRAMES, basis, evaluate

SETS = ('ts_deep0', 'ts_shallow0', 'ts_shallow-deep0', 'ts_beach-shallow-waves0')


def joined_depth(depth, u, v, beach=False):
    """Reconstruct shared edge profiles from the guide's terrain corner types.

    Painted guides have different colour noise and foam at matching edges.
    Blurring each diamond independently cannot make those depths agree. Use the
    same profile between each pair of corner types, retaining guide detail away
    from the boundary. Flat shallow/deep edges also meet their uniform tiles.
    """
    corners = []
    for x, y in ((-.43, -.43), (-.43, .43), (.43, -.43), (.43, .43)):
        sample = (abs(u - x) < .05) & (abs(v - y) < .05)
        corners.append(round(float(np.median(depth[sample]))))
    x, y = np.clip(u + .5, 0, 1), np.clip(v + .5, 0, 1)
    a, b, c, d = corners
    field = a * (1-x) * (1-y) + b * (1-x) * y + c * x * (1-y) + d * x * y
    low = 1 if beach else 0
    fraction = np.clip((field - low - .28) / .48, 0, 1)
    canonical = low + fraction * fraction * (3 - 2 * fraction)
    distance = .5 - np.maximum(abs(u), abs(v))
    blend = np.clip(distance / .28, 0, 1)
    blend = blend * blend * (3 - 2 * blend)
    return canonical * (1 - blend) + depth * blend


def sea(source, destination):
    depth, broad, _, alpha = guides(source / 'ts_deep0/straight/45/0.png')
    # Same field origin as the accepted moving D scene. Ten-cell shifts alias.
    wx, wy = preview.coordinates(alpha.width, alpha.height, 9, 9)
    fields = basis(wx, wy)
    directory = destination / 'ts_deep0/straight/45'
    directory.mkdir(parents=True, exist_ok=True)
    mean = np.zeros(3)
    opaque = np.asarray(alpha) == 255
    for frame in range(FRAMES):
        phase = 2 * np.pi * frame / FRAMES
        wave = evaluate(fields, phase)
        rgb, _ = preview.material('photoreal', wx, wy, depth, broad, phase, wave)
        rgb = np.rint(rgb).clip(0, 255).astype('uint8')
        mean += rgb[opaque].mean(axis=0) / FRAMES
        Image.fromarray(np.dstack((rgb, np.asarray(alpha)))).save(directory / f'{frame}@2x.png')
    marker(directory.parent)
    return mean


def marker(directory):
    path = directory / f'tm_{DURATION}'
    path.mkdir(exist_ok=True)
    (path / '.keepme').touch()


def shoreline(source, destination, name, sea_mean, dry_sand=None):
    original = 'ts_beach-shallow0' if name == SETS[-1] else name
    for path in sorted((source / original).glob('*/*/0.png')):
        depth, broad, paint, coverage = guides(path)
        paint_depth = depth
        u, v = preview.coordinates(coverage.width, coverage.height, 0, 0)
        owned = (u >= -.5) & (u < .5) & (v >= -.5) & (v < .5)
        depth = joined_depth(depth, u, v, beach=name == SETS[-1])
        # Painted colour variation must not reintroduce independent edge tints.
        broad = interpolate(ORIGINAL, depth)
        if name == 'ts_shallow0':
            # An open shallow tile has one depth. Its ripples come from the shared
            # sea, rather than a repeating patch of the old painted grain.
            depth = np.ones_like(depth)
            broad = np.broadcast_to(np.array((126., 152., 143.)), broad.shape)
        zeros = np.zeros_like(depth)
        target, _ = preview.material('photoreal', zeros, zeros, depth, broad,
                                     wave_fields=(zeros, zeros, zeros))
        zero_depth = np.zeros((1, 1))
        original_deep = np.array([[[49., 105., 139.]]])
        reference, _ = preview.material('photoreal', zero_depth, zero_depth,
                                        zero_depth, original_deep,
                                        wave_fields=(zero_depth, zero_depth, zero_depth))
        target += sea_mean - reference[0, 0]
        wet = np.clip((1.78 - paint_depth) / .28, 0, 1)[..., None]
        # Old opaque diamonds deliberately overlap along their outer raster rows.
        # A translucent material must own each screen pixel once, or those rows
        # blend twice and draw a bright diagonal grid. Keep dry sand overhangs.
        mask = np.asarray(coverage).copy()
        mask[~owned & (wet[..., 0] > 0)] = 0
        dry = paint if dry_sand is None else dry_sand
        target = target * wet + dry * (1 - wet)
        # Find sufficient opacity for the desired tint without clipping RGB.
        required = np.maximum((target - sea_mean) / (255 - sea_mean),
                              (sea_mean - target) / sea_mean).max(axis=-1)
        opacity = np.maximum(np.clip(depth / 1.7, 0, .96), required).clip(.001, 1)
        # Transmission follows water depth across the whole tile. An opaque rim
        # would erase the sea reflections and reveal every isometric tile edge.
        opacity = opacity * wet[..., 0] + (1 - wet[..., 0])
        padded = ImageOps.expand(coverage, 8)
        fade = np.asarray(padded.filter(ImageFilter.MinFilter(13)).filter(
            ImageFilter.GaussianBlur(2)), dtype=float)[8:-8, 8:-8] / 255
        protected = np.asarray(padded.filter(ImageFilter.MinFilter(7)))[8:-8, 8:-8] == 255
        fade *= protected
        grain = (paint.mean(axis=-1) - broad.mean(axis=-1)) / 16
        broken = np.clip(.43 + .17 * grain, .07, .85)
        count = FRAMES if name == SETS[-1] else 1
        directory = destination / name / path.parent.relative_to(source / original)
        directory.mkdir(parents=True, exist_ok=True)
        for frame in range(count):
            phase = 2 * np.pi * frame / FRAMES
            foam = np.zeros_like(depth)
            if count > 1:
                fixed = np.exp(-((depth - 1.36) / .060) ** 2) * broken * .62
                moving = np.exp(-((depth - (1.36 + .035 * np.sin(phase))) / .060) ** 2) * broken * .62
                foam = fixed + (moving - fixed) * fade
            transmission = (1 - opacity) * (1 - foam)
            result_alpha = 1 - transmission
            desired = target * (1 - foam[..., None]) + np.array((226, 234, 220)) * foam[..., None]
            rgb = (desired - transmission[..., None] * sea_mean) / result_alpha[..., None]
            rgba = np.dstack((np.rint(rgb).clip(0, 255).astype('uint8'),
                              np.rint(mask * result_alpha).astype('uint8')))
            Image.fromarray(rgba).save(directory / f'{frame}@2x.png')
        if count > 1:
            marker(directory.parent)


def main(source, destination, surf_only=False):
    destination.mkdir(parents=True, exist_ok=True)
    dry = np.asarray(shared_beach().convert('RGB'), dtype=float)
    if surf_only:
        # Keep the existing sea baking out of a dry-sand-only refresh.
        reference = Path('content/gfx/base/moderate/ts_deep0/straight/45')
        colors = []
        for path in sorted(reference.glob('*@2x.png')):
            pixels = np.asarray(Image.open(path).convert('RGBA'))
            colors.append(pixels[pixels[..., 3] == 255, :3].mean(axis=0))
        assert len(colors) == FRAMES
        shoreline(source, destination, SETS[-1], np.mean(colors, axis=0), dry)
        return
    mean = sea(source, destination)
    for name in SETS[1:]:
        shoreline(source, destination, name, mean, dry if name == SETS[-1] else None)
    files = list(destination.rglob('*.png'))
    assert len(files) == 432, len(files)
    (destination / 'material.json').write_text(json.dumps({
        'frames': FRAMES, 'duration_ms': DURATION, 'sea_mean_rgb': mean.tolist(),
        'physical_pngs': len(files), 'raw_pixel_bytes': sum(
            Image.open(path).width * Image.open(path).height * 4 for path in files),
    }, indent=2) + '\n')
    print(f'Baked {len(files)} native D sea/depth/surf PNGs', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--surf-only', action='store_true')
    args = parser.parse_args()
    main(args.source, args.destination, args.surf_only)
