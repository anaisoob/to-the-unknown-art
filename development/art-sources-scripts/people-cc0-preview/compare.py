# SPDX-License-Identifier: GPL-2.0-or-later
"""Compose the SD reference and native HD farmer sprites for review."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SOURCE = Path(__file__).resolve().parent
ROOT = SOURCE.parents[2]
LEGACY = ROOT / "content/gfx/units/farmer/as_farmer0/move"
OUT = ROOT / "dist/hd-buildings/screenshots/hd-lik-proba"
HEADINGS = tuple(range(0, 360, 45))
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BG = "#525f48"


def title(board, center, top, value, size=17):
    font = ImageFont.truetype(FONT, size)
    draw = ImageDraw.Draw(board)
    draw.text((center, top), value, fill="#f3ecdb", font=font, anchor="mt")


def load():
    sd, hd = {}, {}
    bbox_range = []
    for heading in HEADINGS:
        sd[heading] = []
        hd[heading] = []
        for ref in sorted((LEGACY / str(heading)).glob("*.png")):
            with Image.open(ref) as image:
                assert image.size == (32, 42)
                sd[heading].append(image.convert("RGBA"))
        assert len(sd[heading]) == 4
        for path in sorted((SOURCE / "walk" / str(heading)).glob("*@2x.png")):
            with Image.open(path) as image:
                assert image.mode == "RGBA" and image.size == (64, 84)
                body = image.getchannel("A").point(lambda a: 255 if a > 130 else 0).getbbox()
                assert body and 0 < body[0] < body[2] < image.width, (path, body)
                assert 0 < body[1] < body[3] < image.height, (path, body)
                bbox_range.append(body)
                hd[heading].append(image.copy())
        assert len(hd[heading]) == 16
        assert len({im.tobytes() for im in hd[heading]}) == 16
    print("Verified 128 unique-per-heading native RGBA frames, eight directions and unclipped silhouettes.")
    print("Solid coverage extents:", min(b[0] for b in bbox_range), min(b[1] for b in bbox_range),
          max(b[2] for b in bbox_range), max(b[3] for b in bbox_range))
    return sd, hd


def place(board, sprite, x, y, width, resample):
    height = width * sprite.height // sprite.width
    board.alpha_composite(sprite.resize((width, height), resample), (x - width // 2, y))


def main():
    sd, hd = load()
    nearest = Image.Resampling.NEAREST
    lanczos = Image.Resampling.LANCZOS
    board = Image.new("RGBA", (1120, 558), BG)
    title(board, 560, 20, "Ratar · SD i HD u osam smjerova", 26)
    title(board, 42, 153, "SD")
    title(board, 42, 335, "HD")
    title(board, 560, 484, "Veličina u igri (1×)", 19)
    for i, heading in enumerate(HEADINGS):
        x = 137 + 130 * i
        title(board, x, 66, f"{heading}°")
        place(board, sd[heading][0], x, 92, 116, nearest)
        place(board, hd[heading][7], x, 274, 116, lanczos)
        place(board, hd[heading][7], x, 509, 32, lanczos)
    draw = ImageDraw.Draw(board)
    draw.line((28, 258, 1092, 258), fill="#859075")
    draw.line((28, 471, 1092, 471), fill="#859075")
    board.convert("RGB").save(OUT / "ratar-sd-hd.png", optimize=True)

    gif = []
    for index in range(16):
        frame = Image.new("RGBA", (724, 314), BG)
        title(frame, 362, 16, "Ratar u hodu", 24)
        for group, heading in enumerate((0, 315)):
            center = 184 + 355 * group
            title(frame, center, 53, f"{heading}°", 19)
            title(frame, center - 81, 85, "SD")
            title(frame, center + 81, 85, "HD")
            place(frame, sd[heading][index // 2 % 4], center - 81, 104, 144, nearest)
            place(frame, hd[heading][index], center + 81, 104, 144, lanczos)
        gif.append(frame.convert("RGB"))
    gif[0].save(OUT / "ratar-sd-hd-hod.gif", save_all=True, append_images=gif[1:],
                duration=[70, 60, 70] * 5 + [70], disposal=2, loop=0)


if __name__ == "__main__":
    main()
