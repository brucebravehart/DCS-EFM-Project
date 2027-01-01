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
  * weapon bay doors (args 26 front main bay, 338 rear main bay, 27 side bays) with dark bay liners behind them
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
from exterior import geometry as G, details as DT, unwrap, make_mesh  # noqa: E402

OBJ = os.path.join(paths.SHAPES_SRC, "su57_base.obj")
BLEND = os.path.join(paths.SHAPES_SRC, "su57_edm_setup.blend")

# ================================================================ data tables
# Control surfaces: name prefix -> (deflection at arg = 1 in degrees, reference point on the part,
# direction that point moves for +arg (DCS frame), argument range)
SURF = {
    "Stab":     (20, "aft", (0, 1, 0), "sym"),    # +arg = trailing edge up (nose up)
    "Flaperon": (30, "aft", (0, -1, 0), "sym"),   # +arg = trailing edge down
    "Fin":      (25, "aft", (0, 0, 1), "sym"),    # +arg = trailing edge right
    "LEVCON":   (30, "fwd", (0, -1, 0), "lev"),   # 0..1 = leading edge down, below 0 = raised (take-off)
    "Wing_Slat": (24, "fwd", (0, -1, 0), "pos"),  # leading-edge flap, moves with the LEVCON (args 13, 14)
    "Canopy":   (32, "fwd", (0, 1, 0), "pos"),    # 0..1 = open (rear-hinged)
}
TVC_DEG = 15                                      # nozzle deflection at arg = +-1
TVC_ARGS = {"L": (91, 93), "R": (92, 94)}         # side: (pitch arg, yaw arg)

GROUND_Y = -2.10   # DCS model y of the ground with the gear on the FM's static compression
# name: (retract arg, hinge DCS, wheel centre DCS, wheel radius, wheel width, steering arg)
GEAR = {
    "Nose":  (0, (3.60, 0.12, 0.0),    (3.41, GROUND_Y + 0.33, 0.0),    0.33, 0.17, 2),
    "Left":  (5, (-2.58, -0.16, -2.18), (-2.58, GROUND_Y + 0.50, -2.57),  0.50, 0.30, None),
    "Right": (3, (-2.58, -0.16, 2.18),  (-2.58, GROUND_Y + 0.50, 2.57),   0.50, 0.30, None),
}
WHEEL_ROLL = {"Nose": 76, "Left": 77, "Right": 78}    # arg_wheel_rotation in FM/config.lua, 0..1 = one turn
# Shock absorbers: name: (DCS amortizer arg, stroke in m), the arg_amortizer / amortizer_max_length of each leg in
# FM/config.lua. DCS writes 0 = fully extended (the modelled wheel position: config pos = wheel centre + stroke)
# .. 1 = compressed by the whole stroke; the oleo and the wheel move up the strut by arg x stroke.
SHOCK = {"Nose": (1, 0.45), "Left": (6, 0.40), "Right": (4, 0.40)}

# Doors: panels that follow the lower skin (geometry.section_surfaces) a few mm below it, hinged along x.
# Outlines match the serrated door outlines painted by make_textures.py. Bays: arg 0 = closed, 1 = open
# (FM_BAY_* from the FM). Gear doors open during the first 15% of the gear arg and stay open while down.
# (name, arg, kind, x fwd, x aft, z of the hinge edge, z of the free edge, opening angle deg)
# Main bays: two tandem bays between the nacelles, 4.6 m long each (a Kh-58UShK is 4.2 m), real cavities cut into the
# fuselage (MAIN_BAYS). Side bays: in the fairings under the wing roots beside the nacelles (SIDE_FAIRING), doors
# on the fairing bottom ("side": flat at the fairing floor instead of following the skin).
MAIN_BAYS = [(2.50, -2.07), (-2.83, -7.39)]       # (x fwd, x aft) of each main bay
BAY_HALF = 0.57                                    # half width of the main bays
BAY_TOP = 0.20                                     # DCS y of the main bay ceiling
# The fairing itself is geometry.fairing_y.
DOORS = [
    ("Door_MainBay_FL", 26, "bay", 2.54, -2.11, -0.57, -0.003, 95),
    ("Door_MainBay_FR", 26, "bay", 2.54, -2.11, 0.57, 0.003, 95),
    ("Door_MainBay_RL", 338, "bay", -2.79, -7.43, -0.57, -0.003, 95),
    ("Door_MainBay_RR", 338, "bay", -2.79, -7.43, 0.57, 0.003, 95),
    ("Door_SideBay_L", 27, "side", 1.50, -1.47, -2.50, -2.95, 75),     # hinged on the inboard edge (photo of 054)
    ("Door_SideBay_R", 27, "side", 1.50, -1.47,  2.50,  2.95, 75),
    ("Door_NoseGear_L", 0, "nose", 5.55, 4.13, -0.31, -0.005, 95),      # closes again behind the extended leg
    ("Door_NoseGear_R", 0, "nose", 5.55, 4.13,  0.31,  0.005, 95),
    ("Door_NoseLeg_L", 0, "noseleg", 4.12, 3.56, -0.31, -0.005, 95),       # small pair behind them: stays open with the leg down
    ("Door_NoseLeg_R", 0, "noseleg", 4.12, 3.56,  0.31,  0.005, 95),
    ("Door_MainGear_L", 5, "maingear", -0.25, -2.95, -2.46, -1.80, 132),
    ("Door_MainGear_R", 3, "maingear", -0.25, -2.95,  2.46,  1.80, 132),
]
DOOR_GAP = 0.005     # door skin below the fuselage skin (m)
WELL_GAP = 0.003     # dark bay / wheel-well liner, between the skin and the closed door
WELLS = [            # (name, x fwd, x aft, z0, z1): shown through the open doors
    ("Well_NoseGear", 5.54, 3.57, -0.30, 0.30),
]

# Connectors (DCS frame). Pylon numbers match SU57.lua's Pylons table.
CONNECTORS = {f"Pylon{n}": xyz for n, xyz in enumerate([
    (-3.27, -0.42, -5.00), (-2.36, -0.46, -3.90), (-1.20, -1.33, -1.28), (-0.01, -0.08, -2.67),
    (0.20, 0.05, -0.29), (-5.10, 0.05, -0.29), (-5.10, 0.05, 0.29), (0.20, 0.05, 0.29),
    (-0.01, -0.08, 2.67), (-1.20, -1.33, 1.28), (-2.36, -0.46, 3.90), (-3.27, -0.42, 5.00)], 1)}
# Wing pylons, shown by their argument (307 + station) while a store is loaded: station: (length, y inside the wing skin)
WING_PYLONS = {1: (1.60, -0.07), 2: (2.00, -0.08), 3: (2.20, -0.93), 10: (2.20, -0.93), 11: (2.00, -0.08), 12: (1.60, -0.07)}
# Bay stations (4-9) are recessed: the store (launch rail + missile, about 0.3 m below the attach point) hangs
# inside the cavity / fairing with the doors closed. Raise or lower their y here if a store pokes through.
CONNECTORS.update({
    "Gun_point": (3.90, 0.10, 0.96),          # GSh-30-1 at the right LEVCON root
    "BANO_L": (-4.75, -0.05, -7.00), "BANO_R": (-4.75, -0.05, 7.00), "BANO_T": (-10.08, 0.06, 0.00),
    "BANO_1": (-1.00, 0.52, 0.00), "MAIN_SPOT_PTR": (3.60, -0.90, 0.0),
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
    "FIN_L_TOP":           ((-6.05,  1.35, -2.95), (2.8, 2.0, 0.8)),   # 39
    "FIN_R_TOP":           ((-6.05,  1.35,  2.95), (2.8, 2.0, 0.8)),   # 40
    "ELEVATOR_L_IN":       ((-7.20, -0.05, -3.80), (3.0, 0.2, 2.6)),   # 51
    "ELEVATOR_R_IN":       ((-7.20, -0.05,  3.80), (3.0, 0.2, 2.6)),   # 52
    "TAIL":                ((-8.30,  0.10,  0.00), (2.6, 0.6, 1.4)),   # 55
    "WHEEL_F":             (( 3.41, GROUND_Y + 0.33,  0.00), (0.66, 0.66, 0.50)),   # 83
    "WHEEL_L":             ((-2.58, GROUND_Y + 0.50, -2.57), (0.90, 0.90, 0.30)),   # 84
    "WHEEL_R":             ((-2.58, GROUND_Y + 0.50,  2.57), (0.90, 0.90, 0.30)),   # 85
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
    ("Light_Nav_L",     190, [(-3.62, -0.07, -6.40)], "red",    0.35),
    ("Light_Nav_R",     191, [(-3.62, -0.07,  6.40)], "green",  0.35),
    ("Light_Tail",      192, [(-7.12, 1.52, -2.98)], "white",  0.30),
    ("Light_Strobe_T",  193, [(-1.50,  0.52,  0.00)], "strobe", 0.60),
    ("Light_Strobe_B",  194, [(-1.50, -0.68,  0.00)], "strobe", 0.60),
    ("Light_Formation", 195, [(6.30, -0.05, -0.86), (6.30, -0.05, 0.86), (-5.12, -0.05, -7.00), (-5.12, -0.05, 7.00),
                              (-6.43, 1.34, -2.95), (-6.43, 1.34, 2.95)], "form", 0.25),
]
NOSE_GEAR_LIGHTS = [   # ride on the nose gear strut (positions relative to its hinge, gear down)
    ("Light_Taxi",    200, [(3.60, -0.90, -0.135)], "land", 0.50),
    ("Light_Landing", 208, [(3.60, -0.90,  0.135)], "land", 0.90),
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


TILE = 0.5                                         # m covered by one repeat of a tiled surface (box_uv)
TILED = {"strut": "cast", "hub": "cast", "steel": "metal", "tire": "rubber", "well": "ribs", "paintlight": "paint", "paintbelly": "paint",
         "paintdark": "paint", "white": "paint", "primer": "paint", "chute": "cloth", "soot": "paint"}


def tile_maps(kind, rgb, rough, metal, seed, n=512):
    """Seamless surface: (colour, occlusion/roughness/metal, normal), arrays n x n x 3."""
    r = np.random.default_rng(seed); f = np.hypot(np.fft.fftfreq(n)[:, None], np.fft.rfftfreq(n)[None]); fy, fx = np.abs(np.fft.fftfreq(n))[:, None], np.fft.rfftfreq(n)[None]
    def noise(size, sx=1.0):                       # smooth periodic noise with grains of about `size` pixels, sx = stretch along u
        k = np.exp(-((np.hypot(fx * sx, fy) if sx != 1 else f) * size) ** 2 * 6); a = np.fft.irfft2(np.fft.rfft2(r.standard_normal((n, n))) * k, (n, n)); return a / a.std()
    big, mid, fine = noise(120), noise(28), noise(2.5); h = np.zeros((n, n)); ao = np.ones((n, n)); v = 1 + .045 * big + .035 * mid + .015 * fine; ro = rough + .05 * big + .04 * mid; me = np.full((n, n), float(metal)); px = 0.5 / n
    if kind == "ribs":                             # sheet metal bay: stiffeners, rivet rows, lightening pads
        y, x = np.mgrid[:n, :n] / n; rib = np.exp(-(((x * 4) % 1 - .5) / .075) ** 6) + np.exp(-(((y * 2) % 1 - .5) / .035) ** 6); h += .006 * np.clip(rib, 0, 1)
        d = np.hypot(((x * 4) % 1 - .5) * .125, ((y * 16) % 1 - .5) * .03125); h += .0012 * np.clip(1 - d / .004, 0, 1); edge = np.clip(rib, 0, 1) * (1 - np.clip(rib, 0, 1)) * 4; ao -= .45 * edge; v -= .22 * edge; v -= .10 * np.clip(mid - .6, 0, 1)
    elif kind == "cast": h += .00012 * fine + .00015 * noise(6); v -= .30 * np.clip(noise(16) - 1.3, 0, 1); ro += .12 * np.clip(mid, 0, 1)
    elif kind == "metal": h += .00004 * noise(2.2, .05); v += .05 * noise(2.2, .05); ro += .04 * noise(3, .1)
    elif kind == "rubber": h += .00022 * fine; dust = np.clip(big * .5 + mid * .4, 0, 1); v += .9 * dust; ro += .05 * dust
    elif kind == "cloth": y, x = np.mgrid[:n, :n]; h += .0003 * np.sin(x * math.pi / 4) * np.sin(y * math.pi / 4) + .002 * noise(60)
    else:                                          # paint: orange peel, a few scratches down to the primer
        h += .00005 * fine + .00008 * noise(9); v = 1 + .014 * big + .010 * mid + .008 * fine; s = np.clip(noise(1.6, .03) - 3.1, 0, 1) * (mid > .8); v -= .25 * s; ro -= .1 * s
    gy, gx = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * px), (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * px); nm = np.dstack([-gx, -gy, np.ones_like(h)]); nm /= np.linalg.norm(nm, axis=2, keepdims=True)
    return np.clip(np.array(rgb) * v[..., None], 0, 1), np.clip(np.dstack([ao, np.clip(ro, .06, 1), me]), 0, 1), nm * .5 + .5


def box_uv(ob):
    """Project a small part's faces along their main axis, so that a tiled surface keeps its scale."""
    me = ob.data; uv = me.uv_layers[0].data if me.uv_layers else me.uv_layers.new(name="UVMap").data
    for p in me.polygons:
        a = max(range(3), key=lambda i: abs(p.normal[i])); i, j = ((1, 2), (0, 2), (0, 1))[a]
        for l in p.loop_indices: c = me.vertices[me.loops[l].vertex_index].co; uv[l].uv = (c[i] / TILE, c[j] / TILE)


def sheet_material(name, folder, base):
    """EDM material on existing <base>_{diff,nrm,RoughMet}.dds sheets (pilot, cockpit)."""
    m, g = new_material(name)
    for suf, sock in (("diff", "Base Color"), ("RoughMet", "RoughMet (Non-Color)"), ("nrm", "Normal (Non-Color)")):
        im = bpy.data.images.load(os.path.join(folder, f"{base}_{suf}.dds"), check_existing=True)
        if suf != "diff": im.colorspace_settings.name = "Non-Color"
        link_image(m, g, im, sock)
    m["su57_tex"] = base; return m


def solid_material(name, rgb, rough=0.6, metal=0.0):
    """Material of the small parts, PNGs in SU57/Textures: a repeating painted surface with relief for the kinds in TILED,
    one flat colour for the rest."""
    m, g = new_material(name); kind = TILED.get(name.replace("su57_", ""))
    if kind:
        col, rm_, nm = tile_maps(kind, rgb, rough, metal, sum(map(ord, name))); n = col.shape[0]; px = lambda a: np.dstack([a, np.ones((n, n))]).astype(np.float32).ravel()
        base, rm, nr = save_png(name, paths.MOD_TEXTURES, n, n, px(col), False), save_png(name + "_RoughMet", paths.MOD_TEXTURES, n, n, px(rm_), False), save_png(name + "_nrm", paths.MOD_TEXTURES, n, n, px(nm), False)
        nr.colorspace_settings.name = "Non-Color"; link_image(m, g, nr, "Normal (Non-Color)"); m["su57_tex"] = name
    else: base, rm = solid_image(name, paths.MOD_TEXTURES, rgb), solid_image(name + "_RoughMet", paths.MOD_TEXTURES, (1.0, rough, metal))
    rm.colorspace_settings.name = "Non-Color"; link_image(m, g, base, "Base Color"); link_image(m, g, rm, "RoughMet (Non-Color)")
    m["su57"] = (*rgb, rough, metal)                       # read by tools/exterior/render_photo.py
    return m


# name: (sRGB colour, roughness, metallic) of the small parts built by details.py
SOLIDS = {
    "SU57_Tire": ((0.055, 0.055, 0.058), 0.85, 0.0), "SU57_Strut": ((0.17, 0.18, 0.18), 0.50, 0.3),
    "SU57_Hub": ((0.70, 0.70, 0.68), 0.38, 0.35), "SU57_Steel": ((0.74, 0.75, 0.76), 0.18, 1.0),
    "SU57_Dark": ((0.05, 0.05, 0.055), 0.8, 0.0), "SU57_White": ((0.88, 0.88, 0.86), 0.35, 0.0),
    "SU57_Primer": ((0.62, 0.68, 0.68), 0.5, 0.0), "SU57_Lens": ((0.85, 0.88, 0.90), 0.05, 0.6),
    "SU57_Sensor": ((0.62, 0.64, 0.64), 0.12, 0.8), "SU57_StripeRed": ((0.60, 0.12, 0.10), 0.5, 0.0), "SU57_StripeOrange": ((0.90, 0.62, 0.14), 0.5, 0.0), "SU57_Vent": ((0.40, 0.41, 0.42), 0.6, 0.0), "SU57_PaintLight": ((0.745, 0.76, 0.76), 0.45, 0.0), "SU57_PaintBelly": ((0.31, 0.32, 0.37), 0.5, 0.0),
    "SU57_Ramp": ((0.17, 0.185, 0.18), 0.5, 0.0), "SU57_RampPatch": ((0.105, 0.118, 0.115), 0.6, 0.0),
    "SU57_PaintDark": ((0.20, 0.30, 0.34), 0.45, 0.0), "SU57_CptBlack": ((0.045, 0.047, 0.05), 0.75, 0.0),
    "SU57_CptPanel": ((0.09, 0.12, 0.13), 0.6, 0.0), "SU57_CptScreen": ((0.02, 0.05, 0.05), 0.12, 0.0),
    "SU57_Seat": ((0.20, 0.21, 0.17), 0.9, 0.0), "SU57_SeatFrame": ((0.10, 0.11, 0.115), 0.5, 0.3),
    "SU57_Suit": ((0.22, 0.27, 0.22), 0.9, 0.0), "SU57_Visor": ((0.03, 0.03, 0.035), 0.06, 0.3),
    "SU57_Well": ((0.52, 0.55, 0.53), 0.6, 0.0), "SU57_Soot": ((0.045, 0.042, 0.04), 0.9, 0.0),
    "SU57_Fan": ((0.50, 0.51, 0.53), 0.32, 0.75), "SU57_FanCase": ((0.36, 0.37, 0.38), 0.45, 0.4), "SU57_Turbine": ((0.36, 0.29, 0.23), 0.5, 0.6),
    "SU57_Hole": ((0.008, 0.008, 0.008), 1.0, 0.0), "SU57_Chute": ((0.86, 0.84, 0.78), 0.9, 0.0),
}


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
    MATS["SU57_Wings"] = livery_material("SU57_Wings", "su57_wings_diff", "su57_wings_nrm", "su57_wings_RoughMet")
    MATS["SU57_Nozzle"] = livery_material("SU57_Nozzle", "su57_nozzle_diff", "su57_nozzle_nrm", "su57_nozzle_RoughMet")
    MATS["SU57_Glass"] = glass = livery_material("SU57_Glass", None, glass=True)
    node = next((n for n in glass.node_tree.nodes if n.bl_idname == "EdmGlassShaderNodeType"), None)
    setup_glass(glass, node, (0.95, 0.92, 0.80), paths.MOD_TEXTURES, "su57_glass_dirt")   # light gold tint
    for name, (rgb, rough, metal) in SOLIDS.items():
        MATS[name] = solid_material(name.lower().replace("su57_", "su57_"), rgb, rough, metal)
    MATS["SU57_HudGlass"] = MATS["SU57_Glass"]
    MATS["SU57_Pilot"] = sheet_material("SU57_Pilot", paths.MOD_TEXTURES, "su57_pilot")
    for k in ("atlas0", "atlas1", "plates"): MATS["su57_cpt_" + k] = sheet_material("SU57_Cpt_" + k, paths.COCKPIT_TEX, "su57_cpt_" + k)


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
    if name.startswith("Duct"):                                # seen from inside: normals point to the duct's axis
        c = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
        flip = [f for f in bm.faces if (f.normal.x < 0 if abs(f.normal.x) > 0.95 else
                f.normal.yz.dot(f.calc_center_median().yz - c.yz) > 0)]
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
    wings = p["name"].startswith(("Wing_", "Flaperon", "Stab", "Fin_", "LEVCON"))
    me.materials.append(MATS["SU57_Wings" if wings else p["mat"]]); me.update()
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
    elif rng == "lev":
        key_arg(ob, p["arg"], ax, lambda a: s * math.radians(maxdeg) * a, (50, 100, 200))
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


def detail_object(name, m, origin_dcs=(0, 0, 0), parent=None):
    """One object per material from a details.M mesh (the exporter wants a single material per object)."""
    obs = []
    for mat in sorted(set(m.m)):
        fs = [f for f, k in zip(m.f, m.m) if k == mat]; used = sorted({i for f in fs for i in f}); at = {v: i for i, v in enumerate(used)}
        me = bpy.data.meshes.new(f"{name}_{mat[5:]}")
        me.from_pydata([d2b(m.v[i]) for i in used], [], [[at[i] for i in f] for f in fs]); me.update()
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me); bm.free()
        uv = me.uv_layers.new(name="UVMap")
        for l in uv.data: l.uv = (0.5, 0.5)
        me.materials.append(MATS[mat]); split_sharp(me, 35)
        ob = bpy.data.objects.new(me.name, me); ob.location = d2b(origin_dcs); ob.parent = parent or ROOT
        EXPORT.objects.link(ob); obs.append(ob)
        if mat in ("SU57_HudGlass", "SU57_CptBlack", "SU57_CptPanel"): ob.EDMProps.TWO_SIDED = True
    return obs


def split_sharp(me, deg, chine=False):
    """Smooth shading with hard edges: split the mesh along edges sharper than deg (works with any exporter)."""
    bm = bmesh.new(); bm.from_mesh(me); lim = math.radians(deg)
    bmesh.ops.split_edges(bm, edges=[e for e in bm.edges if len(e.link_faces) == 2 and (e.calc_face_angle(0) > lim or chine and on_chine(e))])
    for f in bm.faces: f.smooth = True
    bm.to_mesh(me); bm.free(); me.update()


def on_chine(e):
    """Edge running along the body's chine, ahead of the wing (sharp on the aircraft, too flat an angle for the limit)."""
    for v in e.verts:
        x, y, z = v.co.x, v.co.z, abs(v.co.y)
        if x < 2.2 or x > 9.95 or abs(z - G.fuselage_halfwidth(x)) > 0.004: return False
    return abs(e.verts[0].co.x - e.verts[1].co.x) > 0.01


def empty(name, loc_dcs, parent):
    e = bpy.data.objects.new(name, None); e.location = d2b(loc_dcs); e.parent = parent; EXPORT.objects.link(e); return e


def add_gear(name, arg, pivot_dcs, wheel_dcs, wheel_r, wheel_w, steer_arg=None):
    """Landing gear leg, retracting forward 90 deg (DCS gear arg: 1 = down and locked, 0 = up). The mains turn their
    wheel flat while folding. Everything below the cylinder slides up by the shock absorber arg (SHOCK)."""
    piv = empty(f"Gear_{name}", pivot_dcs, ROOT)
    dy = pivot_dcs[1] - wheel_dcs[1]; trail = wheel_dcs[0] - pivot_dcs[0]; dz = wheel_dcs[2] - pivot_dcs[2]; nose = name == "Nose"; sg = -1 if dz < 0 else 1
    fix = lambda m: m.mirrored() if sg < 0 else m
    detail_object(f"Gear_{name}_Leg", DT.nose_leg(dy, lambda x, z: float(G.section_surfaces(x, np.array([z]))[1][0])) if nose else fix(DT.main_leg(dy, abs(dz))), parent=piv)
    br = empty(f"Gear_{name}_Brace", (pivot_dcs[0] + DT.BRACE_X[nose], pivot_dcs[1] - (0.47 if nose else 0), pivot_dcs[2]), ROOT)      # folds up flat behind its hinge
    detail_object(f"Gear_{name}_BraceRod", DT.brace(nose), parent=br)
    key_arg(br, arg, Vector((0, 1, 0)), lambda a: math.radians(-20 if nose else 28) * (1 - max(a, 0)), (100, 200))
    s_arg, stroke = SHOCK[name]
    shock = empty(f"Gear_{name}_Shock", (0, 0, 0), piv)
    shock.animation_data_create()
    shock.animation_data.action = bpy.data.actions.new(f"{s_arg}_{shock.name}")   # leading number = DCS argument
    for fr, up in ((100, 0.0), (200, stroke)):
        shock.location = (0, 0, up); shock.keyframe_insert("location", frame=fr)
    shock.location = (0, 0, 0)
    if not nose:                # the strut is pulled in while it folds, so that the wheel ends behind the side bay
        fold = empty(f"Gear_{name}_Fold", (0, 0, 0), shock); fold.animation_data_create()
        fold.animation_data.action = bpy.data.actions.new(f"{arg}_{fold.name}")
        for fr, up in ((100, 0.92), (170, 0.0), (200, 0.0)):
            fold.location = (0, 0, up); fold.keyframe_insert("location", frame=fr)
        shock = fold
    detail_object(f"Gear_{name}_Slide", DT.nose_slide(dy) if nose else DT.main_slide(dy), parent=shock)
    hub = empty(f"Gear_{name}_Hub", (0, -dy, 0), shock)
    if steer_arg is not None:   # steering about the strut axis, +arg = wheel front to the right
        key_arg(hub, steer_arg, Vector((0, 0, 1)), lambda a: -math.radians(60) * a)
        detail_object(f"Gear_{name}_Fork", DT.nose_fork(wheel_r, wheel_w, trail), parent=hub)
        axle, w = (trail, 0, 0), DT.nose_wheels(wheel_r, wheel_w)
    else:                       # wheel turned flat under the folded leg
        key_arg(hub, arg, Vector((0, 0, 1)), lambda a: -sg * math.radians(90) * (1 - max(a, 0)), (100, 130, 165, 200))
        detail_object(f"Gear_{name}_Axle", fix(DT.main_axle(wheel_r, wheel_w, abs(dz))), parent=hub)
        axle, w = (0, 0, dz), fix(DT.wheel(DT.M(), (0, 0, 0), wheel_r, wheel_w))
    if steer_arg is None:       # the wheel slides in on its axle while it folds, to lie inside the shallow fairing
        tuck = empty(f"Gear_{name}_Tuck", (0, 0, 0), hub); tuck.animation_data_create()
        tuck.animation_data.action = bpy.data.actions.new(f"{arg}_{tuck.name}")
        for fr, k in ((100, 1.0), (145, 1.0), (180, 0.0), (200, 0.0)):
            tuck.location = d2b((0, 0, -sg * 0.45 * k)); tuck.keyframe_insert("location", frame=fr)
        hub = tuck
    roll = empty(f"Gear_{name}_Roll", axle, hub)
    key_arg(roll, WHEEL_ROLL[name], d2b((0, 0, 1)), lambda a: -2 * math.pi * max(a, 0), (100, 125, 150, 175, 200))
    detail_object(f"Gear_{name}_Wheel", w, parent=roll)
    key_arg(piv, arg, Vector((0, 1, 0)), lambda a: -math.radians(90) * (1 - max(a, 0)), (100, 200))
    return piv


def cut_intakes(fus):
    """Open the hull over the intake ducts and, at the back, the nacelles' end caps where the jet pipes pass through them:
    boolean difference with the duct / a cylinder, then drop the cutter's own faces."""
    N = G.NOZZLE; q = np.linspace(0, 2 * np.pi, 48, endpoint=False); rc = N["r_out"] + .08
    pipe = np.array([np.c_[np.full(48, N["x_ring"] + dx), N["y"] + rc * np.sin(q), N["z"] + rc * np.cos(q)] for dx in (.12, -.25)])
    for R, sg in ((make_mesh.duct_rings(x_fwd=0.03), 1), (make_mesh.duct_rings(x_fwd=0.03), -1), (pipe, 1), (pipe, -1)):
        n = R.shape[1]
        pts = [d2b((x, y, sg * z)) for ring in R for x, y, z in ring]
        faces = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(R) - 1) for j in range(n)]
        faces += [tuple(range(n)), tuple(range((len(R) - 1) * n, len(R) * n))]
        me = bpy.data.meshes.new("cut"); me.from_pydata(pts, [], faces); me.materials.append(MATS["SU57_Dark"]); me.update()
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        cut = bpy.data.objects.new("cut", me); bpy.context.scene.collection.objects.link(cut)
        n0 = len(fus.data.polygons)
        md = fus.modifiers.new("intake", "BOOLEAN"); md.operation = "DIFFERENCE"; md.object = cut; md.solver = "EXACT"
        md.material_mode = "TRANSFER"; md.use_hole_tolerant = True
        with bpy.context.temp_override(object=fus, active_object=fus, selected_objects=[fus]):
            bpy.ops.object.modifier_apply(modifier=md.name)
        bpy.data.objects.remove(cut, do_unlink=True)
        k = [i for i, m in enumerate(fus.data.materials) if m == MATS["SU57_Dark"]]
        bm = bmesh.new(); bm.from_mesh(fus.data)
        dead = [f for f in bm.faces if f.material_index in k]; bmesh.ops.delete(bm, geom=dead, context="FACES")
        bm.to_mesh(fus.data); bm.free()
        print("intake" if len(R) > 2 else "jet pipe", sg, "faces", n0, "->", len(fus.data.polygons), "removed", len(dead))
        assert dead, "the boolean cut nothing"
    while len(fus.data.materials) > 1: fus.data.materials.pop(index=len(fus.data.materials) - 1)


def add_cockpit():
    """The player's cockpit (tools/cockpit), without what cannot be seen from outside, and the pilot (build_pilot.py). The pilot follows arg 50 (pilot_body_arg in SU57.lua:
    1 = gone); everything here also hides on arg 114, so that it cannot stand in the player's own cockpit view."""
    hide = empty("Cockpit_Exterior", G.COCKPIT_ORIGIN, ROOT)
    man = empty("Pilot", (0, 0, 0), hide)
    for e, a in ((hide, 114), (man, 50)):
        e.animation_data_create(); e.animation_data.action = bpy.data.actions.new(f"{a}_{e.name}")
        for fr, v in ((100, 1.0), (101, 0.001), (200, 0.001)):
            e.scale = (v, v, v); e.keyframe_insert("scale", frame=fr)
        e.scale = (1, 1, 1)
    detail_object("Cockpit_Deck", DT.rear_deck(), parent=hide)
    for ob in detail_object("Glare_Deck", DT.glare_deck()):                 # its points are in the aircraft frame; both hide with arg 114
        ob.parent = hide; ob.location = d2b([-v for v in G.COCKPIT_ORIGIN]); ob.EDMProps.TWO_SIDED = True
    old = set(bpy.data.objects); skip = ("Bow_", "Pedal", "Floor", "Lamp_", "Harness", "Oxygen_Hose", "Knee", "Plate_knee", "Body_knee", "Compass"); bpy.context.scene.frame_set(100)
    with bpy.data.libraries.load(os.path.join(paths.COCKPIT_SRC, "cockpit_su57.blend")) as (src, dst):
        dst.objects = [n for n in src.objects if not n.startswith(skip) and not n.endswith("_decal") and not (n.startswith("SW_") and "Lever" not in n)]
    got = [o for o in dst.objects if o]
    for o in got: bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update(); by = {}
    for o in got:
        k = o.data.materials[0].name.split(".")[0] if o.type == "MESH" and o.data.materials else None; k = {"su57_cpt_hudglass": "SU57_Glass", "su57_cpt_mirror": "SU57_Lens"}.get(k, k)
        if k in MATS: by.setdefault(k, []).append((o.data, o.matrix_world.copy(), o.name.startswith(("Tub", "Bulkheads"))))
    for k, parts in by.items():
        bm = bmesh.new(); lay = None
        for me, mw, wall in parts:
            t = bmesh.new(); t.from_mesh(me); t.transform(mw); bmesh.ops.delete(t, geom=[f for f in t.faces if max(v.co.z for v in f.verts) < -.62], context="FACES")
            if wall: bmesh.ops.delete(t, geom=[f for f in t.faces if f.calc_center_median().x > .85 and max(v.co.z for v in f.verts) > -.34], context="FACES")      # front corners stood above the glare deck
            tmp = bpy.data.meshes.new("t")
            t.to_mesh(tmp); t.free()
            if tmp.uv_layers: tmp.uv_layers[0].name = "UVMap"
            bm.from_mesh(tmp); bpy.data.meshes.remove(tmp)
        me = bpy.data.meshes.new("Cockpit_" + k[-6:]); bm.to_mesh(me); bm.free(); me.materials.clear(); me.materials.append(MATS[k]); me.polygons.foreach_set("material_index", [0] * len(me.polygons))
        if len(me.polygons) > 2000: thin(me, .45)                           # small bevels and screws do not show through the canopy
        split_sharp(me, 35)
        while len(me.uv_layers) > 1: me.uv_layers.remove(me.uv_layers[-1])
        ob = bpy.data.objects.new(me.name, me); ob.parent = hide; EXPORT.objects.link(ob); ob.EDMProps.TWO_SIDED = k == "SU57_Glass"; print("cockpit", k, len(me.polygons), "faces")
    for o in set(bpy.data.objects) - old:
        if o.name not in EXPORT.objects: bpy.data.objects.remove(o)
    with bpy.data.libraries.load(os.path.join(paths.SHAPES_SRC, "su57_pilot.blend")) as (src, dst): dst.objects = ["Pilot_Figure"]
    o = dst.objects[0]; EXPORT.objects.link(o); o.parent = man; o.data.materials.append(MATS["SU57_Pilot"]); o.data.polygons.foreach_set("material_index", [0] * len(o.data.polygons)); o.data.attributes.remove(o.data.attributes["head"]) if "head" in o.data.attributes else None


def thin(me, ratio):
    """Collapse a mesh to `ratio` of its triangles."""
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new("thin", me); bpy.context.scene.collection.objects.link(ob); mod = ob.modifiers.new("d", "DECIMATE"); mod.ratio = ratio; mod.use_collapse_triangulate = True
    with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]): bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(ob)


def add_wing_pylons():
    """Removable pylons under the wing, there only while something hangs on them."""
    for n, (length, top) in WING_PYLONS.items():
        x, y, z = CONNECTORS[f"Pylon{n}"]; e = empty(f"WingPylon_{n}", (x, y, z), ROOT); a = 307 + n
        e.animation_data_create(); e.animation_data.action = bpy.data.actions.new(f"{a}_{e.name}")
        for fr, v in ((100, .001), (101, 1.0), (200, 1.0)): e.scale = (v, v, v); e.keyframe_insert("scale", frame=fr)
        e.scale = (1, 1, 1); detail_object(f"WingPylon{n}", DT.wing_pylon(length, top - y), parent=e)


def wing_lower_y(x, z):
    P = G.WING; e = G.wing_eta(z); xl, xt = P.edge("le", e)[0], P.edge("te", e)[0]
    return P.y + (z - 2.9) * math.tan(math.radians(P.dih)) - float(G.airfoil_half_thickness((xl - x) / (xl - xt), P.t)) * (xl - xt)


def add_small_parts():
    detail_object("Sensors", DT.sensors(G))
    for ob in detail_object("IRST_Shield", DT.irst_shield(G.IRST["r"]), G.IRST["c"]):     # arg 339: 0 = behind the ball, 1 = in front of it (sensor off)
        ob.EDMProps.TWO_SIDED = True; key_arg(ob, 339, d2b((0, 1, 0)), lambda a: math.pi * max(a, 0), (100, 150, 200))
    fixed, cap = DT.gun_fairing(); detail_object("Gun_Fairing", fixed, DT.GUN_C)
    for ob in detail_object("Gun_Port", cap, DT.GUN_C):                                   # arg 340: rolls into the hull and bares the muzzle
        ob.EDMProps.TWO_SIDED = True; key_arg(ob, 340, d2b((1, 0, 0)), lambda a: math.radians(172) * max(a, 0), (100, 150, 200))
    add_intake_ramps()
    fus = bpy.data.objects["Fuselage"]; fo = b2d(fus.location)
    def wall(x, y, sg):
        """Point on the outer nacelle wall (seen from the side), 3 mm proud."""
        o = d2b((x - fo[0], y - fo[1], sg * 3.2 - fo[2])); hit, p, *_ = fus.ray_cast(o, d2b((0, 0, -sg)))
        return None if not hit else (x, y, b2d(p)[2] + fo[2] + sg * .003)
    for sg, side in ((1, "R"), (-1, "L")):                       # red to orange dashes along the outer lip
        m = DT.M(); ys = np.linspace(-.72, -.30, 14); off = lambda y: next((e for e in np.arange(.05, .9, .02) if (lambda q: q and 1.6 < abs(q[2]) < 2.4)(wall(G.intake_lip_x(y, 1.95) - e, y, sg))), None)
        ey = [(y, off(y)) for y in np.linspace(-.72, -.30, 9)]; ey = [q for q in ey if q[1] is not None]; cf = np.polyfit(*zip(*ey), 1); up = max(e - np.polyval(cf, y) for y, e in ey)
        for k, (a, b) in enumerate(zip(ys[:-1], ys[1:])):
            b = a + (b - a) * .72
            e0 = lambda y: float(np.polyval(cf, y)) + up
            g = [[wall(G.intake_lip_x(y, 1.95) - e0(y) - e, y, sg) for y in (a, (a + b) / 2, b)] for e in (.06, .095, .13)]
            if all(q is not None and abs(q[2]) > 1.5 for r in g for q in r): m.grid(g, "SU57_StripeRed" if k < 6 else "SU57_StripeOrange")
        def patch(rows, mat, out=0.0):
            g = [[wall(x, y, sg) for x, y in r] for r in rows]
            if all(p for r in g for p in r): m.grid([[(p[0], p[1], p[2] + sg * out) for p in r] for r in g], mat)
        for i in range(5):                                       # slats of the upper outlet, behind the stripe
            x = .62 - i * .088; patch([[(x, -.36), (x - .055, -.36)], [(x - .10, -.56), (x - .155, -.56)]], "SU57_Vent")
        cx, cy, a, h = -.02, -.52, .30, .17                      # six-sided outlet with a grid of holes
        patch([[(cx + (a - .11 * abs(v)) * u, cy + h * v) for u in np.linspace(-1, 1, 7)] for v in (-1, -.5, 0, .5, 1)], "SU57_Vent")
        for i in range(6):
            for j in range(4):
                x, y = cx + (i - 2.5) * .078, cy + (j - 1.5) * .078; patch([[(x + .013, y - .013), (x - .013, y - .013)], [(x + .013, y + .013), (x - .013, y + .013)]], "SU57_PaintLight", .002)
        for ob in detail_object(f"Intake_Stripe_{side}", m): ob.EDMProps.TWO_SIDED = True
    for sg, side in ((1, "R"), (-1, "L")):                       # flap actuator fairings under the wing
        for z0, x0, x1, hw, dep in ((3.77, -4.03, -6.15, 0.19, 0.17), (5.24, -4.20, -5.90, 0.15, 0.13)):
            rows = []
            for t in np.linspace(0.0, 1.0, 22):
                x = x0 + (x1 - x0) * t; k = max(math.sin(math.pi * t ** 0.8), 0.0) ** 0.75
                rows.append([(x, wing_lower_y(min(x, x0), z0 + hw * k * math.cos(a)) + 0.012 - (dep * k + 0.012) * math.sin(a), sg * (z0 + hw * k * math.cos(a)))
                             for a in np.linspace(0, math.pi, 13)])
            flap = bpy.data.objects[f"Flaperon_{'' if z0 < G.FLAP_SPLIT_Z else 'Out_'}{side}"]; fp = b2d(flap.location)      # the aft half moves with the flap
            xh = float(np.interp(z0, G.FLAP_HINGE[:, 0], G.FLAP_HINGE[:, 1])); k = next(i for i, r in enumerate(rows) if r[0][0] < xh)
            m = DT.M(); m.grid(rows[:k], "SU57_Wings"); detail_object(f"Fairing_Flap_{side}_{int(z0 * 10)}", m)
            m = DT.M(); m.grid([[tuple(p[i] - fp[i] for i in range(3)) for p in r] for r in rows[k:]], "SU57_Wings"); detail_object(f"Fairing_Flap_{side}_{int(z0 * 10)}_Aft", m, parent=flap)


RAMP_ARG = 341       # intake ramps: 0 = flat against the roof of the duct, 1 = fully lowered (EFM.cpp, scheduled with Mach number)


def add_intake_ramps():
    """Two movable ramps under the roof of each intake, front and rear, with the bleed gap between them. The front one hinges at
    the lip, the rear one at its back edge, so the gap stays closed to the flow as both come down. Perforated patches, white marks."""
    R = make_mesh.duct_rings()
    def ring(x):
        r = R[np.argmin([abs(r[:, 0].mean() - x) for r in R])]; q = r[r[:, 1] > r[:, 1].mean()]; return q[np.argsort(q[:, 2])]
    def y_at(x, z): q = ring(x); return float(np.interp(z, q[:, 2], q[:, 1]))
    def roof(s):                                                 # z where the flat part of the roof ends, s metres behind the lip
        q = ring(lip(1.45) - s); q = q[q[:, 1] > q[:, 1].max() - .085]; return q[:, 2].min() + .05, min(q[:, 2].max() - .07, 1.80)
    lip = lambda z: float(G.intake_lip_x(np.interp(z, [.97, 1.965], [-.17, -.235]), z))
    for sg, side in ((1, "R"), (-1, "L")):
        for part, a, b, hinge, sign, amax in (("F", .10, .72, .10, 1, 7.0), ("B", .77, 1.60, 1.60, -1, 5.0)):      # metres behind the lip
            m = DT.M(); Z = np.linspace(1.03, 1.86, 7); X = np.linspace(a, b, 9)
            def P(s, z, d):
                z0, z1 = roof(s); z = z0 + (z - 1.03) / .83 * (z1 - z0); x = lip(z) - s; return (x, y_at(x, z) - d, sg * z)
            zc = 1.45; h0 = P(hinge, zc, .02); ax = np.array([lip(1.86) - lip(1.03), 0, sg * .83]); ax = ax / np.linalg.norm(ax) * sg
            loc = lambda p: tuple(p[i] - h0[i] for i in range(3))
            m.grid([[loc(P(s, z, .022)) for z in Z] for s in X], "SU57_Ramp"); m.grid([[loc(P(b if part == "F" else a, z, d)) for z in Z] for d in (.022, -.01)], "SU57_Dark")
            nx = 4 if part == "F" else 6
            for i in range(nx):                                  # grid of perforated patches
                for j in range(6):
                    s0 = a + .10 + i * (b - a - .14) / nx; z0 = 1.07 + j * .130; w = (b - a - .14) / nx * .72
                    m.grid([[loc(P(s0 + u * w, z0 + v * .095, .0245)) for v in (0, 1)] for u in (0, 1)], "SU57_RampPatch")
            if part == "F":
                for z0 in (1.12, 1.74): m.grid([[loc(P(.03 + s, z0 + v * .016, .026)) for v in (0, 1)] for s in (.03, .16)], "SU57_White")
            else:
                for j in range(3): m.grid([[loc(P(.80 + u * .035, 1.14 + j * .22 + v * .15, .026)) for v in (0, 1)] for u in (0, 1)], "SU57_Dark")      # relief slots
            for ob in detail_object(f"Intake_Ramp_{part}_{side}", m, h0):
                ob.EDMProps.TWO_SIDED = True; key_arg(ob, RAMP_ARG, d2b(tuple(ax)), lambda q, k=sign * math.radians(amax): k * max(q, 0), (100, 150, 200))


def add_wicks(objs):
    """Static wicks on the trailing edges, riding on the surface they belong to."""
    P, Q, fc = G.WING, G.STAB, math.radians(G.FIN["cant"])
    for sg, side in ((1, "R"), (-1, "L")):
        for part, pts in (
            (f"Flaperon_Out_{side}", [(G.WING.edge("te", G.wing_eta(z))[0], P.y + (z - 2.9) * math.tan(math.radians(P.dih)), sg * z) for z in (5.4, 5.8, 6.2)]),
            (f"Wing_{side}", [(G.WING.edge("te", G.wing_eta(z))[0], P.y + (z - 2.9) * math.tan(math.radians(P.dih)), sg * z) for z in (6.6, 6.95)]),
            (f"Stab_{side}", [(*(lambda q: (q[0], Q.y))(Q.edge("te", e)), sg * Q.edge("te", e)[1]) for e in (.55, .75, .95)]),
            (f"Fin_{side}", [(G.FIN["root_x_te"] + h / G.FIN["height"] * (G.FIN["tip_x_te"] - G.FIN["root_x_te"]), G.FIN["y"] + h * math.cos(fc), sg * (G.FIN["root_z"] + h * math.sin(fc))) for h in (1.55, 1.72, 1.89)])):
            ob = objs[part]; o = b2d(ob.location)
            detail_object(f"Wicks_{part}", DT.wicks([tuple(a - b for a, b in zip(p, o)) for p in pts]), parent=ob)


def lower_skin_y(x, z):
    """DCS y of the fuselage / nacelle lower skin at (x, z)."""
    _, lo = G.section_surfaces(x, np.array([abs(z)]))
    return float(lo[0])


def bottom_atlas_uv(x, z):
    """Same planform atlas as make_mesh.atlas_uv for a lower surface, so the painted outlines line up."""
    return ((G.X_NOSE - x) / G.L, 0.25 + z / (4 * G.Z_HALF * 1.02) + 0.5)


def skin_panel(name, x0, x1, z0, z1, gap, mat, origin_dcs, nx=16, nz=6, teeth=0.0):
    """Mesh following the lower skin `gap` metres below it over x0..x1, z0..z1, faces pointing down.
    Vertices are relative to origin_dcs (the object origin, e.g. the hinge)."""
    pts, uvs = [], []
    for i in range(nx + 1):
        x = x0 + (x1 - x0) * i / nx
        for j in range(nz + 1):
            z = z0 + (z1 - z0) * j / nz
            q = x + (teeth * (1 - abs(j % 4 - 2) / 2) * (max(0, 1 - i) - max(0, i - nx + 1)) if teeth else 0)      # saw-tooth ends
            pts.append((q, lower_skin_y(q, z) - gap, z)); uvs.append(bottom_atlas_uv(q, z))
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
        top = lambda x, z: (x, min(BAY_TOP, float(G.section_surfaces(x, np.array([BAY_HALF]))[0][0]) - .04), z)
        skin = lambda x, z: (x, lower_skin_y(x, z) + 0.01, z)
        for zz in (-BAY_HALF, BAY_HALF):                        # side walls
            strip([skin(x, zz) for x in xs], [top(x, zz) for x in xs])
        for xx in (x0, x1):                                     # front / aft walls
            strip([skin(xx, z) for z in zs], [top(xx, z) for z in zs])
        for i in range(n):                                      # ceiling
            strip([top(xs[i], z) for z in zs], [top(xs[i + 1], z) for z in zs])
        uvs = [(0.5, 0.5)] * len(pts)
        mesh_object(f"Well_MainBay_{k + 1}", pts, faces, uvs, MATS["SU57_Well"])


def lens_door_z(x, inset=0.0): return G.f(G.LENS_OUT, x) - .03 - inset      # outer edge of the side bay door


def add_side_fairings():
    """Fairings under the wing roots: side bay lens and gear bulge (geometry.fairing_y), open where the doors are."""
    side = next(d for d in DOORS if d[2] == "side"); zs0 = min(abs(side[5]), abs(side[6])) + .02; gear = next(d for d in DOORS if d[2] == "maingear")
    hs, hg = (side[3] - .02, side[4] + .02), (gear[3] - .02, gear[4] + .02); keep = (*G.FAIRING_X, *hs, *hg)
    xs = sorted(set(keep) | {x for x in np.linspace(*G.FAIRING_X, 150) if min(abs(x - e) for e in keep) > .012}, reverse=True); pts, faces = [], []; n = 0
    for x in xs:
        zo = G.fairing_z_out(x) + .02; g1 = min(float(G.f(G.GEAR_OUT, x)) - .015, zo - .12); a = min(max(zs0, g1 + .02), zo - .09); b = min(max(lens_door_z(x, .015), a + .02), zo - .03)
        q = [2.0, *np.linspace(2.02, g1, 13), *np.linspace(g1, a, 4)[1:], *np.linspace(a, b, 17)[1:], *np.linspace(b, zo, 9)[1:]]; n = len(q)      # columns follow both doors
        for z in q:
            y = G.fairing_y(x, z); sk = G._wing_y(x, z); pts.append((x, y if y < sk - .002 else sk + .012, z))
    for r in range(len(xs) - 1):
        xm = (xs[r] + xs[r + 1]) / 2
        for k in range(n - 1):
            if hs[0] > xm > hs[1] and 16 <= k < 32 or hg[0] > xm > hg[1] and k < 13: continue
            q = (r * n + k, r * n + k + 1, (r + 1) * n + k + 1, (r + 1) * n + k)
            if not all(pts[i][1] > G._wing_y(pts[i][0], pts[i][2]) + .005 for i in q): faces.append(q)      # else nothing there but the hull
    for sgn, sd in ((-1, "L"), (1, "R")):
        ob = mesh_object(f"Fairing_SideBay_{sd}", [(x, y, sgn * z) for x, y, z in pts], faces, [(0.5, 0.5)] * len(pts), MATS["SU57_Wings"])
        bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS"); bm.normal_update()
        flip = [q for q in bm.faces if q.normal.z > 0]
        if flip: bmesh.ops.reverse_faces(bm, faces=flip)
        bm.to_mesh(ob.data); bm.free(); split_sharp(ob.data, 40)
        w = DT.M()                                               # dark end walls of the side bay
        for x in hs:
            zz = np.linspace(zs0 - .02, lens_door_z(x) + .02, 12); w.grid([[(x, G._wing_y(x, z) + .01, sgn * z) for z in zz], [(x, G.fairing_y(x, z) + .004, sgn * z) for z in zz]], "SU57_Dark")
        for ob in detail_object(f"Bay_Walls_{sd}", w): ob.EDMProps.TWO_SIDED = True
        w = DT.M(); w.grid([[(x, lower_skin_y(x, z) - WELL_GAP, sgn * z) for z in np.linspace(float(G.f(G.GEAR_IN, x)) + .02, float(G.f(G.GEAR_OUT, x)) - .01, 30)] for x in np.linspace(hg[0], hg[1], 90)], "SU57_Well")
        for ob in detail_object(f"Well_MainGear_{sd}", w): ob.EDMProps.TWO_SIDED = True


def fairing_door(name, x0, x1, z0, z1, mat, origin_dcs, nx=60, nz=24):
    """Door flush with the belly, with a small lip of thickness; vertices relative to origin. Side bay: out to the curved edge
    of the lens. Main gear: the outline geometry.GEAR_IN / GEAR_OUT."""
    th = 0.022; m = DT.M(); lens = "Side" in name; sg = math.copysign(1, z1)
    zr = (lambda x: (min(abs(z0), abs(z1)), lens_door_z(x))) if lens else (lambda x: (float(G.f(G.GEAR_IN, x)), float(G.f(G.GEAR_OUT, x))))
    xs = np.linspace(x0, x1, nx + 1) if lens else np.unique(np.r_[np.linspace(x0, x1, nx + 1), G.GEAR_OUT[:, 0], G.GEAR_IN[:, 0]])[::-1]
    gap = lambda z: DOOR_GAP + .022 * min(max((2.08 - z) / .12, 0), 1)      # prouder on the steep nacelle side
    Z = np.array([np.linspace(*zr(x), nz + 1) for x in xs]); Y = np.array([[G.belly_y(x, z) - gap(z) for z in r] for x, r in zip(xs, Z)])
    if not lens:                                                 # evens out the crease along the foot of the nacelle wall
        for _ in range(3): Y[1:-1, 1:-1] = np.minimum((Y[:-2, 1:-1] + 2 * Y[1:-1, 1:-1] + Y[2:, 1:-1] + Y[1:-1, :-2] + Y[1:-1, 2:]) / 6, Y[1:-1, 1:-1] + .010)
    lay = lambda d: [[(x, y + d, sg * z) for y, z in zip(r, q)] for x, r, q in zip(xs, Y, Z)]
    A, B = lay(0.0), lay(th); m.grid(A, "SU57_Wings"); m.grid(B, "SU57_Wings")
    for e in (lambda Q: Q[0], lambda Q: Q[-1], lambda Q: [r[0] for r in Q], lambda Q: [r[-1] for r in Q]): m.grid([e(A), e(B)], "SU57_Wings")
    m.v = [tuple(a - b for a, b in zip(p, origin_dcs)) for p in m.v]
    ob = detail_object(name, m, origin_dcs)[0]; ob.name = name; return ob


# Side bay launcher: a rail on two arms that swings the missile out and down beside the open door (photo of 054 with open bays).
# The station connector hangs on the rail, so the store moves with it. pivot (y, |z|) of the arms, swing in degrees.
SWING = dict(pivot=(-0.17, 2.94), start=(-0.08, 2.67), deg=145, from_=0.40)
def swing_offset(a):
    """(dy, d|z|) of the launch rail at door argument a."""
    k = min(max((a - SWING["from_"]) / (1 - SWING["from_"]), 0), 1); k = k * k * (3 - 2 * k); t = math.radians(SWING["deg"]) * k
    (py, pz), (sy, sz) = SWING["pivot"], SWING["start"]; y, z = sy - py, sz - pz
    return py + y * math.cos(t) + z * math.sin(t) - sy, pz + z * math.cos(t) - y * math.sin(t) - sz


def add_side_launchers():
    frames = (100, *range(140, 201, 6))
    for n, sg in ((4, -1), (9, 1)):
        x, y, z = CONNECTORS[f"Pylon{n}"]; e = empty(f"SideRail_{n}", (x, y, z), ROOT); e.animation_data_create(); e.animation_data.action = bpy.data.actions.new(f"27_{e.name}")
        for fr in frames: dy, dz = swing_offset((fr - 100) / 100); e.location = d2b((x, y + dy, z + sg * dz)); e.keyframe_insert("location", frame=fr)
        e.location = d2b((x, y, z)); m = DT.M(); m.box((.05, .035, 0), (1.70, .055, .070), "SU57_Steel"); m.box((-.92, .030, 0), (.20, .080, .085), "SU57_Dark"); detail_object(f"SideRail{n}", m, parent=e)
        py, pz = SWING["pivot"]; ly, lz = y + .035 - py, (abs(z) - pz)
        for k, ax in enumerate((-.20, -1.15)):
            piv = empty(f"SideArm_{n}_{k}", (x + ax, py, sg * pz), ROOT); m = DT.M(); L = math.hypot(ly, lz); q = [(ox, ly * t + oy, sg * (lz * t)) for t in (0, 1) for ox in (-.05, .05) for oy in (0,)]
            m.grid([[(ox, ly * t + oy, sg * lz * t) for ox, oy in ((-.05, -.018), (.05, -.018), (.05, .018), (-.05, .018), (-.05, -.018))] for t in (0, .5, 1)], "SU57_Dark"); detail_object(f"SideArm{n}{k}", m, parent=piv)
            s = rotation_sign((0, ly, sg * lz), (0, 0, 0), (1, 0, 0), (0, -1, 0)); F = SWING["from_"]
            def ang(a, s=s): k_ = min(max((a - F) / (1 - F), 0), 1); return s * math.radians(SWING["deg"]) * k_ * k_ * (3 - 2 * k_)
            key_arg(piv, 27, d2b((1, 0, 0)).normalized(), ang, frames)


def add_doors():
    if "Fuselage" in bpy.data.objects:
        cut_main_bays(bpy.data.objects["Fuselage"])
    add_main_bay_wells()
    add_side_fairings()
    for name, x0, x1, z0, z1 in WELLS:
        skin_panel(name, x0, x1, z0, z1, WELL_GAP, MATS["SU57_Well"], (0, 0, 0))
    for name, arg, kind, x0, x1, z_hinge, z_free, deg in DOORS:
        xm = (x0 + x1) / 2
        if kind in ("side", "maingear"):
            hinge = (xm, G.belly_y(xm, z_hinge) - DOOR_GAP, z_hinge)
            door = fairing_door(name, x0, x1, z_hinge, z_free, MATS["SU57_Wings"], hinge)
        else:
            hinge = (xm, lower_skin_y(xm, z_hinge) - DOOR_GAP, z_hinge)
            door = skin_panel(name, x0, x1, z_hinge, z_free, DOOR_GAP, MATS["SU57_Airframe"], hinge, nz=8, teeth=.11 if kind == "bay" else 0)
        s = rotation_sign((xm, hinge[1], (z_hinge + z_free) / 2), hinge, (1, 0, 0), (0, -1, 0))   # free edge down
        ax = d2b((1, 0, 0)).normalized()
        if kind in ("bay", "side"):
            k = .55 if kind == "side" else 1.0                   # the side door is out of the way before the launcher swings
            key_arg(door, arg, ax, lambda a, s=s, d=deg, k=k: s * math.radians(d) * min(max(a, 0) / k, 1.0), (100, 100 + round(100 * k), 200))
        elif kind in ("maingear", "noseleg"):
            key_arg(door, arg, ax, lambda a, s=s, d=deg: s * math.radians(d) * min(max(a, 0) / 0.15, 1.0), (100, 115, 200))
        else:                                                   # open while the leg passes, closed again when it is down
            key_arg(door, arg, ax, lambda a, s=s, d=deg: s * math.radians(d) * min(max(a, 0) / 0.15, max(1 - a, 0) / 0.15, 1.0),
                    (100, 115, 185, 200))


def add_connectors():
    for name, xyz in CONNECTORS.items():
        e = bpy.data.objects.new(name, None); e.empty_display_type = "ARROWS"; e.empty_display_size = 0.3
        rail = bpy.data.objects.get(f"SideRail_{name[5:]}") if name in ("Pylon4", "Pylon9") else None      # these move with the launcher
        e.location = (0, 0, 0) if rail else d2b(xyz); e.parent = rail or ROOT; EXPORT.objects.link(e)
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
# The plume is part of the model and hangs under the nozzle, so it swings with thrust vectoring (the effect of DCS itself is
# fixed to the airframe; SU57.lua gives it an empty picture and keeps only its light on the ground). Args 28 = left, 29 = right
# engine (EFM.cpp): brightness and length. Built from thin shells, one inside the other: every shell adds a little light, so the
# plume is soft and slightly see-through from every side. Colours: make_flame.py mesh_plume().
AB_ARGS = {"L": 28, "R": 29}
AB_LEN, AB_SHELLS = 6.4, 14         # plume length behind the nozzle exit (m) at full afterburner; make_flame.py SHELLS
NOZ_XEXIT, NOZ_Y, NOZ_Z = G.NOZZLE["x_exit"], G.NOZZLE["y"], G.NOZZLE["z"]


def flame_material(side, arg):
    m, g = new_material(f"SU57_AB_{side}")
    link_image(m, g, bpy.data.images.load(os.path.join(paths.MOD_TEXTURES, "su57_ab_plume.png"), check_existing=True), "Emissive")
    link_image(m, g, solid_image("su57_black", paths.MOD_TEXTURES, (0, 0, 0)), "Base Color")
    set_enum(g, ("SUM_BLENDING_SI", "SHADOW_CASTER_NO")); assert g.transparency == "SUM_BLENDING_SI", "the flame would be opaque"; nt = m.node_tree; ev = g.inputs["Emissive Value"]
    nt.animation_data_create(); nt.animation_data.action = bpy.data.actions.new(f"{arg}_{m.name}")
    for fr, v in ((100, 0.0), (110, .9), (200, 3.0)): ev.default_value = v; ev.keyframe_insert("default_value", frame=fr)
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


def plume_radius(t, r0):
    """Radius along the plume, t = 0 nozzle .. 1 tip: as wide as the nozzle, a slight bulge, then a long taper."""
    return r0 * (1 + .10 * math.sin(math.pi * min(t / .22, 1)) ) * max(1 - max(t - .10, 0) / .90, 0) ** .62 + .004


def add_afterburner(objs):
    r0 = G.NOZZLE["r_out"] - .045; T = [(i / 18) ** 1.35 for i in range(19)]; seg = 24
    for side, arg in AB_ARGS.items():
        noz = objs[f"Nozzle_{side}"]; me = bpy.data.meshes.new(f"AB_Flame_{side}"); bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap")
        for k in range(AB_SHELLS):
            f = (k + 1) / AB_SHELLS; u = (k + .5) / AB_SHELLS
            R = [[bm.verts.new(d2b((-AB_LEN * t, plume_radius(t, r0) * f * math.cos(2 * math.pi * i / seg), plume_radius(t, r0) * f * math.sin(2 * math.pi * i / seg)))) for i in range(seg)] for t in T]
            for a in range(len(T) - 1):
                for i in range(seg):
                    j = (i + 1) % seg; q = bm.faces.new((R[a][i], R[a][j], R[a + 1][j], R[a + 1][i])); q.smooth = True
                    for l, t in zip(q.loops, (T[a], T[a], T[a + 1], T[a + 1])): l[uv].uv = (u, .003 + .994 * t)       # not up to the border, where the picture wraps round
        bm.to_mesh(me); bm.free(); me.materials.append(flame_material(side, arg))
        ob = bpy.data.objects.new(me.name, me); EXPORT.objects.link(ob); ob.EDMProps.EMISSIVE_ARG = arg; ob.EDMProps.TWO_SIDED = True
        ob.parent = noz; ob.location = d2b((NOZ_XEXIT + .04 - G.NOZZLE["x"], 0, 0))
        ob.animation_data_create(); ob.animation_data.action = bpy.data.actions.new(f"{arg}_{ob.name}")
        for fr, sc in ((100, (.001, .001, .001)), (101, (.45, .90, .90)), (200, (1, 1, 1))): ob.scale = sc; ob.keyframe_insert("scale", frame=fr)     # x = along the plume
        ob.scale = (.001, .001, .001)


# ================================================================ engine seen through the intake and the nozzle
# Args 324 / 325 (EFM.cpp): rotation of the left / right engine's fan and turbine, 0..1 = one turn. AI jets keep them still.
# Args 28 / 29 also light the inside of the nozzle: an additive skin just inside the jet pipe, gone without afterburner.
SPIN_ARGS = {"L": 324, "R": 325}


def nozzle_glow_material(side, arg):
    m, g = new_material(f"SU57_NozzleGlow_{side}")            # picture: make_flame.py nozzle_glow(); v 0 = exit .. 1 = middle of the turbine
    link_image(m, g, bpy.data.images.load(os.path.join(paths.MOD_TEXTURES, "su57_nozzle_glow.png"), check_existing=True), "Emissive")
    link_image(m, g, solid_image("su57_black", paths.MOD_TEXTURES, (0, 0, 0)), "Base Color")
    set_enum(g, ("SUM_BLENDING_SI", "SHADOW_CASTER_NO")); assert g.transparency == "SUM_BLENDING_SI", "the glow would be opaque"; nt = m.node_tree; ev = g.inputs["Emissive Value"]
    nt.animation_data_create(); nt.animation_data.action = bpy.data.actions.new(f"{arg}_{m.name}")
    for fr, v in ((100, 0.0), (110, .6), (200, 2.2)): ev.default_value = v; ev.keyframe_insert("default_value", frame=fr)
    return m


def add_engine_faces(objs):
    xe, (cz, cy), r = G.DUCT["x_end"], G.DUCT["c"], G.DUCT["r"]; N = G.NOZZLE; turn = lambda a: 2 * math.pi * max(a, 0); fr = (100, 125, 150, 175, 200)
    for sg, side in ((-1, "L"), (1, "R")):
        o = (xe, cy, sg * cz); detail_object(f"Fan_Case_{side}", DT.fan_static(r), o); detail_object(f"Radar_Blocker_{side}", DT.radar_blocker(r), (xe + .50, cy, sg * cz))
        rot = empty(f"Fan_{side}", o, ROOT); key_arg(rot, SPIN_ARGS[side], d2b((1, 0, 0)), turn, fr); detail_object(f"Fan_Blades_{side}", DT.fan_rotor(r), parent=rot)
        noz = objs[f"Nozzle_{side}"]; x = N["x_exit"] + 1.60 - N["x"]; rt = N["r_out"] + .015      # they swing with the nozzle, like the jet pipe
        detail_object(f"Turbine_{side}", DT.turbine_static(rt), (x, 0, 0), noz)
        rot = empty(f"Turbine_Spin_{side}", (x, 0, 0), noz); key_arg(rot, SPIN_ARGS[side], d2b((1, 0, 0)), turn, fr); detail_object(f"Turbine_Blades_{side}", DT.turbine_rotor(rt), parent=rot)
        ro, xx = N["r_out"], N["x_exit"] - N["x"]; prof = [(.03, ro - .036), (.16, ro - .062), (.42, ro - .078), (.62, ro - .042), (1.05, ro + .012), (1.27, ro + .012), (1.28, .30), (1.29, .12), (1.30, .01)]
        me = bpy.data.meshes.new(f"Nozzle_Glow_{side}"); bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); L = np.r_[0, np.cumsum(np.hypot(*np.diff(np.array(prof), axis=0).T))]; L = .006 + .988 * L / L[-1]
        for (xa, ra), (xb, rb), va, vb in zip(prof, prof[1:], L, L[1:]): cone_mesh(bm, uv, xx + xa, xx + xb, ra, rb, seg=32, rings=1, v0=va, v1=vb)
        bm.to_mesh(me); bm.free(); arg = AB_ARGS[side]; me.materials.append(nozzle_glow_material(side, arg))
        ob = bpy.data.objects.new(me.name, me); EXPORT.objects.link(ob); ob.parent = noz; ob.EDMProps.EMISSIVE_ARG = arg; ob.EDMProps.TWO_SIDED = True
        ob.animation_data_create(); ob.animation_data.action = bpy.data.actions.new(f"{arg}_{ob.name}")
        for f, v in ((100, .001), (101, 1.0), (200, 1.0)): ob.scale = (v, v, v); ob.keyframe_insert("scale", frame=f)
        ob.scale = (.001, .001, .001)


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
    "FLAP_L": (228, -5.60, -4.0, 0.26, "tb"), "FLAP_R": (218, -5.60, 4.0, 0.26, "tb"),
    "FIN_L": (244, -6.2, 1.5, 0.40, "s"), "FIN_R": (241, -6.2, 1.5, 0.40, "s"),          # 2nd number = height y
    "ELEVATOR_L": (240, -7.6, -3.6, 0.45, "tb"), "ELEVATOR_R": (238, -7.6, 3.6, 0.45, "tb"),
    "TAIL": (159, -8.6, 0.12, 0.22, "t"),
}


def add_damage(objs):
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    trees = []
    for ob in objs.values():
        if "Glass" in ob.name or "Cockpit" in ob.name or "Duct" in ob.name or "Nozzle" in ob.name: continue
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
            if ob.type != "MESH" or len(ob.data.polygons) < 40 or ob.name.startswith(("AB_Flame", "Nozzle_Glow")):
                continue
            if ob.data.users > 1:
                ob.data = ob.data.copy()
            bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)   # undo split_sharp
            bm.to_mesh(ob.data); bm.free()
            mod = ob.modifiers.new("lod", "DECIMATE"); mod.ratio = ratio * (.3 if ob.name.startswith(("Cockpit_", "Pilot")) else 1); mod.use_collapse_triangulate = True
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
    cut_intakes(objs["Fuselage"])
    add_tvc(objs)
    add_afterburner(objs)
    add_engine_faces(objs)

    gear = {name: add_gear(name, *spec) for name, spec in GEAR.items()}
    add_doors()
    add_chute()
    add_probe()
    add_cockpit()
    add_wing_pylons()
    add_side_launchers()
    add_small_parts()
    add_damage(objs)
    add_wicks(objs)
    for ob in EXPORT.objects:
        if ob.type == "MESH" and ob.data.materials and ob.data.materials[0] in (MATS["SU57_Airframe"], MATS["SU57_Wings"], MATS["SU57_Nozzle"]):
            split_sharp(ob.data, 32 if ob.name.startswith("Boom") else 38, chine=ob.name == "Fuselage")
    for ob in EXPORT.objects:
        if ob.type == "MESH" and ob.data.materials and ob.data.materials[0].get("su57_tex", "")[5:] in TILED: box_uv(ob)
    unwrap.unwrap(EXPORT, {"SU57_Airframe": MATS["SU57_Airframe"], "SU57_Wings": MATS["SU57_Wings"]},
                  os.path.join(paths.SHAPES_SRC, "su57_uv.npz"))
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
