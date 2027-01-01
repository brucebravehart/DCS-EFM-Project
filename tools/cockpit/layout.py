"""Shared Su-57 cockpit layout (pure Python, no numpy): used by make_textures.py (panel artwork) and
build_cockpit.py (Blender geometry), so painted legends and 3D switches line up.

Frame: DCS cockpit frame (x fwd, y up, z right, metres), origin = cockpit_local_point (5.35, 0.88, 0) of
mainpanel_init.lua; the pilot's eye is at EYE.

A *surface* is a flat, textured plate: origin O = its lower-left corner as the pilot sees it, R = the pilot's
"right" along the plate, U = "up" along the plate, W x H metres. A point on it is O + R*s + U*t; texture pixel
(s, t) -> (s * ppm, (H - t) * ppm).
"""
import math

EYE = (0.05, 0.19, 0.0)      # level with the HUD centre (Views.lua EYE_UP)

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
# Positions below were measured on two cockpit photos (Dubai 2025 and a night shot): both cameras were solved against
# the display, which has the proportion 2.7 : 1 in both, i.e. one panoramic screen shared by the two MFI halves.
PANEL_HALF_U = 0.345
WING_V = (-0.115, 0.160)
WING_W, WING_ANG, WING_OFF = 0.096, math.radians(25.0), 0.030    # outer edge stays inside the wall (WALL_Z)
STRIP_V = (0.186, 0.268)     # panels between the display and the shroud

def ppos(u, v, off=0.0): return add(P_C, mul(P_U, u), mul(P_V, v), mul(P_N, off))

# glareshield hood and HUD (HUD_X / HUD_Y / connector sizes keep the HUD symbology calibration)
HOOD_X, HOOD_TOP = 0.60, 0.078
UFCP_SCREEN = dict(s=0.145, t=0.056, w=0.152, h=0.086)      # live display on the surface "ufcp"
HUD_X, HUD_Y, HUD_HALF = 0.62, 0.188, 0.075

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
_hinge_l, _hinge_r = ppos(-PANEL_HALF_U, WING_V[0], WING_OFF), ppos(PANEL_HALF_U, WING_V[0], WING_OFF)
WING_H = WING_V[1] - WING_V[0]
_slope = lambda x0, y0, x1, y1: ((x1 - x0, y1 - y0, 0), math.hypot(x1 - x0, y1 - y0))
_lf, _lfh = _slope(0.375, -0.388, 0.655, -0.338)       # forward left console, sloping up to the wing (photo)
_rf, _rfh = _slope(0.375, -0.388, 0.600, -0.340)       # forward right console with the portrait display
_kn, _knh = _slope(0.655, -0.505, 0.705, -0.395)       # knee panel under the display
SURFACES = {
    "lcon": _surface("lcon", (CON_X[0] + 0.02, SURF_Y, -WALL_Z + 0.01), (0, 0, 1), (1, 0, 0),
                     WALL_Z - 0.01 - CON_IN, CON_X[1] - CON_X[0] - 0.04),
    "rcon": _surface("rcon", (CON_X[0] + 0.02, SURF_Y, CON_IN), (0, 0, 1), (1, 0, 0),
                     WALL_Z - 0.01 - CON_IN, CON_X[1] - CON_X[0] - 0.04),
    "lfwd": _surface("lfwd", (0.375, -0.388, -WALL_Z + 0.012), (0, 0, 1), _lf, 0.190, _lfh),
    "rfwd": _surface("rfwd", (0.375, -0.388, CON_IN + 0.004), (0, 0, 1), _rf, 0.186, _rfh),
    "knee": _surface("knee", (0.655, -0.505, -0.095), (0, 0, 1), _kn, 0.190, _knh),
    "lwing": _surface("lwing", add(_hinge_l, mul(_wl, WING_W)), mul(_wl, -1), P_V, WING_W, WING_H),
    "rwing": _surface("rwing", _hinge_r, _wr, P_V, WING_W, WING_H),
    "lstrip": _surface("lstrip", ppos(-0.340, STRIP_V[0], 0.012), P_U, P_V, 0.200, STRIP_V[1] - STRIP_V[0]),
    "rstrip": _surface("rstrip", ppos(0.100, STRIP_V[0], 0.012), P_U, P_V, 0.240, STRIP_V[1] - STRIP_V[0]),
    # up-front control unit under the HUD: display with a knob block either side, 25 mm left of centre (photo)
    "ufcp": _surface("ufcp", (0.606, -0.018, -0.170), (0, 0, 1), (math.sin(math.radians(12)), math.cos(math.radians(12)), 0),
                     0.290, 0.118),
}

# ---------------------------------------------------------------- sub-panels (painted): surface, s0, s1, t0, t1, title
SUBPANELS = [
    ("lcon", 0.005, 0.070, 0.405, 0.735, "ЗАПУСК"),
    ("lcon", 0.005, 0.185, 0.290, 0.400, "ЭЛЕКТРОПИТАНИЕ"),
    ("lcon", 0.005, 0.185, 0.095, 0.285, "ДВИГАТЕЛИ / ТОПЛИВО"),
    ("lcon", 0.005, 0.185, 0.005, 0.090, "КИСЛОРОД"),
    ("rcon", 0.005, 0.185, 0.565, 0.735, "РЭБ"),
    ("rcon", 0.005, 0.185, 0.460, 0.560, "ОСВЕЩЕНИЕ"),
    ("rcon", 0.005, 0.185, 0.360, 0.455, "АВТОПИЛОТ"),
    ("rcon", 0.005, 0.185, 0.170, 0.355, "ШАССИ / ФОНАРЬ"),
    ("rcon", 0.005, 0.185, 0.005, 0.165, "СВЯЗЬ"),
    ("lfwd", 0.005, 0.185, 0.006, 0.276, ""),
    ("knee", 0.006, 0.184, 0.004, 0.117, "ДОЗАПРАВКА"),
    ("lwing", 0.005, 0.091, 0.165, 0.268, ""),
    ("lwing", 0.005, 0.091, 0.012, 0.158, "ШАССИ"),
    ("rwing", 0.005, 0.091, 0.150, 0.268, "СДУ"),
    ("rwing", 0.005, 0.091, 0.012, 0.143, "ТАБЛО"),
]
THROTTLE = dict(surface="lcon", s=(0.078, 0.182), t=(0.470, 0.735), pivot_st=(0.130, 0.625))   # quadrant slot
RC_DISPLAY = dict(surface="rfwd", s=0.100, t=0.105, w=0.112, h=0.158)      # portrait display, right forward console

# ---------------------------------------------------------------- switches: arg -> (kind, surface, s, t, label)
# Kinds as in clickabledata.lua: sw2 toggle, sw3 three-position, btn push button, knob rotary 0..1, gear lever.
SWITCHES = {
    100: ("sw2", "lcon", 0.0400, 0.340, "АКК"),
    101: ("sw2", "lcon", 0.0950, 0.340, "ГЕН Л"),
    102: ("sw2", "lcon", 0.1500, 0.340, "ГЕН П"),
    105: ("sw2", "lcon", 0.0375, 0.675, "ВСУ"),
    106: ("btn", "lcon", 0.0375, 0.575, "ЗАП Л"),
    107: ("btn", "lcon", 0.0375, 0.475, "ЗАП П"),
    108: ("sw2", "lcon", 0.0500, 0.235, "НАСОС Л"),
    109: ("sw2", "lcon", 0.1400, 0.235, "НАСОС П"),
    110: ("sw2", "lcon", 0.0500, 0.148, "ДВ Л"),
    111: ("sw2", "lcon", 0.1400, 0.148, "ДВ П"),
    125: ("sw2", "lwing", 0.0260, 0.198, "АНО"),
    126: ("sw2", "lwing", 0.0680, 0.198, "МАЯК"),
    127: ("sw3", "lwing", 0.0470, 0.238, "ФАРА"),
    128: ("knob", "rcon", 0.0400, 0.507, "СТРОЙ"),
    129: ("knob", "rcon", 0.0950, 0.507, "ПОДСВ"),
    130: ("knob", "rcon", 0.1500, 0.507, "ЗАЛИВ"),    # flood light
    # fuel: crossfeed, dump; fire handles (pull = fuel off + extinguisher)
    104: ("sw2", "lcon", 0.0950, 0.235, "КОЛЬЦ"),
    103: ("sw2", "knee", 0.1140, 0.052, "СЛИВ"),
    112: ("sw2", "lstrip", 0.0750, 0.040, "ЛЕВ"),
    113: ("sw2", "rstrip", 0.1780, 0.040, "ПРАВ"),
    # autopilot (Systems/flight_aids.lua)
    151: ("btn", "rcon", 0.034, 0.404, "СТАБ"),
    152: ("btn", "rcon", 0.075, 0.404, "ВЫС"),
    153: ("btn", "rcon", 0.116, 0.404, "ГОР"),
    154: ("btn", "rcon", 0.157, 0.404, "ОТКЛ"),
    # refuelling probe, drag chute
    131: ("sw2", "knee", 0.0250, 0.052, "ШТАНГА"),
    155: ("btn", "knee", 0.1620, 0.052, "ПАРАШ"),
    # EW panel: receiver power and volume, jammer, program; bingo fuel, stopwatch
    142: ("sw2", "rcon", 0.0400, 0.690, "СПО"),
    143: ("knob", "rcon", 0.0950, 0.690, "ГРОМК"),
    141: ("btn", "rcon", 0.1500, 0.690, "ПОМЕХА"),
    144: ("btn", "rcon", 0.0400, 0.612, "ПРОГР"),
    156: ("knob", "rcon", 0.0950, 0.612, "ОСТАТ"),
    157: ("btn", "rcon", 0.1500, 0.612, "СЕК"),
    121: ("sw2", "rcon", 0.0950, 0.300, "ТОРМ"),
    122: ("sw2", "rcon", 0.0400, 0.300, "ФОНАРЬ"),
    123: ("sw2", "rcon", 0.1500, 0.300, "АВАР ШАС"),
    135: ("sw2", "lfwd", 0.0340, 0.214, "ГЛ ВЫКЛ"),
    136: ("sw3", "lfwd", 0.0830, 0.148, "РЕЖИМ"),
    137: ("btn", "lfwd", 0.1680, 0.140, "ТОЧКА"),
    138: ("btn", "lfwd", 0.0340, 0.140, "СБРОС"),
    187: ("sw3", "lfwd", 0.0830, 0.078, "ОТСЕКИ"),     # weapon bays by hand: AUTO / MAIN / ALL
    139: ("sw3", "lfwd", 0.1220, 0.148, "ЛТЦ"),
    140: ("btn", "lfwd", 0.1680, 0.100, "ОТСТР"),
    161: ("btn", "rwing", 0.0270, 0.232, "КОНТР"),
    115: ("sw3", "rwing", 0.0680, 0.232, "РЕЖ"),
    116: ("btn", "rwing", 0.0270, 0.185, "СБРОС"),
    117: ("sw2", "rwing", 0.0680, 0.185, "УВТ"),
    147: ("knob", "ufcp", 0.0240, 0.082, "ЯРК"),
    148: ("btn", "ufcp", 0.2660, 0.082, "РЕЖ"),
    149: ("knob", "ufcp", 0.2660, 0.038, "КАН"),     # radio channel 1-20 (Systems/radio_ctrl.lua)
    150: ("knob", "ufcp", 0.0240, 0.038, "ТЧК"),     # steerpoint (Systems/nav.lua)
    120: ("gear", "lwing", 0.0470, 0.082, ""),
}
GUARDED = {123, 138, 135, 103, 112, 113}                       # red guard / red cap
MFD = {"L": dict(u=-0.150, v=0.035), "R": dict(u=0.150, v=0.035)}   # halves of the one panoramic screen
MFD_SCREEN = (0.300, 0.225)     # w, h: ~15" 4:3 displays as in the Su-57 (photo)
MFD_BEZEL = (0.664, 0.281)      # one frame round both halves, carrying the keys
MFD_OFF = 0.020                 # screen glass in front of the panel plane
MFD_KEYS = (12, 12)             # keys per half in the top / bottom row, in the outer side column (photo: 11-12)
MFD_KEY_OUT = 0.0135            # key centres outside the screen edge
MFD_PAGE_BTN = {"L": 145, "R": 146}             # bottom-centre bezel key on each display
# direct page keys (roadmap AV-9), in the order of the page labels in MFI_pages.lua; args MFD_PAGE_ARG0 + index
# (one row along the bottom of each half; the knob between them, on the middle, belongs to no page)
MFD_PAGE_KEYS = {"L": ("B1", "B2", "B3", "B4", "B6", "B7", "B8", "B9"), "R": ("B2", "B3", "B4", "B5", "B7", "B8", "B9", "B10")}
MFD_PAGE_STEP = {"L": "B5", "R": "B6"}          # steps to the next page
MFD_PAGE_ARG0 = {"L": 170, "R": 178}
MFD_BRIGHT_KNOB = 186                           # right one of the two small knobs at the lower centre of the display frame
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
LAMP_GRID = dict(surface="rwing", s0=0.026, ds=0.043, t0=0.119, dt=-0.0185, w=0.039, h=0.0155, cols=2)
# master caution (lamp + push button 160) and the fire lamps beside the fire handles: surface, s, t, w, h
HOOD_LAMPS = {224: ("rstrip", 0.045, 0.040, 0.046, 0.034), 225: ("lstrip", 0.030, 0.040, 0.034, 0.030), 226: ("rstrip", 0.125, 0.040, 0.034, 0.030)}
MASTER_CAUTION_BTN = 160

def lamp_uv(arg):
    i = LAMP_ORDER.index(arg); c, r = LAMP_ATLAS
    col, row = i % c, i // c
    return (col / c, 1 - (row + 1) / r, (col + 1) / c, 1 - row / r)     # u0, v0, u1, v1 (v up)

# ---------------------------------------------------------------- painted plate atlas (one 4096 texture for all surfaces)
PLATE_PPM, PLATE_ATLAS = 5000, 4096
PLATE_RECT = {"lcon": (6, 6), "rcon": (966, 6), "lfwd": (1926, 6), "rfwd": (1926, 1440), "knee": (1926, 2604), "ufcp": (1926, 3222),
              "lwing": (2886, 6), "rwing": (3376, 6), "lstrip": (2886, 1396), "rstrip": (2886, 1816)}      # upper-left texel

def plate_uv(name, s, t):
    """Texture coordinates (v up) of a point on a painted surface."""
    x0, y0 = PLATE_RECT[name]; S = SURFACES[name]
    return ((x0 + s * PLATE_PPM) / PLATE_ATLAS, 1 - (y0 + (S["H"] - t) * PLATE_PPM) / PLATE_ATLAS)

# ---------------------------------------------------------------- small lettering on 3D parts: name -> (text, w mm, h mm, fg, bg)
_R, _K, _T, _W = (150, 22, 24), (24, 25, 27), (70, 95, 108), (226, 228, 222)
DECALS = {
    "eject":  ("ТЯНУТЬ ТОЛЬКО ПРИ\nКАТАПУЛЬТИРОВАНИИ", 72, 15, _W, _R),
    "canopy": ("СБРОС ФОНАРЯ", 92, 15, _W, _R),
    "tp":     ("< СБРОС\nТП\n< ВЫПУСК", 46, 40, _W, _T),
    "sn":     ("447", 26, 15, (20, 20, 20), (232, 232, 228)),
    "o2":     ("АВАР.\nКИСЛОРОД", 30, 16, _W, _R),
    "lbox":   ("ОБЗОР\n1  2  3\n4  5  6\nСТОП", 40, 46, _W, _K),
    "k0": ("ПОВ", 27, 26, _W, _K), "k1": ("МВД", 27, 26, _W, _K), "k2": ("Н/М", 27, 26, _W, _K), "k3": ("МВП", 27, 26, _W, _K),
    "man":    ("МАНЕВР", 16, 4, _W, _K),
    "zel":    ("ЗЕЛ\n↕\nКРАС", 18, 22, _W, _K),
    "strap":  ("К-36Д-5", 40, 12, (40, 42, 40), (150, 152, 146)),
    "key":    ("|", 5, 5, (170, 172, 170), _K),
}
DECAL_PPM, DECAL_ATLAS = 9000, 2048
def decal_rects():
    out, x, y, row = {}, 4, 4, 0
    for n, d in DECALS.items():
        w, h = int(d[1] * DECAL_PPM / 1000), int(d[2] * DECAL_PPM / 1000)
        if x + w + 4 > DECAL_ATLAS: x, y, row = 4, y + row + 6, 0
        out[n] = (x, y, w, h); x += w + 6; row = max(row, h)
    return out
