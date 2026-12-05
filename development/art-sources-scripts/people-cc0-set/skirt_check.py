# SPDX-License-Identifier: GPL-2.0-or-later
"""Check leg-to-garment clearance through the saved idle and walk loops."""

import bpy
from mathutils.bvhtree import BVHTree


def mesh_at(obj, depsgraph):
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.data
    mesh.calc_loop_triangles()
    return (
        evaluated.matrix_world.copy(),
        [v.co.copy() for v in mesh.vertices],
        [tuple(triangle.vertices) for triangle in mesh.loop_triangles],
    )


def verify(scene):
    rig = next(obj for obj in scene.objects if obj.type == "ARMATURE")
    walk = rig.animation_data.action
    idle = bpy.data.actions["CharacterArmature|Idle"]
    garment = scene.objects.get("Pleated skirt") or scene.objects["Waistcoat hem"]
    parts = [scene.objects[name] for name in ("Casual_Legs", "Casual_Feet")]
    samples = 0
    intersections = []

    for action in (walk, idle):
        rig.animation_data.action = action
        start, end = action.frame_range
        for offset in range(round((end - start) * 4) + 1):
            time = start + offset / 4
            scene.frame_set(int(time), subframe=time - int(time))
            depsgraph = bpy.context.evaluated_depsgraph_get()
            garment_world, coords, triangles = mesh_at(garment, depsgraph)
            inverse_garment = garment_world.inverted()
            garment_bvh = BVHTree.FromPolygons(coords, triangles, all_triangles=True)
            samples += 1
            for part in parts:
                world, points, faces = mesh_at(part, depsgraph)
                to_garment = inverse_garment @ world
                vertices = [to_garment @ point for point in points]
                part_bvh = BVHTree.FromPolygons(vertices, faces, all_triangles=True)
                contact = garment_bvh.overlap(part_bvh)
                if contact:
                    intersections.append((action.name, time, part.name, len(contact)))
    return samples, intersections


if __name__ == "__main__":
    count, results = verify(bpy.context.scene)
    print(f"Checked {count} poses in {bpy.data.filepath}: {len(results)} intersections.")
    assert not results, results[:12]
