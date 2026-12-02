# SPDX-License-Identifier: GPL-2.0-or-later
"""Render the restored Settlers warehouse from its archived Blender Internal model."""
import hashlib
import math
import os

import bpy

ROOT = 'external/uh-gfx/warehouse-settlers'


def require_blob(path, expected):
    with open(path, 'rb') as source:
        data = source.read()
    header = 'blob {}\0'.format(len(data)).encode()
    assert hashlib.sha1(header + data).hexdigest() == expected, path


def add_shed_roof(scene):
    authored = scene.objects['roof tile2A.000']
    mesh = authored.data
    world = [authored.matrix_world * v.co for v in mesh.vertices]
    # Select complete tiles from the main roof's near slope.
    parents = list(range(len(world)))

    def find(index):
        while parents[index] != index:
            parents[index] = parents[parents[index]]
            index = parents[index]
        return index

    for edge in mesh.edges:
        first, second = edge.vertices
        parents[find(second)] = find(first)
    tiles = {}
    for vertex in mesh.vertices:
        tiles.setdefault(find(vertex.index), []).append(vertex.index)
    assert len(tiles) == 276 and all(len(tile) == 100 for tile in tiles.values())
    kept = []
    for tile in tiles.values():
        x = sum(world[i].x for i in tile) / len(tile)
        y = sum(world[i].y for i in tile) / len(tile)
        if y < .335 and -.102 < x < .809:
            kept.extend(tile)
    points = [world[i] for i in kept]
    assert len(points) == 10200, len(points)
    xmin, xmax = min(v.x for v in points), max(v.x for v in points)
    ymin, ymax = min(v.y for v in points), max(v.y for v in points)
    # Fit the eaves to the existing shed beams and match the shipped views.
    # Subtract the old slope to retain the relief of each tile.
    roof = []
    for vertex in points:
        x = .076 + .939 * (vertex.x - xmin) / (xmax - xmin)
        fraction = (vertex.y - ymin) / (ymax - ymin)
        y = -1.018 + .608 * fraction
        z = .403 + .142 * fraction + (vertex.z - (.692 + 1.086 * vertex.y))
        roof.append((x, y, z))

    lookup = {original: index for index, original in enumerate(kept)}
    faces = [face for face in mesh.polygons if all(i in lookup for i in face.vertices)]
    rebuilt = bpy.data.meshes.new('Restored shed roof')
    rebuilt.from_pydata(roof, [], [[lookup[i] for i in face.vertices] for face in faces])
    rebuilt.materials.append(bpy.data.materials['rooftile2'])
    for original, finished in zip(faces, rebuilt.polygons):
        finished.use_smooth = original.use_smooth
    rebuilt.update()
    result = bpy.data.objects.new('Restored shed roof', rebuilt)
    scene.objects.link(result)
    result.layers = scene.objects['wood4.000'].layers[:]


def main():
    assert bpy.app.version[:2] == (2, 69)
    require_blob(bpy.data.filepath, '7542b7425d1ddadbca72ce4f44816ad7653d7c4d')
    require_blob('external/uh-gfx/warehouse/LICENSE-unknownscribe.txt', 'e31c6747d6b9a40aabc22be2388d4393f1cd564b')
    scene = bpy.context.scene
    render = scene.render
    assert (render.resolution_x, render.resolution_y, render.resolution_percentage) == (192, 192, 100)
    assert render.engine == 'BLENDER_RENDER' and render.alpha_mode == 'TRANSPARENT'
    sail = bpy.data.images['Unbenannt-1.jpg']
    path = os.path.abspath('external/uh-gfx/lumberjack/Unbenannt-1.jpg')
    require_blob(path, 'd050a188e454599b66cdb33a94e7bc1c8e31164e')
    sail.filepath = path
    sail.reload()
    # The shipped plaster pixels match the archived diffuse colour with this
    # unavailable image left out of the texture stack.
    material = bpy.data.materials['main plaster']
    assert material.texture_slots[0].texture.image.name.startswith('PlanksOld0247')
    material.use_textures[0] = False
    add_shed_roof(scene)
    render.resolution_x = render.resolution_y = 384
    render.image_settings.file_format = 'PNG'
    render.image_settings.color_mode = 'RGBA'
    out = os.path.abspath(os.path.join(ROOT, 'native'))
    os.makedirs(out, exist_ok=True)
    rig = scene.camera.parent
    base = rig.rotation_euler.z
    for heading in (45, 135, 225, 315):
        rig.rotation_euler.z = base - math.radians(heading - 45)
        scene.update()
        bpy.ops.render.render()
        bpy.data.images['Render Result'].save_render(os.path.join(out, '{}.png'.format(heading)))


if __name__ == '__main__':
    main()
