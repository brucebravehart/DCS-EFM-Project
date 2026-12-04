"""Shared Su-57 cockpit layout (pure Python, no numpy): used by make_cockpit_textures.py (panel artwork) and
build_cockpit.py (Blender geometry), so painted legends and 3D switches line up.

Frame: DCS cockpit frame (x fwd, y up, z right, metres), origin = cockpit_local_point (5.35, 0.88, 0) of
mainpanel_init.lua; the pilot's eye is at EYE.

A *surface* is a flat, textured plate: origin O = its lower-left corner as the pilot sees it, R = the pilot's
"right" along the plate, U = "up" along the plate, W x H metres. A point on it is O + R*s + U*t; texture pixel
(s, t) -> (s * ppm, (H - t) * ppm).
"""
import math

EYE = (0.05, 0.10, 0.0)

# ---------------------------------------------------------------- vector helpers (tuples)
def add(*v): return tuple(sum(c) for c in zip(*v))
def mul(a, k): return tuple(c * k for c in a)
def sub(a, b): return tuple(x - y for x, y in zip(a, b))
def dot(a, b): return sum(x * y for x, y in zip(a, b))
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def norm(a):
    l = math.sqrt(dot(a, a)); return mul(a, 1.0 / l)

# ---------------------------------------------------------------- tub
FLOOR_Y = -0.85
CONSOLE_Y = -0.40            # console body top; plates add PLATE_T
PLATE_T = 0.006
WALL_Z = 0.455               # inner side wall
CON_IN = 0.255               # inboard edge of the side consoles
CON_X = (-0.38, 0.40)        # aft / forward end of the consoles
TUB_X = (-0.42, 1.16)        # aft bulkhead .. windscreen base

# ---------------------------------------------------------------- front panel (tilted 15 deg, top forward)
TILT = math.radians(15.0)
P_C = (0.75, -0.28, 0.0)
P_V = (math.sin(TILT), math.cos(TILT), 0.0)     # up along the panel
P_U = (0.0, 0.0, 1.0)                           # right
P_N = (-math.cos(TILT), math.sin(TILT), 0.0)    # out of the panel, towards the pilot
PANEL_HALF_U = 0.30
PANEL_V = (-0.20, 0.18)
WING_W, WING_ANG = 0.14, math.radians(25.0)

def ppos(u, v, off=0.0): return add(P_C, mul(P_U, u), mul(P_V, v), mul(P_N, off))

# glareshield hood and HUD (HUD_X / HUD_Y / connector sizes keep the HUD symbology calibration)
HOOD_X, HOOD_TOP = 0.66, -0.03
HUD_X, HUD_Y, HUD_HALF = 0.62, 0.098, 0.075

# ---------------------------------------------------------------- surfaces
def _surface(name, O, R, U, W, H, tex=None):
    R, U = norm(R), norm(U)
    N = cross(R, U)
    centre = add(O, mul(R, W / 2), mul(U, H / 2))
    if dot(N, sub(EYE, centre)) < 0: N = mul(N, -1)
    return dict(name=name, O=O, R=R, U=U, N=N, W=W, H=H, tex=tex or f"su57_cpt_{name}")

def point(S, s, t, off=0.0):
    return add(S["O"], mul(S["R"], s), mul(S["U"], t), mul(S["N"], off))

SURF_Y = CONSOLE_Y + PLATE_T
_wl = add(mul(P_U, -math.cos(WING_ANG)), mul(P_N, math.sin(WING_ANG)))     # left wing, hinge -> outer edge
_wr = add(mul(P_U, math.cos(WING_ANG)), mul(P_N, math.sin(WING_ANG)))
_hinge_l, _hinge_r = ppos(-PANEL_HALF_U, PANEL_V[0]), ppos(PANEL_HALF_U, PANEL_V[0])
PANEL_H = PANEL_V[1] - PANEL_V[0]
SURFACES = {
    "lcon": _surface("lcon", (CON_X[0] + 0.02, SURF_Y, -WALL_Z + 0.01), (0, 0, 1), (1, 0, 0),
                     WALL_Z - 0.01 - CON_IN, CON_X[1] - CON_X[0] - 0.04),
    "rcon": _surface("rcon", (CON_X[0] + 0.02, SURF_Y, CON_IN), (0, 0, 1), (1, 0, 0),
                     WALL_Z - 0.01 - CON_IN, CON_X[1] - CON_X[0] - 0.04),
    "panel": _surface("panel", ppos(-PANEL_HALF_U, PANEL_V[0], 0.0005), P_U, P_V, 2 * PANEL_HALF_U, PANEL_H),
    "lwing": _surface("lwing", add(_hinge_l, mul(_wl, WING_W)), mul(_wl, -1), P_V, WING_W, PANEL_H),
    "rwing": _surface("rwing", _hinge_r, _wr, P_V, WING_W, PANEL_H),
    "ufcp": _surface("ufcp", (0.598, -0.045, -0.10), (0, 0, 1), (math.sin(math.radians(12)), math.cos(math.radians(12)), 0),
                     0.20, 0.055),
}

# ---------------------------------------------------------------- sub-panels (painted): surface, s0, s1, t0, t1, title
SUBPANELS = [
    ("lcon", 0.005, 0.185, 0.62, 0.715, "ЭЛЕКТРОПИТАНИЕ"),
    ("lcon", 0.005, 0.070, 0.28, 0.615, "ЗАПУСК"),
    ("lcon", 0.005, 0.185, 0.09, 0.275, "ДВИГАТЕЛИ / ТОПЛИВО"),
    ("lcon", 0.005, 0.185, 0.005, 0.085, "КИСЛОРОД"),
    ("rcon", 0.005, 0.185, 0.36, 0.555, "ОСВЕЩЕНИЕ"),
    ("rcon", 0.005, 0.185, 0.17, 0.355, "ШАССИ / ФОНАРЬ"),
    ("rcon", 0.005, 0.185, 0.005, 0.165, "СВЯЗЬ"),
    ("panel", 0.010, 0.590, 0.004, 0.075, "ВООРУЖЕНИЕ"),
    ("rwing", 0.008, 0.132, 0.228, 0.372, "ТАБЛО"),
    ("rwing", 0.008, 0.132, 0.095, 0.222, "СДУ"),
]
THROTTLE = dict(surface="lcon", s=(0.078, 0.182), t=(0.30, 0.60), pivot_st=(0.13, 0.44))   # quadrant slot
RC_DISPLAY = dict(surface="rcon", s=0.095, t=0.645, w=0.15, h=0.11)

# ---------------------------------------------------------------- switches: arg -> (kind, surface, s, t, label)
# Kinds as in clickabledata.lua: sw2 toggle, sw3 three-position, btn push button, knob rotary 0..1, gear lever.
SWITCHES = {
    100: ("sw2", "lcon", 0.040, 0.665, "АКК"),
    101: ("sw2", "lcon", 0.095, 0.665, "ГЕН Л"),
    102: ("sw2", "lcon", 0.150, 0.665, "ГЕН П"),
    105: ("sw2", "lcon", 0.0375, 0.555, "ВСУ"),
    106: ("btn", "lcon", 0.0375, 0.455, "ЗАП Л"),
    107: ("btn", "lcon", 0.0375, 0.355, "ЗАП П"),
    108: ("sw2", "lcon", 0.050, 0.225, "НАСОС Л"),
    109: ("sw2", "lcon", 0.140, 0.225, "НАСОС П"),
    110: ("sw2", "lcon", 0.050, 0.140, "ДВ Л"),
    111: ("sw2", "lcon", 0.140, 0.140, "ДВ П"),
    125: ("sw2", "rcon", 0.040, 0.505, "АНО"),
    126: ("sw2", "rcon", 0.095, 0.505, "МАЯК"),
    127: ("sw3", "rcon", 0.150, 0.505, "ФАРА"),
    128: ("knob", "rcon", 0.060, 0.415, "СТРОЙ"),
    129: ("knob", "rcon", 0.130, 0.415, "ПОДСВ"),
    121: ("sw2", "rcon", 0.040, 0.300, "ТОРМ"),
    122: ("sw2", "rcon", 0.095, 0.300, "ФОНАРЬ"),
    123: ("sw2", "rcon", 0.150, 0.300, "АВАР ШАС"),
    135: ("sw2", "panel", 0.050, 0.030, "ГЛ ВЫКЛ"),
    136: ("sw3", "panel", 0.150, 0.030, "РЕЖИМ"),
    137: ("btn", "panel", 0.250, 0.030, "ТОЧКА"),
    138: ("btn", "panel", 0.350, 0.030, "СБРОС"),
    139: ("sw3", "panel", 0.450, 0.030, "ЛТЦ"),
    140: ("btn", "panel", 0.550, 0.030, "ОТСТР"),
    161: ("btn", "rwing", 0.035, 0.195, "КОНТР"),
    115: ("sw3", "rwing", 0.105, 0.195, "РЕЖ СДУ"),
    116: ("btn", "rwing", 0.035, 0.125, "СБРОС"),
    117: ("sw2", "rwing", 0.105, 0.125, "УВТ"),
    147: ("knob", "ufcp", 0.018, 0.0275, ""),
    148: ("btn", "ufcp", 0.182, 0.0275, ""),
    120: ("gear", "lwing", 0.070, 0.060, "ШАССИ"),
}
GUARDED = {123, 138, 135}                       # red guard / red cap
MFD = {"L": dict(u=-0.148, v=0.02), "R": dict(u=0.148, v=0.02)}
MFD_BEZEL, MFD_SCREEN = 0.27, 0.215
MFD_PAGE_BTN = {"L": 145, "R": 146}             # bottom-centre bezel key on each display

# ---------------------------------------------------------------- gauges: (surface, s, t, radius, arg, dial, label)
GAUGES = [
    ("lwing", 0.070, 0.318, 0.034, 200, "ias", "V км/ч"),
    ("lwing", 0.070, 0.238, 0.034, 202, "alt", "H км"),
    ("lwing", 0.070, 0.158, 0.034, 204, "aoa", "α°"),
    ("rwing", 0.070, 0.048, 0.032, 212, "fuel", "ТОПЛ т"),
]
DIAL_SWEEP = 330.0          # degrees of needle travel for arg 0 -> 1, clockwise; arg 0 at DIAL_ZERO
DIAL_ZERO = -165.0          # degrees from 12 o'clock (negative = anticlockwise)

# ---------------------------------------------------------------- annunciators: arg -> (legend, colour)
LAMPS = {
    217: ("СРЫВ", "red"), 218: ("ОГРАН", "amber"), 219: ("СДУ НОРМ", "green"),
    220: ("СДУ РУЧН", "amber"), 221: ("СДУ ПРЯМ", "red"), 222: ("ОТСЕК ОСН", "amber"),
    223: ("ОТСЕК БОК", "amber"), 227: ("ОСТАТОК", "amber"), 228: ("ГЕН ЛЕВ", "amber"),
    229: ("ГЕН ПРАВ", "amber"), 230: ("ОРУЖ ВКЛ", "green"), 234: ("ФОНАРЬ", "red"),
    224: ("ВНИМАНИЕ", "amber"), 225: ("ПОЖАР ЛЕВ", "red"), 226: ("ПОЖАР ПРАВ", "red"),
}
LAMP_ORDER = [217, 218, 219, 220, 221, 222, 223, 227, 228, 229, 230, 234, 224, 225, 226]   # atlas cell order
LAMP_ATLAS = (4, 4)                               # columns, rows
# the 12 panel lamps sit in a 3 x 4 grid on the right wing
LAMP_GRID = dict(surface="rwing", s0=0.027, ds=0.043, t0=0.335, dt=-0.028, w=0.039, h=0.022, cols=3)
# master caution (lamp + push button 160) and fire lamps on top of the hood
HOOD_LAMPS = {224: (-0.25, 0.060, 0.030), 225: (0.215, 0.050, 0.026), 226: (0.27, 0.050, 0.026)}   # z, w, h
MASTER_CAUTION_BTN = 160

def lamp_uv(arg):
    i = LAMP_ORDER.index(arg); c, r = LAMP_ATLAS
    col, row = i % c, i // c
    return (col / c, 1 - (row + 1) / r, (col + 1) / c, 1 - row / r)     # u0, v0, u1, v1 (v up)
