# SPDX-License-Identifier: GPL-2.0-or-later
"""Interpolate the rendered Cycles poses into 22 native RGBA gust frames."""

import argparse
import shutil
from pathlib import Path

import cv2
import numpy as np
from catalog import LABELS, POLY_HAVEN, POSES, TEVY
from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
HEADINGS = (45, 135, 225, 315)
KEYS = (*POSES, 22)
BACKGROUND = np.array([161, 182, 146], dtype=np.float32)


def load(path):
    with Image.open(path) as image:
        return image.convert("RGBA")


def flow_source(rgba):
    alpha = rgba[:, :, 3:4] / 255
    rgb = rgba[:, :, :3] * alpha + BACKGROUND * (1 - alpha)
    return cv2.cvtColor(np.rint(rgb).astype(np.uint8), cv2.COLOR_RGB2GRAY)


def remap(image, grid):
    return cv2.remap(image, grid, None, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)


def premultiply(rgba):
    result = rgba.astype(np.float32)
    result[:, :, :3] *= result[:, :, 3:4] / 255
    return result


def unpremultiply(rgba):
    alpha = rgba[:, :, 3:4]
    np.divide(rgba[:, :, :3] * 255, alpha, out=rgba[:, :, :3], where=alpha > .5)
    return Image.fromarray(np.rint(np.clip(rgba, 0, 255)).astype(np.uint8))


def directions(start, end):
    first, last = flow_source(start), flow_source(end)
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    dis.setFinestScale(0)
    return dis.calc(first, last, None), dis.calc(last, first, None)


def interpolate(start, end, gap):
    first, last = (np.asarray(image, dtype=np.float32) for image in (start, end))
    forward, backward = directions(first, last)
    y, x = np.indices(first.shape[:2], dtype=np.float32)
    grid = np.dstack((x, y))
    first, last = premultiply(first), premultiply(last)
    for step in range(1, gap):
        time = step / gap
        pre, post = grid.copy(), grid.copy()
        for _ in range(3):
            pre = grid - time * remap(forward, pre)
            post = grid - (1 - time) * remap(backward, post)
        frame = (1 - time) * remap(first, pre) + time * remap(last, post)
        yield unpremultiply(frame)


def bake(tree, heading):
    directory = HERE / LABELS[tree][0]
    source = directory / "poses" / str(heading)
    installed = ROOT / "content/gfx/terrain/trees" / tree / "idle_full" / str(heading) / "0@2x.png"
    reference = load(installed)
    starts = [load(source / f"{n-1:02d}@2x.png") for n in POSES]
    assert ImageChops.difference(starts[0], reference).getbbox(alpha_only=False) is None, (tree, heading)
    frames = starts + [reference]
    destination = directory / tree / "gust" / str(heading)
    destination.mkdir(parents=True, exist_ok=True)
    for index, (first, last) in enumerate(zip(KEYS, KEYS[1:])):
        path = installed if first == 1 else source / f"{first - 1:02d}@2x.png"
        shutil.copyfile(path, destination / f"{first - 1:02d}@2x.png")
        for frame, image in enumerate(interpolate(frames[index], frames[index + 1], last-first), start=first):
            image.save(destination / f"{frame:02d}@2x.png")
    shutil.copyfile(installed, destination / "21@2x.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tree", nargs="+", choices=sorted(POLY_HAVEN | TEVY))
    parser.add_argument("--heading", type=int, choices=HEADINGS)
    args = parser.parse_args()
    cv2.setNumThreads(1)
    for name in args.tree:
        for heading in ((args.heading,) if args.heading else HEADINGS):
            bake(name, heading)
        print("Baked", name)


if __name__ == "__main__":
    main()
