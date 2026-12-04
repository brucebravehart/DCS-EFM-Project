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

def glass_dirt_texture(d, name="su57_glass_dirt", rgb=(0.72, 0.70, 0.62), alpha=0.03):
    """Nearly transparent dirt layer for EDM glass, as an RGBA PNG. The glass exporter writes the dirt
    layer's transparency ONLY from the alpha channel of a linked dirt texture (ED's Learning_Demo/Glass.blend
    does this); a plain 'Diffuse Color (Dirt)' colour is exported as an opaque ColorBaseBlock and the
    'Diffuse Alpha*' value is ignored, which is what made the canopy solid grey in DCS."""
    os.makedirs(d, exist_ok=True)
    img = bpy.data.images.get(name) or bpy.data.images.new(name, 16, 16, alpha=True)
    img.alpha_mode = "STRAIGHT"; img.pixels[:] = [*rgb, alpha] * 256
    img.filepath_raw = os.path.join(d, name + ".png"); img.file_format = "PNG"; img.save()
    return img

def setup_glass(m, dirt_dir=None):
    """Canopy glass. The node defaults (50% grey colour filter, 'Instrumental' glass type meant for gauge
    glass) made the canopy look dark in DCS. Glass Colour is the filter the scene is seen through, so keep
    it near white with a light gold tint. The dirt layer comes from a linked RGBA texture whose alpha
    (3%) is what makes the glass see-through: see glass_dirt_texture()."""
    g = next((n for n in m.node_tree.nodes if n.bl_idname == "EdmGlassShaderNodeType"), None)
    if g is None:
        TODO.append("Glass: EDM glass node missing, canopy will not be transparent."); return
    def put(sock, val):
        if sock in g.inputs: g.inputs[sock].default_value = val
        else: TODO.append(f"Glass: input '{sock}' not found on the glass node")
    put("Glass Color (Color Filter)", (0.95, 0.92, 0.80, 1.0))
    put("Opacity Value", 1.0)
    nt = m.node_tree
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = glass_dirt_texture(dirt_dir or os.path.join(ROOT, "SU57", "Textures"))
    for out_sock, in_sock in (("Color", "Diffuse Color (Dirt)"), ("Alpha", "Diffuse Alpha*")):
        if in_sock in g.inputs: nt.links.new(t.outputs[out_sock], g.inputs[in_sock])
        else: TODO.append(f"Glass: input '{in_sock}' not found on the glass node")
    # drop-downs are enum properties on the node itself (names abbreviated by the add-on): set by enum item
    for want in ("GLASS_COCKPIT", "ALPHA_BLENDING", "SHADOW_CASTER_NO"):   # clear glass must not shade the cockpit
        for prop in g.bl_rna.properties:
            if prop.type == "ENUM" and want in [i.identifier for i in prop.enum_items]:
                setattr(g, prop.identifier, want)
    try:                                   # report what the exporter will read
        from materials.material_glass import GlassMaterial
        gm = GlassMaterial(m, g)
        print("=== glass:", {k: getattr(v, "value", None) for k, v in gm.values.__dict__.items()},
              "filter", tuple(gm.textures.glass_filter.default_color), "dirt", tuple(gm.textures.albedo.default_color))
    except Exception as exc:
        print("=== glass check failed:", exc)
setup_glass(MATS["SU57_Glass"])
def solid(name, rgb):
    """Material with a 16x16 solid-colour PNG in SU57/Textures (the exporter writes base colour only as a texture)."""
    d = os.path.join(ROOT, "SU57", "Textures"); os.makedirs(d, exist_ok=True)
    img = bpy.data.images.new(name, 16, 16, alpha=False); img.pixels[:] = [*rgb, 1.0] * 256
    img.filepath_raw = os.path.join(d, name + ".png"); img.file_format = "PNG"; img.save()
    m = material(name, None)
    nt = m.node_tree; g = next(n for n in nt.nodes if n.bl_idname == "EdmDefaultShaderNodeType")
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = img; nt.links.new(t.outputs["Color"], g.inputs["Base Color"])
    return m
MATS["SU57_Tire"] = solid("su57_tire", (0.05, 0.05, 0.05))
MATS["SU57_Strut"] = solid("su57_strut", (0.62, 0.64, 0.66))
MATS["SU57_Hub"] = solid("su57_hub", (0.35, 0.37, 0.40))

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

# Scene layers the exporter reads: root layer "Export" (model, connectors, boxes) with a child layer "Collision".
EXPORT = bpy.data.collections.new("Export"); scene.collection.children.link(EXPORT)
COLL = bpy.data.collections.new("Collision"); EXPORT.children.link(COLL)
root = bpy.data.objects.new("Su-57", None); EXPORT.objects.link(root)

def make_mesh(p):
    used = sorted({vi for f in p["f"] for vi, _ in f}); remap = {v: i for i, v in enumerate(used)}
    origin = d2b(p["pivot"]) if p["pivot"] else Vector()
    me = bpy.data.meshes.new(p["name"])
    me.from_pydata([d2b(V[i]) - origin for i in used], [], [[remap[vi] for vi, _ in f] for f in p["f"]])
    uv = me.uv_layers.new(name="UVMap")
    for poly, f in zip(me.polygons, p["f"]):
        for li, (_, ti) in zip(poly.loop_indices, f): uv.data[li].uv = VT[ti]
    me.materials.append(MATS[p["mat"]]); me.update()
    orient_outward(me, p["name"])
    for poly in me.polygons: poly.use_smooth = True
    ob = bpy.data.objects.new(p["name"], me); ob.location = origin; ob.parent = root
    EXPORT.objects.link(ob)
    if p["mat"] == "SU57_Glass" or p["name"].startswith(("Intake", "Cockpit_Well")):
        ob.EDMProps.TWO_SIDED = True
    return ob

def orient_outward(me, name):
    """DCS culls back faces, so every face must point outwards. The OBJ generator's winding is not
    consistent (most surfaces came out inward), so weld coincident vertices (closes the wing LE/TE seams
    and the nose point) and let Blender orient each connected surface outwards. Flat intake faces have
    no inside/outside: they must face forward (+X)."""
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if name.startswith("Intake"):
        flip = [f for f in bm.faces if f.normal.x < 0]
        if flip: bmesh.ops.reverse_faces(bm, faces=flip)
    if name.startswith("Cockpit_Well"):                     # open box seen from inside: face the centre
        c = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
        flip = [f for f in bm.faces if f.normal.dot(f.calc_center_median() - c) > 0]
        if flip: bmesh.ops.reverse_faces(bm, faces=flip)
    bm.to_mesh(me); bm.free(); me.update()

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
    EXPORT.objects.link(yaw); noz.parent = yaw; noz.location = Vector()
    exit_dcs = [piv.x - 1.3, piv.z, -piv.y]                    # Blender->DCS for the reference point
    piv_dcs = [piv.x, piv.z, -piv.y]
    sp = signed(exit_dcs, piv_dcs, (0, 0, 1), (0, -1, 0)); sy = signed(exit_dcs, piv_dcs, (0, 1, 0), (0, 0, -1))
    key_arg(noz, ap, d2b((0, 0, 1)), lambda a, s=sp: s * math.radians(15) * a, desc="TVC pitch")
    key_arg(yaw, ay, d2b((0, 1, 0)), lambda a, s=sy: s * math.radians(15) * a, desc="TVC yaw")

def prim(name, kind, size, loc, rot=None, parent=None, mat=None, coll=None):
    """Context-free primitive: kind 'cube' (size = x,y,z) or 'cyl' (size = radius, depth), Blender frame."""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")                       # the exporter needs a UV map on every textured mesh
    if kind == "cube":
        bmesh.ops.create_cube(bm, size=1.0, calc_uvs=True)
        bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    else:
        bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=size[0], radius2=size[0], depth=size[1], calc_uvs=True)
    bm.to_mesh(me); bm.free()
    if mat: me.materials.append(mat)
    ob = bpy.data.objects.new(name, me); ob.location = loc
    if rot: ob.rotation_euler = rot
    ob.parent = parent; (coll or EXPORT).objects.link(ob)
    return ob

# ---------------------------------------------------------------- placeholder landing gear (args 0 / 3 / 5)
def gear(name, arg, pivot_dcs, wheel_dcs, wheel_r, wheel_w, steer_arg=None):
    """Strut from a hinge inside the hull down to the wheel; retracts forward 90 deg (DCS gear arg:
    1 = down & locked, 0 = up) so the folded wheel ends up inside the nacelle / nose."""
    piv = bpy.data.objects.new(f"Gear_{name}", None); piv.location = d2b(pivot_dcs); piv.parent = root
    EXPORT.objects.link(piv)
    L = pivot_dcs[1] - wheel_dcs[1]; dz = wheel_dcs[2] - pivot_dcs[2]
    prim(f"Gear_{name}_Strut", "cyl", (0.07, L - wheel_r * 0.4), (0, -dz, -(L - wheel_r * 0.4) / 2), parent=piv, mat=MATS["SU57_Strut"])
    prim(f"Gear_{name}_Oleo", "cyl", (0.045, 0.45), (0, -dz, -L + wheel_r * 0.4 + 0.1), parent=piv, mat=MATS["SU57_Hub"])
    hub = piv
    if steer_arg is not None:   # steering fork about the strut axis, +arg = wheel front to the right
        hub = bpy.data.objects.new(f"Gear_{name}_Steer", None); hub.parent = piv; hub.location = (0, -dz, -L)
        EXPORT.objects.link(hub)
        key_arg(hub, steer_arg, Vector((0, 0, 1)), lambda a: -math.radians(60) * a, desc="steer")
        off = Vector((0, 0, 0))
    else:
        off = Vector((0, -dz, -L))
    prim(f"Gear_{name}_Tire", "cyl", (wheel_r, wheel_w), off, (math.pi / 2, 0, 0), hub, MATS["SU57_Tire"])
    prim(f"Gear_{name}_Hub", "cyl", (wheel_r * 0.55, wheel_w * 1.05), off, (math.pi / 2, 0, 0), hub, MATS["SU57_Hub"])
    key_arg(piv, arg, Vector((0, 1, 0)), lambda a: -math.radians(90) * (1 - max(a, 0)), (100, 200), "gear")
GROUND_Y = -2.10   # DCS model y of the ground with the gear on the FM's static compression
gear("Nose",  0, (5.60, -0.10, 0.0),   (5.60, GROUND_Y + 0.33, 0.0),   0.33, 0.20, steer_arg=2)
gear("Left",  5, (-1.20, -0.45, -1.65), (-1.20, GROUND_Y + 0.45, -1.65), 0.45, 0.27)
gear("Right", 3, (-1.20, -0.45, 1.65),  (-1.20, GROUND_Y + 0.45, 1.65),  0.45, 0.27)
TODO.append("Gear folds into the hull without bay doors yet (doors: args 26/27 bays, gear doors to add).")

# ---------------------------------------------------------------- connectors
CONN = {f"Pylon{n}": xyz for n, xyz in enumerate([
    (-3.20, -0.15, -5.60), (-2.00, -0.20, -4.20), (-1.00, -0.25, -3.10), (0.80, -0.20, -2.30),
    (1.10, -0.62, -0.45), (1.10, -0.62, 0.45), (-3.00, -0.62, -0.45), (-3.00, -0.62, 0.45),
    (0.80, -0.20, 2.30), (-1.00, -0.25, 3.10), (-2.00, -0.20, 4.20), (-3.20, -0.15, 5.60)], 1)}
CONN.update({
    "Gun_point": (3.90, 0.10, 0.96),          # GSh-30-1 at the right LEVCON root
    "BANO_L": (-4.90, -0.05, -7.16), "BANO_R": (-4.90, -0.05, 7.16), "BANO_T": (-10.08, 0.06, 0.00),
    "BANO_1": (-1.00, 0.52, 0.00), "MAIN_SPOT_PTR": (6.10, -1.20, 0.0),
    "PNT_HUD_CENTER": (6.35, 1.05, 0.0), "PNT_MFI_L_CENTER": (6.05, 0.75, -0.22), "PNT_MFI_R_CENTER": (6.05, 0.75, 0.22),
})
for name, xyz in CONN.items():
    e = bpy.data.objects.new(name, None); e.empty_display_type = "ARROWS"; e.empty_display_size = 0.3
    e.location = d2b(xyz); e.parent = root; EXPORT.objects.link(e)
    edm_type(e, "CONNECTOR")
TODO.append("Cockpit: PNT_HUD_*/PNT_MFI_* belong in the separate cockpit .edm, with PNT_100..PNT_161 on the switches.")

# ---------------------------------------------------------------- collision shells (damage zones + wheels)
# Names are DCS damage cells (Scripts/Aircrafts/_Common/Damage.lua); SU57.lua's Damage table uses exactly
# these cells (index in the comment). Keep both lists in sync, or DCS reports "Corrupt damage model".
SHELLS = {   # name: (centre DCS, size x/y/z)
    "NOSE_CENTER":         (( 8.40,  0.00,  0.00), (3.2, 0.9, 1.2)),   # 0
    "NOSE_BOTTOM":         (( 6.80, -0.55,  0.00), (2.0, 0.4, 1.4)),   # 59
    "COCKPIT":             (( 5.60,  0.65,  0.00), (3.0, 0.8, 1.2)),   # 3
    "FUSELAGE_LEFT_SIDE":  (( 2.00,  0.00, -1.10), (5.0, 1.0, 1.0)),   # 9
    "FUSELAGE_RIGHT_SIDE": (( 2.00,  0.00,  1.10), (5.0, 1.0, 1.0)),   # 10
    "FUSELAGE_BOTTOM":     (( 0.00, -0.60,  0.00), (6.0, 0.4, 1.2)),   # 82
    "ENGINE_L":            ((-1.00, -0.20, -1.45), (4.0, 1.2, 1.3)),   # 11
    "ENGINE_R":            ((-1.00, -0.20,  1.45), (4.0, 1.2, 1.3)),   # 12
    "ENGINE_L_OUT":        ((-5.70, -0.15, -1.55), (5.4, 1.2, 1.2)),   # 17
    "ENGINE_R_OUT":        ((-5.70, -0.15,  1.55), (5.4, 1.2, 1.2)),   # 18
    "WING_L_IN":           ((-1.80,  0.05, -3.40), (6.0, 0.3, 2.2)),   # 35
    "WING_R_IN":           ((-1.80,  0.05,  3.40), (6.0, 0.3, 2.2)),   # 36
    "WING_L_OUT":          ((-4.00,  0.10, -5.80), (3.0, 0.2, 2.5)),   # 23
    "WING_R_OUT":          ((-4.00,  0.10,  5.80), (3.0, 0.2, 2.5)),   # 24
    "FLAP_L_IN":           ((-5.10,  0.00, -3.60), (0.8, 0.2, 2.6)),   # 37
    "FLAP_R_IN":           ((-5.10,  0.00,  3.60), (0.8, 0.2, 2.6)),   # 38
    "FIN_L_TOP":           ((-6.40,  1.35, -2.95), (2.8, 2.0, 0.8)),   # 39
    "FIN_R_TOP":           ((-6.40,  1.35,  2.95), (2.8, 2.0, 0.8)),   # 40
    "ELEVATOR_L_IN":       ((-7.60, -0.05, -3.80), (3.0, 0.2, 2.6)),   # 51
    "ELEVATOR_R_IN":       ((-7.60, -0.05,  3.80), (3.0, 0.2, 2.6)),   # 52
    "TAIL":                ((-8.30,  0.10,  0.00), (2.6, 0.6, 1.4)),   # 55
    "WHEEL_F":             (( 5.60, GROUND_Y + 0.33,  0.00), (0.66, 0.66, 0.20)),   # 83
    "WHEEL_L":             ((-1.20, GROUND_Y + 0.45, -1.65), (0.90, 0.90, 0.30)),   # 84
    "WHEEL_R":             ((-1.20, GROUND_Y + 0.45,  1.65), (0.90, 0.90, 0.30)),   # 85
}
for name, (c, s) in SHELLS.items():
    b = prim(name, "cube", (s[0], s[2], s[1]), d2b(c), coll=COLL)   # no parent across layers (exporter 'Walker' error)
    b.display_type = "WIRE"; b.hide_render = True
    edm_type(b, "COLLISION_SHELL")

# Bounding box (covers the model incl. animation) and user box (just the model), Empty cubes in the root layer.
for nm, kind, half in (("Bounding_Box", "BOUNDING_BOX", (10.6, 7.4, 3.0)), ("User_Box", "USER_BOX", (10.1, 7.1, 2.4))):
    bx = bpy.data.objects.new(nm, None); bx.empty_display_type = "CUBE"; bx.scale = half
    bx.location = (0.0, 0.0, 0.2); EXPORT.objects.link(bx); edm_type(bx, kind)

# ---------------------------------------------------------------- external lights (fake lights)
# Each light is a vertices-only mesh of type FAKE_LIGHT (every vertex is a light point) with an EDM fake-omni
# material and a brightness action on its draw argument: arg 0 = off, 1 = on. The args are the ones the
# cockpit lights device (Cockpit/Scripts/Systems/lights.lua) and SU57.lua's lights_data drive.
from materials.materials import build_material_descriptions
_FAKE = build_material_descriptions()["EDM_Fake_Omni_Material"]

def glow_material(name, rgb, luminance):
    """Fake-omni material with a generated radial glow texture (PNG in SU57/Textures)."""
    d = os.path.join(ROOT, "SU57", "Textures"); os.makedirs(d, exist_ok=True)
    n = 64; img = bpy.data.images.new(name, n, n, alpha=True); px = []
    for j in range(n):
        for i in range(n):
            r = math.hypot((i + 0.5) / n - 0.5, (j + 0.5) / n - 0.5) * 2
            a = max(0.0, 1 - r) ** 2
            core = max(0.0, 1 - r * 3)
            px += [min(1, rgb[0] + core), min(1, rgb[1] + core), min(1, rgb[2] + core), a]
    img.pixels[:] = px; img.filepath_raw = os.path.join(d, name + ".png"); img.file_format = "PNG"; img.save()
    m = bpy.data.materials.new(name); nt = m.node_tree
    for nd in list(nt.nodes):
        if nd.type != "OUTPUT_MATERIAL": nt.nodes.remove(nd)
    g = nt.nodes.new("EdmFakeOmniShaderNodeType"); g.post_init(_FAKE); g.inputs["Luminance"].default_value = luminance
    nt.links.new(g.outputs[0], next(nd for nd in nt.nodes if nd.type == "OUTPUT_MATERIAL").inputs[0])
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = img; nt.links.new(t.outputs["Color"], g.inputs["Emissive"])
    return m

GLOW = {
    "red":    glow_material("su57_light_red",   (1.0, 0.08, 0.05), 40.0),
    "green":  glow_material("su57_light_green", (0.10, 1.0, 0.25), 40.0),
    "white":  glow_material("su57_light_white", (1.0, 1.0, 0.95), 40.0),
    "strobe": glow_material("su57_light_strobe", (1.0, 0.15, 0.10), 120.0),
    "form":   glow_material("su57_light_form",  (0.55, 1.0, 0.35), 15.0),
    "land":   glow_material("su57_light_land",  (1.0, 0.97, 0.85), 200.0),
}

def fake_light(name, arg, points_dcs, colour, size, parent=None, pivot_dcs=None):
    """points in the DCS frame; with a parent, relative to pivot_dcs (the parent's hinge, unrotated)."""
    base = Vector(pivot_dcs) if pivot_dcs else Vector()
    me = bpy.data.meshes.new(name)
    me.from_pydata([d2b(Vector(p) - base) for p in points_dcs], [], []); me.materials.append(GLOW[colour])
    ob = bpy.data.objects.new(name, me); EXPORT.objects.link(ob); ob.parent = parent or root
    edm_type(ob, "FAKE_LIGHT"); ob.EDMProps.SIZE = size
    ob.animation_data_create(); ob.animation_data.action = bpy.data.actions.new(f"{arg}_{name}")
    for fr, v in ((100, 0.0), (200, 1.0)):
        ob.EDMProps.ANIMATED_BRIGHTNESS = v; ob.keyframe_insert("EDMProps.ANIMATED_BRIGHTNESS", frame=fr)
    ob.EDMProps.ANIMATED_BRIGHTNESS = 0.0
    return ob

fake_light("Light_Nav_L",    190, [(-4.90, -0.05, -7.17)], "red",    0.35)
fake_light("Light_Nav_R",    191, [(-4.90, -0.05,  7.17)], "green",  0.35)
fake_light("Light_Tail",     192, [(-10.12, 0.06,  0.00)], "white",  0.30)
fake_light("Light_Strobe_T", 193, [(-1.50,  0.52,  0.00)], "strobe", 0.60)
fake_light("Light_Strobe_B", 194, [(-1.50, -0.68,  0.00)], "strobe", 0.60)
fake_light("Light_Formation", 195, [(6.30, -0.05, -0.86), (6.30, -0.05, 0.86), (-5.30, -0.05, -7.16), (-5.30, -0.05, 7.16),
                                    (-6.80, 1.34, -2.97), (-6.80, 1.34, 2.97)], "form", 0.25)
_nose = bpy.data.objects["Gear_Nose"]; _np = (5.60, -0.10, 0.0)      # lights ride on the nose gear strut
fake_light("Light_Taxi",    200, [(5.78, -1.25, -0.06)], "land", 0.50, _nose, _np)
fake_light("Light_Landing", 208, [(5.78, -1.25,  0.06)], "land", 0.90, _nose, _np)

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

# Headless export: blender --background --python tools/art/blender_setup_edm.py -- SU57/Shapes/Su-57.edm
import sys
_argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if _argv:
    edm = os.path.abspath(_argv[0])
    scene.edm_export_path = edm
    print("=== EDM export:", edm, bpy.ops.edm.export(filepath=edm))
