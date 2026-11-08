"""Build an EDM-ready Su-57 scene in Blender from su57_base.obj, for ED's Blender-EDM-Exporter.

Run (Blender 4.2 / 4.5 / 5.1 with the io_scene_edm add-on enabled):
    blender --python tools/art/blender_setup_edm.py
or open Blender > Scripting > open this file > Run Script.

What it does
  * imports the OBJ (DCS frame) into Blender's DCS/3ds Max convention: X forward, Y left, Z up, metres
  * puts each moving part's origin on its hinge and keys one action per DCS draw argument
    (frame 0 = arg -1, 100 = arg 0, 200 = arg +1, linear)
  * TVC: yaw empty (args 93/94) parents the nozzle (pitch, args 91/92)
  * adds placeholder landing gear (args 0/3/5 retract), connectors (Pylon1-12, Gun_point, BANO_*, ...)
    and collision boxes named as SU57.lua's damage table and FM/config.lua's wheel shells
  * creates materials SU57_Airframe / SU57_Nozzle / SU57_Glass with the DDS textures
EDM specifics follow the add-on source: actions are named '<arg>_<part>' (the exporter reads the leading
number), Obj.Type is Object.EDMProps.SPECIAL_TYPE, materials use the add-on's custom EDM_Default/Glass shader nodes.
Requires the io_scene_edm add-on to be enabled before running.
"""
import bpy, bmesh, math, os
from mathutils import Vector, Quaternion

DEFAULT_ROOT = r"D:\projects\DCS-EFM-Project"     # edit if the repo lives elsewhere

def find_root():
    """Repo root: from this script's real path (also when run from the Text Editor), else DEFAULT_ROOT."""
    cands = []
    try: cands.append(os.path.abspath(__file__))
    except NameError: pass
    cands += [bpy.path.abspath(t.filepath) for t in bpy.data.texts if t.filepath and "blender_setup_edm" in t.name]
    for c in cands:
        r = os.path.normpath(os.path.join(os.path.dirname(c), "..", ".."))
        if os.path.exists(os.path.join(r, "SU57", "Shapes", "Source", "su57_base.obj")): return r
    if os.path.exists(os.path.join(DEFAULT_ROOT, "SU57")): return DEFAULT_ROOT
    raise FileNotFoundError("Su-57 repo not found - set DEFAULT_ROOT at the top of blender_setup_edm.py")

ROOT = find_root()
OBJ = os.path.join(ROOT, "SU57", "Shapes", "Source", "su57_base.obj")
TEX = os.path.join(ROOT, "SU57", "Liveries", "Su-57", "default")
print("blender_setup_edm v3 (custom EDM shader nodes) | Su-57 repo:", ROOT)
TODO = []

def d2b(v):                       # DCS (x fwd, y up, z right) -> Blender/Max (x fwd, y left, z up)
    return Vector((v[0], -v[2], v[1]))

# ---------------------------------------------------------------- EDM add-on API (io_scene_edm)
def edm_type(ob, special_type):
    """Obj.Type in the EDM panel = Object.EDMProps.SPECIAL_TYPE (e.g. CONNECTOR, COLLISION_SHELL)."""
    try:
        ob.EDMProps.SPECIAL_TYPE = special_type
    except AttributeError:
        TODO.append(f"Object {ob.name}: Obj.Type = {special_type} (EDM add-on not enabled?)")

EDM_NODE = {"EDM_Default_Material": "EdmDefaultShaderNodeType", "EDM_Glass_Material": "EdmGlassShaderNodeType"}

def edm_node(nt, name):
    """Add the add-on's custom EDM shader node (not a plain node group, which the exporter rejects as 'Green RW')."""
    try:
        from materials.materials import build_material_descriptions   # add-on module (on sys.path when enabled)
        node = nt.nodes.new(EDM_NODE[name])
        node.post_init(build_material_descriptions()[name])
        node.width = 400
        return node
    except Exception as exc:
        TODO.append(f"Could not create {name} node ({exc}); enable the EDM add-on and re-run.")
        return None

# ---------------------------------------------------------------- scene reset + materials
# Clear the current scene (a factory reset would kill the Text Editor that runs this script).
for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.actions, bpy.data.images, bpy.data.node_groups):
    for block in list(coll):
        if not ((coll is bpy.data.images or coll is bpy.data.node_groups) and block.users):
            coll.remove(block)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"; scene.frame_start, scene.frame_end = 0, 200
bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"   # EDM supports linear keys only

def material(name, base, nrm=None, rm=None, glass=False):
    m = bpy.data.materials.new(name)
    if hasattr(m, "use_nodes") and not m.use_nodes: m.use_nodes = True   # always on in Blender 5+
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL": nt.nodes.remove(n)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    def img(fn, colour=True):
        path = os.path.join(TEX, fn + ".dds")
        n = nt.nodes.new("ShaderNodeTexImage")
        if os.path.exists(path):
            n.image = bpy.data.images.load(path, check_existing=True)
            if not colour: n.image.colorspace_settings.name = "Non-Color"
        return n
    g = edm_node(nt, "EDM_Glass_Material" if glass else "EDM_Default_Material")
    if g:
        if g.outputs: nt.links.new(g.outputs[0], out.inputs["Surface"])
        for fn, sock, col in ((base, "Base Color", True), (rm, "RoughMet (Non-Color)", False), (nrm, "Normal (Non-Color)", False)):
            if fn and sock in g.inputs: nt.links.new(img(fn, col).outputs["Color"], g.inputs[sock])
    else:   # preview-only fallback
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
        if base: nt.links.new(img(base).outputs["Color"], bsdf.inputs["Base Color"])
    return m

MATS = {
    "SU57_Airframe": material("SU57_Airframe", "su57_airframe_diff", "su57_airframe_nrm", "su57_airframe_RoughMet"),
    "SU57_Nozzle":   material("SU57_Nozzle", "su57_nozzle_diff", "su57_nozzle_nrm", "su57_nozzle_RoughMet"),
    "SU57_Glass":    material("SU57_Glass", None, glass=True),
}
TODO.append("Glass: set tint/opacity on the EDM_Glass_Material node of SU57_Glass if you want it darker than default.")

# ---------------------------------------------------------------- OBJ import (own parser keeps pivot/arg comments)
parts, V, VT = [], [], []
for line in open(OBJ):
    t = line.split()
    if not t: continue
    if t[0] == "o": parts.append(dict(name=t[1], f=[], arg=None, pivot=None, axis=None, mat="SU57_Airframe"))
    elif line.startswith("# arg"): parts[-1]["arg"] = int(t[2])
    elif line.startswith("# pivot"):
        parts[-1]["pivot"] = [float(x) for x in t[2:5]]
        if "axis" in t: parts[-1]["axis"] = [float(x) for x in t[6:9]]
    elif t[0] == "usemtl": parts[-1]["mat"] = t[1]
    elif t[0] == "v": V.append([float(x) for x in t[1:4]])
    elif t[0] == "vt": VT.append((float(t[1]), float(t[2])))
    elif t[0] == "f": parts[-1]["f"].append([tuple(int(a) - 1 for a in c.split("/")) for c in t[1:]])

root = bpy.data.objects.new("Su-57", None); scene.collection.objects.link(root)

def make_mesh(p):
    used = sorted({vi for f in p["f"] for vi, _ in f}); remap = {v: i for i, v in enumerate(used)}
    origin = d2b(p["pivot"]) if p["pivot"] else Vector()
    me = bpy.data.meshes.new(p["name"])
    me.from_pydata([d2b(V[i]) - origin for i in used], [], [[remap[vi] for vi, _ in f] for f in p["f"]])
    uv = me.uv_layers.new(name="UVMap")
    for poly, f in zip(me.polygons, p["f"]):
        for li, (_, ti) in zip(poly.loop_indices, f): uv.data[li].uv = VT[ti]
    me.materials.append(MATS[p["mat"]]); me.update()
    for poly in me.polygons: poly.use_smooth = True
    ob = bpy.data.objects.new(p["name"], me); ob.location = origin; ob.parent = root
    scene.collection.objects.link(ob)
    return ob

# ---------------------------------------------------------------- argument animation
def key_arg(ob, arg, axis_b, angle_at, frames=(0, 100, 200), desc=""):
    """Rotate ob about axis_b (Blender frame) by angle_at(arg_value) at frames mapped to -1/0/+1."""
    ob.rotation_mode = "QUATERNION"
    ob.animation_data_create()
    act = bpy.data.actions.new(f"{arg}_{ob.name}"); ob.animation_data.action = act   # exporter reads the arg from the leading number
    for fr in frames:
        a = (fr - 100) / 100.0
        ob.rotation_quaternion = Quaternion(axis_b, angle_at(a)); ob.keyframe_insert("rotation_quaternion", frame=fr)
    ob.rotation_quaternion = Quaternion(axis_b, angle_at(0.0))
    return act

def signed(ob_pts_dcs, pivot, axis, want_dir):
    """+1 if a positive rotation about `axis` moves the reference point toward want_dir (all DCS frame)."""
    p = Vector(ob_pts_dcs) - Vector(pivot); r = Vector(axis).normalized().cross(p)
    return 1.0 if r.dot(Vector(want_dir)) > 0 else -1.0

def ref_point(p, which):
    pts = [V[vi] for f in p["f"] for vi, _ in f]
    key = {"aft": lambda q: -q[0], "fwd": lambda q: q[0]}[which]
    best = sorted(pts, key=key)[: max(1, len(pts) // 20)]
    return [sum(c[i] for c in best) / len(best) for i in range(3)]

# Arg -> (deflection at arg=1 in degrees, reference point, wanted motion of that point for +arg, range)
SURF = {
    "Stab":     (20, "aft", (0, 1, 0), "sym"),    # +arg = trailing edge up (nose up)
    "Flaperon": (30, "aft", (0, -1, 0), "sym"),   # +arg = trailing edge down
    "Fin":      (25, "aft", (0, 0, 1), "sym"),    # +arg = trailing edge right
    "LEVCON":   (30, "fwd", (0, -1, 0), "pos"),   # 0..1 = leading edge down
    "Canopy":   (32, "fwd", (0, 1, 0), "pos"),    # 0..1 = open (rear-hinged)
}

objs = {}
for p in parts:
    ob = objs[p["name"]] = make_mesh(p)
    kind = next((k for k in SURF if p["name"].startswith(k)), None)
    if kind and p["arg"] is not None:
        maxdeg, which, want, rng = SURF[kind]
        s = signed(ref_point(p, which), p["pivot"], p["axis"], want)
        ax = d2b(p["axis"]).normalized()
        if rng == "sym":
            key_arg(ob, p["arg"], ax, lambda a, s=s, m=maxdeg: s * math.radians(m) * a, desc=kind)
        else:   # 0..1 arguments: keys at 100 (0) and 200 (1)
            key_arg(ob, p["arg"], ax, lambda a, s=s, m=maxdeg: s * math.radians(m) * max(a, 0), (100, 200), kind)

# TVC: yaw empty (91/92 pitch on the nozzle mesh, 93/94 yaw on the parent empty). +pitch = exit moves down,
# +yaw = exit moves left (thrust to the right), +/-15 deg.
for side, (ap, ay) in (("L", (91, 93)), ("R", (92, 94))):
    noz = objs[f"Nozzle_{side}"]; piv = noz.location.copy()
    yaw = bpy.data.objects.new(f"TVC_Yaw_{side}", None); yaw.location = piv; yaw.parent = root
    scene.collection.objects.link(yaw); noz.parent = yaw; noz.location = Vector()
    exit_dcs = [piv.x - 1.3, piv.z, -piv.y]                    # Blender->DCS for the reference point
    piv_dcs = [piv.x, piv.z, -piv.y]
    sp = signed(exit_dcs, piv_dcs, (0, 0, 1), (0, -1, 0)); sy = signed(exit_dcs, piv_dcs, (0, 1, 0), (0, 0, -1))
    key_arg(noz, ap, d2b((0, 0, 1)), lambda a, s=sp: s * math.radians(15) * a, desc="TVC pitch")
    key_arg(yaw, ay, d2b((0, 1, 0)), lambda a, s=sy: s * math.radians(15) * a, desc="TVC yaw")

def prim(name, kind, size, loc, rot=None, parent=None, mat=None):
    """Context-free primitive: kind 'cube' (size = x,y,z) or 'cyl' (size = radius, depth), Blender frame."""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")                       # the exporter needs a UV map on every textured mesh
    if kind == "cube":
        bmesh.ops.create_cube(bm, size=1.0, calc_uvs=True)
        bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    else:
        bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=size[0], radius2=size[0], depth=size[1], calc_uvs=True)
    bm.to_mesh(me); bm.free()
    if mat: me.materials.append(mat)
    ob = bpy.data.objects.new(name, me); ob.location = loc
    if rot: ob.rotation_euler = rot
    ob.parent = parent; scene.collection.objects.link(ob)
    return ob

# ---------------------------------------------------------------- placeholder landing gear (args 0 / 3 / 5)
def gear(name, arg, pos_dcs, length, wheel_r, fold_dir):
    piv = bpy.data.objects.new(f"Gear_{name}", None); piv.location = d2b(pos_dcs); piv.parent = root
    scene.collection.objects.link(piv)
    prim(f"Gear_{name}_Strut", "cyl", (0.06, length), (0, 0, -length / 2), parent=piv, mat=MATS["SU57_Nozzle"])
    prim(f"Gear_{name}_Wheel", "cyl", (wheel_r, wheel_r * 0.6), (0, 0, -length), (math.pi / 2, 0, 0), piv, MATS["SU57_Nozzle"])
    # DCS gear arg: 1 = down & locked, 0 = retracted. Fold 90 deg about the lateral axis.
    key_arg(piv, arg, Vector((0, 1, 0)), lambda a: fold_dir * math.radians(90) * (1 - max(a, 0)), (100, 200), "gear")
gear("Nose", 0, (6.20, -1.05, 0.0), 0.40, 0.33, -1)
gear("Left", 5, (-1.10, -0.90, -2.05), 0.45, 0.515, 1)
gear("Right", 3, (-1.10, -0.90, 2.05), 0.45, 0.515, 1)
TODO.append("Landing gear and bay doors are placeholders: model real struts/doors (args 0-6, 26, 27, 101-103).")

# ---------------------------------------------------------------- connectors
CONN = {f"Pylon{n}": xyz for n, xyz in enumerate([
    (-2.40, -0.10, -5.60), (-1.50, -0.25, -4.20), (-0.80, -0.35, -3.10), (2.30, -0.25, -1.90),
    (1.10, -0.85, -0.45), (1.10, -0.85, 0.45), (-3.00, -0.85, -0.45), (-3.00, -0.85, 0.45),
    (2.30, -0.25, 1.90), (-0.80, -0.35, 3.10), (-1.50, -0.25, 4.20), (-2.40, -0.10, 5.60)], 1)}
CONN.update({
    "Gun_point": (4.10, 0.25, 1.30),          # GSh-30-1 under the right LEVCON root
    "BANO_L": (-5.95, 0.00, -7.05), "BANO_R": (-5.95, 0.00, 7.05), "BANO_T": (-9.95, 2.70, -2.70),
    "BANO_1": (-1.00, 0.70, 0.00), "MAIN_SPOT_PTR": (6.10, -1.20, 0.0),
    "PNT_HUD_CENTER": (6.35, 1.05, 0.0), "PNT_MFI_L_CENTER": (6.05, 0.75, -0.22), "PNT_MFI_R_CENTER": (6.05, 0.75, 0.22),
})
for name, xyz in CONN.items():
    e = bpy.data.objects.new(name, None); e.empty_display_type = "ARROWS"; e.empty_display_size = 0.3
    e.location = d2b(xyz); e.parent = root; scene.collection.objects.link(e)
    edm_type(e, "CONNECTOR")
TODO.append("Cockpit: PNT_HUD_*/PNT_MFI_* belong in the separate cockpit .edm, with PNT_100..PNT_161 on the switches.")

# ---------------------------------------------------------------- collision shells (damage zones + wheels)
SHELLS = {   # name: (centre DCS, size x/y/z)
    "NOSE_CENTER": ((8.3, 0.0, 0.0), (3.4, 1.0, 1.4)), "COCKPIT": ((5.6, 0.6, 0.0), (3.0, 0.9, 1.6)),
    "ENGINE_L": ((-3.5, -0.2, -1.4), (9.0, 1.3, 1.4)), "ENGINE_R": ((-3.5, -0.2, 1.4), (9.0, 1.3, 1.4)),
    "WING_L_IN": ((-2.6, 0.0, -3.4), (6.5, 0.3, 2.2)), "WING_R_IN": ((-2.6, 0.0, 3.4), (6.5, 0.3, 2.2)),
    "WING_L_OUT": ((-5.0, 0.0, -5.9), (3.0, 0.2, 2.3)), "WING_R_OUT": ((-5.0, 0.0, 5.9), (3.0, 0.2, 2.3)),
    "FIN_L_TOP": ((-8.3, 1.6, -2.1), (2.8, 2.2, 0.3)), "FIN_R_TOP": ((-8.3, 1.6, 2.1), (2.8, 2.2, 0.3)),
    "ELEVATOR_L_IN": ((-8.8, -0.05, -3.1), (2.6, 0.2, 2.3)), "ELEVATOR_R_IN": ((-8.8, -0.05, 3.1), (2.6, 0.2, 2.3)),
    "WHEEL_F": ((6.20, -1.45, 0.0), (0.66, 0.66, 0.2)), "WHEEL_L": ((-1.10, -1.35, -2.05), (1.03, 1.03, 0.35)),
    "WHEEL_R": ((-1.10, -1.35, 2.05), (1.03, 1.03, 0.35)),
}
for name, (c, s) in SHELLS.items():
    b = prim(name, "cube", (s[0], s[2], s[1]), d2b(c), parent=root)
    b.display_type = "WIRE"; b.hide_render = True
    edm_type(b, "COLLISION_SHELL")

# Safety net: let the add-on convert any legacy group nodes, then report what each material uses.
try:
    bpy.ops.edm.import_matrials()          # = EDM panel "Update EDM Materials"
except Exception as exc:
    print("Update EDM Materials failed:", exc)
for m in MATS.values():
    kinds = [n.bl_idname for n in m.node_tree.nodes if n.type != "OUTPUT_MATERIAL" and n.bl_idname != "ShaderNodeTexImage"]
    print(f"  material {m.name}: {kinds}")
    if "ShaderNodeGroup" in kinds: TODO.append(f"{m.name} still has a legacy group node - send me this console output.")

out = os.path.join(ROOT, "SU57", "Shapes", "Source", "su57_edm_setup.blend")
bpy.ops.wm.save_as_mainfile(filepath=out)
print("\n=== Su-57 EDM scene saved:", out)
print("Export: File > Export > EDM  ->  SU57/Shapes/Su-57.edm")
print("Remaining manual steps (%d):" % len(TODO))
for t in dict.fromkeys(TODO): print("  -", t)
