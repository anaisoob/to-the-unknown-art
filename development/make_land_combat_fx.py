#!/usr/bin/env python3
"""Generate only land combat sprites and sounds; existing sea effects are untouched.

Run with numpy, Pillow and ffmpeg installed. Sprites use the same ground anchor and
transparent animation tails as make_combat_fx.py. All sounds are synthesized here.
--hd [--out DIR] draws the sprites at twice the resolution (N@2x.png) and makes no sounds.
"""
import argparse
import math
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np
from make_combat_fx import OUT, TAIL_MS, anchor, blob, paste
from PIL import Image, ImageDraw, ImageFilter

ACTIONS = {
    'ground_hit': (96, 96, 16, 800),
    'building_hit': (112, 128, 20, 1000),
    'collapse': (128, 144, 36, 1800),
}
S = 1 # pixels per logical pixel: 2 for the native HD images (--hd)


def frames(kind, width, height, count, rng):
    ax, ay = anchor(width, height)
    collapse = kind == 'collapse'
    ground = kind == 'ground_hit'
    origin = ay if ground else ay - S * (12 if collapse else 10)
    shapes = [blob(rng, 64 * S) for _ in range(7 if collapse else 4)]
    puffs = [(rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(.8, 1.2)) for _ in shapes]
    chips = [(rng.uniform(0, 2 * math.pi), rng.uniform(12, 37), rng.uniform(1, 2.5),
              rng.choice([0, 1])) for _ in range(22 if collapse else 12)]
    result = []
    for frame in range(count):
        t = (frame + .5) / count
        img = Image.new('RGBA', (width, height))
        # Low spreading earth dust, higher pale plaster dust for a wall or collapse.
        envelope = min(1, t / .12) * (1 - t) ** (0.9 if collapse else 1.4)
        for shape, (dx, dy, scale) in zip(shapes, puffs, strict=True):
            size = int(S * (12 + (70 if collapse else 38) * (1 - (1 - t) ** 3)) * scale)
            puff = Image.fromarray((shape * 255).astype(np.uint8)).resize(
                (size, max(8 * S, int(size * (.5 if ground else .9)))), Image.Resampling.BILINEAR)
            alpha = np.asarray(puff, float) / 255 * envelope * (.7 if collapse else .65)
            rgb = (126, 105, 76) if ground else (160, 146, 121)
            paste(img, rgb, alpha, ax + S * dx * (8 + 21 * t),
                  origin + S * (dy * 8 - (7 if ground else 12) * t))
        draw = ImageDraw.Draw(img)
        for angle, speed, radius, stone in chips:
            flight = min(1, t / .65)
            x = ax + S * math.cos(angle) * speed * flight
            y = origin + S * (math.sin(angle) * speed * flight * .4 - 32 * flight + 40 * flight ** 2)
            radius *= S
            opacity = int(230 * (1 - t) ** 1.3)
            color = (114, 106, 92, opacity) if stone else (103, 75, 48, opacity)
            if ground:
                draw.ellipse((x - radius / 2, y - radius / 3, x + radius / 2, y + radius / 3), fill=color)
            else:
                draw.polygon([(x - radius * 2, y), (x, y - radius),
                              (x + radius * 2, y + radius / 2), (x, y + radius)], fill=color)
        result.append(img.filter(ImageFilter.GaussianBlur(.35 * S)))
    return result


def sounds():
    rate = 22050
    rng = np.random.default_rng(914)
    out = Path(__file__).resolve().parents[1] / 'content/audio/sounds'
    # a building hit sounds like a ship hit (cannon_hit.ogg, both are wood): not made here
    for name, duration in [('ground_hit', .65), ('building_collapse', 1.8)]:
        t = np.arange(int(rate * duration)) / rate
        noise = rng.normal(0, 1, len(t))
        rumble = np.convolve(noise, np.ones(55) / 55, mode='same')
        signal = rumble * np.exp(-t * 4) * 2.5
        signal += np.sin(2 * math.pi * (65 * t - 9 * t * t)) * np.exp(-t * 15) * .3
        # Uneven timber snaps above a low, sustained collapse rumble.
        for offset in ([.02, .12, .25, .43, .62] if name == 'building_collapse' else [.01, .045]):
            envelope = np.exp(-np.maximum(0, t - offset) * 70) * (t >= offset)
            signal += noise * envelope * (.13 if name == 'ground_hit' else .23)
        signal *= np.minimum(1, t * 500) * np.minimum(1, (duration - t) * 10)
        signal = signal / max(1, np.max(np.abs(signal))) * .8
        with tempfile.TemporaryDirectory() as directory:
            wav = Path(directory) / 'sound.wav'
            with wave.open(str(wav), 'wb') as stream:
                stream.setnchannels(1)
                stream.setsampwidth(2)
                stream.setframerate(rate)
                stream.writeframes((signal * 32767).astype('<i2').tobytes())
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(wav), '-c:a', 'libvorbis',
                            '-q:a', '5', str(out / f'{name}.ogg')], check=True)


def main():
    global S
    parser = argparse.ArgumentParser()
    parser.add_argument('--hd', action='store_true')
    parser.add_argument('--out', default=OUT)
    args = parser.parse_args()
    S, suffix = (2, '@2x') if args.hd else (1, '')
    for n, (kind, (width, height, count, duration)) in enumerate(ACTIONS.items()):
        width, height = S * width, S * height
        step = duration / count
        tail = math.ceil(TAIL_MS / step)
        root = Path(args.out) / kind
        # Only our own action directories, never the existing ship effects.
        if root.exists():
            shutil.rmtree(root)
        timing = root / f'tm_{round(step * (count + tail))}'
        timing.mkdir(parents=True)
        (timing / '.keepme').touch()
        for variant, rotation in enumerate(range(0, 360, 45)):
            folder = root / str(rotation)
            folder.mkdir()
            images = frames(kind, width, height, count, np.random.default_rng(1800 + n * 100 + variant))
            images[-1] = Image.new('RGBA', (width, height))
            images += [Image.new('RGBA', (width, height)) for _ in range(tail)]
            for index, image in enumerate(images):
                image.save(folder / f'{index}{suffix}.png', optimize=True)
    if not args.hd:
        sounds()


if __name__ == '__main__':
    main()
