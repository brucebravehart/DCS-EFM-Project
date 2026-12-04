"""Build the Su-57 exterior scene in Blender from su57_base.obj and (optionally) export Su-57.edm.

    blender --background --python tools/exterior/build_exterior.py -- SU57/Shapes/Su-57.edm
    (or open in Blender > Scripting and press Run Script; then File > Export > EDM)

Needs Blender 4.2+ with ED's io_scene_edm add-on enabled. Inputs: SU57/Shapes/Source/su57_base.obj (from
make_mesh.py) and the livery textures (from make_textures.py). Writes SU57/Shapes/Source/su57_edm_setup.blend.

What it builds
  * the airframe parts from the OBJ, each with its origin on its hinge (the OBJ's '# pivot' comments)
  * one action per moving part on its DCS draw argument (the OBJ's '# arg' comments, table SURF below)
  * thrust vectoring: a yaw empty (args 93/94) carries the nozzle, which pitches (args 91/92)
  * placeholder landing gear (args 0/3/5 retract, 2 nose-wheel steering)
  * connectors (Pylon1-12, Gun_point, BANO_*, ...), collision shells named after SU57.lua's damage table and
    FM/config.lua's wheels, bounding / user box
  * external lights as EDM fake lights on the args the lights device drives

The draw argument numbers used here are listed in the README ("Draw arguments").
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector, Quaternion


def _tools_dir():
    """tools/ (for `common`): from this file, or from the Text Editor when run inside Blender's UI."""
    cands = []
    try:
        cands.append(os.path.abspath(__file__))
    except NameError:
        pass
    cands += [bpy.path.abspath(t.filepath) for t in bpy.data.texts if t.filepath.endswith("build_exterior.py")]
    for c in cands:
        d = os.path.dirname(os.path.dirname(c))
        if os.path.exists(os.path.join(d, "common", "paths.py")):
            return d
    raise FileNotFoundError("run build_exterior.py from its place in the repository (tools/exterior/)")


sys.path.insert(0, _tools_dir())
from common import paths                                        # noqa: E402
from common.blender_edm import (TODO, d2b, b2d, prepare_scene, edm_type, new_material, link_image,  # noqa: E402
                                save_png, solid_image, setup_glass, material_descriptions, save_blend,
                                export_from_argv, print_todo)

OBJ = os.path.join(paths.SHAPES_SRC, "su57_base.obj")
BLEND = os.path.join(paths.SHAPES_SRC, "su57_edm_setup.blend")

# ================================================================ data tables
# Control surfaces: name prefix -> (deflection at arg = 1 in degrees, reference point on the part,
# direction that point moves for +arg (DCS frame), argument range)
SURF = {
    "Stab":     (20, "aft", (0, 1, 0), "sym"),    # +arg = trailing edge up (nose up)
    "Flaperon": (30, "aft", (0, -1, 0), "sym"),   # +arg = trailing edge down
    "Fin":      (25, "aft", (0, 0, 1), "sym"),    # +arg = trailing edge right
    "LEVCON":   (30, "fwd", (0, -1, 0), "pos"),   # 0..1 = leading edge down
    "Canopy":   (32, "fwd", (0, 1, 0), "pos"),    # 0..1 = open (rear-hinged)
}
TVC_DEG = 15                                      # nozzle deflection at arg = +-1
TVC_ARGS = {"L": (91, 93), "R": (92, 94)}         # side: (pitch arg, yaw arg)

GROUND_Y = -2.10   # DCS model y of the ground with the gear on the FM's static compression
# name: (retract arg, hinge DCS, wheel centre DCS, wheel radius, wheel width, steering arg)
GEAR = {
    "Nose":  (0, (5.60, -0.10, 0.0),   (5.60, GROUND_Y + 0.33, 0.0),   0.33, 0.20, 2),
    "Left":  (5, (-1.20, -0.45, -1.65), (-1.20, GROUND_Y + 0.45, -1.65), 0.45, 0.27, None),
    "Right": (3, (-1.20, -0.45, 1.65),  (-1.20, GROUND_Y + 0.45, 1.65),  0.45, 0.27, None),
}

# Connectors (DCS frame). Pylon numbers match SU57.lua's Pylons table.
CONNECTORS = {f"Pylon{n}": xyz for n, xyz in enumerate([
    (-3.20, -0.15, -5.60), (-2.00, -0.20, -4.20), (-1.00, -0.25, -3.10), (0.80, -0.20, -2.30),
    (1.10, -0.62, -0.45), (1.10, -0.62, 0.45), (-3.00, -0.62, -0.45), (-3.00, -0.62, 0.45),
    (0.80, -0.20, 2.30), (-1.00, -0.25, 3.10), (-2.00, -0.20, 4.20), (-3.20, -0.15, 5.60)], 1)}
CONNECTORS.update({
    "Gun_point": (3.90, 0.10, 0.96),          # GSh-30-1 at the right LEVCON root
    "BANO_L": (-4.90, -0.05, -7.16), "BANO_R": (-4.90, -0.05, 7.16), "BANO_T": (-10.08, 0.06, 0.00),
    "BANO_1": (-1.00, 0.52, 0.00), "MAIN_SPOT_PTR": (6.10, -1.20, 0.0),
    "PNT_HUD_CENTER": (6.35, 1.05, 0.0), "PNT_MFI_L_CENTER": (6.05, 0.75, -0.22), "PNT_MFI_R_CENTER": (6.05, 0.75, 0.22),
})

# Collision shells. Names are DCS damage cells (Scripts/Aircrafts/_Common/Damage.lua); SU57.lua's Damage
# table uses exactly these cells (index in the comment). Keep both lists in sync, or DCS reports
# "Corrupt damage model".   name: (centre DCS, size x / y / z)
SHELLS = {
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
# Bounding box (model incl. animation) and user box (just the model): half sizes in Blender axes
BOXES = (("Bounding_Box", "BOUNDING_BOX", (10.6, 7.4, 3.0)), ("User_Box", "USER_BOX", (10.1, 7.1, 2.4)))

# External lights: glow colour (rgb, luminance), then each light: (name, arg, points DCS, colour, size).
# The args are driven by the lights device (Cockpit/Scripts/Systems/lights.lua) and SU57.lua's lights_data;
# arg 0 = off, 1 = on.
GLOW_COLOURS = {
    "red":    ("su57_light_red",    (1.0, 0.08, 0.05), 40.0),
    "green":  ("su57_light_green",  (0.10, 1.0, 0.25), 40.0),
    "white":  ("su57_light_white",  (1.0, 1.0, 0.95), 40.0),
    "strobe": ("su57_light_strobe", (1.0, 0.15, 0.10), 120.0),
    "form":   ("su57_light_form",   (0.55, 1.0, 0.35), 15.0),
    "land":   ("su57_light_land",   (1.0, 0.97, 0.85), 200.0),
}
LIGHTS = [
    ("Light_Nav_L",     190, [(-4.90, -0.05, -7.17)], "red",    0.35),
    ("Light_Nav_R",     191, [(-4.90, -0.05,  7.17)], "green",  0.35),
    ("Light_Tail",      192, [(-10.12, 0.06,  0.00)], "white",  0.30),
    ("Light_Strobe_T",  193, [(-1.50,  0.52,  0.00)], "strobe", 0.60),
    ("Light_Strobe_B",  194, [(-1.50, -0.68,  0.00)], "strobe", 0.60),
    ("Light_Formation", 195, [(6.30, -0.05, -0.86), (6.30, -0.05, 0.86), (-5.30, -0.05, -7.16), (-5.30, -0.05, 7.16),
                              (-6.80, 1.34, -2.97), (-6.80, 1.34, 2.97)], "form", 0.25),
]
NOSE_GEAR_LIGHTS = [   # ride on the nose gear strut (positions relative to its hinge, gear down)
    ("Light_Taxi",    200, [(5.78, -1.25, -0.06)], "land", 0.50),
    ("Light_Landing", 208, [(5.78, -1.25,  0.06)], "land", 0.90),
]

# ================================================================ scene state (filled by main)
EXPORT = None      # collection "Export": everything the exporter writes
COLL = None        # its child collection "Collision": collision shells
ROOT = None        # root empty "Su-57"; all model parts are parented to it
MATS = {}          # material name -> material
GLOW = {}          # light colour -> fake-omni material


def clear_scene():
    """Remove all objects and data (a factory reset would also kill the Text Editor running this script)."""
    for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.actions, bpy.data.images,
                 bpy.data.node_groups):
        for block in list(coll):
            if not ((coll is bpy.data.images or coll is bpy.data.node_groups) and block.users):
                coll.remove(block)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    prepare_scene(scene)
    return scene


# ================================================================ materials
def livery_material(name, base, nrm=None, rm=None, glass=False):
    """EDM material using the livery DDS textures (base colour, normal, roughness/metal)."""
    m, g = new_material(name, "EDM_Glass_Material" if glass else "EDM_Default_Material")

    def image(fn, colour):
        path = os.path.join(paths.LIVERY, fn + ".dds")
        img = None
        if os.path.exists(path):
            img = bpy.data.images.load(path, check_existing=True)
            if not colour:
                img.colorspace_settings.name = "Non-Color"
        return img

    if g is None:   # preview-only fallback without the add-on
        nt = m.node_tree
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs[0], next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL").inputs["Surface"])
        if base:
            t = nt.nodes.new("ShaderNodeTexImage"); t.image = image(base, True)
            nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
        return m
    for fn, sock, colour in ((base, "Base Color", True), (rm, "RoughMet (Non-Color)", False),
                             (nrm, "Normal (Non-Color)", False)):
        if fn and sock in g.inputs:
            link_image(m, g, image(fn, colour), sock)
    return m


def solid_material(name, rgb):
    """Plain-colour material (gear parts) with a 16x16 PNG in SU57/Textures."""
    m, g = new_material(name)
    link_image(m, g, solid_image(name, paths.MOD_TEXTURES, rgb), "Base Color")
    return m


def glow_material(name, rgb, luminance):
    """Fake-omni (light point) material with a generated radial glow texture (PNG in SU57/Textures)."""
    n = 64
    px = []
    for j in range(n):
        for i in range(n):
            r = math.hypot((i + 0.5) / n - 0.5, (j + 0.5) / n - 0.5) * 2
            a = max(0.0, 1 - r) ** 2
            core = max(0.0, 1 - r * 3)
            px += [min(1, rgb[0] + core), min(1, rgb[1] + core), min(1, rgb[2] + core), a]
    img = save_png(name, paths.MOD_TEXTURES, n, n, px, alpha=True)
    m, g = new_material(name, "EDM_Fake_Omni_Material")
    g.inputs["Luminance"].default_value = luminance
    link_image(m, g, img, "Emissive")
    return m


def make_materials():
    MATS["SU57_Airframe"] = livery_material("SU57_Airframe", "su57_airframe_diff", "su57_airframe_nrm",
                                            "su57_airframe_RoughMet")
    MATS["SU57_Nozzle"] = livery_material("SU57_Nozzle", "su57_nozzle_diff", "su57_nozzle_nrm", "su57_nozzle_RoughMet")
    MATS["SU57_Glass"] = glass = livery_material("SU57_Glass", None, glass=True)
    node = next((n for n in glass.node_tree.nodes if n.bl_idname == "EdmGlassShaderNodeType"), None)
    setup_glass(glass, node, (0.95, 0.92, 0.80), paths.MOD_TEXTURES, "su57_glass_dirt")   # light gold tint
    MATS["SU57_Tire"] = solid_material("su57_tire", (0.05, 0.05, 0.05))
    MATS["SU57_Strut"] = solid_material("su57_strut", (0.62, 0.64, 0.66))
    MATS["SU57_Hub"] = solid_material("su57_hub", (0.35, 0.37, 0.40))


# ================================================================ OBJ import
def read_obj(path):
    """Own OBJ parser: keeps the '# arg N' and '# pivot x y z [axis ax ay az]' comments of make_mesh.py.
    Returns (parts, vertices, uvs); vertices are DCS frame."""
    parts, verts, uvs = [], [], []
    for line in open(path):
        t = line.split()
        if not t:
            continue
        if t[0] == "o":
            parts.append(dict(name=t[1], f=[], arg=None, pivot=None, axis=None, mat="SU57_Airframe"))
        elif line.startswith("# arg"):
            parts[-1]["arg"] = int(t[2])
        elif line.startswith("# pivot"):
            parts[-1]["pivot"] = [float(x) for x in t[2:5]]
            if "axis" in t:
                parts[-1]["axis"] = [float(x) for x in t[6:9]]
        elif t[0] == "usemtl":
            parts[-1]["mat"] = t[1]
        elif t[0] == "v":
            verts.append([float(x) for x in t[1:4]])
        elif t[0] == "vt":
            uvs.append((float(t[1]), float(t[2])))
        elif t[0] == "f":
            parts[-1]["f"].append([tuple(int(a) - 1 for a in c.split("/")) for c in t[1:]])
    return parts, verts, uvs


def orient_outward(me, name):
    """DCS culls back faces, so every face must point outwards. The OBJ's winding is not consistent, so weld
    coincident vertices (closes the wing LE/TE seams and the nose point) and let Blender orient each connected
    surface outwards. Flat intake faces have no inside: they face forward (+X). The cockpit well is an open
    box seen from inside: its faces point to its centre."""
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if name.startswith("Intake"):
        flip = [f for f in bm.faces if f.normal.x < 0]
        if flip: bmesh.ops.reverse_faces(bm, faces=flip)
    if name.startswith("Cockpit_Well"):
        c = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
        flip = [f for f in bm.faces if f.normal.dot(f.calc_center_median() - c) > 0]
        if flip: bmesh.ops.reverse_faces(bm, faces=flip)
    bm.to_mesh(me); bm.free(); me.update()


def part_object(p, verts, uvs):
    """Blender object for one OBJ part, origin on its pivot."""
    used = sorted({vi for f in p["f"] for vi, _ in f}); remap = {v: i for i, v in enumerate(used)}
    origin = d2b(p["pivot"]) if p["pivot"] else Vector()
    me = bpy.data.meshes.new(p["name"])
    me.from_pydata([d2b(verts[i]) - origin for i in used], [], [[remap[vi] for vi, _ in f] for f in p["f"]])
    uv = me.uv_layers.new(name="UVMap")
    for poly, f in zip(me.polygons, p["f"]):
        for li, (_, ti) in zip(poly.loop_indices, f): uv.data[li].uv = uvs[ti]
    me.materials.append(MATS[p["mat"]]); me.update()
    orient_outward(me, p["name"])
    for poly in me.polygons: poly.use_smooth = True
    ob = bpy.data.objects.new(p["name"], me); ob.location = origin; ob.parent = ROOT
    EXPORT.objects.link(ob)
    if p["mat"] == "SU57_Glass" or p["name"].startswith(("Intake", "Cockpit_Well")):
        ob.EDMProps.TWO_SIDED = True
    return ob


# ================================================================ argument animation
def key_arg(ob, arg, axis_b, angle_at, frames=(0, 100, 200)):
    """Rotate ob about axis_b (Blender frame) by angle_at(arg value) at frames mapped to -1 / 0 / +1."""
    ob.rotation_mode = "QUATERNION"
    ob.animation_data_create()
    ob.animation_data.action = bpy.data.actions.new(f"{arg}_{ob.name}")   # leading number = DCS argument
    for fr in frames:
        a = (fr - 100) / 100.0
        ob.rotation_quaternion = Quaternion(axis_b, angle_at(a)); ob.keyframe_insert("rotation_quaternion", frame=fr)
    ob.rotation_quaternion = Quaternion(axis_b, angle_at(0.0))


def rotation_sign(point, pivot, axis, want_dir):
    """+1 if a positive rotation about `axis` moves `point` towards want_dir (all DCS frame), else -1."""
    p = Vector(point) - Vector(pivot); r = Vector(axis).normalized().cross(p)
    return 1.0 if r.dot(Vector(want_dir)) > 0 else -1.0


def ref_point(p, verts, which):
    """Mean of the 5% most aft ('aft') or most forward ('fwd') vertices of a part."""
    pts = [verts[vi] for f in p["f"] for vi, _ in f]
    key = {"aft": lambda q: -q[0], "fwd": lambda q: q[0]}[which]
    best = sorted(pts, key=key)[: max(1, len(pts) // 20)]
    return [sum(c[i] for c in best) / len(best) for i in range(3)]


def animate_surface(ob, p, verts):
    """Key a control surface / canopy listed in SURF on its argument."""
    kind = next((k for k in SURF if p["name"].startswith(k)), None)
    if not kind or p["arg"] is None:
        return
    maxdeg, which, want, rng = SURF[kind]
    s = rotation_sign(ref_point(p, verts, which), p["pivot"], p["axis"], want)
    ax = d2b(p["axis"]).normalized()
    if rng == "sym":
        key_arg(ob, p["arg"], ax, lambda a: s * math.radians(maxdeg) * a)
    else:           # 0..1 arguments: keys at 100 (0) and 200 (1)
        key_arg(ob, p["arg"], ax, lambda a: s * math.radians(maxdeg) * max(a, 0), (100, 200))


def add_tvc(objs):
    """Nozzle pitch on the nozzle mesh, yaw on a parent empty. +pitch = exit moves down,
    +yaw = exit moves left (thrust to the right)."""
    for side, (ap, ay) in TVC_ARGS.items():
        noz = objs[f"Nozzle_{side}"]; piv = noz.location.copy()
        yaw = bpy.data.objects.new(f"TVC_Yaw_{side}", None); yaw.location = piv; yaw.parent = ROOT
        EXPORT.objects.link(yaw); noz.parent = yaw; noz.location = Vector()
        exit_dcs = b2d(piv); exit_dcs[0] -= 1.3
        piv_dcs = b2d(piv)
        sp = rotation_sign(exit_dcs, piv_dcs, (0, 0, 1), (0, -1, 0))
        sy = rotation_sign(exit_dcs, piv_dcs, (0, 1, 0), (0, 0, -1))
        key_arg(noz, ap, d2b((0, 0, 1)), lambda a, s=sp: s * math.radians(TVC_DEG) * a)
        key_arg(yaw, ay, d2b((0, 1, 0)), lambda a, s=sy: s * math.radians(TVC_DEG) * a)


# ================================================================ gear, connectors, collision, lights
def prim(name, kind, size, loc, rot=None, parent=None, mat=None, coll=None):
    """Primitive mesh object, Blender frame: kind 'cube' (size = x, y, z) or 'cyl' (size = radius, depth)."""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")                       # the exporter needs a UV map on every textured mesh
    if kind == "cube":
        bmesh.ops.create_cube(bm, size=1.0, calc_uvs=True)
        bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    else:
        bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=size[0], radius2=size[0], depth=size[1],
                              calc_uvs=True)
    bm.to_mesh(me); bm.free()
    if mat: me.materials.append(mat)
    ob = bpy.data.objects.new(name, me); ob.location = loc
    if rot: ob.rotation_euler = rot
    ob.parent = parent; (coll or EXPORT).objects.link(ob)
    return ob


def add_gear(name, arg, pivot_dcs, wheel_dcs, wheel_r, wheel_w, steer_arg=None):
    """Placeholder gear leg: strut from a hinge inside the hull down to the wheel, retracting forward 90 deg
    (DCS gear arg: 1 = down and locked, 0 = up) so the folded wheel ends up inside the nacelle / nose."""
    piv = bpy.data.objects.new(f"Gear_{name}", None); piv.location = d2b(pivot_dcs); piv.parent = ROOT
    EXPORT.objects.link(piv)
    length = pivot_dcs[1] - wheel_dcs[1]; dz = wheel_dcs[2] - pivot_dcs[2]
    prim(f"Gear_{name}_Strut", "cyl", (0.07, length - wheel_r * 0.4), (0, -dz, -(length - wheel_r * 0.4) / 2),
         parent=piv, mat=MATS["SU57_Strut"])
    prim(f"Gear_{name}_Oleo", "cyl", (0.045, 0.45), (0, -dz, -length + wheel_r * 0.4 + 0.1), parent=piv,
         mat=MATS["SU57_Hub"])
    hub = piv
    if steer_arg is not None:   # steering fork about the strut axis, +arg = wheel front to the right
        hub = bpy.data.objects.new(f"Gear_{name}_Steer", None); hub.parent = piv; hub.location = (0, -dz, -length)
        EXPORT.objects.link(hub)
        key_arg(hub, steer_arg, Vector((0, 0, 1)), lambda a: -math.radians(60) * a)
        off = Vector((0, 0, 0))
    else:
        off = Vector((0, -dz, -length))
    prim(f"Gear_{name}_Tire", "cyl", (wheel_r, wheel_w), off, (math.pi / 2, 0, 0), hub, MATS["SU57_Tire"])
    prim(f"Gear_{name}_Hub", "cyl", (wheel_r * 0.55, wheel_w * 1.05), off, (math.pi / 2, 0, 0), hub, MATS["SU57_Hub"])
    key_arg(piv, arg, Vector((0, 1, 0)), lambda a: -math.radians(90) * (1 - max(a, 0)), (100, 200))
    return piv


def add_connectors():
    for name, xyz in CONNECTORS.items():
        e = bpy.data.objects.new(name, None); e.empty_display_type = "ARROWS"; e.empty_display_size = 0.3
        e.location = d2b(xyz); e.parent = ROOT; EXPORT.objects.link(e)
        edm_type(e, "CONNECTOR")


def add_collision():
    for name, (c, s) in SHELLS.items():
        # no parent: parenting across layers makes the exporter fail ('Walker' error)
        b = prim(name, "cube", (s[0], s[2], s[1]), d2b(c), coll=COLL)
        b.display_type = "WIRE"; b.hide_render = True
        edm_type(b, "COLLISION_SHELL")
    for nm, kind, half in BOXES:
        bx = bpy.data.objects.new(nm, None); bx.empty_display_type = "CUBE"; bx.scale = half
        bx.location = (0.0, 0.0, 0.2); EXPORT.objects.link(bx); edm_type(bx, kind)


def add_fake_light(name, arg, points_dcs, colour, size, parent=None, pivot_dcs=None):
    """Vertices-only mesh of type FAKE_LIGHT (every vertex is a light point) whose brightness is keyed on arg
    (0 = off, 1 = on). Points in the DCS frame; with a parent, relative to pivot_dcs (the parent's hinge)."""
    base = Vector(pivot_dcs) if pivot_dcs else Vector()
    me = bpy.data.meshes.new(name)
    me.from_pydata([d2b(Vector(p) - base) for p in points_dcs], [], []); me.materials.append(GLOW[colour])
    ob = bpy.data.objects.new(name, me); EXPORT.objects.link(ob); ob.parent = parent or ROOT
    edm_type(ob, "FAKE_LIGHT"); ob.EDMProps.SIZE = size
    ob.animation_data_create(); ob.animation_data.action = bpy.data.actions.new(f"{arg}_{name}")
    for fr, v in ((100, 0.0), (200, 1.0)):
        ob.EDMProps.ANIMATED_BRIGHTNESS = v; ob.keyframe_insert("EDMProps.ANIMATED_BRIGHTNESS", frame=fr)
    ob.EDMProps.ANIMATED_BRIGHTNESS = 0.0
    return ob


def add_lights(nose_gear):
    for colour, (name, rgb, lum) in GLOW_COLOURS.items():
        GLOW[colour] = glow_material(name, rgb, lum)
    for light in LIGHTS:
        add_fake_light(*light)
    nose_hinge = GEAR["Nose"][1]
    for light in NOSE_GEAR_LIGHTS:
        add_fake_light(*light, parent=nose_gear, pivot_dcs=nose_hinge)


def check_materials():
    """Let the add-on convert any legacy group nodes, then report what each material uses."""
    try:
        bpy.ops.edm.import_matrials()          # = EDM panel "Update EDM Materials"
    except Exception as exc:
        print("Update EDM Materials failed:", exc)
    for m in MATS.values():
        kinds = [n.bl_idname for n in m.node_tree.nodes
                 if n.type != "OUTPUT_MATERIAL" and n.bl_idname != "ShaderNodeTexImage"]
        print(f"  material {m.name}: {kinds}")
        if "ShaderNodeGroup" in kinds:
            TODO.append(f"{m.name} still has a legacy group node.")


# ================================================================ main
def main():
    global EXPORT, COLL, ROOT
    print("build_exterior | repo:", paths.ROOT)
    scene = clear_scene()
    make_materials()

    # Layers the exporter reads: root layer "Export" (model, connectors, boxes), child layer "Collision".
    EXPORT = bpy.data.collections.new("Export"); scene.collection.children.link(EXPORT)
    COLL = bpy.data.collections.new("Collision"); EXPORT.children.link(COLL)
    ROOT = bpy.data.objects.new("Su-57", None); EXPORT.objects.link(ROOT)

    parts, verts, uvs = read_obj(OBJ)
    objs = {}
    for p in parts:
        objs[p["name"]] = ob = part_object(p, verts, uvs)
        animate_surface(ob, p, verts)
    add_tvc(objs)

    gear = {name: add_gear(name, *spec) for name, spec in GEAR.items()}
    TODO.append("Gear folds into the hull without bay doors yet (doors: args 26/27 bays, gear doors to add).")
    add_connectors()
    TODO.append("Cockpit display connectors (PNT_HUD_*/PNT_MFI_*) also exist in the cockpit .edm.")
    add_collision()
    add_lights(gear["Nose"])
    check_materials()

    save_blend(BLEND)
    print("\n=== Su-57 EDM scene saved:", BLEND)
    print("Export: File > Export > EDM  ->  SU57/Shapes/Su-57.edm")
    print_todo()
    export_from_argv(scene)


main()
