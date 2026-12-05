# SPDX-License-Identifier: GPL-2.0-or-later
"""Show the installed still and animated mature tree for every active HD set."""

import argparse
from pathlib import Path

import yaml
from catalog import LABELS
from PIL import Image, ImageDraw, ImageFont, ImageSequence

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / "dist/hd-buildings/screenshots/hd-vjetar"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
COLUMNS = 3
CELL = (322, 184)
GAP = 12
TOP = 84
N = 22
FRAME_MS = 80
INK = "#f4efdf"


def dataset(tree, angle):
    slug, title = LABELS[tree]
    directory = HERE.parent / "maple-wind-review" if tree == "as_maple0" else HERE / slug
    source = directory / tree / "gust" / str(angle)
    files = sorted(source.glob("*@2x.png"))
    assert len(files) == N, (tree, source)
    sprites = []
    for path in files:
        with Image.open(path) as image:
            sprites.append(image.convert("RGBA"))
    bounds = [image.getchannel("A").point(lambda a: 255 if a > 32 else 0).getbbox()
              for image in sprites]
    left = min(rect[0] for rect in bounds)
    top = min(rect[1] for rect in bounds)
    right = max(rect[2] for rect in bounds)
    bottom = max(rect[3] for rect in bounds)
    crop = (left - 10, top - 6, right + 10, bottom + 7)
    return title, crop, sprites


def text(draw, pos, label, size, color=INK):
    draw.text(pos, label, fill=color, font=ImageFont.truetype(FONT, size), anchor="mt")


def make_board(trees, angle, frame):
    width, height = CELL
    scale = min(
        .72,
        (width // 2 - 8) / max(crop[2] - crop[0] for _, crop, _ in trees),
        (height - 31) / max(crop[3] - crop[1] for _, crop, _ in trees),
    )
    columns = min(COLUMNS, len(trees))
    rows = (len(trees) + columns - 1) // columns
    canvas = Image.new("RGBA", (columns * (width + GAP) + GAP, TOP + rows * (height + GAP)), "#303a2c")
    draw = ImageDraw.Draw(canvas)
    text(draw, (canvas.width // 2, 14), f"Udar vjetra · {len(trees)} HD stabala", 28)
    text(draw, (canvas.width // 2, 52), f"{angle}° · mirno stablo lijevo, animirano desno", 16, "#d5decc")
    for item, (title, crop, sprites) in enumerate(trees):
        row, column = divmod(item, columns)
        left = GAP + column * (width + GAP)
        top = TOP + row * (height + GAP)
        text(draw, (left + width // 2, top), title, 18)
        size = (round((crop[2] - crop[0]) * scale), round((crop[3] - crop[1]) * scale))
        assert size[0] <= width // 2 and size[1] <= height - 31, title
        for half, pose in enumerate((0, frame)):
            x = left + half * (width // 2)
            draw.rectangle((x + 2, top + 27, x + width // 2 - 3, top + height), fill="#536648")
            sprite = sprites[pose].crop(crop).resize(size, Image.Resampling.LANCZOS)
            canvas.alpha_composite(sprite, (x + (width // 2 - size[0]) // 2,
                                            top + 27 + (height - 27 - size[1]) // 2))
    return canvas.convert("RGB")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--angle", type=int, default=45, choices=(45, 135, 225, 315))
    args = parser.parse_args()
    actionsets = yaml.safe_load((ROOT / "content/objects/buildings/tree.yaml").read_text())["actionsets"]["TIER.NATURE"]
    assert LABELS.keys() == actionsets.keys(), (LABELS.keys() - actionsets.keys(), actionsets.keys() - LABELS.keys())
    trees = [dataset(tree, args.angle) for tree in LABELS]
    boards = [make_board(trees, args.angle, frame) for frame in range(N)]
    context = Image.new("RGB", (boards[0].width, boards[0].height * 3))
    for index, frame in enumerate((0, 6, 12)):
        context.paste(boards[frame], (0, index * boards[0].height))
    palette = context.quantize(colors=256)
    frames = [board.quantize(palette=palette, dither=Image.Dither.NONE) for board in boards]
    duration = [FRAME_MS] * (N - 1) + [FRAME_MS + 1100]
    output = OUT / "sva-stabla-udar-vjetra.gif"
    frames[0].save(output, save_all=True, append_images=frames[1:], loop=0, disposal=2, duration=duration)
    with Image.open(output) as gif:
        assert gif.n_frames == N
        decoded = []
        delays = []
        for frame in ImageSequence.Iterator(gif):
            decoded.append(frame.convert("RGB"))
            delays.append(frame.info["duration"])
        assert delays == duration
        assert decoded[0].tobytes() == decoded[-1].tobytes()
        for item, (title, _, _) in enumerate(trees):
            row, column = divmod(item, COLUMNS)
            x, y = GAP + column * (CELL[0] + GAP), TOP + row * (CELL[1] + GAP)
            center = x + CELL[0] // 2
            still = x + 2, y + 27, center - 3, y + CELL[1]
            moving = center + 2, y + 27, x + CELL[0] - 3, y + CELL[1]
            assert all(frame.crop(still).tobytes() == decoded[0].crop(still).tobytes() for frame in decoded), title
            assert len({frame.crop(moving).tobytes() for frame in decoded}) >= 18, title
    print("Verified", len(trees), "tree comparisons in", output)


if __name__ == "__main__":
    main()
