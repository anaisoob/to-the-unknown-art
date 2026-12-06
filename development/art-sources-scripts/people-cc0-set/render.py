# SPDX-License-Identifier: GPL-2.0-or-later
"""Render modular civilian costumes and worker props on Quaternius rigs."""
import argparse
import importlib.util
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from cast import BODY_ACTIONS, CAST, COAL, CREAM, GOLD, OAK, SPECIALS

spec = importlib.util.spec_from_file_location("farmer_style", ROOT.parent / "people-cc0-preview/render_farmer.py")
style = importlib.util.module_from_spec(spec)
spec.loader.exec_module(style)
HEADINGS = tuple(range(0, 360, 45))
# loads carried home (run from the repository root): a roe and a hare, both CC0
DEER = Path("external/uh-gfx/deer/quaternius-deer.glb").resolve()
RABBIT = Path("development/models/rabbit.glb").resolve()
BARK = (.10, .066, .040)
HEARTWOOD = (.42, .29, .15)
ARM_HOLDS = {}  # load group -> the IK constraints of the arms that hold it (on while it shows)


def material(name, color):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = .83
    return mat


def recolor(name, color):
    if name not in bpy.data.materials:
        return
    mat = bpy.data.materials[name]
    if not mat.use_nodes:
        return
    shader = mat.node_tree.nodes.get("Principled BSDF")
    if shader:
        shader.inputs["Base Color"].default_value = (*color, 1)
        shader.inputs["Roughness"].default_value = .83
        shader.inputs["Specular IOR Level"].default_value = .23
    mat.diffuse_color = (*color, 1)


def remove_faces(obj, mat):
    if mat not in [m.name for m in obj.data.materials]:
        return
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    idx = obj.data.materials.find(mat)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == idx], context="FACES")
    bm.to_mesh(obj.data)
    bm.free()


def shorten_stockings(obj, height):
    """Keep the stockings below the dress, with their original skin weights."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    transform = obj.matrix_world
    bmesh.ops.bisect_plane(
        bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces),
        dist=.00001, plane_co=transform.inverted() @ Vector((0, 0, height)),
        plane_no=transform.to_3x3().transposed() @ Vector((0, 0, 1)),
        clear_outer=True,
    )
    bm.to_mesh(obj.data)
    bm.free()


def lathe(name, origin, rings, mat, sides=32, shape=None, caps=True):
    points = []
    for z, rx, ry in rings:
        for index in range(sides):
            angle = index * math.tau / sides
            points.append((rx*math.cos(angle), ry*math.sin(angle), z + (shape(angle, z) if shape else 0)))
    faces = [(j*sides+i, j*sides+(i+1)%sides, (j+1)*sides+(i+1)%sides, (j+1)*sides+i)
             for j in range(len(rings)-1) for i in range(sides)]
    if caps:
        faces.extend([tuple(reversed(range(sides))), tuple((len(rings)-1)*sides+i for i in range(sides))])
    data = bpy.data.meshes.new(name)
    data.from_pydata(points, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = origin
    data.materials.append(mat)
    for face in data.polygons:
        face.use_smooth = len(face.vertices) == 4
    return obj


def ellipsoid(name, origin, dims, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, location=origin)
    obj = bpy.context.object
    obj.name = name
    obj.scale = dims
    obj.data.materials.append(mat)
    for f in obj.data.polygons:
        f.use_smooth = True
    return obj


def rod(name, start, end, radius, mat):
    start, end = Vector(start), Vector(end)
    delta = end - start
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=radius, depth=delta.length, location=(end+start)/2)
    obj = bpy.context.object
    obj.name = name
    obj.rotation_euler = delta.to_track_quat("Z", "Y").to_euler()
    obj.data.materials.append(mat)
    return obj


def cord(name, coords, radius, mat):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    spline = curve.splines.new("POLY")
    spline.points.add(len(coords)-1)
    for p, xyz in zip(spline.points, coords):
        p.co = (*xyz, 1)
    curve.bevel_depth = radius
    curve.bevel_resolution = 2
    obj = bpy.data.objects.new(name, curve)
    bpy.context.scene.collection.objects.link(obj)
    curve.materials.append(mat)
    return obj


def bind(obj, rig, bone):
    bpy.context.view_layer.update()
    world = obj.matrix_world.copy()
    obj.parent = rig
    obj.parent_type = "BONE"
    obj.parent_bone = bone
    obj.matrix_world = world


def frozen(path, action, frame, length, axis_forward, axis_down, at, name, head=(0, -1, 0), legs=(0, 0, -1)):
    """A model in one pose (frame -1: the action's last) as a plain mesh, scaled to *length*
    along its head-to-tail axis: its *head* direction (model space) turned to *axis_forward*,
    its *legs* direction to *axis_down*, its middle at *at*."""
    before = set(bpy.context.scene.objects)
    # the importer takes over materials of the same name (the figure's recoloured "Brown",
    # "Black"...): kept out of its way under other names meanwhile
    kept = {m: m.name for m in bpy.data.materials}
    for m in kept:
        m.name = "kept " + m.name
    bpy.ops.import_scene.gltf(filepath=str(path))
    for m in bpy.data.materials:
        if m not in kept:
            m.name = "load " + m.name
    for m, name in kept.items():
        m.name = name
    new = set(bpy.context.scene.objects) - before
    rig = next(o for o in new if o.type == "ARMATURE")
    mesh = next(o for o in new if o.type == "MESH" and o.find_armature() == rig)
    names = [o.name for o in new]
    act = next(a for a in bpy.data.actions
               if a.name.split(".")[0].endswith("|" + action) and not a.name.startswith("CharacterArmature"))
    rig.animation_data.action = act
    for track in rig.animation_data.nla_tracks:
        track.mute = True
    was = bpy.context.scene.frame_current
    bpy.context.scene.frame_set(int(frame if frame >= 0 else act.frame_range[1]))
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    data = bpy.data.meshes.new_from_object(mesh.evaluated_get(depsgraph), depsgraph=depsgraph)
    data.transform(mesh.matrix_world.copy())
    for n in names:
        if n in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)
    bpy.context.scene.frame_set(was)
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)

    def basis(first, second):
        first = Vector(first).normalized()
        second = Vector(second)
        second = (second - first * second.dot(first)).normalized()
        return Matrix((first, second, first.cross(second))).transposed()  # columns
    model = basis(head, legs)
    target = basis(axis_forward, axis_down)
    along = model.col[0]
    cos = [v.co.copy() for v in data.vertices]
    reach = [c.dot(along) for c in cos]
    scale = length / (max(reach) - min(reach))
    lo = Vector([min(c[i] for c in cos) for i in range(3)])
    hi = Vector([max(c[i] for c in cos) for i in range(3)])
    data.transform(Matrix.Translation(-(lo + hi) / 2))
    data.transform((target @ model.transposed()).to_4x4() @ Matrix.Scale(scale, 4))
    obj.location = at
    for face in data.polygons:
        face.use_smooth = True
    return obj


def log(name, start, end, radius):
    bark = material(name + " bark", BARK)
    wood = material(name + " end grain", HEARTWOOD)
    trunk = rod(name, start, end, radius, bark)
    direction = (Vector(end) - Vector(start)).normalized()
    ends = []
    for p in (start, end):
        cap = rod(name + " cut", Vector(p) - direction * .004, Vector(p) + direction * .004, radius * .93, wood)
        ends.append(cap)
    return [trunk] + ends


def hold(rig, bone, side, hand, elbow):
    """The arm of *side* reaches *hand* (IK over the wrist, lower and upper arm), its elbow towards *elbow*."""
    marks = []
    for label, at in (("hand", hand), ("elbow", elbow)):
        mark = bpy.data.objects.new(f"{side} {label} target", None)
        bpy.context.scene.collection.objects.link(mark)
        mark.location = at
        bind(mark, rig, bone)
        marks.append(mark)
    # the rig's bones are nearly zero long (glTF): the chain ends at the wrist, whose tail is
    # its head, and bends the lower and upper arm
    ik = rig.pose.bones[f"Wrist.{side}"].constraints.new("IK")
    ik.target, ik.pole_target = marks
    ik.pole_angle = math.pi
    ik.chain_count = 3
    return ik



def pose(scene, rig, action, frame):
    rig.animation_data.action = action
    scene.frame_set(int(frame), subframe=frame-int(frame))


def hat(rig, label, base_color, donor):
    mat = material("Felt or linen headwear", base_color)
    ribbon = material("Hat band", tuple(t * .58 for t in base_color))
    y = -.035 if donor in ("woman", "hood") else -.041
    z = 1.77 if donor in ("woman", "hood") else 1.75
    if label == "cap":
        rings = ((0,.113,.108),(.035,.127,.118),(.083,.107,.099),(.107,.064,.061),(.114,.02,.02))
    elif label == "tall_hat":
        rings = ((0,.198,.176),(.021,.196,.175),(.029,.119,.111),(.136,.102,.093),(.164,.079,.075))
    else:
        rings = ((0,.202,.178),(.025,.205,.181),(.032,.119,.109),(.102,.103,.096),(.12,.078,.073))
    def tricorn(angle, height):
        return .073*(.5+.5*math.sin(3*angle)) if height < .031 else 0
    bind(lathe(label, (0,y,z), rings, mat, shape=tricorn if label=="tricorn" else None),rig,"Head")
    if label != "cap":
        ring = ((.034,.122,.113),(.055,.122,.113))
        bind(lathe("Hat band", (0,y,z), ring, ribbon, caps=False),rig,"Head")


def torso(rig, accessories, upper, lower, donor):
    coat = material("Layered clothing", tuple(.78*t for t in upper))
    trim = material("Unbleached linen", CREAM)
    if "vest" in accessories or "coat" in accessories:
        # A fitted waistcoat hem layered over the donor shirt.
        rings = ((.965,.185,.126),(1.025,.185,.135),(1.12,.183,.137),(1.26,.196,.142))
        if "coat" in accessories:
            rings = ((.81,.219,.164),(.925,.202,.150))+rings
        if donor == "woman":
            # The trouser outfit has a short bodice that ends above the moving hips.
            rings = ((1.195,.145,.116),(1.225,.153,.127),(1.28,.157,.132),(1.344,.161,.127))
        bind(lathe("Waistcoat hem", (0,-.045,0), rings, coat, caps=False), rig, "Torso")
    if "collar" in accessories:
        # Split linen collar follows the chest and leaves the throat open.
        data = bpy.data.meshes.new("Linen collar flaps")
        side = ((.018,-.146,1.465),(.08,-.143,1.478),(.153,-.164,1.425),
                (.094,-.207,1.36),(.01,-.209,1.391))
        vertices = list(side) + [(-x,y,z) for x,y,z in side]
        data.from_pydata(vertices,[],[(0,1,2,3,4),(9,8,7,6,5)])
        data.update()
        collar = bpy.data.objects.new("Linen collar flaps",data)
        bpy.context.scene.collection.objects.link(collar)
        data.materials.append(trim)
        collar.modifiers.new("Linen thickness","SOLIDIFY").thickness=.009
        bind(collar,rig,"Chest")
    if "lace" in accessories:
        bead = material("Muted embroidery", GOLD)
        for z in (1.11,1.19,1.27):
            bind(ellipsoid("Bodice clasp",(0,-.192,z),(.026,.015,.013),bead),rig,"Torso")
    if "skirt" not in accessories:
        return
    cloth = material("Skirt wool", lower)
    apron = material("Apron linen", CREAM)
    skirt_fit = ((.38,.276,.296),(.48,.27,.273),(.59,.252,.252),(.70,.237,.231),
                 (.81,.219,.205),(.92,.205,.168),(1.025,.18,.139),(1.123,.155,.115))
    side_count = 48
    skirt = lathe("Pleated skirt", (0,-.077,0), skirt_fit, cloth, side_count, caps=False)
    skirt.data.materials.append(apron)
    if "apron" in accessories:
        for face in skirt.data.polygons:
            row, sector = divmod(face.index, side_count)
            if row > 0 and 30 <= sector < 42:
                face.material_index = 1
    for name in ("Hips", "UpperLeg.L", "UpperLeg.R"):
        skirt.vertex_groups.new(name=name)
    for vertex in skirt.data.vertices:
        x, y, z = vertex.co
        leg = min(.43, max(0, (1.025-z)*.69))
        left = min(1,max(0,.5+x/.41))
        for name, value in (("Hips",1-leg),("UpperLeg.L",leg*left),("UpperLeg.R",leg*(1-left))):
            skirt.vertex_groups[name].add([vertex.index], value, "REPLACE")
    bpy.context.view_layer.update()
    world = skirt.matrix_world.copy()
    skirt.parent = rig
    skirt.matrix_world = world
    mod = skirt.modifiers.new("Follow the gait", "ARMATURE")
    mod.object = rig


def soften_stride(rig, actions, amount):
    for name in ("Idle", "Walk"):
        action = actions[name]
        slot = action.slots[0]
        curves = action.layers[0].strips[0].channelbag(slot).fcurves
        for side in ("L", "R"):
            for bone in ("UpperLeg", "LowerLeg", "Foot"):
                path = f'pose.bones["{bone}.{side}"].rotation_quaternion'
                group = [curves.find(path, index=i) for i in range(4)]
                if None in group:
                    continue
                for points in zip(*(curve.keyframe_points for curve in group), strict=True):
                    rotation = Quaternion(tuple(p.co.y for p in points)).normalized()
                    rotation = Quaternion().slerp(rotation, amount)
                    for point, value in zip(points, rotation):
                        point.co.y = value
                for curve in group:
                    curve.update()


def equipment(rig, accessories):
    obj = {}
    holds = {}
    mat = material("Dark leather and oak", OAK)
    steel = material("Forged steel", (.22,.23,.22))
    cloth = material("Flax and wicker", (.32,.216,.105))
    grip = rig.matrix_world @ rig.pose.bones["Wrist.R"].head
    x,y,z = grip
    if "basket" in accessories:
        obj["basket"] = [lathe("Field basket",(x,y,z-.32),
            ((0,.106,.088),(.046,.132,.107),(.16,.152,.118),(.181,.157,.122)),cloth)]
        obj["basket"].append(cord("Bent wicker handle",[(x+.148*math.cos(i*math.pi/12),y,z-.145+.168*math.sin(i*math.pi/12)) for i in range(13)],.013,mat))
    if "sack" in accessories:
        # The load rides against the torso on a simple sewn strap.
        sack = ellipsoid("Sack of goods", (.055,.162,1.14),(.205,.146,.271),cloth)
        knot = ellipsoid("Sack knot",(.055,.184,1.387),(.07,.063,.05),mat)
        strap = cord("Shoulder strap",[(-.13,.14,1.405),(-.13,-.055,1.45),(-.123,-.195,1.36),(.01,-.202,1.215),(.134,-.156,1.034),(.199,.09,1.033)],.025,mat)
        obj["loaded"] = [sack,knot,strap]
        for prop in obj["loaded"]:
            bind(prop,rig,"Chest")
    if "crook" in accessories:
        obj["crook"] = [rod("Shepherd staff",(x,y,z-.51),(x,y,z+.305),.025,mat),
            cord("Crook",[(x,y-.122+.122*math.cos(i*math.pi/12),z+.305+.12*math.sin(i*math.pi/12)) for i in range(16)],.027,mat)]
    if "bow" in accessories:
        ends = [(x,y-.06+.127*math.cos(i*math.pi/16-math.pi/2),z+.285*math.sin(i*math.pi/16-math.pi/2)) for i in range(17)]
        obj["bow"] = [cord("Hunting bow",ends,.024,mat),rod("Bowstring",ends[0],ends[-1],.005,cloth)]
        # carried home across the shoulders, both hands at its legs (limp: the last frame of
        # its death; it lies on its side in the model, legs towards -X), or a hare held by the
        # hind legs in a still right hand
        obj["game"] = [frozen(DEER, "Death", -1, .74, (1, 0, -.2), (0, -.45, -1), (0, .06, 1.60), "Roe carried",
                              legs=(-1, 0, 0))]
        hand = (-.25, -.16, 1.06)
        obj["rabbit"] = [frozen(RABBIT, "Bunny_idle", 1, .46, (0, 0, -1), (0, 1, 0),
                                Vector(hand) + Vector((0, 0, -.27)), "Hare carried")]
        holds["game"] = {"L": ((.19, -.2, 1.38), (.55, .1, 1.0)), "R": ((-.19, -.2, 1.38), (-.55, .1, 1.0))}
        holds["rabbit"] = {"R": (hand, (-.45, .35, 1.15))}
    if "axe" in accessories:
        obj["axe"] = [rod("Axe handle",(x,y,z-.18),(x,y,z+.29),.027,mat),
            ellipsoid("Axe head",(x,y-.047,z+.264),(.039,.111,.063),steel)]
        # a log balanced on the left shoulder, held by the left hand; the axe stays in the right
        obj["loaded"] = log("Log on the shoulder", (.17, -.70, 1.59), (.17, .58, 1.50), .085)
        for prop in obj["loaded"]:
            bind(prop,rig,"Chest")
        holds["loaded"] = {"L": ((.20, -.36, 1.47), (.55, .15, 1.05))}
    for group, items in obj.items():
        for prop in items:
            bind(prop,rig,"Chest" if group in ("loaded","game","rabbit") else "Wrist.R")
    ARM_HOLDS.clear()
    for group, arms in holds.items():
        ARM_HOLDS[group] = [hold(rig, "Chest", side, hand, elbow) for side, (hand, elbow) in arms.items()]
    return obj


def setup(cast, samples):
    name, title, donor, upper, lower, accessories = cast
    # Reuse the approved farmer's camera, sun, shadows and render settings.
    # Its scene import is replaced below while these camera/environment objects remain.
    scene, pivot, _ = style.setup(samples)
    for obj in list(scene.objects):
        if obj.parent == pivot or obj.name.startswith("Farmer") or obj.type=="ARMATURE":
            bpy.data.objects.remove(obj,do_unlink=True)
    for data in list(bpy.data.materials):
        if data.users == 0:
            bpy.data.materials.remove(data)
    for action in bpy.data.actions:
        action.name = "Unused farmer " + action.name
    before = set(scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(ROOT/"models"/f"{donor}.glb"))
    new = set(scene.objects)-before
    rig = next(obj for obj in new if obj.type=="ARMATURE")
    for root in new:
        if root.parent is None:
            root.parent = pivot
    pivot.location.z = 0
    rig.data.pose_position = "REST"
    for track in rig.animation_data.nla_tracks:
        track.mute=True
    for obj in new:
        if obj.type!="MESH":
            continue
        if obj.name.startswith("Sword"):
            obj.hide_render = True
        if obj.name.startswith("Worker_Head"):
            remove_faces(obj,"Worker_Yellow")
        if obj.name.startswith("King_Head"):
            remove_faces(obj,"Gold")
        for face in obj.data.polygons:
            face.use_smooth=True
    for mat in {"Brown","LightBlue","Beige","Worker_Vest","Worker_Yellow","LightBrown","Brown2",
                "DarkBrown","White","Orange","Black","Blue","Metal","Metal_Dark","Grey","Hair_White"}:
        # Use the actual slots of the imported model, even when an old donor
        # material name had to be suffixed by Blender.
        for obj in new:
            if obj.type != "MESH":
                continue
            for slot in obj.material_slots:
                if not slot.material or slot.material.name.split(".")[0] != mat:
                    continue
                color = upper
                if mat in ("LightBlue","Brown2","Orange","DarkBrown","Black","Metal_Dark"):
                    color=lower
                if obj.name.endswith("Feet"):
                    color=OAK
                if mat=="Hair_White":
                    color=(.26,.23,.17)
                if mat=="Beige":
                    color=(.32,.245,.144)
                recolor(slot.material.name,color)
    bpy.context.view_layer.update()
    if "skirt" in accessories:
        stockings = next(obj for obj in new if obj.name.startswith("Casual_Legs"))
        shorten_stockings(stockings, .51)
    torso(rig,accessories,upper,lower,donor)
    for label in ("cap","tall_hat","felt","tricorn"):
        if label in accessories:
            hat(rig,label,COAL if "cap"!=label else (.236,.189,.128),donor)

    actions = {a.name.split("|")[-1].split(".")[0]:a for a in bpy.data.actions if not a.name.startswith("Unused farmer")}
    rig.data.pose_position="POSE"
    if "skirt" in accessories:
        soften_stride(rig, actions, .61)
    pose(scene,rig,actions["Idle"],actions["Idle"].frame_range[0])
    props=equipment(rig,accessories)
    pivot.location.z=.014
    worker = name in {entry[0] for entry in CAST[11:]}
    scene.render.resolution_x = 64 if worker else 48
    scene.render.resolution_y = 84 if worker else 80
    scene.camera.data.ortho_scale = 2.34 if {"bow", "axe"} & set(accessories) else 2.19 if worker else 2.24
    scene.camera.location.z -= 0 if worker else .045
    return scene,rig,pivot,props,actions


def render(name, args):
    cast = next(entry for entry in CAST if entry[0]==name)
    scene,rig,pivot,props,actions=setup(cast,args.samples)
    plan = BODY_ACTIONS | SPECIALS.get(name,{})
    output=ROOT/("test" if args.probe else "frames")/name
    headings=(270,315) if args.probe else HEADINGS
    phase = args.phase if args.probe else None
    for action,(clip,count) in plan.items():
        if args.probe and action not in ("idle","move"):
            continue
        for group, values in props.items():
            visible = True
            if group=="loaded":
                visible="full" in action
            if group=="game":
                visible=action.endswith("_full")
            if group=="rabbit":
                visible=action.endswith("_rabbit")
            if group=="bow" and "full" in action:
                visible=False
            for obj in values:
                obj.hide_render=not visible
            for ik in ARM_HOLDS.get(group, ()):
                ik.mute=not visible
        motion=actions[clip]
        start,end=motion.frame_range
        for heading in headings:
            pivot.rotation_euler.z=math.radians(90+heading)
            for i in range(1 if args.probe else count):
                point = start+(end-start)*(phase if phase is not None and count>1 else i/count)
                pose(scene,rig,motion,point)
                path=output/action/str(heading)/f"{i:02d}@2x.png"
                path.parent.mkdir(parents=True,exist_ok=True)
                scene.render.filepath=str(path)
                bpy.ops.render.render(write_still=True)
    if not args.probe:
        pivot.rotation_euler.z=math.radians(405)
        rig.animation_data.action=actions["Walk"]
        scene.frame_start,scene.frame_end=map(int,actions["Walk"].frame_range)
        scene.frame_set(scene.frame_start)
        for group, values in props.items():
            for obj in values:
                obj.hide_render=group in ("loaded","game","rabbit")
            for ik in ARM_HOLDS.get(group, ()):
                ik.mute=True
        for obj in scene.objects:
            if obj.hide_render or obj.name == "Ground shadow":
                obj.hide_set(True)
        scene_dir=ROOT/"scenes"
        scene_dir.mkdir(exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(scene_dir/f"{name}.blend"))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names",nargs="*")
    parser.add_argument("--probe",action="store_true")
    parser.add_argument("--phase",type=float,default=.43)
    parser.add_argument("--samples",type=int,default=32)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    for name in args.names or [entry[0] for entry in CAST]:
        render(name,args)


if __name__=="__main__":
    main()
