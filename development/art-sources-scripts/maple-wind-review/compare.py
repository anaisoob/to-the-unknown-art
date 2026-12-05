# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate a tree animation and build a static/animated review GIF."""

import argparse
import hashlib
import json
import sys
from math import hypot
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageSequence

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / "dist/hd-buildings/screenshots/hd-vjetar"
sys.path.insert(0, str(HERE.parent / "tree-wind-review"))
from catalog import LABELS, POLY_HAVEN, TEVY

HEADINGS = (45, 135, 225, 315)
FRAME_MS = 80
N = 22
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BG = "#536648"
INK = "#f4efdf"
CUT = (52, 118, 210, 290)


def crown_center(image, bottom):
    """Measure the center of alpha coverage above the trunk and shadow."""
    alpha = image.getchannel("A").crop((0, 0, image.width, bottom))
    columns = alpha.resize((image.width, 1), Image.Resampling.BOX).get_flattened_data()
    rows = alpha.resize((1, alpha.height), Image.Resampling.BOX).get_flattened_data()
    return tuple(sum(i * w for i, w in enumerate(weights)) / sum(weights)
                 for weights in (columns, rows))


def verify(tree, directory):
    base = ROOT / "content/gfx/terrain/trees" / tree / "idle_full"
    source = directory / tree / "gust"
    is_cycles = tree in POLY_HAVEN or tree in TEVY
    expected_size = (256, 288) if tree in TEVY else (192, 256) if tree in POLY_HAVEN else (256, 320)
    manifest = {"tree": tree, "action": "gust", "duration_ms": FRAME_MS * N, "canvas": expected_size,
                "scale": .5, "headings": {}}
    frames = {}
    crops = {}
    for angle in HEADINGS:
        path = source / str(angle)
        files = sorted(path.glob("*@2x.png"))
        assert [f.name for f in files] == [f"{i:02d}@2x.png" for i in range(N)]
        with Image.open(base / str(angle) / "0@2x.png") as original:
            rest = original.convert("RGBA")
        frames[angle] = []
        hashes = []
        shifts = []
        bounds = None
        assert rest.size == expected_size
        _, top, _, bottom = rest.getchannel("A").point(lambda a: 255 if a > 32 else 0).getbbox()
        crown_bottom = top + round((bottom - top) * .63)
        rest_x, rest_y = crown_center(rest, crown_bottom)

        for file in files:
            with Image.open(file) as sprite:
                assert sprite.mode == "RGBA" and sprite.size == expected_size
                alpha = sprite.getchannel("A")
                if is_cycles:
                    # The Cycles catcher adds faint alpha across the full canvas.
                    alpha = alpha.point(lambda a: 255 if a > 32 else 0)
                region = alpha.getbbox()
                assert 0 < region[0] < region[2] < sprite.width, (file, region)
                assert 0 < region[1] < region[3] < sprite.height, (file, region)
                if bounds is None:
                    bounds = region
                else:
                    bounds = (min(bounds[0], region[0]), min(bounds[1], region[1]),
                              max(bounds[2], region[2]), max(bounds[3], region[3]))
                frames[angle].append(sprite.copy())
                x, y = crown_center(sprite, crown_bottom)
                shifts.append([round(x - rest_x, 2), round(y - rest_y, 2)])
            hashes.append(hashlib.sha256(file.read_bytes()).hexdigest())
        first, last = frames[angle][0], frames[angle][-1]
        assert ImageChops.difference(rest, first).getbbox(alpha_only=False) is None, angle
        assert ImageChops.difference(rest, last).getbbox(alpha_only=False) is None, angle
        assert len({f.tobytes() for f in frames[angle]}) >= 18, angle
        assert max(hypot(x, y) for x, y in shifts) >= 1.5, (angle, shifts)
        manifest["headings"][angle] = {"crown_xy_shift_px": shifts, "sha256": hashes}
        crops[angle] = (CUT if tree == "as_maple0" else
                        (bounds[0] - 10, bounds[1] - 6, bounds[2] + 10, bounds[3] + 6))
    (directory / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return frames, crops


def label(draw, pos, string, size):
    draw.text(pos, string, font=ImageFont.truetype(FONT, size), fill=INK, anchor="mt")


def preview(frames, index, title, crops, scale):
    board = Image.new("RGBA", (880, 599), "#303a2c")
    draw = ImageDraw.Draw(board)
    label(draw, (440, 16), f"{title} · jedan udar vjetra", 27)
    for group, angle in enumerate(HEADINGS):
        row, col = divmod(group, 2)
        x, y = 16 + 428*col, 62 + 259*row
        crop = crops[angle]
        size = round((crop[2] - crop[0]) * scale), round((crop[3] - crop[1]) * scale)
        label(draw, (x+211,y+1), f"{angle}°", 19)
        for part, stamp in enumerate(("Miruje", "Udar vjetra")):
            left = x + 209*part
            label(draw, (left+103,y+28), stamp, 16)
            draw.rectangle((left+5,y+49,left+201,y+250),fill=BG)
            sprite = frames[angle][index if part == 1 else 0]
            cut = sprite.crop(crop).resize(size, Image.Resampling.LANCZOS)
            board.alpha_composite(cut, (left + 103 - size[0] // 2, y + 149 - size[1] // 2))
    return board.convert("RGB")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tree", choices=sorted(LABELS), default="as_maple0")
    args = parser.parse_args()
    slug, title = LABELS[args.tree]
    directory = HERE if args.tree == "as_maple0" else HERE.parent / "tree-wind-review" / slug
    frames, crops = verify(args.tree, directory)
    width = max(right - left for left, _, right, _ in crops.values())
    height = max(bottom - top for _, top, _, bottom in crops.values())
    scale = min(179 / width, 195 / height)
    previews = [preview(frames, index, title, crops, scale) for index in range(N)]
    context = Image.new("RGB", (880, 3 * previews[0].height))
    for row, index in enumerate((0, 6, 12)):
        context.paste(previews[index], (0, row*previews[0].height))
    palette = context.quantize(colors=256)
    animated = [frame.quantize(palette=palette, dither=Image.Dither.NONE) for frame in previews]
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{slug}-udar-vjetra.gif"
    # Pause on the exact idle pose in the review to show the intermittent gust.
    animated[0].save(path,save_all=True,append_images=animated[1:],loop=0,disposal=2,
                     duration=[FRAME_MS]*(N-1)+[FRAME_MS+1100])
    with Image.open(path) as gif:
        assert gif.n_frames == N
        clips = []
        durations = []
        for frame in ImageSequence.Iterator(gif):
            clips.append(frame.convert("RGB"))
            durations.append(frame.info["duration"])
        assert durations == [FRAME_MS] * (N - 1) + [FRAME_MS + 1100]
        assert clips[0].tobytes() == clips[-1].tobytes()
        for x in (16,444):
            for y in (62,321):
                static = (x+6,y+50,x+201,y+250)
                assert all(frame.crop(static).tobytes()==clips[0].crop(static).tobytes() for frame in clips)
    tag = directory / args.tree / "gust" / f"tm_{N*FRAME_MS}"
    tag.touch()
    print("Verified 88 native frames, exact installed rest pose and all four headings.")


if __name__ == "__main__":
    main()
