# SPDX-License-Identifier: GPL-2.0-or-later
"""Render Blender poses for the eight Cycles gusts and resume partial work."""

import argparse
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from catalog import LABELS, POLY_HAVEN, POSES, TEVY

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BLENDER = ROOT / "external/blender-4.5.16-linux-x64/blender"
HEAVY = ("as_pine_ph_a_hd", "as_fir_ph_b_fuller_hd", "as_fir_ph_a_hd")
LIGHT = ("as_tupelo1", "as_broadleaf_ph1_hd", "as_tupelo0", "as_tupelo2", "as_alder_tevy_hd")
HEADINGS = (45, 135, 225, 315)


def run(tree, threads):
    destination = HERE / LABELS[tree][0]
    destination.mkdir(parents=True, exist_ok=True)
    base = destination / "poses"
    missing = {
        angle: [n for n in POSES if not (base / str(angle) / f"{n-1:02d}@2x.png").is_file()]
        for angle in HEADINGS
    }
    scene = destination / (LABELS[tree][0] + "-udar-vjetra.blend")
    command = [
        str(BLENDER), "-b", "-t", str(threads), "--factory-startup", "--disable-autoexec",
        "--python-exit-code", "1", "--python", str(HERE / "render_cycles.py"), "--", "--tree", tree,
    ]
    with (destination / "render.log").open("a") as log:
        def render(args):
            subprocess.run(command + args, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=True)

        if all(frames == list(POSES) for frames in missing.values()):
            render([])
        else:
            if not scene.is_file() and not missing[45]:
                missing[45] = [1]
            for angle, frames in missing.items():
                if frames:
                    render(["--heading", str(angle), "--frames", *(str(n) for n in frames)])
    return tree


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tree", nargs="*")
    args = parser.parse_args()
    requested = args.tree or (*HEAVY, *LIGHT)
    if not set(requested) <= POLY_HAVEN.keys() | TEVY.keys():
        parser.error("Select an active Cycles tree action-set ID.")
    def render_group(group, threads):
        errors = []
        for tree in group:
            try:
                print("Rendered", run(tree, threads), flush=True)
            except Exception:
                errors.append(tree)
                print("Render failed for", tree, flush=True)
        return errors

    with ThreadPoolExecutor(max_workers=5) as executor:
        jobs = [executor.submit(render_group, [t for t in HEAVY if t in requested], 8)]
        jobs += [executor.submit(render_group, [t], 2) for t in LIGHT if t in requested]
        errors = [tree for future in as_completed(jobs) for tree in future.result()]
    if errors:
        raise SystemExit("Inspect render.log for " + ", ".join(errors))


if __name__ == "__main__":
    main()
