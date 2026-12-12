"""Build the Su-57 cockpit scene in Blender and (optionally) export it for DCS.

    python tools/cockpit/make_textures.py                                      (panel artwork, run first)
    blender --background --python tools/cockpit/build_cockpit.py -- SU57/Cockpit/Shape/Cockpit_Su-57.edm

Needs Blender 4.2+ with ED's io_scene_edm add-on enabled. Writes SU57/Cockpit/Shape/Source/cockpit_su57.blend
and, with the '-- <file>' argument, the .edm.

Coordinates are written in the DCS cockpit frame (x fwd, y up, z right, metres; origin = cockpit_local_point
of mainpanel_init.lua = exterior/geometry.py COCKPIT_ORIGIN; the pilot's eye is at layout.EYE). Where panels,
switches, gauges and lamps sit comes from layout.py, which make_textures.py also uses, so painted legends
and 3D parts line up. Mesh / animation primitives are in shapes.py.

What it builds (each part is driven by the existing cockpit Lua):
  * tub lofted up to the exterior canopy glass, floor, bulkheads, cable looms, oxygen hose
  * glareshield hood, HUD with combiner, up-front control panel, canopy bows with three mirrors
  * front panel with two ~15" MFI displays ringed by keys (no standby gauges: all glass, as the real jet;
    args 200-212 unused), annunciators (217-230, 234), gear lever (120); master caution / fire lamps on the hood
  * K-36 style seat with harness and ejection handles, pedals, centre stick (231 / 232), throttle (233)
  * switches on args 100..161 with connectors PNT_100..PNT_161 (clickabledata.lua)
  * display connectors PNT_HUD_* / PNT_MFI_L_* / PNT_MFI_R_* (device_init.lua indicators)
Key frames: 0 / 100 / 200 = arg -1 / 0 / +1 (linear).
"""
import math
import os
import sys

import bpy
from mathutils import Vector, Matrix

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # tools/
from common import paths                                                          # noqa: E402
from common.blender_edm import (d2b, prepare_scene, new_material, link_image, solid_image,  # noqa: E402
                                setup_glass, save_blend, export_from_argv, print_todo)
from cockpit import layout as L                                                   # noqa: E402
from cockpit import shapes                                                        # noqa: E402
from cockpit.shapes import (V, smoothstep, lerp, empty, connector, frame_matrix, facing_frame,  # noqa: E402
                            loft, box, dbox, surface_box, cylinder, tube, mesh, key)
from exterior import geometry as G                                                # noqa: E402

BLEND = os.path.join(paths.COCKPIT_SRC, "cockpit_su57.blend")
TEXDIR = paths.COCKPIT_TEX
OX, OY = G.COCKPIT_ORIGIN[0], G.COCKPIT_ORIGIN[1]
W, FY = L.WALL_Z, L.FLOOR_Y          # inner side wall (z), floor height (y)
HW_HOOD = 0.40                       # half width of the glareshield crown


# ================================================================ materials
PANEL_LIGHT_ARG = 300   # cockpit arg: panel backlighting 0..1 (Systems/lights.lua: knob 129 x DC power)


def material(name, rgb=None, image=None, glass=False, glow=None, nrm=None):
    """EDM material: plain colour (16x16 PNG 'su57_cpt_col_*'), a painted texture from make_textures.py, or
    clear canopy / HUD glass. glow: emissive map (legends only) whose 'Emissive Value' is keyed 0 -> 1 on
    PANEL_LIGHT_ARG; objects using it get EDMProps.EMISSIVE_ARG in set_glow_args()."""
    m, g = new_material(name, "EDM_Glass_Material" if glass else "EDM_Default_Material")
    if glow and g is not None and os.path.exists(os.path.join(TEXDIR, glow + ".png")):
        link_image(m, g, bpy.data.images.load(os.path.join(TEXDIR, glow + ".png")), "Emissive")
        ev = g.inputs.get("Emissive Value")
        nt = m.node_tree
        nt.animation_data_create(); nt.animation_data.action = bpy.data.actions.new(f"{PANEL_LIGHT_ARG}_{name}_glow")
        for fr, v in ((100, 0.0), (200, 1.2)):
            ev.default_value = v; ev.keyframe_insert("default_value", frame=fr)
        m["su57_glow"] = True
    img = None
    if image:
        img = bpy.data.images.load(os.path.join(TEXDIR, image + ".png"))
    elif rgb:
        img = solid_image("su57_cpt_col_" + name.replace("su57_cpt_", ""), TEXDIR, rgb)
    if img:
        link_image(m, g, img, "Base Color")
    if nrm and g is not None and os.path.exists(os.path.join(TEXDIR, nrm + ".png")):      # make_textures.panel_normals
        ni = bpy.data.images.load(os.path.join(TEXDIR, nrm + ".png")); ni.colorspace_settings.name = "Non-Color"
        sock = next((s.name for s in g.inputs if s.name.startswith("Normal")), None)
        if sock: link_image(m, g, ni, sock)
    if glass:
        setup_glass(m, g, (0.95, 0.95, 0.92), TEXDIR, name + "_dirt")
    return m


def mirror_material():
    """DCS's own mirror shader (roadmap CP-8): the surface shows the rear view set up by mirrors_data in
    mainpanel_init.lua when mirrors are on in the DCS options (M key)."""
    m, g = new_material("su57_cpt_mirror", "EDM_Mirror_Material")
    if g is not None:
        link_image(m, g, solid_image("su57_cpt_col_mirror", TEXDIR, (0.70, 0.74, 0.78)), "Base Color")
    return m


def make_materials():
    """Material key -> material. Colours from the Su-57E cockpit photo (Dubai Airshow 2025): blue-turquoise
    panels, black display bezels, light grey-blue canopy frame, khaki seat cushions, red ejection handle."""
    M = {
        "console": material("su57_cpt_console", (0.32, 0.46, 0.50)),
        "frame":   material("su57_cpt_frame",   (0.50, 0.60, 0.64)),
        "bezel":   material("su57_cpt_bezel",   (0.03, 0.03, 0.035)),
        "screen":  material("su57_cpt_screen",  (0.01, 0.03, 0.02)),
        "seatfrm": material("su57_cpt_seatfrm", (0.20, 0.25, 0.27)),
        "metal":   material("su57_cpt_metal",   (0.55, 0.56, 0.58)),
        "white":   material("su57_cpt_white",   (0.92, 0.92, 0.90)),
        "grip":    material("su57_cpt_grip",    (0.03, 0.03, 0.03)),
        "red":     material("su57_cpt_red",     (0.65, 0.06, 0.04)),
        "hose":    material("su57_cpt_hose",    (0.18, 0.22, 0.16)),
        "mirror":  mirror_material(),
        "wall":    material("su57_cpt_wall_m",  image="su57_cpt_wall"),
        "floor":   material("su57_cpt_floor_m", image="su57_cpt_floor"),
        "hood":    material("su57_cpt_hood_m",  image="su57_cpt_hood"),
        "seat":    material("su57_cpt_seat_m",  image="su57_cpt_seat"),
        "strap":   material("su57_cpt_strap_m", image="su57_cpt_strap"),
        "eject":   material("su57_cpt_eject_m", image="su57_cpt_eject"),
        "mfdbez":  material("su57_cpt_mfd_bezel_m", image="su57_cpt_mfd_bezel"),
        "lamp_off": material("su57_cpt_lamps_off_m", image="su57_cpt_lamps_off"),
        "lamp_on":  material("su57_cpt_lamps_on_m",  image="su57_cpt_lamps_on"),
        "glass":   material("su57_cpt_glass", glass=True),
    }
    for key_, S in L.SURFACES.items():                 # painted panel plates
        M["surf_" + key_] = material(S["tex"] + "_m", image=S["tex"], glow=S["tex"] + "_glow", nrm=S["tex"] + "_nrm")
    for g in L.GAUGES:                                 # gauge dials
        M["dial_" + g[5]] = material(f"su57_cpt_gauge_{g[5]}_m", image=f"su57_cpt_gauge_{g[5]}")
    return M


# ================================================================ canopy shape (exterior geometry, cockpit frame)
def can_sill(x): return G.canopy_sill(x + OX) - OY - 0.033          # glass lower edge (canopy_rows: sill - 0.03)
def can_hw(x): return G.canopy_half_width(x + OX)
def can_top(x): return G.canopy_top(x + OX) - OY


def canopy_point(x, t, inset=0.0, e=2.4):
    """Point on the canopy section at x, angle t in [0, pi] (0 = right sill), moved `inset` towards the inside."""
    hw, top, yb = can_hw(x), can_top(x), can_sill(x)
    y = yb + (top - yb) * math.sin(t) ** (2 / e)
    z = hw * math.copysign(abs(math.cos(t)) ** (2 / e), math.cos(t))
    if inset:
        cy = yb + (top - yb) * 0.25
        d = Vector((0, cy - y, -z)); d.normalize()
        return (x, y + d.y * inset, z + d.z * inset)
    return (x, y, z)


# ================================================================ tub
def console_s(x):
    """0 outside the side consoles' x range, 1 along them (smooth ends)."""
    return smoothstep(L.CON_X[0] - 0.03, L.CON_X[0] + 0.01, x) * (1 - smoothstep(L.CON_X[1] - 0.01, L.CON_X[1] + 0.06, x))


def tub_profile(x):
    """Right half of the tub section at x, from the floor edge up the console and wall to the glass edge:
    [(z, y), ...]."""
    s = console_s(x)
    ci, cy = lerp(W - 0.02, L.CON_IN, s), lerp(FY + 0.03, L.CONSOLE_Y, s)
    sill, hw = can_sill(x), can_hw(x) - 0.004
    return [(ci, FY), (ci, cy - 0.012), (ci + 0.012, cy), (W - 0.006, cy), (W, cy + 0.006), (W, sill - 0.035),
            (W + 0.006, sill - 0.012), (W + 0.025, sill), (hw - 0.008, sill), (hw, sill - 0.014)]


def build_tub():
    xs = [L.TUB_X[0] + (L.TUB_X[1] - L.TUB_X[0]) * k / 79 for k in range(80)]
    for side, nm in ((1, "R"), (-1, "L")):
        loft(f"Tub_{nm}", [[(x, y, side * z) for z, y in tub_profile(x)] for x in xs], "wall", tile=0.5, face_eye=True)
    loft("Floor", [[(x, FY, -tub_profile(x)[0][0]), (x, FY, tub_profile(x)[0][0])] for x in xs], "floor", tile=0.5,
         face_eye=True)
    bx = L.TUB_X[0]      # aft bulkhead behind the seat
    loft("Bulkhead_Aft", [[(bx, FY, -can_hw(bx)), (bx, FY, can_hw(bx))],
                          [(bx, can_sill(bx) + 0.02, -can_hw(bx)), (bx, can_sill(bx) + 0.02, can_hw(bx))]],
         "wall", tile=0.5, face_eye=True)
    fx = L.TUB_X[1]      # footwell front
    loft("Footwell_Front", [[(fx, FY, -W), (fx, FY, W)], [(fx, can_sill(fx), -W), (fx, can_sill(fx), W)]],
         "console", face_eye=True)

    # cable looms along both walls, oxygen hose from the left console to the seat, canopy jettison handle
    for side in (-1, 1):
        tube(f"Loom_{side}", [(x, can_sill(x) - 0.075, side * (W - 0.012)) for x in xs if -0.40 < x < 0.62], 0.009, "grip")
        tube(f"Loom2_{side}", [(x, can_sill(x) - 0.105, side * (W - 0.010)) for x in xs if -0.36 < x < 0.50], 0.006, "hose")
    hose = [Vector((-0.30, L.CONSOLE_Y + 0.02, -0.30)), Vector((-0.22, L.CONSOLE_Y - 0.03, -0.26)),
            Vector((-0.12, -0.50, -0.20)), Vector((-0.02, -0.56, -0.16)), Vector((0.06, -0.60, -0.12))]
    path = [tuple(hose[i].lerp(hose[i + 1], k / 8)) for i in range(len(hose) - 1) for k in range(8)] + [tuple(hose[-1])]
    tube("Oxygen_Hose", path, 0.017, "hose", seg=12)
    jy = lambda x: can_sill(x) - 0.05
    tube("Canopy_Jett_Handle", [(0.05, jy(0.05), W - 0.002), (0.05, jy(0.05), W - 0.04), (0.13, jy(0.13), W - 0.04),
                                (0.13, jy(0.13), W - 0.002)], 0.007, "eject", tile=0.05)


# ================================================================ panels (textured plates on the layout surfaces)
def build_panels():
    surface_box("Console_L_Plate", L.SURFACES["lcon"], L.PLATE_T, "surf_lcon")
    surface_box("Console_R_Plate", L.SURFACES["rcon"], L.PLATE_T, "surf_rcon")
    surface_box("Front_Panel", L.SURFACES["panel"], 0.05, "surf_panel")
    surface_box("Panel_Wing_L", L.SURFACES["lwing"], 0.04, "surf_lwing")
    surface_box("Panel_Wing_R", L.SURFACES["rwing"], 0.04, "surf_rwing")
    surface_box("UFCP_Face", L.SURFACES["ufcp"], 0.062, "surf_ufcp")
    S = L.SURFACES["ufcp"]   # live UFCP display (Cockpit/Scripts/UFCP/): screen area s 0.05-0.21, t 0.008-0.088
    for suffix, (s_, t_) in (("CENTER", (0.130, 0.048)), ("DOWN", (0.130, 0.008)), ("RIGHT", (0.170, 0.048))):
        connector(f"PNT_UFCP_{suffix}", Matrix.Translation(d2b(L.point(S, s_, t_, 0.0015))), half=0.005)
    pb = L.ppos(0, L.PANEL_V[0])        # knee panel below the front panel, down to the footwell
    kz = L.PANEL_HALF_U + 0.12
    loft("Knee_Panel", [[(pb[0], pb[1], -kz), (pb[0], pb[1], kz)],
                        [(pb[0] + 0.12, -0.66, -kz), (pb[0] + 0.12, -0.66, kz)]], "console", face_eye=True)
    rd = L.RC_DISPLAY; S = L.SURFACES[rd["surface"]]       # right console display
    box("RC_Display_Bezel", L.point(S, rd["s"], rd["t"], 0.006), (S["R"], S["U"], S["N"]),
        (rd["w"] / 2 + 0.016, rd["h"] / 2 + 0.016, 0.006), "bezel")
    box("RC_Display_Screen", L.point(S, rd["s"], rd["t"], 0.0125), (S["R"], S["U"], S["N"]),
        (rd["w"] / 2, rd["h"] / 2, 0.0005), "screen")
    for nm, ds, dt in mfd_keys(rd["w"] / 2, rd["h"] / 2, (5, 4), out=0.008):   # keys (photo)
        box(f"RC_Display_Key_{nm}", L.point(S, rd["s"] + ds, rd["t"] + dt, 0.0135), (S["R"], S["U"], S["N"]),
            (0.0042, 0.0042, 0.0018), "grip")


# ================================================================ glareshield hood, HUD
def hood_top_y(x): return lerp(L.HOOD_TOP, can_sill(1.16) + 0.04, smoothstep(0.95, 1.16, x))


def hood_profile(x, lip=False):
    """Across the hood from the left sill to the right sill: crown (|z| < HW_HOOD) and cheeks down to the ledge."""
    top = hood_top_y(x)
    pts = [(HW_HOOD * 0.95 * k / 8, top - 0.012 * (0.95 * k / 8) ** 2 - (0.03 if lip else 0.0)) for k in range(-8, 9)]
    edge = [(HW_HOOD, top - 0.03), (W + 0.02, can_sill(x) + 0.002)]
    return [(-z, y) for z, y in reversed(edge)] + pts + edge


def panel_top_at(z):
    """Top edge of the front panel / side wings at lateral position z."""
    a = abs(z)
    if a <= L.PANEL_HALF_U: return L.ppos(z, L.PANEL_V[1])
    w = min((a - L.PANEL_HALF_U) / math.cos(L.WING_ANG), L.WING_W)
    d = L.add(L.mul(L.P_U, math.copysign(math.cos(L.WING_ANG), z)), L.mul(L.P_N, math.sin(L.WING_ANG)))
    return L.add(L.ppos(math.copysign(L.PANEL_HALF_U, z), L.PANEL_V[1]), L.mul(d, w))


def build_hood_and_hud():
    hx = [L.HOOD_X + (1.16 - L.HOOD_X) * k / 24 for k in range(25)]
    loft("Hood", [[(x, y, z) for z, y in hood_profile(x)] for x in hx], "hood", tile=0.4, face_eye=True, smooth=True)
    loft("Hood_Lip", [[(L.HOOD_X, y, z) for z, y in hood_profile(L.HOOD_X, lip=True)],
                      [(L.HOOD_X, y, z) for z, y in hood_profile(L.HOOD_X)]], "hood", tile=0.4, face_eye=True)
    zs = [HW_HOOD * k / 10 for k in range(-10, 11)]      # dark underside between the lip and the panel top
    loft("Hood_Under", [[(L.HOOD_X, L.HOOD_TOP - 0.03, z) for z in zs], [panel_top_at(z) for z in zs]], "console",
         face_eye=True)
    dbox("HUD_Housing", (0.73, (L.HOOD_TOP + 0.02) / 2, 0.0), (0.14, 0.02 - L.HOOD_TOP, 0.20), "bezel")
    dbox("HUD_Ledge", (0.632, 0.016, 0.0), (0.056, 0.012, 0.21), "bezel")
    for s in (-1, 1):
        dbox(f"HUD_Post_{s}", (L.HUD_X, 0.101, 0.09 * s), (0.014, 0.158, 0.010), "bezel")
    dbox("HUD_Top_Bar", (L.HUD_X, 0.183, 0.0), (0.014, 0.008, 0.19), "bezel")
    dbox("HUD_Combiner", (L.HUD_X, L.HUD_Y, 0.0), (0.004, 0.152, 0.17), "glass")
    # HUD symbology anchors (device_init.lua)
    connector("PNT_HUD_CENTER", Matrix.Translation(d2b((L.HUD_X, L.HUD_Y, 0.0))), half=0.01)
    connector("PNT_HUD_DOWN", Matrix.Translation(d2b((L.HUD_X, L.HUD_Y - L.HUD_HALF, 0.0))), half=0.01)
    connector("PNT_HUD_RIGHT", Matrix.Translation(d2b((L.HUD_X, L.HUD_Y, L.HUD_HALF))), half=0.01)


# ================================================================ annunciators
def lamp(arg, centre, axes, w, h, parent=None, origin=None):
    """Black housing, unlit legend face, and a lit face that slides out in front of it at arg = 1."""
    R, U, N = (Vector(a) for a in axes); c = Vector(centre)
    box(f"Lamp_{arg}_Housing", c - N * 0.006, (R, U, N), (w / 2 + 0.003, h / 2 + 0.003, 0.006), "bezel",
        parent=parent, origin=origin)
    uv = L.lamp_uv(arg)
    box(f"Lamp_{arg}_Off", c + N * 0.0005, (R, U, N), (w / 2, h / 2, 0.0005), "lamp_off", front_uv=uv,
        parent=parent, origin=origin)
    lit = empty(f"Lamp_{arg}_Anim", parent=parent, size=0.01)
    base = d2b(c - (Vector(origin) if origin is not None else Vector()))
    lit.location = base
    box(f"Lamp_{arg}_On", c - N * 0.002, (R, U, N), (w / 2, h / 2, 0.0005), "lamp_on", front_uv=uv,
        parent=lit, origin=tuple(c))
    key(lit, f"{arg}_LAMP", [(100, base.copy()), (200, base + d2b(N) * 0.0035)], "loc")


def build_annunciators():
    for arg, (z, w, h) in L.HOOD_LAMPS.items():         # master caution (= reset button 160) and fire lamps
        p = (L.HOOD_X + 0.05, L.HOOD_TOP - 0.012 * (z / HW_HOOD) ** 2 + h / 2 + 0.008, z)
        R, U, N = facing_frame(p)
        dbox(f"Lamp_{arg}_Base", (p[0] + 0.01, L.HOOD_TOP + 0.004, z), (0.05, 0.026, w + 0.012), "bezel")
        if arg == 224:                                  # master caution is also a push button
            btn_e = empty("MC_Btn_Mount", matrix=Matrix.Translation(d2b(p)), size=0.02)
            mv = empty("MC_Btn_Anim", parent=btn_e, size=0.02)
            key(mv, f"{L.MASTER_CAUTION_BTN}_BTN", [(100, Vector((0, 0, 0))), (200, -d2b(N) * 0.004)], "loc")
            lamp(arg, p, (R, U, N), w, h, parent=mv, origin=p)
            connector(f"PNT_{L.MASTER_CAUTION_BTN}", Matrix.Translation(d2b(Vector(p) + N * 0.01)), half=0.02)
        else:
            lamp(arg, p, (R, U, N), w, h)
    lg = L.LAMP_GRID; S = L.SURFACES[lg["surface"]]     # the rest in a grid on the right wing
    for i, arg in enumerate(a for a in L.LAMP_ORDER if a not in L.HOOD_LAMPS):
        s, t = lg["s0"] + lg["ds"] * (i % lg["cols"]), lg["t0"] + lg["dt"] * (i // lg["cols"])
        lamp(arg, L.point(S, s, t, 0.006), (S["R"], S["U"], S["N"]), lg["w"], lg["h"])


# ================================================================ MFI displays with bezel keys
def mfd_keys(screen_hw, screen_hh, counts, out=L.MFD_KEY_OUT):
    """Bezel key centres (ds, dt) around a screen: rows of counts[0] along top / bottom, counts[1] down each side.
    Yields (name, ds, dt)."""
    nx, ny = counts
    for i in range(nx):
        p = -screen_hw + 2 * screen_hw * (i + 0.5) / nx
        yield f"T{i}", p, screen_hh + out
        yield f"B{i}", p, -screen_hh - out
    for i in range(ny):
        p = -screen_hh + 2 * screen_hh * (i + 0.5) / ny
        yield f"L{i}", -screen_hw - out, p
        yield f"R{i}", screen_hw + out, p


def build_mfds():
    """Two ~15" 4:3 displays edge to edge (Su-57 photo), framed by rows of square keys; the middle bottom key is the
    page key (arg MFD_PAGE_BTN). Connectors keep the 0.10 m DOWN / RIGHT offsets that MFI_pages.lua is scaled to."""
    S = L.SURFACES["panel"]; axes = (S["R"], S["U"], S["N"])
    (sw, sh), (bw, bh) = L.MFD_SCREEN, L.MFD_BEZEL
    page_key = f"B{L.MFD_KEYS[0] // 2}"
    for side, m in L.MFD.items():
        s0, t0 = m["u"] + L.PANEL_HALF_U, m["v"] - L.PANEL_V[0]
        box(f"MFD_{side}_Bezel", L.point(S, s0, t0, 0.010), axes, (bw / 2, bh / 2, 0.010), "mfdbez", front_uv=(0, 0, 1, 1))
        box(f"MFD_{side}_Screen", L.point(S, s0, t0, 0.0205), axes, (sw / 2, sh / 2, 0.0005), "screen")
        for nm, ds, dt in mfd_keys(sw / 2, sh / 2, L.MFD_KEYS):
            if nm == page_key: continue                   # animated below
            if nm in L.MFD_PAGE_KEYS[side]:                # direct page key: animated, clickable
                bezel_button(L.MFD_PAGE_ARG0[side] + L.MFD_PAGE_KEYS[side].index(nm), S, s0 + ds, t0 + dt, "grip")
                continue
            box(f"MFD_{side}_Key_{nm}", L.point(S, s0 + ds, t0 + dt, 0.0225), axes, (0.0055, 0.0055, 0.0025), "grip")
        for suffix, (ds, dt) in (("CENTER", (0, 0)), ("DOWN", (0, -0.10)), ("RIGHT", (0.10, 0))):
            connector(f"PNT_MFI_{side}_{suffix}", Matrix.Translation(d2b(L.point(S, s0 + ds, t0 + dt, 0.0215))),
                      half=0.01)
        bezel_button(L.MFD_PAGE_BTN[side], S, s0, t0 - sh / 2 - L.MFD_KEY_OUT, "white")


def bezel_button(arg, S, s, t, mat):
    """Clickable bezel key on display surface S: pressed 3 mm at arg = 1, connector PNT_<arg>."""
    mtx = frame_matrix(L.point(S, s, t, 0.020), S["U"], S["N"])
    mount = empty(f"SW_{arg}_Mount", matrix=mtx, size=0.02)
    mv = empty(f"SW_{arg}_Anim", parent=mount, size=0.02)
    mesh(f"SW_{arg}_Cap", "box", (0.011, 0.011, 0.006), (0, 0, 0.003), mat, mv)
    key(mv, f"{arg}_BTN", [(100, Vector((0, 0, 0))), (200, Vector((0, 0, -0.003)))], "loc")
    connector(f"PNT_{arg}", mtx @ Matrix.Translation((0, 0, 0.006)), half=0.010)


def build_flood_lights():
    """Two spot lights on the canopy bow shining down on the consoles and the panel (roadmap CP-4). Brightness is keyed
    on L.FLOOD_ARG (0 = off); a short range keeps the light inside the cockpit."""
    for side in (-1, 1):
        data = bpy.data.lights.new(f"Flood_{side}", "SPOT")
        if data.node_tree: data.node_tree.links.clear()      # Blender 5 default emission node: the exporter chokes on its RGBA
        data.color = (0.80, 1.0, 0.92); data.energy = 4.0; data.spot_size = math.radians(110); data.spot_blend = 0.6
        data.use_custom_distance = True; data.cutoff_distance = 1.3; data.specular_factor = 0.2
        ob = bpy.data.objects.new(f"Flood_{side}", data)
        pos, aim = Vector(d2b((0.30, 0.33, side * 0.20))), Vector(d2b((0.25, -0.40, side * 0.26)))
        ob.location = pos; ob.rotation_mode = "QUATERNION"
        ob.rotation_quaternion = (aim - pos).to_track_quat("-Z", "Y")
        shapes.EXPORT.objects.link(ob)
        data.animation_data_create(); data.animation_data.action = bpy.data.actions.new(f"{L.FLOOD_ARG}_flood_{side}")
        for fr, e in ((100, 0.0), (200, 4.0)):
            data.energy = e; data.keyframe_insert("energy", frame=fr)
        ob.EDMProps.LIGHT_POWER_ARG = L.FLOOD_ARG


# ================================================================ standby gauges
def build_gauges():
    for sk, s, t, r, arg, dial, _ in L.GAUGES:
        S = L.SURFACES[sk]; N = Vector(S["N"]); c = Vector(L.point(S, s, t))
        cylinder(f"Gauge_{arg}_Bezel", tuple(c + N * 0.007), tuple(N), r + 0.006, 0.014, "bezel", seg=28, up=S["U"])
        cylinder(f"Gauge_{arg}_Dial", tuple(c + N * 0.0142), tuple(N), r, 0.0004, "dial_" + dial, seg=28, cap_uv=True,
                 up=S["U"], smooth=False)
        mount = empty(f"Gauge_{arg}_Mount", matrix=frame_matrix(tuple(c + N * 0.0155), S["U"], S["N"]), size=0.02)
        nd = empty(f"Gauge_{arg}_Needle", parent=mount, size=0.02)
        mesh(f"Gauge_{arg}_Needle_Bar", "box", (r * 0.85, 0.0035, 0.0012), (r * 0.40, 0, 0), "white", nd)
        mesh(f"Gauge_{arg}_Hub", "cyl", (0.004, 0.003), (0, 0, 0.002), "grip", mount)
        # clockwise (as the pilot sees it) from DIAL_ZERO; local +X = dial "up", +Z towards the pilot
        frames = [(f, ((0, 0, 1), -math.radians(L.DIAL_ZERO + (f - 100) / 100 * L.DIAL_SWEEP)))
                  for f in range(0, 201, 10)]
        key(nd, f"{arg}_GAUGE", frames, "rot")


# ================================================================ seat (K-36 style) and pedals
def build_seat():
    SX = -0.05                                         # seat pan centre x
    dbox("Seat_Base", (SX - 0.05, -0.78, 0.0), (0.46, 0.13, 0.46), "seatfrm")
    dbox("Seat_Pan", (SX, -0.67, 0.0), (0.44, 0.09, 0.40), "seat", front_uv=(0, 0, 1, 1))
    for s in (-1, 1):
        box(f"Seat_Side_{s}", (SX - 0.14, -0.50, s * 0.235), ((1, 0, 0), (0, 1, 0), (0, 0, s)), (0.26, 0.30, 0.02),
            "seatfrm")
        tube(f"Seat_Rail_{s}", [(-0.40, FY + 0.05, s * 0.17), (-0.40, 0.22, s * 0.17)], 0.018, "metal")
    # K-36 ejection handle (photo): red pull loop between the knees, standing out of a black pouch on the seat front
    hx, hy = SX + 0.215, -0.665
    dbox("Eject_Pouch", (hx - 0.005, hy + 0.025, 0.0), (0.035, 0.07, 0.13), "grip")
    loop = [(hx, hy + 0.05, -0.055), (hx + 0.03, hy + 0.11, -0.058), (hx + 0.05, hy + 0.15, -0.045),
            (hx + 0.055, hy + 0.165, -0.015), (hx + 0.055, hy + 0.165, 0.015), (hx + 0.05, hy + 0.15, 0.045),
            (hx + 0.03, hy + 0.11, 0.058), (hx, hy + 0.05, 0.055)]
    tube("Eject_Handle", loop, 0.009, "red", seg=12)
    back_c = Vector((-0.33, -0.27, 0.0)); lean = math.radians(14)
    bu = Vector((-math.sin(lean), math.cos(lean), 0)); bn = Vector((math.cos(lean), math.sin(lean), 0))
    box("Seat_Back", tuple(back_c), ((0, 0, 1), tuple(bu), tuple(bn)), (0.20, 0.42, 0.05), "seat",
        front_uv=(0, 0, 1, 1.6))
    box("Seat_Back_Frame", tuple(back_c - bn * 0.07), ((0, 0, 1), tuple(bu), tuple(bn)), (0.23, 0.45, 0.03), "seatfrm")
    dbox("Headbox", (-0.45, 0.21, 0.0), (0.17, 0.26, 0.36), "seatfrm")
    dbox("Headbox_Top", (-0.43, 0.355, 0.0), (0.13, 0.03, 0.30), "seatfrm")
    box("Headrest", (-0.355, 0.19, 0.0), ((0, 0, 1), (0, 1, 0), (1, 0, 0)), (0.12, 0.09, 0.025), "seat",
        front_uv=(0, 0, 1, 0.8))
    for s in (-1, 1):   # harness: shoulder straps over the back cushion, lap belt
        top = back_c + bu * 0.38 + bn * 0.06 + Vector((0, 0, s * 0.07))
        bot = Vector((SX + 0.12, -0.58, s * 0.05))
        mid = top.lerp(bot, 0.5) + bn * 0.03
        for nm, a, b in (("Up", top, mid), ("Lo", mid, bot)):
            d = (b - a).normalized(); n = d.cross(Vector((0, 0, 1))).normalized()
            if n.dot(Vector(L.EYE) - a) < 0: n = -n
            box(f"Strap_{s}_{nm}", tuple((a + b) / 2), ((0, 0, 1), tuple(d), tuple(n)),
                (0.022, (b - a).length / 2, 0.003), "strap", front_uv=(0, 0, 1, 2))
        box(f"Lap_Belt_{s}", (SX + 0.10, -0.60, s * 0.13), ((0, 0, 1), (1, 0, 0), (0, 1, 0)), (0.09, 0.022, 0.004),
            "strap", front_uv=(0, 0, 1, 1))
    dbox("Harness_Buckle", (SX + 0.12, -0.585, 0.0), (0.05, 0.012, 0.07), "metal")


PEDAL_ARG = 235          # FM_PEDAL -1..1 (mainpanel_init.lua); right pedal forward = +1
PEDAL_TRAVEL = 0.05      # m fore / aft at full deflection


def build_pedals():
    for s in (-1, 1):
        nm = "L" if s < 0 else "R"
        mount = empty(f"Pedal_{nm}_Mount")                       # at the origin: children keep their world place
        for ob in (tube(f"Pedal_{nm}_Arm", [(1.00, -0.60, 0.13 * s), (0.93, -0.70, 0.13 * s)], 0.012, "metal"),
                   box(f"Pedal_{nm}", (0.92, -0.75, 0.13 * s),
                       ((0, 0, 1), (math.sin(0.35), math.cos(0.35), 0), (-math.cos(0.35), math.sin(0.35), 0)),
                       (0.045, 0.075, 0.008), "metal")):
            ob.parent = mount
        d = PEDAL_TRAVEL * s                                     # right rudder: right pedal fwd, left pedal aft
        key(mount, f"{PEDAL_ARG}_Pedal_{nm}", [(0, d2b((d, 0, 0))), (100, d2b((0, 0, 0))), (200, d2b((-d, 0, 0)))],
            "loc")


# ================================================================ canopy bows and mirrors (follow the glass)
def bow(name, x0, x1, depth=0.038, n=33):
    """Frame between x0 and x1 following the canopy section: inner face plus aft and forward edges."""
    ts = [math.pi * k / (n - 1) for k in range(n)]
    o0 = [canopy_point(x0, t, 0.004) for t in ts]; o1 = [canopy_point(x1, t, 0.004) for t in ts]
    i0 = [canopy_point(x0, t, depth) for t in ts]; i1 = [canopy_point(x1, t, depth) for t in ts]
    loft(name + "_In", [i0, i1], "frame", tile=0.3, face_eye=True, smooth=True)
    loft(name + "_Aft", [o0, i0], "frame", tile=0.3, face_eye=True)
    loft(name + "_Fwd", [i1, o1], "frame", tile=0.3, face_eye=True)


def build_canopy_frame():
    wx0, wx1 = (x - OX for x in G.FRAME_X["windscreen"])
    ax0, ax1 = (x - OX for x in G.FRAME_X["canopy_aft"])
    bow("Windscreen_Bow", wx0, wx1)
    bow("Canopy_Bow_Aft", ax0, ax1)
    for k, t in enumerate((math.pi * 0.5, math.pi * 0.27, math.pi * 0.73)):     # three rear-view mirrors
        p = Vector(canopy_point(wx0, t, 0.065)); R, U, N = facing_frame(tuple(p))
        w = 0.12 if k == 0 else 0.08
        box(f"Mirror_{k}_Frame", tuple(p), (R, U, N), (w / 2 + 0.006, 0.026, 0.008), "bezel")
        box(f"Mirror_{k}", tuple(p + N * 0.0085), (R, U, N), (w / 2, 0.020, 0.0005), "mirror")
        tube(f"Mirror_{k}_Stem", [tuple(p + U * 0.02), canopy_point(wx0 + 0.02, t, 0.03)], 0.005, "bezel")


# ================================================================ stick (args 231 pitch, 232 roll), throttle (233)
def build_stick():
    STK = Vector((0.30, -0.72, 0.0))
    pitch = empty("Stick_Pitch", matrix=Matrix.Translation(d2b(STK)))
    roll = empty("Stick_Roll", parent=pitch)
    cylinder("Stick_Boot", tuple(STK + V(0, 0.03, 0)), (0, 1, 0), 0.06, 0.06, "grip", r2=0.02, seg=16)
    mesh("Stick_Shaft", "cyl", (0.012, 0.30), (0, 0, 0.15), "metal", roll)
    mesh("Stick_Grip_Lo", "cyl", (0.019, 0.10), (0.004, 0, 0.35), "grip", roll, rot=(0, math.radians(-8), 0))
    mesh("Stick_Grip_Head", "box", (0.05, 0.042, 0.05), (0.012, 0, 0.415), "grip", roll)
    mesh("Stick_Hat", "cyl", (0.006, 0.012), (0.012, 0, 0.445), "metal", roll)
    mesh("Stick_Trigger", "box", (0.012, 0.016, 0.03), (0.035, 0, 0.375), "red", roll)
    mesh("Stick_Pinky", "box", (0.03, 0.02, 0.006), (-0.02, 0, 0.32), "metal", roll)
    R14 = math.radians(14.0)
    # +pitch = stick aft (top moves -x): rotation about DCS +z = Blender -y; +roll = stick right: about DCS +x
    key(pitch, "231_Stick_Pitch", [(0, ((0, -1, 0), -R14)), (100, ((0, -1, 0), 0.0)), (200, ((0, -1, 0), R14))], "rot")
    key(roll, "232_Stick_Roll", [(0, ((1, 0, 0), -R14)), (100, ((1, 0, 0), 0.0)), (200, ((1, 0, 0), R14))], "rot")


def build_throttle():
    S = L.SURFACES[L.THROTTLE["surface"]]
    THR = Vector(L.point(S, *L.THROTTLE["pivot_st"], -0.02))
    thr = empty("Throttle", matrix=Matrix.Translation(d2b(THR)))
    for k, dz in enumerate((-0.012, 0.012)):
        mesh(f"Throttle_Lever_{k}", "box", (0.018, 0.010, 0.17), (0, -dz, 0.085), "metal", thr)
    mesh("Throttle_Grip", "box", (0.075, 0.055, 0.07), (0.012, 0, 0.19), "grip", thr)
    mesh("Throttle_Grip_Top", "box", (0.06, 0.05, 0.015), (0.008, 0, 0.231), "grip", thr)
    mesh("Throttle_Btn_A", "cyl", (0.006, 0.01), (0.03, -0.02, 0.236), "red", thr)
    mesh("Throttle_Btn_B", "cyl", (0.005, 0.01), (0.0, -0.02, 0.236), "metal", thr)
    # 0 = idle (lever aft), 1 = full AB (lever forward 40 deg): top moves +x = rotation about Blender +y
    key(thr, "233_Throttle", [(100, ((0, 1, 0), math.radians(-20))), (200, ((0, 1, 0), math.radians(20)))], "rot")
    grip = connector("THROTTLE_HANDLE", Matrix.Translation((0.012, 0, 0.19)), half=0.01)   # VR grab point
    grip.parent = thr                                                                     # (VR_config.lua)


# ================================================================ switches (args = clickabledata.lua)
def build_switch(arg, kind, S, s, t):
    """One switch on surface S at (s, t): kind 'sw2'/'sw3' toggle, 'btn' push button, 'knob' rotary, 'gear'
    gear lever. Mount empty on the panel, moving empty keyed on the arg, clickable connector PNT_<arg>."""
    mtx = frame_matrix(L.point(S, s, t), S["U"], S["N"])
    mount = empty(f"SW_{arg}_Mount", matrix=mtx, size=0.02)
    moving = empty(f"SW_{arg}_Anim", parent=mount, size=0.02)
    red = arg in L.GUARDED
    if kind in ("sw2", "sw3"):
        mesh(f"SW_{arg}_Base", "cyl", (0.009, 0.006), (0, 0, 0.003), "metal", mount)
        mesh(f"SW_{arg}_Nut", "cyl", (0.006, 0.004), (0, 0, 0.008), "frame", mount)
        mesh(f"SW_{arg}_Bat", "cyl", (0.0032, 0.022), (0, 0, 0.011), "white", moving)
        mesh(f"SW_{arg}_Tip", "cyl", (0.0045, 0.006), (0, 0, 0.022), "red" if red else "white", moving)
        A = math.radians(25.0)   # arg 0 -> lever aft/down, 1 -> forward/up (about local +Y)
        key(moving, f"{arg}_SW", [(100, ((0, 1, 0), -A)), (200, ((0, 1, 0), A))], "rot")
        if red:   # guard: two red cheeks either side of the bat
            for gy in (-1, 1):
                mesh(f"SW_{arg}_Guard_{gy}", "box", (0.03, 0.003, 0.022), (0, gy * 0.011, 0.011), "red", mount)
    elif kind == "btn":
        mesh(f"SW_{arg}_Ring", "cyl", (0.011, 0.005), (0, 0, 0.0025), "bezel", mount)
        mesh(f"SW_{arg}_Cap", "cyl", (0.0085, 0.008), (0, 0, 0.007), "red" if red else "grip", moving)
        key(moving, f"{arg}_BTN", [(100, Vector((0, 0, 0))), (200, Vector((0, 0, -0.004)))], "loc")
    elif kind == "knob":
        mesh(f"SW_{arg}_Skirt", "cyl", (0.013, 0.004), (0, 0, 0.002), "frame", moving)
        mesh(f"SW_{arg}_Knob", "cyl", (0.010, 0.014), (0, 0, 0.011), "grip", moving)
        mesh(f"SW_{arg}_Mark", "box", (0.012, 0.0025, 0.003), (0.005, 0, 0.0185), "white", moving)
        key(moving, f"{arg}_KNOB", [(100, ((0, 0, 1), math.radians(135))), (200, ((0, 0, 1), math.radians(-135)))], "rot")
    else:   # gear lever: arm out of the wing, white wheel knob; 0 = up (gear retracted), 1 = down
        mesh(f"SW_{arg}_Arm", "cyl", (0.0055, 0.07), (0, 0, 0.035), "metal", moving)
        mesh(f"SW_{arg}_Knob", "cyl", (0.02, 0.014), (0, 0, 0.072), "white", moving, rot=(math.pi / 2, 0, 0))
        A = math.radians(28.0)
        key(moving, f"{arg}_GEAR", [(100, ((0, 1, 0), A)), (200, ((0, 1, 0), -A))], "rot")
    reach = 0.07 if kind == "gear" else 0.015
    connector(f"PNT_{arg}", mtx @ Matrix.Translation((0, 0, reach)), half=0.025 if kind == "gear" else 0.018)


def build_switches():
    for arg, (kind, sk, s, t, _) in L.SWITCHES.items():
        build_switch(arg, kind, L.SURFACES[sk], s, t)
    for sk, s, t, r in (("lcon", 0.06, 0.045, 0.016),):
        S = L.SURFACES[sk]; N = Vector(S["N"])       # decorative oxygen knob without an argument
        cylinder(f"Deco_Knob_{sk}_{s}", tuple(Vector(L.point(S, s, t)) + N * 0.008), tuple(N), r, 0.016, "grip", seg=16)


def add_boxes():
    for nm, kind, half, c in (("Bounding_Box", "BOUNDING_BOX", (1.00, 0.65, 0.75), (0.18, 0, -0.20)),
                              ("User_Box", "USER_BOX", (0.95, 0.60, 0.70), (0.18, 0, -0.22))):
        bx = empty(nm, display="CUBE", size=1.0); bx.scale = half; bx.location = c
        bx.EDMProps.SPECIAL_TYPE = kind


# ================================================================ main
def set_glow_args(export):
    """Bind the backlit materials' keyed emissive value to PANEL_LIGHT_ARG on every object that uses them (the
    exporter reads the arg from the object, EDMProps.EMISSIVE_ARG)."""
    n = 0
    for ob in export.all_objects:
        if ob.type == "MESH" and any(m and m.get("su57_glow") for m in ob.data.materials):
            ob.EDMProps.EMISSIVE_ARG = PANEL_LIGHT_ARG; n += 1
    print(f"=== panel backlighting: {n} objects on arg {PANEL_LIGHT_ARG}")


def main():
    os.makedirs(TEXDIR, exist_ok=True)
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    prepare_scene(scene)
    materials = make_materials()
    export = bpy.data.collections.new("Export"); scene.collection.children.link(export)
    shapes.init(export, materials)

    build_tub()
    build_panels()
    build_hood_and_hud()
    build_annunciators()
    build_mfds()
    build_gauges()
    build_seat()
    build_pedals()
    build_canopy_frame()
    build_stick()
    build_throttle()
    build_switches()
    build_flood_lights()
    add_boxes()
    set_glow_args(export)

    save_blend(BLEND)
    meshes = [o for o in export.objects if o.type == "MESH"]
    print(f"=== cockpit scene saved: {BLEND}  meshes {len(meshes)}  "
          f"triangles {sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)}")
    print_todo()
    export_from_argv(scene)


main()
