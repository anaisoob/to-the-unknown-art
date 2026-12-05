# SPDX-License-Identifier: GPL-2.0-or-later
"""Reconstruct Viktoria S's second Citizens house as native isometric sprites."""

import random
import sys
from math import cos, pi, radians, sin, sqrt
from pathlib import Path

import bpy

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent / "external/uh-gfx/citizen-house2-review"
sys.path.insert(0, str(SCRIPTS))
from render_hd_citizen_townhouses import (
    HEADINGS,
    Mesh,
    facade_project,
    lighting,
    masonry,
    material,
    slate_roof,
    trim_opening,
)

X = 1.04
Y = 0.94
EAVE = 1.31
RISE = 0.80


def recess(glass, trim, timber, project, opening):
    center, width, low, high, door = opening
    if door or low < 0.4:
        trim_opening(trim, glass, timber, project, opening)
        return
    radius = width / 2
    spring = high - radius
    arc = [(center + radius * cos(i * pi / 8), spring + radius * sin(i * pi / 8)) for i in range(9)]
    glass.face(tuple(project(u, 0.004, z) for u, z in
                     [(center - radius, low), (center + radius, low), *arc]), 0)
    outer_arc = [
        (center + (radius + 0.034) * cos(i * pi / 8), spring + (radius + 0.034) * sin(i * pi / 8))
        for i in range(9)
    ]
    for index in range(8):
        trim.face(
            tuple(project(u, 0.052, z) for u, z in
                  (arc[index], arc[index + 1], outer_arc[index + 1], outer_arc[index])),
            index % 2,
        )
    for sign in (-1, 1):
        a, b = sorted((center + sign * radius, center + sign * (radius + 0.034)))
        trim.box((a, -0.035, low), (b, 0.051, spring), 0, project)
    trim.box((center - radius - 0.038, -0.03, low - 0.033),
             (center + radius + 0.038, 0.075, low + 0.002), 1, project)
    timber.box((center - 0.009, 0.006, low), (center + 0.009, 0.020, high), 1, project)
    timber.box((center - radius, 0.006, spring - 0.009),
               (center + radius, 0.020, spring + 0.009), 1, project)


def courtyard(rng, stone, grass):
    paving, plants = Mesh(), Mesh()
    paving.box((-1.21, -1.11, -0.020), (1.21, 1.11, -0.005), 2)
    for sign in (-1, 1):
        for index in range(15):
            y = -1.108 + 0.148 * index
            x0, x1 = sorted((sign * 1.17, sign * 1.216))
            paving.box((x0, y, -0.007), (x1, y + 0.143, 0.013), rng.randrange(2))
        for index in range(16):
            x = -1.169 + 0.146 * index
            y0, y1 = sorted((sign * 1.067, sign * 1.116))
            paving.box((x, y0, -0.007), (x + 0.141, y1, 0.013), rng.randrange(2))
    for sign, ys in ((1, (-0.66, 0.66)), (-1, (-0.55, 0.04, 0.63))):
        for y in ys:
            for _ in range(100):
                angle = rng.random() * 2 * pi
                radius = 0.067 * sqrt(rng.random())
                x = sign * 1.11 + radius * cos(angle)
                py = y + radius * sin(angle)
                z = rng.uniform(0.034, 0.14) * (1 - 4 * radius)
                dx, dy = 0.022 * cos(angle), 0.022 * sin(angle)
                plants.face(((x - dx, py - dy, z), (x + dy, py - dx, z - 0.008),
                             (x + dx, py + dy, z + 0.021), (x - dy, py + dx, z)),
                            rng.randrange(len(grass)))
    for y, height in ((-0.84, 0.39), (0.82, 0.34)):
        for tier in range(7):
            z = 0.066 + height * tier / 8
            extent = 0.078 * (1 - tier / 8)
            for i in range(7):
                angle = 2 * pi * i / 7 + tier * 0.8
                dx, dy = extent * cos(angle), extent * sin(angle)
                x = -1.095
                plants.face(
                    ((x, y, z + 0.08), (x + dx - dy / 3, y + dy + dx / 3, z),
                     (x + dx * 1.15, y + dy * 1.15, z - 0.018),
                     (x + dx + dy / 3, y + dy - dx / 3, z)),
                    rng.randrange(len(grass)),
                )
    paving.create("Courtyard and limestone edging", stone, 0.006)
    plants.create("Low planted borders", grass)


def house(warm):
    rng = random.Random(4902)
    masonry_colors = (
        (0.25, 0.215, 0.159), (0.33, 0.286, 0.217), (0.29, 0.255, 0.193),
        (0.22, 0.205, 0.171), (0.34, 0.302, 0.235), (0.26, 0.232, 0.171),
    )
    stone = [material(f"Limestone block {i}", rgb, 93) for i, rgb in enumerate(masonry_colors)]
    trim_materials = [
        material("Dressed sandstone", (0.43, 0.364, 0.257), 80),
        material("Weathered sandstone", (0.48, 0.404, 0.288), 80),
    ]
    roof_colors = (
        ((0.11, 0.10, 0.086), (0.17, 0.148, 0.118), (0.144, 0.133, 0.119),
         (0.19, 0.175, 0.147), (0.128, 0.12, 0.11), (0.152, 0.141, 0.118))
        if warm else
        ((0.017, 0.021, 0.028), (0.029, 0.035, 0.047), (0.036, 0.043, 0.057),
         (0.049, 0.054, 0.067), (0.024, 0.029, 0.038), (0.039, 0.045, 0.059))
    )
    slate = [material(f"Slate shade {i}", rgb, 125) for i, rgb in enumerate(roof_colors)]
    wood = [material("Oak doors", (0.13, 0.067, 0.033), 80),
            material("Dark stained glazing bars", (0.084, 0.062, 0.046), 90)]
    dark = [material("Dark window recesses", (0.025, 0.030, 0.033))]
    mortar = [material("Lime mortar", (0.19, 0.168, 0.127), 68)]
    lawn = [material("Shaded grassy courtyard", (0.066, 0.106, 0.027), 48)]
    foliage = [material("Hedge leaves", (0.085, 0.145, 0.034)),
               material("Sunlit hedge leaves", (0.145, 0.213, 0.055)),
               material("Shaded hedge leaves", (0.057, 0.100, 0.024))]
    wall, trim, glass, timber, core = Mesh(), Mesh(), Mesh(), Mesh(), Mesh()
    core.box((-X + 0.024, -Y + 0.024, 0), (X - 0.024, Y - 0.024, EAVE), 0)
    for y in (-Y + 0.015, Y - 0.015):
        core.face(((-X, y, EAVE - 0.012), (X, y, EAVE - 0.012),
                   (0, y, EAVE + RISE + 0.025)), 0)

    upper = [(u, 0.235, 0.81, 1.162, False) for u in (-0.60, 0, 0.60)]
    front = [*upper, (0, 0.31, 0.025, 0.53, True),
             (-0.60, 0.209, 0.22, 0.51, False), (0.60, 0.209, 0.22, 0.51, False)]
    rear = [*upper, (0, 0.27, 0.025, 0.47, True),
            (-0.60, 0.20, 0.19, 0.49, False), (0.60, 0.20, 0.19, 0.49, False)]
    for index, (offset, length, openings) in enumerate(
        ((X, 2 * Y, front), (Y, 2 * X, ()), (X, 2 * Y, rear), (Y, 2 * X, ()))
    ):
        project = facade_project(index, offset)
        gable = RISE - 0.035 if index % 2 else 0
        masonry(wall, project, length, EAVE, openings, rng, len(stone), gable)
        for opening in openings:
            recess(glass, trim, timber, project, opening)
        if openings:
            trim.box((-Y - 0.065, -0.028, 0.674), (Y + 0.065, 0.047, 0.703), 0, project)

    # Limestone fascia follows both gables and turns along the eaves.
    reach = X + 0.101
    for y in (-Y - 0.074, Y + 0.074):
        for side in (-1, 1):
            trim.face(((0, y, EAVE + RISE - 0.016), (side * reach, y, EAVE - 0.031),
                       (side * reach, y, EAVE + 0.034), (0, y, EAVE + RISE + 0.056)), 1)
    for side in (-1, 1):
        xa, xb = sorted((side * (reach - 0.022), side * (reach + 0.034)))
        trim.box((xa, -Y - 0.09, EAVE - 0.027), (xb, Y + 0.09, EAVE + 0.027), 1)

    chimney_x, chimney_y = 0.16, -0.78
    top = 2.22
    trim.box((chimney_x - 0.091, chimney_y - 0.088, 1.60),
             (chimney_x + 0.091, chimney_y + 0.088, top - 0.044), 0)
    for sign in (-1, 1):
        a, b = sorted((sign * 0.071, sign * 0.118))
        trim.box((chimney_x + a, chimney_y - 0.118, top - 0.044),
                 (chimney_x + b, chimney_y + 0.118, top), 1)
        trim.box((chimney_x - 0.071, chimney_y + a, top - 0.044),
                 (chimney_x + 0.071, chimney_y + b, top), 1)
    glass.box((chimney_x - 0.074, chimney_y - 0.074, top - 0.049),
              (chimney_x + 0.074, chimney_y + 0.074, top - 0.042), 0)
    core.create("Mortared wall core and gables", mortar)
    wall.create("Individual masonry courses", stone, 0.006)
    glass.create("Glazing and shaded flue", dark)
    timber.create("Doors and glazing bars", wood, 0.003)
    trim.create("Window surrounds, stringcourse and fascia", trim_materials, 0.005)
    slate_roof(reach, Y + 0.081, EAVE + 0.022, RISE, 0, slate, rng)
    courtyard(rng, trim_materials + lawn, foliage)


def render(name, warm):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    house(warm)
    scene = bpy.context.scene
    lighting(scene)
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.60
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.render.resolution_x = scene.render.resolution_y = 256
    scene.render.resolution_percentage = 100
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    data = bpy.data.cameras.new("Isometric")
    data.type = "ORTHO"
    data.ortho_scale = 3.55
    data.shift_y = 0.238
    camera = bpy.data.objects.new("Isometric", data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    output = ROOT / name
    output.mkdir(exist_ok=True)
    for index, heading in enumerate(HEADINGS):
        a = radians(-45 - 90 * index)
        camera.location = (8 * cos(a), 8 * sin(a), 8 / sqrt(3))
        camera.rotation_euler = (-camera.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(output / f"{heading}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    render("dark-slate", False)
    render("warm-slate", True)
