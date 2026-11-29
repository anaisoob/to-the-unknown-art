# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate and install native chapel/tower sprites, preserving logical geometry."""
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageStat

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'external/uh-gfx/chapel'
OUT = ROOT / 'dist/hd-buildings/screenshots/hd-chapel-tower'
SPECS = (
    ('chapel', 'as_sunsail0', 'sailors/sunsail', (128, 128)),
    ('tower', 'as_woodentower0', 'pioneers/tower_wooden', (128, 208)),
)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    staged = []
    for asset, name, directory, logical in SPECS:
        folder = SOURCE / ('native' if asset == 'chapel' else 'tower-native')
        report = json.loads((folder / (name + '-render.json')).read_text())
        assert report['scale'] == 2 and tuple(report['logical_pixels']) == logical
        assert digest(Path(report['source'])) == report['source_sha256']
        assert {f['rotation'] for f in report['frames']} == {45, 135, 225, 315}
        target = ROOT / 'content/gfx/buildings' / directory / name
        for resource in report['resources']:
            assert digest(Path(resource['path'])) == resource['sha256']
        for frame in report['frames']:
            raw = Path(frame['raw_path'])
            assert digest(raw) == frame['raw_sha256']
            relative = Path('idle') / str(frame['rotation']) / '0.png'
            old = target / relative
            backup = SOURCE / 'original-sd' / name / relative
            assert old.exists() or backup.exists()
            if old.exists() and backup.exists():
                assert digest(old) == digest(backup)
            original = Image.open(old if old.exists() else backup).convert('RGBA')
            native = Image.open(raw).convert('RGBA')
            if asset == 'tower':
                assert native.size == (256, 512)
                # Original shipped tower is source frame 1, cropped by 36px at
                # the top and 12px at the bottom; keep this precise anchor.
                native = native.crop((0, 72, 256, 488))
            assert original.size == logical
            assert native.size == tuple(2 * n for n in logical)
            bounds = native.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
            assert bounds and 0 < bounds[0] < bounds[2] < native.width
            assert 0 < bounds[1] < bounds[3] < native.height
            old_bounds = original.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
            assert max(abs(a - 2*b) for a, b in zip(bounds, old_bounds)) <= 4, (asset, bounds, old_bounds)
            reduced = native.resize(logical, Image.Resampling.LANCZOS)
            mask = ImageChops.darker(original.getchannel('A'), reduced.getchannel('A'))
            mask = mask.point(lambda a: 255 if a > 250 else 0)
            error = ImageStat.Stat(ImageChops.difference(original, reduced), mask).mean[:3]
            frame.update({'native_bounds': bounds, 'original_bounds': old_bounds,
                          'opaque_rgb_mean_error': error,
                          'original_sha256': digest(old if old.exists() else backup),
                          'logical_pixels': logical})
            assert max(error) < 12, (asset, error)
            staged.append((asset, name, target, relative, backup, native, frame))
    # Validate every frame before changing any game content.
    baseline = SOURCE / 'other-assets-before.json'
    if not baseline.exists():
        targets = {item[2] / item[3] for item in staged}
        baseline.write_text(json.dumps({str(p.relative_to(ROOT)): digest(p)
                                       for p in sorted((ROOT / 'content/gfx').rglob('*.png'))
                                       if p not in targets and 'atlas' not in p.relative_to(ROOT).parts}, indent=2) + '\n')
    reports = []
    for asset, name, target, relative, backup, native, frame in staged:
        old = target / relative
        backup.parent.mkdir(parents=True, exist_ok=True)
        if old.exists() and not backup.exists():
            backup.write_bytes(old.read_bytes())
        destination = old.with_name('0@2x.png')
        native.save(destination)
        old.unlink(missing_ok=True)
        frame['path'] = str(destination.relative_to(ROOT))
        frame['native_sha256'] = digest(destination)
        reports.append(dict(frame, asset=asset, action_set=name))
    tower = [ROOT / frame['path'] for frame in reports if frame['asset'] == 'tower']
    assert len({digest(p) for p in tower}) == 1
    (OUT / 'installed-assets.json').write_text(json.dumps(reports, indent=2) + '\n')
    for asset, name, directory, logical in SPECS:
        width, height = (2 * n for n in logical)
        comparison = Image.new('RGB', (4 * (width + 20) + 20, 2 * (height + 40) + 35), '#485047')
        draw = ImageDraw.Draw(comparison)
        draw.text((12, 8), asset.upper() + ' - original SD / native HD (same display size)', fill='white')
        for index, angle in enumerate((45, 135, 225, 315)):
            for row in range(2):
                folder = (SOURCE / 'original-sd' / name if row == 0 else
                          ROOT / 'content/gfx/buildings' / directory / name)
                image = Image.open(folder / 'idle' / str(angle) / ('0.png' if row == 0 else '0@2x.png')).convert('RGBA')
                if row == 0:
                    image = image.resize((width, height), Image.Resampling.NEAREST)
                x, y = 20 + index * (width + 20), 35 + row * (height + 40)
                draw.text((x, y), '{} - {}'.format(angle, 'SD x2' if row == 0 else 'HD'), fill='white')
                comparison.paste(image, (x, y+22), image)
        comparison.save(OUT / (asset + '-comparison.png'))
    print('PASS: eight native frames installed; original dimensions, headings and anchors preserved')


if __name__ == '__main__':
    main()
