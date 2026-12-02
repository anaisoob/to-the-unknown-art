# SPDX-License-Identifier: GPL-2.0-or-later
"""Render the native HD stone pit with Blender 2.79b.

Open external/uh-gfx/deposits/stone/source.blend with this script.
The reconstructed props are positioned from the four shipped views.
"""
import math
import os

import bpy
from mathutils import Matrix, Vector

OUTPUT = 'external/uh-gfx/stone-pit'


def point(u, v, z):
    return Vector(((u + v) / 2, (u - v) / 2, z))


def material(name, low, high, scale):
    result = bpy.data.materials.new(name)
    result.diffuse_color = high
    result.use_nodes = True
    nodes = result.node_tree.nodes
    links = result.node_tree.links
    noise = nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = scale
    noise.inputs['Detail'].default_value = 3
    ramp = nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = low + (1,)
    ramp.color_ramp.elements[1].color = high + (1,)
    links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
    links.new(ramp.outputs['Color'], nodes.get('Diffuse BSDF').inputs['Color'])
    return result


def segment(name, start, end, width, surface, round_sides=0):
    direction = end - start
    center = (start + end) / 2
    if round_sides:
        bpy.ops.mesh.primitive_cylinder_add(vertices=round_sides, radius=width / 2,
                                            depth=direction.length, location=center)
        obj = bpy.context.object
    else:
        bpy.ops.mesh.primitive_cube_add(radius=1, location=center)
        obj = bpy.context.object
        obj.scale = (width / 2, width / 2, direction.length / 2)
    obj.name = name
    obj.rotation_euler = direction.to_track_quat('Z', 'Y').to_euler()
    obj.data.materials.append(surface)
    return obj


def rope(name, coords, radius, surface):
    shape = bpy.data.curves.new(name, 'CURVE')
    shape.dimensions = '3D'
    shape.bevel_depth = radius
    shape.bevel_resolution = 2
    line = shape.splines.new('POLY')
    line.points.add(len(coords) - 1)
    for vertex, coord in zip(line.points, coords):
        vertex.co = tuple(coord) + (1,)
    shape.materials.append(surface)
    obj = bpy.data.objects.new(name, shape)
    bpy.context.scene.objects.link(obj)
    return obj


def crane(wood, worn, hemp, iron):
    left_top, right_top = point(-.035, .135, 1.03), point(.135, .135, 1.03)
    left_foot, right_foot = point(-.135, 1.20, -.17), point(.50, 1.20, -.15)
    for top, foot in ((left_top, left_foot), (right_top, right_foot)):
        segment('Battered head beam', foot, top, .044, wood)
    segment('Head crossbar', left_top, right_top, .039, worn)

    # The sloping engine frame, its cross-timbers and the two bearing posts.
    for u, end in ((-.17, left_top), (.53, right_top)):
        bearing = point(u, 1.14, .22)
        segment('Winch post', point(u, 1.11, -.16), bearing, .034, wood)
        segment('Foot brace', point(u, .80, -.13), point(u, 1.18, .20), .037, wood)
        segment('Head tension line', bearing, end, .017, worn, 8)
    segment('Low cross timber', point(-.17, .80, .25), point(.53, .80, .25), .047, wood)
    segment('Drum axle', point(-.36, 1.14, .22), point(.64, 1.14, .22), .030, iron, 12)
    segment('Wooden drum', point(-.14, 1.14, .22), point(.51, 1.14, .22), .111, wood, 20)
    segment('Winch crank', point(-.36, 1.14, .22), point(-.36, 1.14, .10), .032, wood, 12)
    segment('Crank grip', point(-.47, 1.14, .10), point(-.36, 1.14, .10), .030, worn, 10)
    coils = []
    for step in range(145):
        t = step / 144
        angle = 2 * math.pi * 9 * t
        coils.append(point(-.02 + .36 * t, 1.14 + .084 * math.cos(angle), .22 + .059 * math.sin(angle)))
    rope('Rope on the drum', coils, .008, hemp)
    rope('Running line', [point(.13, 1.13, .29), point(.10, .145, 1.054), point(.117, .132, -.255)], .008, hemp)
    post = point(-.948, .94, .13)
    segment('Rope stake', point(-.948, .94, -.052), post, .039, wood)
    rope('Slack line', [point(.117, .132, -.255), point(-.14, .22, -.263),
                        point(-.41, .40, -.213), point(-.66, .64, -.102), post], .007, hemp)
    segment('Hoist bucket', point(.115, .132, -.39), point(.115, .132, -.235), .125, wood, 12)
    segment('Bucket rim', point(.115, .132, -.244), point(.115, .132, -.231), .140, iron, 12)


def ladder(wood, worn):
    base = point(-.592, -.282, -.295)
    peak = point(-.952, -.421, .115)
    rail = point(.068, -.043, 0)
    for side in (-1, 1):
        segment('Ladder upright', base + side * rail, peak + side * rail, .030, wood)
    for index in range(6):
        middle = base.lerp(peak, .09 + .157 * index)
        segment('Ladder rung', middle - rail, middle + rail, .023, worn)


def barrow(scene, wood, bucket, iron):
    center = point(.899, -.555, .171)
    axis = Vector((.80, .60, 0))
    cross = Vector((-.60, .80, 0))
    up = Vector((0, 0, 1))
    wheel = center - axis * .218 - up * .024
    segment('Barrow axle', wheel - cross * .083, wheel + cross * .083, .031, iron, 10)
    segment('Barrow wheel', wheel - cross * .020, wheel + cross * .020, .139, wood, 18)
    for side in (-1, 1):
        lengthwise = cross * side
        segment('Handle', wheel + lengthwise * .056, center + axis * .282 + lengthwise * .108, .029, wood)
        foot = center + axis * .124 + lengthwise * .063
        segment('Resting leg', foot, foot - up * .204, .029, wood)
    vertices = []
    for length, width, height in ((.135, .068, -.01), (.173, .095, .072)):
        for length_sign, width_sign in ((-1,-1),(1,-1),(1,1),(-1,1)):
            vertices.append(center + axis * (length_sign * length) + cross * (width_sign * width) + up * height)
    basin = bpy.data.meshes.new('Barrow basin')
    basin.from_pydata(vertices, [], [(0,3,2,1), (0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7), (4,5,6,7)])
    basin.materials.append(bucket)
    scene.objects.link(bpy.data.objects.new('Barrow basin', basin))
    for ahead, across, height, size in ((-.11, -.035, .091, .105), (-.014, .03, .099, .125),
                                          (.073, -.041, .096, .103), (.116, .025, .084, .078)):
        source = scene.objects['stone_big']
        rock = source.copy()
        rock.data = source.data
        scene.objects.link(rock)
        rock.parent = None
        rock.name = 'Barrow stone'
        target = center + axis * ahead + cross * across + up * height
        factor = size / max(source.dimensions)
        rock.scale = source.scale * factor
        rock.rotation_euler.z += ahead * 8
        bpy.context.scene.update()
        bounds = [Vector(corner) for corner in rock.bound_box]
        local_center = sum(bounds, Vector()) / len(bounds)
        rock.location = target - rock.matrix_world.to_3x3() * local_center


def tools(wood, iron):
    for u, v, z, direction in ((-.615, -1.03, .090, 1), (.25, .48, -.36, -1)):
        origin = point(u, v, z)
        handle = point(u + .28 * direction, v + .22, z + .01)
        segment('Pick handle', origin, handle, .025, wood, 10)
        blade = point(u + .035 * direction, v + .012, z + .015)
        segment('Pick iron head', blade + point(-.13, .105, -.01),
                blade + point(.13, -.105, -.005), .039, iron)


def main():
    scene = bpy.context.scene
    assert (scene.render.resolution_x, scene.render.resolution_y) == (192, 128)
    wood = material('Weathered dark oak', (.16, .107, .065), (.44, .317, .210), 5)
    worn = material('Worn timber', (.16, .095, .045), (.44, .310, .176), 6)
    hemp = material('Hemp rope', (.36, .232, .081), (.55, .395, .191), 8)
    iron = material('Weathered iron', (.020, .019, .017), (.10, .091, .067), 8)
    crane(wood, worn, hemp, iron)
    ladder(wood, worn)
    bucket = material('Weathered gray barrow', (.060, .055, .046), (.23, .216, .186), 7)
    barrow(scene, wood, bucket, iron)
    tools(wood, iron)
    scene.update()
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 32
    scene.cycles.seed = 0
    scene.cycles.film_transparent = True
    scene.render.layers.active.cycles.use_denoising = True
    scene.render.resolution_x = 384
    scene.render.resolution_y = 256
    originals = {o.name: o.matrix_world.copy() for o in scene.objects if o.type in ('MESH', 'CURVE')}
    folder = os.path.abspath(os.path.join(OUTPUT, 'native-final'))
    os.makedirs(folder, exist_ok=True)
    for index, angle in enumerate((45, 135, 225, 315)):
        turn = Matrix.Rotation(math.radians(index * 90), 4, 'Z')
        for name, transform in originals.items():
            scene.objects[name].matrix_world = turn * transform
        scene.update()
        scene.render.filepath = os.path.join(folder, '{}.png'.format(angle))
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
