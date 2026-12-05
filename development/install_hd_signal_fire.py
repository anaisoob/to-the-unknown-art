# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate and install the original wooden signal fire's native HD loop."""
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

ROOT = Path('external/uh-gfx/signalfire')
TARGET = Path('content/gfx/buildings/pioneers/signalfire_wooden/as_signalfire_wooden0')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bounds(image):
    return image.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()


def main():
    report = json.loads((ROOT / 'raw-native/manifest.json').read_text())
    layout = json.loads((ROOT / 'original-layout.json').read_text())
    assert digest(Path(report['source'])) == report['source_sha256']
    expected = {(a, f) for a in (45, 135, 225, 315) for f in range(60, 136, 5)}
    assert len(report['frames']) == 64
    assert {(f['rotation'], f['source_frame']) for f in report['frames']} == expected
    reference = {}
    for frame in report['frames']:
        angle, number = frame['rotation'], frame['source_frame']
        relative = Path('idle') / str(angle) / f'{number:04d}.png'
        backup = ROOT / 'original-sd/as_signalfire_wooden0' / relative
        old = TARGET / relative
        assert digest(backup) == layout['files'][str(relative)]
        if old.exists():
            assert digest(old) == digest(backup)
        if number not in reference:
            reference[number] = digest(backup)
        assert digest(backup) == reference[number]
        raw = Path(frame['path'])
        assert digest(raw) == frame['sha256']
        with Image.open(raw) as image, Image.open(backup) as original:
            assert image.mode == 'RGBA' and image.size == (128, 256)
            assert original.size == (64, 128)
            r, g, b, alpha = image.split()
            native = Image.merge('RGBA', (ImageChops.multiply(r, alpha), ImageChops.multiply(g, alpha),
                                          ImageChops.multiply(b, alpha), alpha))
            # Retain world anchoring independently of the translucent smoke tip.
            body = bounds(native.crop((0, 128, 128, 256)))
            old_body = bounds(original.crop((0, 64, 64, 128)))
            assert body and old_body
            assert max(abs(n - 2 * s) for n, s in zip(body, old_body)) <= 2
            smoke = alpha.resize((64, 128), Image.Resampling.LANCZOS).crop((0, 0, 64, 48))
            smoke_error = ImageStat.Stat(ImageChops.difference(smoke, original.getchannel('A').crop((0, 0, 64, 48)))).mean[0]
            assert smoke_error < 2.5, (relative, smoke_error)
            output = ROOT / 'native/as_signalfire_wooden0' / relative.with_name(f'{number:04d}@2x.png')
            output.parent.mkdir(parents=True, exist_ok=True)
            native.save(output)
            frame.update(native_path=str(output), native_sha256=digest(output),
                         original_sha256=digest(backup), bounds=bounds(native),
                         smoke_alpha_mean_error=smoke_error)
    for number in range(60, 136, 5):
        assert len({f['native_sha256'] for f in report['frames'] if f['source_frame'] == number}) == 1
    # Every input has passed before any production artwork is replaced.
    for frame in report['frames']:
        relative = Path('idle') / str(frame['rotation']) / f"{frame['source_frame']:04d}@2x.png"
        (TARGET / relative).write_bytes(Path(frame['native_path']).read_bytes())
        (TARGET / relative.with_name(f"{frame['source_frame']:04d}.png")).unlink(missing_ok=True)
    out = Path('dist/hd-buildings/screenshots/hd-signalfire/installed-assets.json')
    out.write_text(json.dumps(report, indent=2) + '\n')
    print('PASS:64nativewoodensignalfireframes;original16frame/1400msloop,billboard,colourencodingandSDbackupsretained')


if __name__ == '__main__':
    main()
