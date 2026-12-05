# SPDX-License-Identifier: GPL-2.0-or-later
"""Build and render the two original procedural Merchants residences."""

import argparse
import sys
from math import cos, radians, sin, sqrt
from pathlib import Path
from random import Random

import bpy
from render_hd_citizen_townhouses import HEADINGS, Mesh, facade_project, lighting, material

ROOT = Path(__file__).resolve().parents[1]

CLAY = (
    (.185, .046, .020), (.33, .100, .041), (.42, .144, .055),
    (.37, .112, .046), (.47, .169, .067), (.30, .084, .036),
)


def materials(name, colors, grain):
    return [material(f"{name} {i + 1}", color, grain) for i, color in enumerate(colors)]


def subtract_openings(left, right, low, high, openings):
    segments = [(left, right)]
    for center, width, bottom, top, _ in openings:
        if max(low, bottom) >= min(high, top):
            continue
        a, b = center - width / 2, center + width / 2
        segments = [
            segment for x, y in segments for segment in ((x, min(a, y)), (max(b, x), y))
            if segment[1] - segment[0] > .006
        ]
    return segments


def plaster_face(mesh, project, length, eave, openings):
    levels = sorted({.10, eave, *(v for opening in openings for v in opening[2:4])})
    for low, high in zip(levels, levels[1:]):
        for left, right in subtract_openings(-length / 2, length / 2, low, high, openings):
            mesh.box((left, -.055, low), (right, 0, high), 0, project)


def roof_clay(ax, ay, eave, rise, tiles, rng, offset=(0, 0, 0), rows=12, fascia=False):
    """Build curved overlapping tile channels and an articulated ridge."""
    x0, y0, z0 = offset

    def project(x, y, z):
        return x0 + x, y0 + y, z0 + z

    mesh = Mesh()
    cols = max(6, round(ay * 2 / .081))
    for sign in (-1, 1):
        mesh.face(tuple(project(sign * ax * (1 - u), v * ay, eave + rise * u)
                        for u, v in ((0, -1), (0, 1), (1, 1), (1, -1))), 0)
        for row in range(rows):
            start, end = row / rows, min(.999, (row + 1.09) / rows)
            for column in range(cols):
                a = -ay + column * 2 * ay / cols
                width = 2 * ay / cols
                color = rng.randrange(1, len(tiles))
                profile = [(0.0, .003), (.23, .019), (.49, .027), (.73, .021), (.97, .003)]
                for (u, depth), (v, next_depth) in zip(profile, profile[1:]):
                    mesh.face((
                        project(sign * ax * (1 - start), a + u * width, eave + rise * start + depth + .009),
                        project(sign * ax * (1 - start), a + v * width, eave + rise * start + next_depth + .009),
                        project(sign * ax * (1 - end), a + v * width, eave + rise * end + next_depth * .61),
                        project(sign * ax * (1 - end), a + u * width, eave + rise * end + depth * .61),
                    ), color)
    for col in range(cols):
        left = -ay + col * 2 * ay / cols
        right = left + 2 * ay / cols - .002
        points = ((-.04, 0), (-.025, .027), (0, .040), (.025, .027), (.04, 0))
        for (x, z), (xx, zz) in zip(points, points[1:]):
            mesh.face((project(x, left, eave + rise + z), project(xx, left, eave + rise + zz),
                       project(xx, right, eave + rise + zz), project(x, right, eave + rise + z)), 3)
    mesh.create("Modeled terracotta channels and ridge caps", tiles)

    if fascia:
        boards = Mesh()
        thickness = .049
        for sign in (-1, 1):
            x = sign * ax
            top = tuple(project(xx, yy, z) for xx, yy, z in (
                (x, -ay, eave), (0, -ay, eave + rise),
                (0, ay, eave + rise), (x, ay, eave),
            ))
            underside = tuple((xx, yy, z - thickness) for xx, yy, z in top)
            boards.face(tuple(reversed(underside)), 0)
            for i, j in ((0, 1), (2, 3), (3, 0)):
                boards.face((top[i], top[j], underside[j], underside[i]), 0)
        boards.create("Continuous timber roof lining and verge", [
            material("Weathered boards at the eaves", (.129, .076, .040), 78),
        ])


def window(trim, glass, timber, project, slot, shutter=None):
    center, width, low, high, kind = slot
    a, b = center - width / 2, center + width / 2
    is_door = kind == "door"
    recess = -.026
    border = .026 if is_door else .022
    glass.box((a, recess - .009, low), (b, recess, high), 1 if is_door else 0, project)
    for u in (a, b):
        trim.box((u - border, -.028, low), (u + border, .036, high), 1, project)
    trim.box((a - border, -.028, high - .004), (b + border, .037, high + .027), 1, project)
    trim.box((a - .047, -.031, low - .029), (b + .047, .058, low + .005), 0, project)
    if is_door:
        for i in range(1, 6):
            pos = a + i * width / 6
            timber.box((pos - .004, recess, low + .012), (pos + .004, recess + .011, high - .022), 0, project)
        timber.box((center + .05, -.018, low + .15), (center + .077, .012, low + .173), 1, project)
        return
    timber.box((center - .009, -.026, low), (center + .009, .004, high), 2, project)
    mid = low + .5 * (high - low)
    timber.box((a, -.026, mid - .009), (b, .004, mid + .009), 2, project)
    if shutter is not None:
        for side in (-1, 1):
            lo, hi = sorted((center + side * (.5 * width + .019), center + side * (.91 * width + .032)))
            timber.box((lo, .013, low + .011), (hi, .038, high - .010), shutter, project)
            for i in range(1, 7):
                z = low + (high - low) * i / 7
                timber.box((lo + .006, .038, z), (hi - .005, .045, z + .009), shutter + 1, project)


def balcony(trim, iron, project, u, z, width):
    a, b = u - width / 2, u + width / 2
    trim.box((a - .018, -.012, z - .048), (b + .018, .205, z), 0, project)
    trim.box((a + .04, -.005, z - .083), (a + .097, .131, z - .044), 1, project)
    trim.box((b - .095, -.005, z - .083), (b - .041, .132, z - .044), 1, project)
    for offset in range(8):
        x = a + .009 + (width - .018) * offset / 7
        iron.box((x - .006, .176, z), (x + .006, .192, z + .16), 0, project)
        if offset in (0, 7):
            iron.box((x - .008, -.005, z + .154), (x + .008, .197, z + .173), 0, project)
    for height in (.034, .16):
        iron.box((a, .172, z + height), (b, .198, z + height + .014), 0, project)
    for x in (a + .006, b - .018):
        iron.box((x, .062, z), (x + .012, .076, z + .163), 0, project)


def flower_box(foliage, project, u, z, width, rng):
    foliage.box((u - width / 2, .039, z), (u + width / 2, .127, z + .053), 0, project)
    for i in range(30):
        x = u + rng.uniform(-width * .49, width * .49)
        y = rng.uniform(.052, .116)
        h = z + rng.uniform(.048, .102)
        spread = rng.uniform(.008, .021)
        foliage.face((project(x - spread, y, h - .026), project(x + spread, y, h - .022),
                      project(x, y - .021, h + .013)), rng.choice((1, 1, 2, 2, 3)))


def paving(x, y, rng):
    ground = Mesh()
    ground.box((-x, -y, -.018), (x, y, -.007), 0)
    for row in range(22):
        bottom = -y + row * 2 * y / 22
        left = -x
        while left < x:
            right = min(x, left + rng.uniform(.079, .163))
            if right - left > .024:
                ground.stone(left + .004, right - .004, bottom + .003, bottom + .092, .009,
                             rng.randrange(4), lambda a, b, c: (a, c, b - .004), rng)
            left = right
    ground.create("Weathered sandstone paving", materials("Paving", (
        (.19, .177, .145), (.25, .234, .192), (.32, .299, .247), (.29, .266, .226),
    ), 72), .003)


def chimney(mesh, x, y, bottom, top):
    mesh.box((x - .079, y - .094, bottom), (x + .079, y + .094, top - .041), 0)
    for side in (-1, 1):
        a, b = sorted((side * .055, side * .107))
        mesh.box((x + a, y - .121, top - .053), (x + b, y + .121, top), 1)
        mesh.box((x - .065, y + a * 1.113, top - .053), (x + .065, y + b * 1.113, top), 1)
    mesh.box((x - .066, y - .088, top - .061), (x + .066, y + .088, top - .052), 2)


def merchant(tall, rng):
    x, y, eave, rise = (.89, .80, 1.84, .60) if tall else (.89, .77, 1.41, .80)
    plaster, trim, glass, timber, iron, plants, stacks = (Mesh() for _ in range(7))
    pale = (.60, .587, .523) if tall else (.63, .415, .174)
    trim_colors = ((.52, .495, .424), (.66, .627, .546)) if tall else ((.48, .358, .228), (.66, .53, .34))
    wood_colors = ((.11, .070, .035), (.32, .19, .060), (.29, .213, .128),
                   (.086, .113, .039), (.114, .154, .054)) if tall else (
                   (.14, .082, .041), (.32, .19, .060), (.50, .448, .355),
                   (.247, .068, .025), (.313, .096, .039))
    glass_colors = ((.066, .095, .104), (.066, .100, .038)) if tall else ((.080, .103, .115), (.15, .076, .036))
    tiles = materials("Fired roof clay", CLAY if tall else tuple((r * 1.13, g * .66, b * .80) for r, g, b in CLAY), 96)
    floor_levels = ((.36, .64), (.83, 1.16), (1.34, 1.67)) if tall else ((.32, .57), (.84, 1.15))
    for side, (offset, half) in enumerate(((x, y), (y, x), (x, y), (y, x))):
        project = facade_project(side, offset)
        openings = []
        columns = (-.53, 0, .53) if side % 2 == 0 else (-.58, 0, .58)
        for level, (low, high) in enumerate(floor_levels):
            for col in columns:
                door = level == 0 and ((side == 0 and col == columns[0] and tall)
                                        or (side == 1 and col == columns[0] and not tall))
                opens_to_balcony = tall and col == 0 and (level == 2 or (level == 1 and side in (0, 2)))
                actual_low = .135 if door else low - .056 if opens_to_balcony else low
                opening = (col, .213 if door else .157, actual_low, high, "door" if door else "window")
                openings.append(opening)
                window(trim, glass, timber, project, opening, shutter=3 if level else None)
                if opens_to_balcony:
                    balcony(trim, iron, project, col, actual_low, .43)
                if level == 0 and not door and (col != 0 or side in (0, 2)):
                    flower_box(plants, project, col, low - .077, .23, rng)
        plaster_face(plaster, project, 2 * half, eave, openings)

        for z in ((.108, .755, 1.25, eave) if tall else (.108, .735, eave)):
            if not tall and z == .735:
                timber.box((-half - .012, -.025, z - .041), (half + .012, .038, z + .016), 0, project)
            else:
                trim.box((-half - .024, -.036, z - .027), (half + .024, .053, z + .016), 0, project)
        for corner in (-1, 1):
            if tall:
                for i in range(13):
                    outer = corner * half
                    inner = outer - corner * (.109 if i % 2 else .142)
                    lo, hi = sorted((inner, outer))
                    z = .13 + i * .126
                    trim.box((lo, -.038, z), (hi, .026, z + .119), i % 2, project)
            else:
                a, b = sorted((corner * (half - .047), corner * (half + .013)))
                timber.box((a, -.036, .74), (b, .041, eave), 0, project)

        if side % 2:
            if tall:
                profile = ((-half, eave - .01), (half, eave - .01), (0, eave + rise))
            else:
                shoulder = eave + .018 + rise * (1 - half / (x + .111))
                profile = ((-half, eave - .014), (half, eave - .014),
                           (half, shoulder), (0, eave + rise + .013), (-half, shoulder))
            plaster.face(tuple(project(h, -.013, z) for h, z in profile), 0)
            if not tall:
                timber.box((-.027, -.015, eave), (.027, .035, eave + rise - .05), 0, project)
                for sign in (-1, 1):
                    timber.face(tuple(project(h, .037, z) for h, z in (
                        (sign * .095, eave + .025), (sign * .16, eave + .025),
                        (sign * .53, eave + .333), (sign * .49, eave + .380),
                    )), 0)

    if tall:
        # A small vine by the entrance gives the tall, straight facade a lived-in edge.
        project = facade_project(1, y)
        for i in range(84):
            z = rng.uniform(.09, 1.01)
            center = .72 + .045 * sin(z * 12)
            u = center + rng.uniform(-.075, .045)
            w = rng.uniform(.018, .039)
            plants.face((project(u - w, .054, z), project(u, .093, z + w),
                         project(u + w, .068, z), project(u, .084, z - w)), rng.choice((1, 2)))
    else:
        porch_x, porch_y = .46, -y - .13
        porch_front = -y - .273
        for px in (porch_x - .31, porch_x + .264):
            plaster.box((px, porch_front + .005, .092), (px + .046, -y + .07, .609), 0)
        facade = facade_project(1, -porch_front)

        def porch(u, depth, z):
            return facade(u - porch_x, depth, z)

        door = (0, .223, .12, .49, "door")
        plaster_face(plaster, porch, .62, .609, [door])
        plaster.box((porch_x - .31, porch_front, .091), (porch_x + .31, -y + .02, .102), 0)
        window(trim, glass, timber, porch, door)
        trim.box((porch_x - .175, porch_front - .115, .037), (porch_x + .175, porch_front, .112), 0)
        shoulder = .612 + .25 * (1 - .31 / .36)
        plaster.face(tuple(porch(h, -.013, z) for h, z in (
            (-.31, .586), (.31, .586), (.31, shoulder),
            (0, .856), (-.31, shoulder),
        )), 0)
        roof_clay(.36, .257, .612, .25, tiles, rng, (porch_x, porch_y, 0), rows=6, fascia=True)

    for px, py, top in ((-.37, -.55, eave + rise + .13), (.51, .49, eave + rise - .03)):
        chimney(stacks, px, py, eave + .035, top)
    plaster.create("Hand-trowelled stucco and recessed wall openings", [material("Lime stucco", pale, 54)])
    trim.create("Stone quoins, plinth and projecting window trim", materials("Dressed limestone", trim_colors, 75), .006)
    glass.create("Window recesses and painted doors", materials("Recessed glazing and doors", glass_colors, 63))
    timber.create("Finger-jointed timber, frame and shutters", materials("Woodwork", wood_colors, 76), .004)
    if iron.faces:
        iron.create("Wrought iron balconies", [material("Blackened iron", (.052, .054, .047), 62)], .002)
    plants.create("Flower boxes and foliage", materials("Window planting", (
        (.22, .106, .041), (.090, .152, .035), (.152, .201, .056), (.45, .114, .044),
    ), 35), .002)
    stacks.create("Sooted chimneys", materials("Chimney masonry", (
        (.26, .214, .162), (.32, .28, .221), (.075, .065, .051),
    ), 75), .006)
    roof_clay(x + .111, y + .096, eave + .018, rise, tiles, rng, fascia=not tall)
    paving(1.13 if tall else 1.23, 1.045, rng)


def build_scene(estate):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    merchant(estate == 1, Random(59711 if estate == 1 else 59726))
    scene = bpy.context.scene
    lighting(scene)
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = .58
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
    data.ortho_scale = 3.61
    data.shift_y = .245
    camera = bpy.data.objects.new("Isometric", data)
    scene.collection.objects.link(camera)
    scene.camera = camera

    return scene


def position(camera, angle):
    a = radians(angle)
    camera.location = (8 * cos(a), 8 * sin(a), 8 / sqrt(3))
    camera.rotation_euler = (-camera.location).to_track_quat("-Z", "Y").to_euler()


def render(estate, out, model=None, model_out=None):
    if model is None:
        scene = build_scene(estate)
    else:
        bpy.ops.wm.open_mainfile(filepath=str(model.resolve()), load_ui=False)
        scene = bpy.context.scene
    camera = scene.camera
    out.mkdir(parents=True, exist_ok=True)
    if model_out is not None:
        position(camera, -45)
        scene.render.filepath = "//45.png"
        model_out.parent.mkdir(parents=True, exist_ok=True)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(model_out.resolve()))
    for index, angle in enumerate(HEADINGS):
        position(camera, -45 - 90 * index)
        scene.render.filepath = str((out / f"{angle}.png").resolve())
        bpy.ops.render.render(write_still=True)


def main(estate):
    parser = argparse.ArgumentParser(description=__doc__)
    source = ROOT / f"external/uh-gfx/merchant-estate{estate}-review"
    parser.add_argument("--out", type=Path, default=source / "native-procedural")
    parser.add_argument("--model", type=Path, help="Render an edited Blender scene instead of rebuilding it")
    parser.add_argument("--model-out", type=Path, help="Save an editable Blender scene")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    render(estate, args.out, args.model, args.model_out)
