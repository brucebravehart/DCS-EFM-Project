"""Shared Su-57 cockpit layout (pure Python, no numpy): used by make_textures.py (panel artwork) and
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
PANEL_HALF_U = 0.355         # two ~15" displays edge to edge, as in the Su-57 (photo: Dubai 2025)
PANEL_V = (-0.20, 0.18)
WING_W, WING_ANG = 0.095, math.radians(25.0)    # outer edge stays inside the wall (WALL_Z)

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
    # up-front control panel under the HUD: small display with knobs either side (photo)
    "ufcp": _surface("ufcp", (0.598, -0.085, -0.13), (0, 0, 1), (math.sin(math.radians(12)), math.cos(math.radians(12)), 0),
                     0.26, 0.095),
}

# ---------------------------------------------------------------- sub-panels (painted): surface, s0, s1, t0, t1, title
SUBPANELS = [
    ("lcon", 0.005, 0.185, 0.62, 0.715, "ЭЛЕКТРОПИТАНИЕ"),
    ("lcon", 0.005, 0.070, 0.28, 0.615, "ЗАПУСК"),
    ("lcon", 0.005, 0.185, 0.09, 0.275, "ДВИГАТЕЛИ / ТОПЛИВО"),
    ("lcon", 0.005, 0.185, 0.005, 0.085, "О2 / ПОЖАРОТУШЕНИЕ"),
    ("rcon", 0.005, 0.185, 0.46, 0.555, "ПОДСВЕТ"),
    ("rcon", 0.005, 0.185, 0.36, 0.455, "АВТОПИЛОТ"),
    ("rcon", 0.005, 0.185, 0.17, 0.355, "ШАССИ / ФОНАРЬ / ЗАПРАВКА"),
    ("rcon", 0.005, 0.185, 0.005, 0.165, "РЭБ"),
    ("panel", 0.010, 0.700, 0.004, 0.075, "ВООРУЖЕНИЕ"),
    ("lwing", 0.006, 0.089, 0.205, 0.372, "ФАРЫ"),
    ("lwing", 0.006, 0.089, 0.010, 0.198, "ШАССИ"),
    ("rwing", 0.006, 0.089, 0.190, 0.372, "ТАБЛО"),
    ("rwing", 0.006, 0.089, 0.040, 0.183, "СДУ"),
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
    125: ("sw2", "lwing", 0.027, 0.245, "АНО"),
    126: ("sw2", "lwing", 0.068, 0.245, "МАЯК"),
    127: ("sw3", "lwing", 0.047, 0.320, "ФАРА"),
    128: ("knob", "rcon", 0.040, 0.502, "СТРОЙ"),
    129: ("knob", "rcon", 0.095, 0.502, "ПОДСВ"),
    130: ("knob", "rcon", 0.150, 0.502, "ЗАЛИВ"),    # flood light
    # fuel: crossfeed, dump; fire handles (pull = fuel off + extinguisher)
    104: ("sw2", "lcon", 0.095, 0.225, "КОЛЬЦ"),
    103: ("sw2", "lcon", 0.095, 0.140, "СЛИВ"),
    112: ("sw2", "lcon", 0.110, 0.042, "ЛЕВ"),
    113: ("sw2", "lcon", 0.155, 0.042, "ПРАВ"),
    # autopilot (Systems/flight_aids.lua)
    151: ("btn", "rcon", 0.034, 0.404, "СТАБ"),
    152: ("btn", "rcon", 0.075, 0.404, "ВЫС"),
    153: ("btn", "rcon", 0.116, 0.404, "ГОР"),
    154: ("btn", "rcon", 0.157, 0.404, "ОТКЛ"),
    # refuelling probe, drag chute
    131: ("sw2", "rcon", 0.040, 0.215, "ШТАНГА"),
    155: ("btn", "rcon", 0.095, 0.215, "ПАРАШ"),
    # EW panel: receiver power and volume, jammer, program; bingo fuel, stopwatch
    142: ("sw2", "rcon", 0.040, 0.112, "СПО"),
    143: ("knob", "rcon", 0.095, 0.112, "ГРОМК"),
    141: ("btn", "rcon", 0.150, 0.112, "ПОМЕХА"),
    144: ("btn", "rcon", 0.040, 0.045, "ПРОГР"),
    156: ("knob", "rcon", 0.095, 0.045, "ОСТАТ"),
    157: ("btn", "rcon", 0.150, 0.045, "СЕК"),
    121: ("sw2", "rcon", 0.040, 0.300, "ТОРМ"),
    122: ("sw2", "rcon", 0.095, 0.300, "ФОНАРЬ"),
    123: ("sw2", "rcon", 0.150, 0.300, "АВАР ШАС"),
    135: ("sw2", "panel", 0.060, 0.030, "ГЛ ВЫКЛ"),
    136: ("sw3", "panel", 0.178, 0.030, "РЕЖИМ"),
    137: ("btn", "panel", 0.296, 0.030, "ТОЧКА"),
    138: ("btn", "panel", 0.414, 0.030, "СБРОС"),
    139: ("sw3", "panel", 0.532, 0.030, "ЛТЦ"),
    140: ("btn", "panel", 0.650, 0.030, "ОТСТР"),
    161: ("btn", "rwing", 0.027, 0.150, "КОНТР"),
    115: ("sw3", "rwing", 0.068, 0.150, "РЕЖ"),
    116: ("btn", "rwing", 0.027, 0.080, "СБРОС"),
    117: ("sw2", "rwing", 0.068, 0.080, "УВТ"),
    147: ("knob", "ufcp", 0.024, 0.062, "ЯРК"),
    148: ("btn", "ufcp", 0.236, 0.062, "РЕЖ"),
    149: ("knob", "ufcp", 0.236, 0.025, "КАН"),     # radio channel 1-20 (Systems/radio_ctrl.lua)
    150: ("knob", "ufcp", 0.024, 0.025, "ТЧК"),     # steerpoint (Systems/nav.lua)
    120: ("gear", "lwing", 0.047, 0.090, ""),
}
GUARDED = {123, 138, 135, 103, 112, 113}                       # red guard / red cap
MFD = {"L": dict(u=-0.175, v=0.035), "R": dict(u=0.175, v=0.035)}
MFD_SCREEN = (0.300, 0.225)     # w, h: ~15" 4:3 displays as in the Su-57 (photo)
MFD_BEZEL = (0.340, 0.265)      # 20 mm frame carrying the keys
MFD_KEYS = (9, 6)               # keys per top / bottom row, per side column
MFD_KEY_OUT = 0.010             # key centres outside the screen edge
MFD_PAGE_BTN = {"L": 145, "R": 146}             # bottom-centre bezel key on each display
# direct page keys (roadmap AV-9), in the order of the page labels in MFI_pages.lua; args MFD_PAGE_ARG0 + index
# (the up-front panel hides the inner half of both top rows from the pilot, so only outer top keys are used)
_BOTTOM = ("B1", "B2", "B3", "B5", "B6", "B7")
MFD_PAGE_KEYS = {"L": ("T2", "T3") + _BOTTOM, "R": ("T5", "T6") + _BOTTOM}
MFD_PAGE_ARG0 = {"L": 170, "R": 178}
FLOOD_ARG = 301                                 # flood light brightness (Systems/lights.lua)

# ---------------------------------------------------------------- gauges: (surface, s, t, radius, arg, dial, label)
# None: the Su-57 cockpit is all glass (photo); the standby data are on the MFI pages. Args 200 / 202 / 204 / 212
# stay in mainpanel_init.lua without a needle in the model.
GAUGES = []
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
# the 12 panel lamps sit in a 2 x 6 grid on the right wing
LAMP_GRID = dict(surface="rwing", s0=0.026, ds=0.043, t0=0.350, dt=-0.028, w=0.039, h=0.022, cols=2)
# master caution (lamp + push button 160) and fire lamps on top of the hood
HOOD_LAMPS = {224: (-0.25, 0.060, 0.030), 225: (0.215, 0.050, 0.026), 226: (0.27, 0.050, 0.026)}   # z, w, h
MASTER_CAUTION_BTN = 160

def lamp_uv(arg):
    i = LAMP_ORDER.index(arg); c, r = LAMP_ATLAS
    col, row = i % c, i // c
    return (col / c, 1 - (row + 1) / r, (col + 1) / c, 1 - row / r)     # u0, v0, u1, v1 (v up)
