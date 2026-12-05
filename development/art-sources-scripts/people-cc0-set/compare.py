# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate the full prototype cast and compose SD/HD comparisons."""
import argparse
import json
from pathlib import Path

from cast import BODY_ACTIONS, CAST, SPECIALS
from PIL import Image, ImageDraw, ImageFont

SOURCE = Path(__file__).resolve().parent
ROOT = SOURCE.parents[2]
BRANCH = ROOT / "dist/hd-buildings"
OUT = BRANCH / "screenshots/hd-likovi"
DIRECTIONS = tuple(range(0, 360, 45))
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BG = "#525f48"
LIGHT = "#eee7d7"
RULE = "#818c71"

WORKER_ANGLES = {"as_carrier0": 315, "as_farmer0": 315, "as_herder0": 45,
                 "as_hunterunit0": 225, "as_lumberjackunit0": 225}

def label(draw, x, y, text, size=17, color=LIGHT):
    draw.text((x, y), text, font=ImageFont.truetype(FONT, size), fill=color, anchor="mt")


def images(cast):
    manifest = json.loads((SOURCE / "source-frames.json").read_text())
    old, new = {}, {}
    total = 0
    collisions = []
    for name, *_ in cast:
        preview = SOURCE / "frames" / name
        plan = BODY_ACTIONS | SPECIALS.get(name, {})
        assert set(plan)==set(manifest[name]), (name, plan, manifest[name])
        for action, (_, count) in plan.items():
            angles = manifest[name][action]
            for angle in DIRECTIONS:
                key = name, action, angle
                old[key], new[key] = [], []
                for item, metadata in sorted(angles[str(angle)].items(), key=lambda entry: entry[1]):
                    with Image.open(ROOT / item) as legacy:
                        old[key].append(legacy.convert("RGBA"))
                expected = tuple(value * 2 for value in old[key][0].size)
                sources = sorted((preview / action / str(angle)).glob("*@2x.png"))
                assert len(sources) == count, (name, action, angle)
                for path in sources:
                    with Image.open(path) as frame:
                        assert frame.mode == "RGBA" and frame.size == expected, (path, frame.size, expected)
                        body = frame.getchannel("A").point(lambda a: 255 if a > 160 else 0).getbbox()
                        if not body or min(body[:2]) <= 0 or body[2] >= frame.width or body[3] >= frame.height:
                            collisions.append(str(path.relative_to(SOURCE)))
                        new[key].append(frame.copy())
                    total += 1
                assert len({im.tobytes() for im in new[key]}) == count
    return old, new, total, collisions


def put_sprite(board, sprite, x, y, ratio, hd):
    divisor = 2 if hd else 1
    w, h = sprite.width * ratio // divisor, sprite.height * ratio // divisor
    scaled = sprite.resize((w, h), Image.Resampling.LANCZOS if hd else Image.Resampling.NEAREST)
    board.alpha_composite(scaled, (x-w//2, y))


def card(board, draw, x, top, width, name, legacy, candidate, factor):
    label(draw, x+width/2, top+8, name, 19)
    for index,(image, hd, text) in enumerate(((legacy,False,"SD"),(candidate,True,"HD"))):
        cx = x + width*(.26 + index*.48)
        label(draw,cx,top+37,text,14)
        put_sprite(board,image,round(cx),top+56,factor,hd)


def lineup(old, new, cast, path, title, columns):
    width, height = 265, 224
    rows = (len(cast)+columns-1)//columns
    board=Image.new("RGBA",(width*columns+28,height*rows+77),BG)
    draw=ImageDraw.Draw(board)
    label(draw,board.width//2,18,title,27)
    for i,(name,local,*_) in enumerate(cast):
        row,col=divmod(i,columns)
        x,y=14+col*width,58+row*height
        count=min(columns,len(cast)-row*columns)
        if count<columns:
            x+=(columns-count)*width//2
        key=name,"idle",WORKER_ANGLES.get(name,315)
        card(board,draw,x,y,width,local,old[key][0],new[key][0],4)
        if row+1<rows:
            draw.line((x+10,y+height-5,x+width-10,y+height-5),fill=RULE)
    board.convert("RGB").save(path,optimize=True)


def motion(old,new,clips,path,title,columns):
    width,height=226,195
    rows=(len(clips)+columns-1)//columns
    boards=[]
    for phase in range(16):
        board=Image.new("RGBA",(width*columns+24,height*rows+61),BG)
        draw=ImageDraw.Draw(board)
        label(draw,board.width//2,13,title,23)
        for i,(name,local,action,heading) in enumerate(clips):
            row,col=divmod(i,columns)
            x,y=12+col*width,42+row*height
            count=min(columns,len(clips)-row*columns)
            if count<columns:
                x+=(columns-count)*width//2
            key = name,action,heading
            before, after = old[key], new[key]
            card(board, draw, x, y, width, local, before[phase*len(before)//16], after[phase*len(after)//16], 3)
        boards.append(board.convert("RGB"))
    boards[0].save(path,save_all=True,append_images=boards[1:],duration=[70,60]*8,disposal=2,loop=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--group", choices=("all", "residents", "workers"), default="all")
    args = parser.parse_args()
    groups = {"residents": CAST[:11], "workers": CAST[11:]}
    for group in (groups if args.group == "all" else (args.group,)):
        cast = groups[group]
        old, new, total, collisions = images(cast)
        print(f"{group}: {len(cast)} costumes, {total} native frames, eight directions and full action coverage.")
        if collisions:
            print(f"Frames touching an edge above alpha 160 ({len(collisions)}):")
            print(*collisions, sep=chr(10))
        assert not collisions
        if group == "residents":
            lineup(old, new, cast, OUT / "stanovnici-sd-hd.png", "Stanovnici · SD i HD", 4)
            motion(old, new, [(a, b, "move", 315) for a, b, *_ in cast],
                   OUT / "stanovnici-sd-hd-hod.gif", "Stanovnici u hodu · SD i HD", 4)
            women = [(name, title, "move", 0 if "skirt" in accessories else 315)
                     for name, title, donor, _, _, accessories in cast if donor == "woman"]
            motion(old, new, women, OUT / "zenski-likovi-sd-hd-hod.gif",
                   "Ženski likovi u hodu · SD i HD", 3)
        else:
            lineup(old, new, cast, OUT / "radnici-sd-hd.png", "Radnici · SD i HD", 3)
            motion(old, new, [(a, b, "move", WORKER_ANGLES[a]) for a, b, *_ in cast] + [
                ("as_carrier0", "Nosač s teretom", "move_full", 45),
                ("as_hunterunit0", "Lovac s plijenom", "move_full_rabbit", 45),
                ("as_lumberjackunit0", "Drvosječa pri radu", "work", 45)],
                OUT / "radnici-sd-hd-animacije.gif", "Radnici u pokretu · SD i HD", 4)


if __name__=="__main__":
    main()
