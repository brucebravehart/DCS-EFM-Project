"""Build the Su-57 exterior scene in Blender from su57_base.obj and (optionally) export Su-57.edm.

    blender --background --python tools/exterior/build_exterior.py -- SU57/Shapes/Su-57.edm
    (or open in Blender > Scripting and press Run Script; then File > Export > EDM)

Needs Blender 4.2+ with ED's io_scene_edm add-on enabled. Inputs: SU57/Shapes/Source/su57_base.obj (from
make_mesh.py) and the livery textures (from make_textures.py). Writes SU57/Shapes/Source/su57_edm_setup.blend.

What it builds
  * the airframe parts from the OBJ, each with its origin on its hinge (the OBJ's '# pivot' comments)
  * one action per moving part on its DCS draw argument (the OBJ's '# arg' comments, table SURF below)
  * thrust vectoring: a yaw empty (args 93/94) carries the nozzle, which pitches (args 91/92)
  * placeholder landing gear (args 0/3/5 retract, 2 nose-wheel steering) with gear doors
  * weapon bay doors (args 26 main bays, 27 side bays) with dark bay liners behind them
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
import numpy as np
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
                                save_png, solid_image, setup_glass, set_enum, material_descriptions, save_blend,
                                export_from_argv, print_todo)
from exterior import geometry as G                              # noqa: E402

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
# Shock absorbers: name: (DCS amortizer arg, stroke in m), the arg_amortizer / amortizer_max_length of each leg in
# FM/config.lua. DCS writes 0 = fully extended (the modelled wheel position: config pos = wheel centre + stroke)
# .. 1 = compressed by the whole stroke; the oleo and the wheel move up the strut by arg x stroke.
SHOCK = {"Nose": (1, 0.45), "Left": (6, 0.40), "Right": (4, 0.40)}

# Doors: panels that follow the lower skin (geometry.section_surfaces) a few mm below it, hinged along x.
# Outlines match the serrated door outlines painted by make_textures.py. Bays: arg 0 = closed, 1 = open
# (FM_BAY_* from the FM). Gear doors open during the first 15% of the gear arg and stay open while down.
# (name, arg, kind, x fwd, x aft, z of the hinge edge, z of the free edge, opening angle deg)
# Main bays: two tandem bays between the nacelles, 3.9 m long each (an R-77 is 3.6 m), real cavities cut into the
# fuselage (MAIN_BAYS). Side bays: in the fairings under the wing roots beside the nacelles (SIDE_FAIRING), doors
# on the fairing bottom ("side": flat at the fairing floor instead of following the skin).
MAIN_BAYS = [(1.80, -2.10), (-2.30, -6.20)]       # (x fwd, x aft) of each main bay
BAY_HALF = 0.60                                    # half width of the main bays
BAY_TOP = 0.20                                     # DCS y of the main bay ceiling
# Side-bay fairing: flat floor from x_b0 to x_b1 (3.1 m, an R-73 is 2.9 m), tapering into the wing skin at x_f0 /
# x_f1; inner wall at z_in against the nacelle, floor out to z_floor, chamfer up to the wing at z_out.
SIDE_FAIRING = dict(x_f0=2.00, x_b0=1.50, x_b1=-1.60, x_f1=-2.10, z_in=2.02, z_floor=2.62, z_out=2.82, y_bot=-0.60)
DOORS = [
    ("Door_MainBay_FL", 26, "bay", 1.80, -2.10, -0.60, -0.02, 95),
    ("Door_MainBay_FR", 26, "bay", 1.80, -2.10,  0.60,  0.02, 95),
    ("Door_MainBay_RL", 26, "bay", -2.30, -6.20, -0.60, -0.02, 95),
    ("Door_MainBay_RR", 26, "bay", -2.30, -6.20,  0.60,  0.02, 95),
    ("Door_SideBay_L", 27, "side", 1.45, -1.55, -2.62, -2.12, 100),    # hinged on the outboard edge
    ("Door_SideBay_R", 27, "side", 1.45, -1.55,  2.62,  2.12, 100),
    ("Door_NoseGear_L", 0, "gear", 7.20, 5.60, -0.35, -0.01, 85),
    ("Door_NoseGear_R", 0, "gear", 7.20, 5.60,  0.35,  0.01, 85),
    ("Door_MainGear_L", 5, "gear", -0.40, -2.10, -2.00, -1.30, 90),
    ("Door_MainGear_R", 3, "gear", -0.40, -2.10,  2.00,  1.30, 90),
]
DOOR_GAP = 0.012     # door skin below the fuselage skin (m)
WELL_GAP = 0.003     # dark bay / wheel-well liner, between the skin and the closed door
WELLS = [            # (name, x fwd, x aft, z0, z1): shown through the open doors
    ("Well_NoseGear", 7.20, 5.60, -0.35, 0.35),
    ("Well_MainGear_L", -0.40, -2.10, -2.00, -1.30), ("Well_MainGear_R", -0.40, -2.10, 1.30, 2.00),
]

# Connectors (DCS frame). Pylon numbers match SU57.lua's Pylons table.
CONNECTORS = {f"Pylon{n}": xyz for n, xyz in enumerate([
    (-3.20, -0.15, -5.60), (-2.00, -0.20, -4.20), (-1.00, -0.25, -3.10), (-0.05, -0.08, -2.37),
    (-0.15, 0.05, -0.30), (-4.25, 0.05, -0.30), (-4.25, 0.05, 0.30), (-0.15, 0.05, 0.30),
    (-0.05, -0.08, 2.37), (-1.00, -0.25, 3.10), (-2.00, -0.20, 4.20), (-3.20, -0.15, 5.60)], 1)}
# Bay stations (4-9) are recessed: the store (launch rail + missile, about 0.3 m below the attach point) hangs
# inside the cavity / fairing with the doors closed. Raise or lower their y here if a store pokes through.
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
    MATS["SU57_Well"] = solid_material("su57_well", (0.20, 0.22, 0.24))    # bay / wheel-well interior
    MATS["SU57_Soot"] = solid_material("su57_soot", (0.045, 0.042, 0.04))     # damage: scorched skin
    MATS["SU57_Hole"] = solid_material("su57_hole", (0.008, 0.008, 0.008))    # damage: hole
    MATS["SU57_Chute"] = solid_material("su57_chute", (0.86, 0.84, 0.78))   # drag chute canopy and risers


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
    # shock absorber: everything below the strut slides up by arg x stroke (SHOCK)
    s_arg, stroke = SHOCK[name]
    shock = bpy.data.objects.new(f"Gear_{name}_Shock", None); shock.parent = piv; EXPORT.objects.link(shock)
    shock.animation_data_create()
    shock.animation_data.action = bpy.data.actions.new(f"{s_arg}_{shock.name}")   # leading number = DCS argument
    for fr, up in ((100, 0.0), (200, stroke)):
        shock.location = (0, 0, up); shock.keyframe_insert("location", frame=fr)
    shock.location = (0, 0, 0)
    prim(f"Gear_{name}_Oleo", "cyl", (0.045, 0.45), (0, -dz, -length + wheel_r * 0.4 + 0.1), parent=shock,
         mat=MATS["SU57_Hub"])
    hub = shock
    if steer_arg is not None:   # steering fork about the strut axis, +arg = wheel front to the right
        hub = bpy.data.objects.new(f"Gear_{name}_Steer", None); hub.parent = shock; hub.location = (0, -dz, -length)
        EXPORT.objects.link(hub)
        key_arg(hub, steer_arg, Vector((0, 0, 1)), lambda a: -math.radians(60) * a)
        off = Vector((0, 0, 0))
    else:
        off = Vector((0, -dz, -length))
    prim(f"Gear_{name}_Tire", "cyl", (wheel_r, wheel_w), off, (math.pi / 2, 0, 0), hub, MATS["SU57_Tire"])
    prim(f"Gear_{name}_Hub", "cyl", (wheel_r * 0.55, wheel_w * 1.05), off, (math.pi / 2, 0, 0), hub, MATS["SU57_Hub"])
    key_arg(piv, arg, Vector((0, 1, 0)), lambda a: -math.radians(90) * (1 - max(a, 0)), (100, 200))
    return piv


def lower_skin_y(x, z):
    """DCS y of the fuselage / nacelle lower skin at (x, z)."""
    _, lo = G.section_surfaces(x, np.array([abs(z)]))
    return float(lo[0])


def bottom_atlas_uv(x, z):
    """Same planform atlas as make_mesh.atlas_uv for a lower surface, so the painted outlines line up."""
    return ((G.X_NOSE - x) / G.L, 0.25 + z / (4 * G.Z_HALF * 1.02) + 0.5)


def skin_panel(name, x0, x1, z0, z1, gap, mat, origin_dcs, nx=16, nz=6):
    """Mesh following the lower skin `gap` metres below it over x0..x1, z0..z1, faces pointing down.
    Vertices are relative to origin_dcs (the object origin, e.g. the hinge)."""
    pts, uvs = [], []
    for i in range(nx + 1):
        x = x0 + (x1 - x0) * i / nx
        for j in range(nz + 1):
            z = z0 + (z1 - z0) * j / nz
            pts.append((x, lower_skin_y(x, z) - gap, z))
            uvs.append(bottom_atlas_uv(x, z))
    faces = [(i * (nz + 1) + j, (i + 1) * (nz + 1) + j, (i + 1) * (nz + 1) + j + 1, i * (nz + 1) + j + 1)
             for i in range(nx) for j in range(nz)]
    o = d2b(origin_dcs)
    me = bpy.data.meshes.new(name)
    me.from_pydata([d2b(p) - o for p in pts], [], faces)
    me.update()
    for poly in me.polygons:
        if poly.normal.z > 0: poly.flip()                    # outward = down (Blender -z)
    me.update()
    uv = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        for li in poly.loop_indices: uv.data[li].uv = uvs[me.loops[li].vertex_index]
    me.materials.append(mat); me.update()
    ob = bpy.data.objects.new(name, me); ob.location = o; ob.parent = ROOT
    EXPORT.objects.link(ob)
    ob.EDMProps.TWO_SIDED = True                             # the inside is seen when open
    return ob


def mesh_object(name, pts, faces, uvs, mat, two_sided=True):
    """Static mesh from DCS-frame points; uvs per point."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([d2b(p) for p in pts], [], faces); me.update()
    uv = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        for li in poly.loop_indices: uv.data[li].uv = uvs[me.loops[li].vertex_index]
    me.materials.append(mat); me.update()
    ob = bpy.data.objects.new(name, me); ob.parent = ROOT; EXPORT.objects.link(ob)
    ob.EDMProps.TWO_SIDED = two_sided
    return ob


def cut_main_bays(fus):
    """Open the fuselage belly over the main bays (faces pointing down inside the bay rectangles)."""
    bm = bmesh.new(); bm.from_mesh(fus.data); bm.normal_update()
    org = b2d(fus.location)
    dead = []
    for f in bm.faces:
        c = b2d(f.calc_center_median()); x, z = c[0] + org[0], c[2] + org[2]
        if f.normal.z < -0.3 and abs(z) < BAY_HALF - 0.01 and any(x1 + 0.01 < x < x0 - 0.01 for x0, x1 in MAIN_BAYS):
            dead.append(f)
    bmesh.ops.delete(bm, geom=dead, context="FACES")
    bm.to_mesh(fus.data); bm.free(); fus.data.update()
    print("main bays: removed", len(dead), "belly faces")


def add_main_bay_wells():
    """Dark open box per main bay: ceiling at BAY_TOP, walls down to the (cut) belly skin."""
    for k, (x0, x1) in enumerate(MAIN_BAYS):
        n = 12
        xs = [x0 + (x1 - x0) * i / n for i in range(n + 1)]
        zs = [-BAY_HALF + 2 * BAY_HALF * j / 6 for j in range(7)]
        pts, faces, uvs = [], [], []
        def strip(a, b):          # quad strip between two equal-length point lists
            i0 = len(pts); pts.extend(a); i1 = len(pts); pts.extend(b)
            for i in range(len(a) - 1): faces.append((i0 + i, i0 + i + 1, i1 + i + 1, i1 + i))
        top = lambda x, z: (x, BAY_TOP, z)
        skin = lambda x, z: (x, lower_skin_y(x, z) + 0.01, z)
        for zz in (-BAY_HALF, BAY_HALF):                        # side walls
            strip([skin(x, zz) for x in xs], [top(x, zz) for x in xs])
        for xx in (x0, x1):                                     # front / aft walls
            strip([skin(xx, z) for z in zs], [top(xx, z) for z in zs])
        for i in range(n):                                      # ceiling
            strip([top(xs[i], z) for z in zs], [top(xs[i + 1], z) for z in zs])
        uvs = [(0.5, 0.5)] * len(pts)
        mesh_object(f"Well_MainBay_{k + 1}", pts, faces, uvs, MATS["SU57_Well"])


def side_floor_y(x):
    """Fairing floor height: y_bot over the flat part, rising into the wing skin at both ends."""
    F = SIDE_FAIRING
    if x > F["x_b0"]: t = (F["x_f0"] - x) / (F["x_f0"] - F["x_b0"])
    elif x < F["x_b1"]: t = (x - F["x_f1"]) / (F["x_b1"] - F["x_f1"])
    else: t = 1.0
    t = max(0.0, min(1.0, t)); t = t * t * (3 - 2 * t)
    wing = lower_skin_y(x, (F["z_in"] + F["z_out"]) / 2)
    return wing + (F["y_bot"] - wing) * t


def add_side_fairings():
    """Side-bay fairings: inner wall, floor (open where the doors are) and outer chamfer, from the wing skin down."""
    F = SIDE_FAIRING
    xs = sorted({F["x_f0"], F["x_f1"], 1.45, -1.55} | {F["x_f0"] + (F["x_f1"] - F["x_f0"]) * i / 40 for i in range(41)},
                reverse=True)
    for sgn, side in ((-1, "L"), (1, "R")):
        pts, faces, uvs = [], [], []
        rows = []
        for x in xs:
            yb = side_floor_y(x)
            sec = [(F["z_in"], lower_skin_y(x, 2.15) + 0.02), (F["z_in"], yb), (2.12, yb), (F["z_floor"], yb),
                   (F["z_out"], lower_skin_y(x, F["z_out"]) + 0.01)]
            i0 = len(pts)
            for z, y in sec:
                pts.append((x, y, sgn * z)); uvs.append(bottom_atlas_uv(x, sgn * z))
            rows.append(i0)
        for r in range(len(xs) - 1):
            a, b = rows[r], rows[r + 1]
            door_zone = -1.55 <= xs[r + 1] and xs[r] <= 1.45
            for k in range(4):
                if k == 2 and door_zone:
                    continue                                    # the door opening in the floor
                faces.append((a + k, a + k + 1, b + k + 1, b + k))
        mesh_object(f"Fairing_SideBay_{side}", pts, faces, uvs, MATS["SU57_Airframe"])


def flat_panel(name, x0, x1, z0, z1, y, mat, origin_dcs, nx=12, nz=4):
    """Flat horizontal door at DCS height y (side-bay doors on the fairing floor), vertices relative to origin."""
    pts, uvs = [], []
    for i in range(nx + 1):
        x = x0 + (x1 - x0) * i / nx
        for j in range(nz + 1):
            z = z0 + (z1 - z0) * j / nz
            pts.append((x, y, z)); uvs.append(bottom_atlas_uv(x, z))
    faces = [(i * (nz + 1) + j, (i + 1) * (nz + 1) + j, (i + 1) * (nz + 1) + j + 1, i * (nz + 1) + j + 1)
             for i in range(nx) for j in range(nz)]
    o = d2b(origin_dcs)
    me = bpy.data.meshes.new(name)
    me.from_pydata([d2b(p) - o for p in pts], [], faces); me.update()
    uv = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        for li in poly.loop_indices: uv.data[li].uv = uvs[me.loops[li].vertex_index]
    me.materials.append(mat); me.update()
    ob = bpy.data.objects.new(name, me); ob.location = o; ob.parent = ROOT; EXPORT.objects.link(ob)
    ob.EDMProps.TWO_SIDED = True
    return ob


def add_doors():
    if "Fuselage" in bpy.data.objects:
        cut_main_bays(bpy.data.objects["Fuselage"])
    add_main_bay_wells()
    add_side_fairings()
    for name, x0, x1, z0, z1 in WELLS:
        skin_panel(name, x0, x1, z0, z1, WELL_GAP, MATS["SU57_Well"], (0, 0, 0))
    for name, arg, kind, x0, x1, z_hinge, z_free, deg in DOORS:
        xm = (x0 + x1) / 2
        if kind == "side":
            y = SIDE_FAIRING["y_bot"] - DOOR_GAP
            hinge = (xm, y, z_hinge)
            door = flat_panel(name, x0, x1, z_hinge, z_free, y, MATS["SU57_Airframe"], hinge)
        else:
            hinge = (xm, lower_skin_y(xm, z_hinge) - DOOR_GAP, z_hinge)
            door = skin_panel(name, x0, x1, z_hinge, z_free, DOOR_GAP, MATS["SU57_Airframe"], hinge)
        s = rotation_sign((xm, hinge[1], (z_hinge + z_free) / 2), hinge, (1, 0, 0), (0, -1, 0))   # free edge down
        ax = d2b((1, 0, 0)).normalized()
        if kind in ("bay", "side"):
            key_arg(door, arg, ax, lambda a, s=s, d=deg: s * math.radians(d) * max(a, 0), (100, 200))
        else:
            key_arg(door, arg, ax, lambda a, s=s, d=deg: s * math.radians(d) * min(max(a, 0) / 0.15, 1.0),
                    (100, 115, 200))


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
    # Wheel contact lines. The suspension's collision_shell_name (FM/config.lua) names these: a vertical segment
    # through the wheel centre, +radius to -radius, one per wheel, as in the stock C-101-COLLISION.edm
    # (SegmentsNode WHEEL_F / WHEEL_L / WHEEL_R). With shells only, DCS found no wheel and the jet sank into the
    # ground. Static at the gear-down position (not parented to the gear: cross-layer parents break the exporter).
    # The ".001" suffix is dropped on export (EDM manual), so they share the WHEEL_* shells' names.
    for gname, shell in (("Nose", "WHEEL_F"), ("Left", "WHEEL_L"), ("Right", "WHEEL_R")):
        _, _, wc, r, _, _ = GEAR[gname]
        me = bpy.data.meshes.new(shell + "_line")
        me.from_pydata([d2b((wc[0], wc[1] + r, wc[2])), d2b((wc[0], wc[1] - r, wc[2]))], [(0, 1)], [])
        ln = bpy.data.objects.new(shell + ".001", me); COLL.objects.link(ln); ln.display_type = "WIRE"
        edm_type(ln, "COLLISION_LINE")
    add_airframe_lines()


THIN_PARTS = ("WING_", "FLAP_", "FIN_", "ELEVATOR_")   # outlined by their SHELLS box edges


def add_airframe_lines():
    """Collision lines for the airframe. DCS collides an aircraft's body with the ground and other objects through
    collision LINES (SegmentsNode), named after the damage cell they belong to; the shells (boxes) only take hits.
    Stock C-101-COLLISION.edm / A-10-COLLISION.edm outline wings, fuselage bottom and sides, nose, tail, fins and
    engines this way. Without them only the wheels (WHEEL_* lines) and the missiles (own models) touched anything.
    Fuselage and nacelles follow the real hull (geometry.section_surfaces): keel, spine, nacelle bottoms and lower-skin
    cross-sections; the thin flying surfaces use their SHELLS box edges. Each segment takes the name of the box
    (x / z footprint) its midpoint falls in, nearest box centre otherwise."""
    cells = {n: v for n, v in SHELLS.items() if not n.startswith("WHEEL_")}
    body = {n: v for n, v in cells.items() if not n.startswith(THIN_PARTS)}

    def cell_for(p, pool):
        inside = [n for n, (c, sz) in pool.items()
                  if abs(p[0] - c[0]) <= sz[0] / 2 and abs(p[2] - c[2]) <= sz[2] / 2]
        if inside:   # smallest containing box wins (NOSE_BOTTOM over FUSELAGE_*)
            return min(inside, key=lambda n: pool[n][1][0] * pool[n][1][2])
        return min(pool, key=lambda n: sum((p[i] - pool[n][0][i]) ** 2 for i in (0, 2)))

    segs = {}
    def add_poly(pts, pool):
        for a_, b_ in zip(pts, pts[1:]):
            mid = [(a_[i] + b_[i]) / 2 for i in range(3)]
            segs.setdefault(cell_for(mid, pool), []).append((a_, b_))

    def skin(x, z, upper=False):
        try:
            up, lo = G.section_surfaces(x, np.array([abs(z)]))
        except Exception:
            return None
        y = float(up[0] if upper else lo[0])
        return (x, y, z) if np.isfinite(y) else None

    xs = np.arange(-9.4, 10.01, 0.5)
    for z, upper in ((0.0, False), (0.0, True), (-1.3, False), (1.3, False)):   # keel, spine, nacelle bottoms
        pts = [q for q in (skin(x, z, upper) for x in xs) if q]
        add_poly(pts, body)
    for x in np.arange(-8.5, 9.01, 1.5):                                          # lower-skin cross-sections
        pts = [q for q in (skin(x, z) for z in np.arange(-2.0, 2.01, 0.25)) if q]
        add_poly(pts, body)

    for n, (c, sz) in cells.items():                                              # thin parts: box edges
        if not n.startswith(THIN_PARTS):
            continue
        hx, hy, hz = sz[0] / 2, sz[1] / 2, sz[2] / 2
        corner = lambda i, j, k: (c[0] + i * hx, c[1] + j * hy, c[2] + k * hz)
        for i, j, k in ((1, 1, 1), (1, 1, -1), (1, -1, 1), (1, -1, -1)):
            segs.setdefault(n, []).append((corner(-1, j, k), corner(1, j, k)))      # along x
        for i, j, k in ((1, 1, 1), (-1, 1, 1), (1, 1, -1), (-1, 1, -1)):
            segs[n].append((corner(i, -1, k), corner(i, 1, k)))                    # along y
        for i, j, k in ((1, 1, 1), (-1, 1, 1), (1, -1, 1), (-1, -1, 1)):
            segs[n].append((corner(i, j, -1), corner(i, j, 1)))                    # along z

    for n, lst in segs.items():
        verts, edges = [], []
        for a_, b_ in lst:
            verts += [d2b(a_), d2b(b_)]; edges.append((len(verts) - 2, len(verts) - 1))
        me = bpy.data.meshes.new(n + "_lines"); me.from_pydata(verts, edges, [])
        ob = bpy.data.objects.new(n + ".002", me); COLL.objects.link(ob); ob.display_type = "WIRE"
        edm_type(ob, "COLLISION_LINE")
    print("  collision lines:", {n: len(v) for n, v in sorted(segs.items())})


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


# ================================================================ afterburner flames
# Plume behind each nozzle: outer flame, hot core and shock diamonds, additive self-illuminated (black = clear).
# Driven by the EFM's afterburner args (ed_fm_set_draw_args_v2: 28 = eng[0] left, 29 = eng[1] right): the plume
# scales from nothing at 0 to full length at 1, and its emissive value follows the same arg. It hangs under the
# nozzle mesh, so it follows thrust vectoring.
# OFF: DCS already draws its own afterburner effect from SU57.lua engines_nozzles (exhaust_length_ab); with both
# the flames doubled up in game. Kept for reference (it follows TVC, the DCS effect does not).
MESH_FLAMES = False
AB_ARGS = {"L": 28, "R": 29}
AB_LEN = 3.4          # outer plume length behind the nozzle exit (m), full afterburner
NOZ_XEXIT, NOZ_Y, NOZ_Z = G.NOZZLE["x_exit"], G.NOZZLE["y"], G.NOZZLE["z"]


def flame_image():
    """256 (along) x 64 (around) gradient: white-yellow at the exit, orange, then fading through dim red."""
    n_u, n_v = 64, 256
    px = []
    for j in range(n_v):              # Blender images: row 0 = bottom = v 0 = nozzle exit
        t = j / (n_v - 1)
        a = (1 - t) ** 1.6
        r, g, b = 1.0, 0.55 + 0.4 * (1 - t) ** 3, 0.18 + 0.6 * (1 - t) ** 6
        for i in range(n_u):
            flick = 0.85 + 0.15 * math.sin(i / n_u * 2 * math.pi * 5 + t * 9)
            px += [r * a * flick, g * a * flick, b * a * flick, 1.0]
    return save_png("su57_ab_flame", paths.MOD_TEXTURES, n_u, n_v, px, alpha=False)


def flame_material(side, arg):
    m, g = new_material(f"SU57_AB_{side}")
    if g is None:
        return m
    img = bpy.data.images.get("su57_ab_flame") or flame_image()
    link_image(m, g, img, "Base Color")
    link_image(m, g, img, "Emissive")
    tr = g.inputs.get("Transparency")
    if tr is not None:
        try:
            tr.default_value = "SUM_BLENDING_SI"
        except Exception as exc:
            TODO.append(f"{m.name}: transparency not set ({exc})")
    set_enum(g, ("SUM_BLENDING_SI", "SHADOW_CASTER_NO", "TWO_SIDED_YES"))
    ev = g.inputs.get("Emissive Value")
    if ev is not None:
        nt = m.node_tree
        nt.animation_data_create(); nt.animation_data.action = bpy.data.actions.new(f"{arg}_{m.name}_glow")
        for fr, v in ((100, 0.0), (200, 3.0)):
            ev.default_value = v; ev.keyframe_insert("default_value", frame=fr)
    else:
        TODO.append(f"{m.name}: no 'Emissive Value' input")
    return m


def cone_mesh(bm, uv, x0, x1, r0, r1, seg=20, rings=8, v0=0.0, v1=1.0):
    """Open cone along -x (DCS) from x0 (radius r0) to x1 (radius r1), Blender frame verts, uv v along length."""
    rows = []
    for k in range(rings + 1):
        t = k / rings
        x = x0 + (x1 - x0) * t; r = r0 + (r1 - r0) * t
        rows.append([bm.verts.new(d2b((x, r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg))))
                     for i in range(seg + 1)])
    for k in range(rings):
        for i in range(seg):
            f = bm.faces.new((rows[k][i], rows[k][i + 1], rows[k + 1][i + 1], rows[k + 1][i]))
            for loop, (a, b) in zip(f.loops, ((i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1))):
                loop[uv].uv = (a / seg, v0 + (v1 - v0) * b / rings)


def add_afterburner(objs):
    for side, arg in AB_ARGS.items():
        noz = objs[f"Nozzle_{side}"]
        piv = b2d(noz.parent.location if noz.parent else noz.location)   # yaw empty sits on the pivot (add_tvc)
        z = -NOZ_Z if side == "L" else NOZ_Z
        xe = NOZ_XEXIT - piv[0]                    # exit, relative to the nozzle pivot
        y, zz = NOZ_Y - piv[1], z - piv[2]
        me = bpy.data.meshes.new(f"AB_Flame_{side}"); bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap")
        cone_mesh(bm, uv, 0.0, -AB_LEN, 0.30, 0.10)                        # outer plume
        cone_mesh(bm, uv, 0.0, -AB_LEN * 0.45, 0.24, 0.03, v1=0.6)         # hot core
        for k in range(5):                                                  # shock diamonds
            xc = -0.35 - k * 0.52; h = 0.20 - k * 0.025; r = 0.13 - k * 0.012
            cone_mesh(bm, uv, xc + h, xc, 0.02, r, seg=12, rings=2, v0=0.05 + 0.1 * k, v1=0.1 + 0.1 * k)
            cone_mesh(bm, uv, xc, xc - h, r, 0.02, seg=12, rings=2, v0=0.1 + 0.1 * k, v1=0.15 + 0.1 * k)
        bm.to_mesh(me); bm.free()
        me.materials.append(flame_material(side, arg))
        ob = bpy.data.objects.new(f"AB_Flame_{side}", me); EXPORT.objects.link(ob)
        ob.EDMProps.EMISSIVE_ARG = arg            # the material's keyed 'Emissive Value' follows this arg
        ob.parent = noz; ob.location = d2b((xe, y, zz))
        ob.animation_data_create(); ob.animation_data.action = bpy.data.actions.new(f"{arg}_{ob.name}")
        for fr, sc in ((100, (0.02, 0.3, 0.3)), (200, (1.0, 1.0, 1.0))):   # x = along the plume (Blender x = DCS x)
            ob.scale = sc; ob.keyframe_insert("scale", frame=fr)
        ob.scale = (0.02, 0.3, 0.3)


# ================================================================ drag chute
# Cruciform-like landing chute (roadmap FM-12), drawn as a round canopy ~4.6 m across on 12 risers, 14 m behind
# the tail container between the nozzles. Arg 35 (EFM.cpp FM_CHUTE_ARG): 0 = stowed (scaled to nothing),
# the risers pay out first (0..0.4), then the canopy inflates; 1 = fully open. Gone again after jettison.
CHUTE_ARG = 35
CHUTE_ATTACH = (-10.2, 0.25, 0.0)      # DCS frame; = data::chute_attach in SU57_EFM/src/Data.h
CHUTE_RISER, CHUTE_R = 14.0, 2.3


def add_chute():
    me = bpy.data.meshes.new("Drag_Chute"); bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap")
    x0 = -CHUTE_RISER
    cone_mesh(bm, uv, x0, x0 - 1.0, CHUTE_R, CHUTE_R * 0.75, seg=24, rings=3, v0=0.0, v1=0.6)   # skirt to crown
    cone_mesh(bm, uv, x0 - 1.0, x0 - 1.6, CHUTE_R * 0.75, 0.25, seg=24, rings=2, v0=0.6, v1=1.0)
    w = 0.025
    for i in range(12):                                   # risers: thin ribbons from the attach point to the skirt
        a = 2 * math.pi * i / 12
        c, s = math.cos(a), math.sin(a)
        p = [(0, -w * s, w * c), (0, w * s, -w * c),
             (x0, CHUTE_R * c + w * s, CHUTE_R * s - w * c), (x0, CHUTE_R * c - w * s, CHUTE_R * s + w * c)]
        vs = [bm.verts.new(d2b(q)) for q in p]
        f = bm.faces.new((vs[0], vs[1], vs[2], vs[3]))
        for loop, t in zip(f.loops, ((0, 0), (0.05, 0), (0.05, 1), (0, 1))): loop[uv].uv = t
    bm.to_mesh(me); bm.free()
    me.materials.append(MATS["SU57_Chute"])
    ob = bpy.data.objects.new("Drag_Chute", me); EXPORT.objects.link(ob)
    ob.parent = ROOT; ob.location = d2b(CHUTE_ATTACH)
    ob.EDMProps.TWO_SIDED = True
    ob.animation_data_create(); ob.animation_data.action = bpy.data.actions.new(f"{CHUTE_ARG}_{ob.name}")
    for fr, sc in ((100, (0.001, 0.001, 0.001)), (140, (1.0, 0.08, 0.08)), (200, (1.0, 1.0, 1.0))):
        ob.scale = sc; ob.keyframe_insert("scale", frame=fr)       # Blender x = DCS x (along the risers)
    ob.scale = (0.001, 0.001, 0.001)


# ================================================================ refuelling probe (roadmap FM-9c)
# Retractable probe left of the nose, ahead of the windscreen. Arg 22 (EFM.cpp, 4 s travel): 0 = lying inside the nose,
# 1 = raised. The raised tip is SU57.lua's air_refuel_receptacle_pos; keep both in sync.
PROBE_ARG = 22
PROBE_HINGE, PROBE_LEN = (6.75, 0.25, -0.50), 1.2       # DCS frame
PROBE_DOWN, PROBE_UP = -17.0, 42.0                       # deg above the x axis


def add_probe():
    piv = bpy.data.objects.new("Probe_Pivot", None); piv.location = d2b(PROBE_HINGE); piv.parent = ROOT
    EXPORT.objects.link(piv)
    lie = (0, math.pi / 2, 0)                            # cylinder axis along Blender / DCS x
    for nm, r, x0, x1, mat in (("Arm", 0.042, -0.05, 0.80, "SU57_Strut"), ("Neck", 0.028, 0.78, 1.06, "SU57_Hub"),
                               ("Tip", 0.045, 1.04, PROBE_LEN, "SU57_Strut")):
        prim("Probe_" + nm, "cyl", (r, x1 - x0), ((x0 + x1) / 2, 0, 0), lie, piv, MATS[mat])
    s = rotation_sign((PROBE_HINGE[0] + 1, PROBE_HINGE[1], PROBE_HINGE[2]), PROBE_HINGE, (0, 0, 1), (0, 1, 0))
    key_arg(piv, PROBE_ARG, d2b((0, 0, 1)),
            lambda a: s * math.radians(PROBE_DOWN + (PROBE_UP - PROBE_DOWN) * max(a, 0)), (100, 200))


# ================================================================ damage states (roadmap EX-7)
# Scorched, ragged patches that grow on the skin with each damage argument of SU57.lua's Damage table (arg 0 = hidden).
# cell: (arg, centre x, z (DCS), radius, sides: "t" top, "b" bottom, or "s" = outer side of the fins)
DAMAGE = {
    "NOSE_CENTER": (146, 8.6, 0.15, 0.30, "tb"), "NOSE_BOTTOM": (148, 7.9, 0.0, 0.28, "b"),
    "COCKPIT": (65, 4.55, 0.62, 0.22, "t"), "FUSELAGE_L": (154, 2.2, -1.05, 0.45, "t"),
    "FUSELAGE_R": (153, 2.2, 1.05, 0.45, "t"), "FUSELAGE_BOTTOM": (152, -2.15, 0.0, 0.16, "b"),
    "ENGINE_L": (167, -1.2, -1.45, 0.45, "t"), "ENGINE_R": (161, -1.2, 1.45, 0.45, "t"),
    "ENGINE_L_OUT": (168, -5.6, -1.45, 0.50, "tb"), "ENGINE_R_OUT": (162, -5.6, 1.45, 0.50, "tb"),
    "WING_L_OUT": (223, -4.6, -5.7, 0.50, "tb"), "WING_R_OUT": (213, -4.6, 5.7, 0.50, "tb"),
    "WING_L_IN": (225, -3.0, -3.9, 0.65, "tb"), "WING_R_IN": (215, -3.0, 3.9, 0.65, "tb"),
    "FLAP_L": (228, -5.85, -4.0, 0.26, "tb"), "FLAP_R": (218, -5.85, 4.0, 0.26, "tb"),
    "FIN_L": (244, -6.5, 1.5, 0.40, "s"), "FIN_R": (241, -6.5, 1.5, 0.40, "s"),          # 2nd number = height y
    "ELEVATOR_L": (240, -8.0, -3.6, 0.45, "tb"), "ELEVATOR_R": (238, -8.0, 3.6, 0.45, "tb"),
    "TAIL": (159, -8.6, 0.12, 0.22, "t"),
}


def add_damage(objs):
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    trees = []
    for ob in objs.values():
        if "Glass" in ob.name or "Cockpit" in ob.name or "Intake" in ob.name: continue
        inv = ob.matrix_world.inverted()
        trees.append((ob, BVHTree.FromObject(ob, dg), inv, inv.to_3x3(), ob.matrix_world.copy()))

    def hit(o, d):
        best = None
        for ob, tree, inv, inv3, mw in trees:
            p, n, _, dist = tree.ray_cast(inv @ o, (inv3 @ d).normalized())
            if p is not None and (best is None or dist < best[0]): best = (dist, mw @ p, ob)
        return best

    import random
    rnd = random.Random(57); made = 0; seg = 14
    for cell, (arg, cx, c2, rad, sides) in DAMAGE.items():
        for k in sides:
            sg = -1 if cell.endswith("_L") else 1
            if k == "s": base, ray, e2 = (cx, c2, sg * 5.0), (0, 0, -sg), (0, 1, 0)
            else: base, ray, e2 = (cx, 4.0 if k == "t" else -4.0, c2), (0, -1 if k == "t" else 1, 0), (0, 0, 1)
            o0, d = d2b(base), d2b(ray); u, v = d2b((1, 0, 0)), d2b(e2)
            c = hit(o0, d)
            if c is None:
                print("damage patch without a surface:", cell, k); continue
            owner, pts = c[2], [c[1]]
            jag = [rnd.uniform(0.62, 1.0) for _ in range(seg)]
            for ring, fr in ((0, 0.45), (1, 1.0)):
                for i in range(seg):
                    a = 2 * math.pi * i / seg; r = rad * fr * jag[(i * (3 - 2 * ring)) % seg]
                    h = hit(o0 + u * (r * 1.35 * math.cos(a)) + v * (r * math.sin(a)), d)
                    # off the edge of the part, or onto something far behind it: stay at the centre's height
                    p = h[1] if h and abs(h[0] - c[0]) < 0.12 else None
                    pts.append(p if p else c[1] + (u * math.cos(a) * 1.35 + v * math.sin(a)) * 0.02)
            for name, mat, lift, idx in (("Burn", "SU57_Soot", 0.006, 1), ("Hole", "SU57_Hole", 0.012, 0)):
                rim = [pts[1 + idx * seg + i] for i in range(seg)]
                vs = [c[1] - d * lift] + [p - d * lift for p in rim]
                inv = owner.matrix_world.inverted(); org = c[1]
                me = bpy.data.meshes.new(f"Dmg_{cell}_{k}_{name}")
                me.from_pydata([inv.to_3x3() @ (q - org) for q in vs], [], [(0, 1 + i, 1 + (i + 1) % seg) for i in range(seg)])
                me.update()
                nd = inv.to_3x3() @ (-d)
                for poly in me.polygons:
                    if poly.normal.dot(nd) < 0: poly.flip()
                me.update(); uv = me.uv_layers.new(name="UVMap")
                for l in uv.data: l.uv = (0.5, 0.5)
                me.materials.append(MATS[mat])
                ob = bpy.data.objects.new(me.name, me); EXPORT.objects.link(ob)
                ob.parent = owner; ob.location = inv @ org
                ob.animation_data_create(); ob.animation_data.action = bpy.data.actions.new(f"{arg}_{ob.name}")
                for fr, sc in ((100, 0.001), (200, 1.0)):
                    ob.scale = (sc, sc, sc); ob.keyframe_insert("scale", frame=fr)
                ob.scale = (0.001,) * 3; made += 1
    print("=== damage patches:", made)


# ================================================================ main
LODS = [("Su-57_lod1.edm", 0.30), ("Su-57_lod2.edm", 0.30)]   # file, decimate ratio (cumulative: lod2 ~9%)


def export_lods(scene):
    """Lower-detail copies for distance (Su-57.lods lists them like the stock C-101EB.lods). Collision lines and
    shells are left out (they live in Su-57-collision.edm); animations, lights and connectors are kept."""
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not argv:
        return
    folder = os.path.dirname(os.path.abspath(argv[0]))
    exp, coll = bpy.data.collections["Export"], bpy.data.collections["Collision"]   # reloaded file: fresh data
    for ob in list(coll.all_objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for fn, ratio in LODS:
        for ob in exp.all_objects:
            if ob.type != "MESH" or len(ob.data.polygons) < 40 or ob.name.startswith("AB_Flame"):
                continue
            if ob.data.users > 1:
                ob.data = ob.data.copy()
            mod = ob.modifiers.new("lod", "DECIMATE"); mod.ratio = ratio; mod.use_collapse_triangulate = True
            with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
                bpy.ops.object.modifier_apply(modifier=mod.name)
        out = os.path.join(folder, fn)
        scene.edm_export_path = out
        print("=== EDM LOD export:", out, bpy.ops.edm.export(filepath=out),
              sum(len(o.data.polygons) for o in exp.all_objects if o.type == "MESH"), "faces")


def export_collision(scene):
    """Second export, after the full model: SU57/Shapes/Su-57-collision.edm with only the collision shells and the
    bounding / user boxes, next to the main .edm. Stock aircraft ship collision this way (A-10-COLLISION.edm,
    C-101-COLLISION.edm), named in <shape>.lods as collision_shell (SU57/Shapes/Su-57.lods). Runs only when an
    output path is given on the command line, like export_from_argv; the saved .blend keeps the full model."""
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not argv:
        return
    out = os.path.join(os.path.dirname(os.path.abspath(argv[0])), "Su-57-collision.edm")
    keep = set(COLL.objects) | {bpy.data.objects[nm] for nm, _, _ in BOXES if nm in bpy.data.objects}
    for ob in list(EXPORT.all_objects):
        if ob not in keep:
            bpy.data.objects.remove(ob, do_unlink=True)
    scene.edm_export_path = out
    print("=== EDM collision export:", out, bpy.ops.edm.export(filepath=out))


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
    if MESH_FLAMES:
        add_afterburner(objs)

    gear = {name: add_gear(name, *spec) for name, spec in GEAR.items()}
    add_doors()
    add_chute()
    add_probe()
    add_damage(objs)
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
    export_collision(scene)        # deletes the visual parts
    bpy.ops.wm.open_mainfile(filepath=BLEND)   # back to the full model
    export_lods(bpy.context.scene)


main()
