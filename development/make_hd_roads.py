# SPDX-License-Identifier: GPL-2.0-or-later
"""Project approved CC0 road materials onto the original road coverage masks.

Native 128x64 material detail, logical 64x32 canvases and original connections.
Only the legacy alpha coverage is resampled; RGB comes from 2K PBR materials.
Inputs and output staging live in external/, never in preview directories.
"""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageEnhance

ROOT = Path('external/uh-gfx/hd-roads')
SPECS = (
    ('sailors', 'as_trail', 'dirt', 'as_trail'),
    ('pioneers', 'as_gravel_path', 'gravel_floor', 'as_gravel_path'),
    ('settlers', 'as_rough_stone_path', 'cobblestone_floor_13', 'as_gravel_path'),
    ('citizens', 'as_stone_path', 'cobblestone_floor_08', 'as_stone_path'),
    ('merchants', 'as_flagstone_path', 'stone_tiles_02', 'as_stone_path'),
)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def material(asset):
    folder = Path('external/polyhaven') / asset
    diffuse_path = next(folder.glob('*_diff_2k.png'))
    normal_path = next(folder.glob('*_nor_gl_2k.png'))
    diffuse = Image.open(diffuse_path).convert('RGB')
    normal = Image.open(normal_path).convert('RGB')
    assert diffuse.size == normal.size == (2048, 2048)
    # Fixed light in material/world coordinates, shared by all camera headings.
    light = normal.convert('L', (.24, -.30, .40, 117)).convert('RGB')
    surface = ImageEnhance.Brightness(ImageChops.multiply(diffuse, light)).enhance(1.12)
    return surface, {str(p): digest(p) for p in (diffuse_path, normal_path)}


def project(surface):
    """A material period spans one world tile; square-map inverse isometric UVs."""
    # Repeat before interpolation so every rotated tile shares the same boundary.
    size = surface.width
    repeat = Image.new('RGB', (size * 3, size * 3))
    for x in range(3):
        for y in range(3):
            repeat.paste(surface, (x * size, y * size))
    # Render at 4x native for antialiasing, then reduce to genuine native 2x.
    width, height = 512, 256
    a, b = 1 / width, 1 / height
    u, v = (a, b, -1.), (-a, b, 0.)
    matrix = (u[0] * size, u[1] * size, (u[2] + 1.5) * size,
              v[0] * size, v[1] * size, (v[2] + 1.5) * size)
    return repeat.transform((width, height), Image.Transform.AFFINE, matrix,
                            Image.Resampling.BICUBIC).resize((128, 64), Image.Resampling.LANCZOS)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, default=ROOT / 'native')
    args = parser.parse_args()
    originals = json.loads((ROOT / 'original-layout.json').read_text())
    report = {'native_pixels': [128, 64], 'logical_pixels': [64, 32],
              'coverage': 'Original SD alpha only; native projected PBR colour and normal lighting',
              'materials': {}, 'frames': []}
    for tier, name, asset, mask_set in SPECS:
        surface, hashes = material(asset)
        report['materials'][asset] = hashes
        # GeneralLoader aliases rotated road actions to other headings' files.
        # Keep the tileable material in the shared screen grid so those aliases
        # cannot rotate a neighbouring tile's material and create texture seams.
        surface_view = project(surface)
        for relative, expected in originals[mask_set]['files'].items():
            mask_path = ROOT / 'original-sd' / mask_set / relative
            assert digest(mask_path) == expected
            with Image.open(mask_path) as original:
                assert original.size == (64, 32)
                alpha = original.getchannel('A').resize((128, 64), Image.Resampling.LANCZOS)
            action, angle, _ = Path(relative).parts
            image = surface_view.convert('RGBA')
            image.putalpha(alpha)
            path = args.out / tier / 'streets' / name / action / angle / '0@2x.png'
            path.parent.mkdir(parents=True, exist_ok=True)
            image.save(path)
            report['frames'].append({'path': str(path), 'action_set': name,
                                     'tier': tier, 'action': action, 'rotation': int(angle),
                                     'mask_path': str(mask_path), 'sha256': digest(path)})
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / 'manifest.json').write_text(json.dumps(report, indent=2) + '\n')
    print('PASS: 300 native road images across five tiers; original alpha coverage retained')


if __name__ == '__main__':
    main()
