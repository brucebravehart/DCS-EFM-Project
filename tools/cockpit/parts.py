"""Every part of the Su-57 cockpit as meshlib records (plain Python, no Blender). Sizes and places follow layout.py and two
cockpit photos (Dubai 2025, night shot). All coordinates: DCS cockpit frame, metres.

Surface keys (textures in surfaces.py): teal panel paint, tealdk structure, frame canopy frame, black crinkle paint, plastic,
rubber, leather, steel, alu, red enamel, white, amber switch tips, khaki cushion, olive fabric, web harness, pad, floor, dark.
"""
import math
import numpy as np
from cockpit import layout as L
from cockpit.meshlib import Rec, surf_frame, rrect, unit
from exterior import geometry as G

OX, OY = G.COCKPIT_ORIGIN[0], G.COCKPIT_ORIGIN[1]
W, FY = L.WALL_Z, L.FLOOR_Y
rad = math.radians


# ================================================================ canopy shape (exterior geometry in the cockpit frame)
def can_sill(x): return G.canopy_sill(x + OX) - OY - 0.033          # glass lower edge
def can_hw(x): return G.canopy_half_width(x + OX)
def can_top(x): return G.canopy_top(x + OX) - OY


def canopy_point(x, t, inset=0.0, e=2.4):
    """Point on the canopy section at x, angle t in [0, pi] (0 = right sill), moved `inset` towards the inside."""
    yn = max(math.sin(t), 0.0) ** (2 / e); x = x + G.canopy_lean(x + OX, yn)
    hw, top, yb = can_hw(x), can_top(x), can_sill(x); y = yb + (top - yb) * yn
    z = hw * math.copysign(abs(math.cos(t)) ** (2 / e), math.cos(t))
    if inset:
        d = np.array([0, yb + (top - yb) * 0.25 - y, -z]); d /= np.linalg.norm(d); y += d[1] * inset; z += d[2] * inset
    return (x, y, z)


def can_z(x, y):
    """Half width of the canopy at height y."""
    yn = min(max((y - can_sill(x)) / max(can_top(x) - can_sill(x), 1e-3), 0), 1); return can_hw(x) * (1 - yn ** 2.4) ** (1 / 2.4)


# ================================================================ structure
def smooth(a, b, x): t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)


def con_top(x):
    """Console body height: level, then sloping up under the forward consoles."""
    return L.CONSOLE_Y - 0.004 + max(0.0, min(x, 0.655) - 0.375) * 0.18


def tub():
    xs = np.linspace(L.TUB_X[0], L.TUB_X[1], 60); r = Rec("Tub", dens=0.75)
    for sd in (-1, 1):
        inner = lambda x: 0.250 if x < 0.655 else 0.250 + (W - 0.27) * smooth(0.655, 0.70, x)
        rows = []
        for x in xs:
            s = 1 - smooth(0.655, 0.70, x); ci = inner(x); cy = FY + 0.03 + (con_top(x) - FY - 0.03) * s; sl = can_sill(x); hw = can_hw(x) - 0.004
            rows.append([(x, y, sd * z) for z, y in ((ci, FY), (ci, cy - 0.016), (ci + 0.005, cy - 0.004), (ci + 0.016, cy), (W - 0.006, cy), (W, cy + 0.006),
                                                     (W, sl - 0.052), (W + 0.003, sl - 0.045), (W + 0.004, sl - 0.028), (hw - 0.004, sl - 0.026), (hw, sl - 0.014))])
        r.sheet(rows, "tealdk")
        for x in (-0.30, -0.10, 0.10, 0.30, 0.50):               # wall stiffeners and their screws
            y0, y1 = con_top(x) + 0.01, can_sill(x) - 0.056
            if y1 - y0 > 0.02:
                r.box((x, (y0 + y1) / 2, sd * (W - 0.004)), (0.022, y1 - y0, 0.008), "tealdk", ch=0.002)
                for y in (y0 + 0.012, y1 - 0.012): r.screw((x, y, sd * (W - 0.008)), (0, 0, -sd))
        for x in (-0.18, 0.14, 0.44): r.box((x, con_top(x) - 0.22, sd * 0.2495), (0.004, 0.40, 0.003), "dark", ch=0.001)
        # canopy rail: the body-colour frame along the sill with its black seal
        rail = [x for x in np.linspace(-0.40, 0.66, 30)]
        r.slab([[(x, can_sill(x) + 0.004 + dy, sd * (can_hw(x) - dz)) for dz, dy in ((0.046, -0.030), (0.046, 0.006), (0.040, 0.014), (0.012, 0.016), (0.004, 0.006))] for x in rail], (0, -0.004, 0), "frame")
        r.tube([(x, can_sill(x) + 0.020, sd * (can_hw(x) - 0.052)) for x in rail[::3]], 0.0055, "rubber", 8, 4)
        for x in rail[2::4]: r.screw((x, can_sill(x) + 0.004, sd * (can_hw(x) - 0.046)), (0, 0, -sd), 0.0036)
    fl = Rec("Floor", dens=0.5)
    fl.sheet([[(x, FY, z) for z in np.linspace(-W, W, 5)] for x in np.linspace(*L.TUB_X, 8)], "floor")
    b = Rec("Bulkheads", dens=0.45); bx, fx = L.TUB_X
    b.sheet([[(bx, y, z) for z in np.linspace(-0.49, 0.49, 5)] for y in np.linspace(FY, can_sill(bx) + 0.02, 4)], "tealdk")
    b.sheet([[(fx, y, z) for z in np.linspace(-0.47, 0.47, 5)] for y in np.linspace(FY, -0.10, 4)], "dark")
    for z in (-0.24, 0.24): b.box((0.95, FY + 0.02, z), (0.42, 0.04, 0.05), "dark", ch=0.004)
    for z in (-0.30, -0.10, 0.08, 0.27): b.tube([(1.15, -0.45, z), (1.02, -0.50, z * 1.1), (0.95, -0.66, z * 0.9), (0.98, -0.84, z)], 0.008, "rubber", 8)
    for x, y in ((0.86, -0.46), (0.90, -0.40)): b.box((x, y, 0.0), (0.10, 0.05, 0.42), "dark", ch=0.004)      # equipment behind the display


def sill_gear():
    """Lamps on coiled cords, connectors, chute box and the canopy jettison lever along the canopy rails."""
    r = Rec("Sill_Equipment", dens=2.2)
    def lamp(o, d, sd):
        o = np.array(o, float); d = unit(d); up = np.array([0, 1, 0.])
        r.cyl(o - d * 0.040, o + d * 0.022, 0.0165, "tealdk"); r.lathe([(0, .0175), (.002, .0205), (.012, .0205), (.016, .0195), (.0162, .015), (.012, .0145)], ["plastic"] * 4 + ["lens"], o + d * 0.022, d, 20, 10, .05)
        r.lathe([(0, .0165), (.006, .0165), (.014, .009), (.024, .009)], "tealdk", o - d * 0.040, -d)
        r.box(o + up * -0.022, (.020, .018, .016), "tealdk", ch=.002); r.cyl(o + up * -0.030 + (0, 0, -.014), o + up * -0.030 + (0, 0, .014), .008, "steel"); r.box(o + up * -0.044, (.016, .030, .014), "tealdk", ch=.002)
        e = o - d * 0.064; r.coil([e, e + (0, .035, -.008 * sd), e + (.045, .050, -.004 * sd), e + (.075, .010, .002 * sd), e + (.080, -.045, .006 * sd)], .0075, .0024, 20, "rubber")
    lamp((0.33, can_sill(0.33) + 0.085, -0.452), (.80, -.42, .42), -1); lamp((0.45, can_sill(0.45) + 0.082, 0.450), (-.72, -.40, -.55), 1)
    # brake-chute box on the left sill
    c = np.array([0.505, can_sill(.5) + 0.052, -0.455]); r.box(c, (.085, .056, .050), "tealdk", ch=.004); r.decal("tp", c + (0, 0, .0253), (1, 0, 0), (0, 1, 0), 1.0)
    r.cyl(c + (-.043, -.006, 0), c + (-.070, -.010, .004), .021, "tealdk", .023); r.cyl(c + (-.066, -.010, .004), c + (-.071, -.010, .004), .018, "dark"); r.cyl(c + (-.043, .020, .018), c + (-.050, .020, .018), .0075, "amber")
    r.box(c + (.010, -.042, 0), (.020, .030, .034), "tealdk", ch=.003)
    # connectors and looms
    for sd in (-1, 1):
        for k, (y, rr) in enumerate(((0.030, .0085), (0.046, .006))): r.tube([(x, can_sill(x) + y + .004 * math.sin(x * 37 + k), sd * (can_hw(x) - .024 - .010 * k)) for x in np.linspace(-.36, .30, 12)], rr, "rubber", 8, 4)
        for x in (-.05, .12, .24):
            p = np.array([x, can_sill(x) + .031, sd * (can_hw(x) - .026)]); r.lathe([(-.022, .010), (-.021, .0125), (-.008, .0125), (-.007, .0145), (.006, .0145), (.007, .0115), (.020, .0115), (.021, .009)], ["steel", "steel", "steel", "alu", "steel", "steel", "steel"], p, (1, 0, 0), 18, 12, .04)
        for x in np.arange(-.30, .34, .16): r.box((x, can_sill(x) + .026, sd * (can_hw(x) - .026)), (.012, .034, .026), "tealdk", ch=.002)
    # red canopy jettison lever, right side
    p0, p1 = np.array([.285, can_sill(.29) - .010, .430]), np.array([.330, can_sill(.29) + .100, .438]); d = unit(p1 - p0); n = unit(np.cross(d, (0, 0, 1)))
    ax = (d, (0, 0, 1), np.cross(d, (0, 0, 1))); r.box((p0 + p1) / 2, (.125, .017, .017), "red", ax, .0022); r.decal("canopy", (p0 + p1) / 2 - np.array(ax[2]) * .0088, d, (0, 0, -1), 1.02)
    r.decal("canopy", (p0 + p1) / 2 + np.array([0, 0, -.0087]), d, unit(np.cross((0, 0, -1), d)), 1.02)
    r.cyl(p0 + (0, 0, -.014), p0 + (0, 0, .02), .012, "steel"); r.tube([p1, p1 + (.01, .016, -.010), p1 + (.030, .012, -.014), p1 + (.038, -.012, -.008), p1 + (.02, -.02, .0)], .0016, "steel", 6)
    # control box on the left of the windscreen bow
    b = Rec("Bow_Box", dens=1.8); c = np.array([.600, -.035, -.410]); R, U = unit((.35, 0, 1)), unit((-.10, 1, .36)); N = unit(np.cross(R, U)); U = np.cross(N, R)
    b.prism([(-.040, -.066), (.026, -.078), (.040, -.060), (.040, .062), (.026, .076), (-.040, .066)], .062, "tealdk", (c - N * .031, R, U, N), .003)
    f = c + N * .031; b.box(f + U * .034, (.046, .054, .006), "plastic", (R, U, N), .0015); b.decal("lbox", f + U * .034 + N * .0033, R, U, .92)
    b.lathe([(0, .016), (.003, .016), (.004, .012), (.018, .011), (.019, .009)], "plastic", f - U * .030 - R * .010, N, 24, 12, .14); b.cyl(f - U * .010 + R * .020, f - U * .010 + R * .020 + N * .012, .004, "steel"); b.cyl(f - U * .052 + R * .016, f - U * .052 + R * .016 + N * .005, .005, "steel"); b.cyl(f - U * .008 - R * .022, f - U * .008 - R * .022 + N * .004, .005, "amber")
    for a, q in ((-.032, .058), (.030, .062), (-.032, -.058), (.026, -.066)): b.screw(f + R * a + U * q, N)
    b.tube([c - U * .06, c - U * .12 + (.02, 0, 0), c - U * .20 + (.05, 0, -.01), (.70, -.30, -.44)], .010, "rubber", 10); b.box(c + U * .045 - R * .045, (.05, .02, .03), "frame", (R, U, N), .003)


# ================================================================ shroud, HUD, up-front unit
LIP = [(0.0, .078), (.10, .078), (.165, .074), (.215, .058), (.270, .020), (.330, -.045), (.385, -.110), (.430, -.165), (.462, -.212), (.470, -.245), (.455, -.285), (.425, -.312)]


def lip_points():
    """Lip outline left to right as (z, y), with extra points where it steps back beside the up-front unit."""
    z, y = [q[0] for q in LIP[:10]], [q[1] for q in LIP[:10]]; half = [(q, float(np.interp(q, z, y))) for q in sorted(set(z + [.118, .128, .140, .148, .152, .172, .182, .197] + [.23 + .014 * i for i in range(17)]))] + LIP[10:]
    return np.array([(-a, b) for a, b in reversed(half[1:])] + half)


def shroud():
    r = Rec("Shroud", dens=1.1); pts = lip_points()
    X0 = L.HOOD_X; rows = []; back = lambda z: .085 * (1 - smooth(.150, .172, abs(z + .025)))        # the lip steps back behind the up-front unit and the HUD
    def hood(x, z, y):
        """Shroud surface at depth x over the lip point (z, y): folded sheet, flat on top, one hard crease, flat flanks over the wing panels."""
        a = abs(z); k = smooth(X0 + .13, 1.16, x); t = min(max((x - X0 - .010) / .105, 0), 1)
        flat = y if y < -.205 else float(np.interp(a, (0, .225, .452, .462), (.070, .058, -.074, -.205)))
        yy = y + (max(flat, y) - y) * t; yy += (-.015 - yy) * k * (.35 + .65 * smooth(-.09, .03, yy)) - .030 * k
        return max(x, X0 + back(z)), yy, math.copysign(min(a * (1 + .05 * k), can_z(x, yy) - .012), z)
    for x in (X0, X0 + .010, .635, .66, .69, X0 + .115, .76, .80, .90, 1.00, 1.08, 1.15): rows.append([hood(x, z, y) for z, y in pts])
    r.sheet(rows, "shroud", away=(.85, -.30, 0))                                                                                    # upper skin
    R_ = np.array(rows[:9], float); d = np.stack([np.zeros(R_.shape[:2]), -.15 - R_[..., 1], -R_[..., 2]], -1); d /= np.linalg.norm(d, axis=2, keepdims=True); r.slab(R_ + d * .0025, d * .003, "blackin")        # dark inner skin, closed all round
    r.tube(rows[0], .0026, "rubber", 8, 1)                                        # rolled lip
    for sd in (-1, 1):
        for x in (.68, .78): r.screw((x, .066 - .1 * (x - .6), sd * .145), (0, 1, 0), .003, "plastic")
    # lamps / handle strips behind the lip are plates; this closes the gap between display and shroud
    r2 = Rec("Panel_Back", dens=.5); lz = np.array(sorted((z, y) for z, y in pts))

    def under(u, v): x, y, z = L.ppos(u, v, -.004); return x, min(y, float(np.interp(z, lz[:, 0], lz[:, 1])) - .010), z       # never above the shroud
    r2.sheet([[under(u, v) for u in np.linspace(-.44, .44, 23)] for v in (-.12, .10, .15, .20, .26, .33)], "blackin")
    top = [hood(.835, z, y) for z, y in pts]; r2.sheet([[(.835, y - .004 + g * (-.36 - y), z * .995) for _, y, z in top] for g in (0, .35, 1)], "blackin")       # back wall behind the lamp strips: no daylight under the shroud


def bar(r, pts, w, d, mat, n=4):
    """Machined flat bar along pts: w across (z), d deep, chamfered edges."""
    from cockpit.meshlib import smooth_path; P = np.array(smooth_path(pts, n), float); c = min(w, d) * .14; rows = []
    for i, p in enumerate(P):
        t = unit(P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]); a = unit(np.array([0, 0, 1.]) - t * t[2]); b = np.cross(t, a)
        rows.append([p + a * x + b * y for x, y in ((-w / 2 + c, -d / 2), (w / 2 - c, -d / 2), (w / 2, -d / 2 + c), (w / 2, d / 2 - c), (w / 2 - c, d / 2), (-w / 2 + c, d / 2), (-w / 2, d / 2 - c), (-w / 2, -d / 2 + c))])
    k = len(rows); r.shell([q for s_ in rows for q in s_], [(i * 8 + j, i * 8 + (j + 1) % 8, (i + 1) * 8 + (j + 1) % 8, (i + 1) * 8 + j) for i in range(k - 1) for j in range(8)] + [tuple(range(7, -1, -1)), tuple((k - 1) * 8 + j for j in range(8))], mat)


def hud():
    r = Rec("HUD_Base", dens=1.8); X = L.HUD_X
    r.box((.715, .058, 0), (.150, .096, .330), "plastic", ch=.004); r.box((.672, .100, 0), (.060, .014, .366), "plastic", ch=.003)
    r.box((.664, .030, 0), (.030, .070, .240), "plastic", ch=.004)
    for z in np.linspace(-.15, .15, 7): r.screw((.6415, .103, z), (-1, 0, 0), .0032)
    for sd in (-1, 1):
        # side cheek with lightening holes and round fasteners, then two curved arms that carry the glass
        fr = ((.655, .045, sd * .176), (-1, 0, 0), (0, 1, 0), (0, 0, sd)); r.prism([(-.075, -.03), (.022, -.03), (.030, .01), (.026, .072), (-.02, .085), (-.075, .06)], .008, "plastic", fr, .001)
        for a, b in ((-.055, -.012), (-.02, -.015), (.008, .0), (.006, .045), (-.05, .035)): r.lathe([(0, .0085), (.003, .0085), (.0032, .005), (.0012, .005), (.0012, .001)], ["knobgrey", "knobgrey", "steel", "dark"], (.655 - a, .045 + b, sd * .184), (0, 0, sd), 14)
        for off, mat, th in ((0, "plastic", .010),):
            bar(r, [(.668, .096, sd * .174), (.655, .130, sd * .171), (.625, .190, sd * .160), (.588, .240, sd * .143), (.552, .284, sd * .122)], .013, .020, mat)
            bar(r, [(.668, .096, sd * .132), (.654, .118, sd * .122), (.628, .172, sd * .118), (.588, .232, sd * .116), (.552, .284, sd * .116)], .011, .018, mat)
            r.prism([(.112, .088), (.184, .088), (.184, .112), (.172, .124), (.126, .124), (.112, .104)] if sd > 0 else [(-.184, .088), (-.112, .088), (-.112, .104), (-.126, .124), (-.172, .124), (-.184, .112)], .006, mat, ((.650, 0, 0), (0, 0, 1), (0, 1, 0), (-1, 0, 0)), .001)      # foot plate with fasteners
            for a, b, q in ((.124, .098, .0072), (.172, .097, .0072), (.148, .098, .0072), (.166, .114, .0060), (.132, .114, .0060)): r.lathe([(0, q), (.0022, q), (.0024, q * .55), (.0010, q * .5), (.0010, .0006)], ["knobgrey", "knobgrey", "steel", "dark"], (.6437, b, sd * a), (-1, 0, 0), 16)
        for x, y, z in ((.6245, .172, .163), (.584, .226, .148), (.622, .160, .118), (.590, .212, .116)): r.lathe([(0, .0040), (.0016, .0040), (.0017, .0016)], "steel", (x, y, sd * z), (-.86, -.5, 0), 12)
        r.box((.550, .286, sd * .119), (.020, .010, .022), "plastic", ch=.002)
    r.coil([(.640, .094, .196), (.640, .060, .197), (.642, .015, .198)], .0065, .0014, 13, "steel"); r.box((.642, .098, .196), (.022, .012, .020), "steel", ch=.002); r.box((.646, .010, .197), (.014, .010, .018), "steel", ch=.002)     # return spring (photo)
    r.tube([(.665, .035, .150), (.640, .010, .165), (.660, -.050, .172), (.720, -.080, .150)], .010, "rubber", 10)
    r.lathe([(0, .013), (.010, .013), (.011, .010), (.018, .010), (.019, .004), (.030, .004)], ["steel"] * 5, (.700, -.076, .070), (-1, .25, 0), 6)     # hex fitting beside the lamps
    # glass: coated combiner between the inner arms, smaller side windows
    def pane(name, pts, key):
        g = Rec(name, glass=key); g.sheet(pts, key); return g
    ys = np.linspace(0, 1, 9); top = lambda k: (.664 - .112 * k ** 1.25, .104 + .182 * k)
    w = lambda k: .118 - .003 * k
    pane("HUD_Combiner", [[(*top(k), q * w(k)) for q in np.linspace(-1, 1, 9)] for k in ys], "hudglass")
    for sd in (-1, 1): pane(f"HUD_Side_{sd}", [[(*top(k), sd * z) for z in np.linspace(w(k) + .004, .170 - .048 * k ** 1.6, 4)] for k in ys[:-1]], "sideglass")


def ufcp():
    S = L.SURFACES["ufcp"]; O = L.point(S, 0, 0); f = (O, S["R"], S["U"], S["N"]); r = Rec("UFCP", f, dens=2.4)
    cx = L.UFCP_SCREEN["s"]; cy = L.UFCP_SCREEN["t"]; w, h = L.UFCP_SCREEN["w"], L.UFCP_SCREEN["h"]
    r.box((cx, .059, -.030), (.200, .118, .060), "plastic", ch=.003)
    r.prism(rrect(.200, .116, .004, 3, cx, .058), .016, "plastic", ((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)), .002, hole=rrect(w + .004, h + .004, .002, 3, cx, cy))
    r.box((cx, cy, .0045), (w + .003, h + .003, .003), "screen", ch=.0004)
    r.cyl((cx - .094, .117, .012), (cx + .094, .117, .012), .0095, "plastic", seg=20); r.box((cx, .110, .004), (.186, .012, .016), "plastic", ch=.002)      # roll bar above the display
    for a, b in ((.006, .006), (.194, .006), (.006, .108), (.194, .108)): r.screw((cx - .100 + a, b, .016), (0, 0, 1), .0024)
    for k, a in enumerate((.022, .268)):                                        # knob blocks (their faces are painted plates)
        r.box((a, .056, -.016), (.046, .112, .034), "plastic", ch=.003)
        for b in (.004, .108): r.screw((a - .017, b, .0015), (0, 0, 1), .002)
    r.lathe([(0, .013), (.004, .013), (.005, .016), (.009, .016), (.010, .012), (.014, .012), (.015, .015), (.020, .015), (.021, .009), (.034, .009), (.035, .007)], ["plastic", "plastic", "white", "white", "plastic", "plastic", "white", "plastic", "alu", "alu"], (.291, .060, -.010), (1, 0, .1), 24, 12, .05)
    r.lathe([(0, .012), (.004, .014), (.012, .014), (.013, .010), (.024, .010)], "plastic", (-.001, .060, -.010), (-1, 0, .1), 24, 12, .06)
    r.plate("ufcp") if False else None
    p = Rec("Plate_ufcp_L"); p.f, p.v, p.m = [], [], []
    for a0, a1 in ((.002, .046), (.244, .288)):
        k = len(p.v); q = [(a0, .004), (a1, .004), (a1, .114), (a0, .114)]; p.v += [np.array(L.point(S, *c, .0018)) for c in q]; p.uv[len(p.f)] = [L.plate_uv("ufcp", *c) for c in q]; p.f.append((k, k + 1, k + 2, k + 3)); p.m.append("plate")


# ================================================================ panels and display
def panels():
    for key in ("lcon", "rcon", "lfwd", "rfwd", "knee", "lwing", "rwing", "lstrip", "rstrip"):
        S = L.SURFACES[key]; depth = {"lwing": .06, "rwing": .06, "lstrip": .012, "rstrip": .012, "knee": .010}.get(key, .006)
        r = Rec("Body_" + key, surf_frame(key, 0, 0)); r.box((S["W"] / 2, S["H"] / 2, -depth / 2 - .0006), (S["W"], S["H"], depth), "teal", ch=.0012)
        Rec("Plate_" + key).plate(key)
    r = Rec("Wing_Sides", dens=.9)                                              # teal side wall between each wing and the display
    for sd, key in ((-1, "lwing"), (1, "rwing")):
        S = L.SURFACES[key]; s = S["W"] if sd < 0 else 0; a = np.array(L.point(S, s, 0)); b = np.array(L.point(S, s, S["H"])); q = np.array(L.P_N) * -.075
        r.slab([[a, a + q], [b, b + q]], (0, 0, sd * .003), "teal")
        for t in (.04, .14, .24): r.screw(a + (b - a) * t / S["H"] + q * .4 + (0, 0, -sd * .0003), (0, 0, -sd), .0032)
        so = 0 if sd < 0 else S["W"]; a = np.array(L.point(S, so, -.02)); b = np.array(L.point(S, so, S["H"] - .02)); r.slab([[a, a + (.10, 0, 0)], [b, b + (.10, 0, 0)]], (0, 0, sd * .003), "teal")
    for sd in (-1, 1):                                                          # rounded lower corner under the wing, knee bolster
        r.slab([[(x, y + dy, sd * z) for z, dy in ((.445, 0), (.27, 0), (.252, -.012), (.25, -.05), (.25, -.24))] for x, y in ((.640, -.341), (.680, -.350), (.715, -.385), (.722, -.44))], (.003, -.003, 0), "teal")
    k = Rec("Knee_Mount", dens=.8); S = L.SURFACES["knee"]; k.box(np.array(L.point(S, S["W"] / 2, -.060, -.012)), (.120, .19, .012), "tealdk", (S["U"], S["R"], S["N"]), .002)
    for s_, t_ in ((.012, -.012), (.178, -.012), (.012, -.108), (.178, -.108), (.095, -.108)): k.screw(np.array(L.point(S, s_, t_, -.006)), S["N"], .0035)
    k.box((.735, -.470, 0), (.06, .16, .10), "dark", ch=.004)


def display():
    m = L.MFD; f = (L.ppos(0, m["L"]["v"], 0), L.P_U, L.P_V, L.P_N); r = Rec("Display_Frame", f, dens=1.7); (sw, sh), (bw, bh) = L.MFD_SCREEN, L.MFD_BEZEL; sw *= 2; off = L.MFD_OFF
    r.prism(rrect(bw, bh, .006, 4), off + .004, "plastic", ch=.0025, hole=rrect(sw + .002, sh + .002, .002, 4))
    r.box((0, 0, off - .008), (sw + .004, sh + .004, .010), "screen", ch=.0002)
    for sx in (-1, 1):
        for sy in (-1, 1): r.lathe([(0, .0075), (.0035, .0075), (.0045, .006), (.0046, .0032), (.0025, .0032)], ["plastic", "plastic", "plastic", "steel"], (sx * (bw / 2 - .012), sy * (bh / 2 - .012), off + .004), (0, 0, 1), 16)
        for a in (.10, .24): r.box((sx * a, -bh / 2 - .004, off - .006), (.016, .010, .006), "steel", ch=.002)
        if sx < 0: r.lathe([(0, .0095), (.003, .0095), (.0035, .0075), (.012, .0070), (.013, .005)], ["plastic"] * 4, (sx * .0135, -sh / 2 - L.MFD_KEY_OUT, off + .004), (0, 0, 1), 24, 12, .10)      # two small knobs at the lower centre (photo)
    g = (np.array(L.ppos(.0135, m["L"]["v"] - sh / 2 - L.MFD_KEY_OUT, off + .004)), L.P_U, L.P_V, L.P_N); a = L.MFD_BRIGHT_KNOB      # the right one sets the display brightness
    q = Rec(f"SW_{a}_Knob", g, 3.0, g[0], [(a, "rot", (0, 0, 1), [(100, rad(135)), (200, rad(-135))])])
    q.lathe([(0, .0095), (.003, .0095), (.0035, .0075), (.012, .0070), (.013, .005)], ["plastic"] * 4, (0, 0, 0), (0, 0, 1), 24, 12, .10); q.box((0, .0035, .0131), (.0014, .0060, .0004), "white", ch=.0001)
    button_point(a, g[0] + np.array(L.P_N) * .008, .011)
    page = {(sd, nm) for sd in "LR" for nm in L.MFD_PAGE_KEYS[sd] + (L.MFD_PAGE_STEP[sd],)}
    for sd in "LR":
        for nm, s, t in display_keys(sd):
            arg = None
            if (sd, nm) in page: arg = L.MFD_PAGE_BTN[sd] if nm == L.MFD_PAGE_STEP[sd] else L.MFD_PAGE_ARG0[sd] + L.MFD_PAGE_KEYS[sd].index(nm)
            if abs(s) < .025 and nm[0] == "B": continue
            g = (np.array(L.ppos(s, m["L"]["v"] + t, off + .004)), L.P_U, L.P_V, L.P_N)
            r.prism(rrect(.0205, .0185, .002, 2, s, t), .0012, "plastic", ((0, 0, off + .004), (1, 0, 0), (0, 1, 0), (0, 0, 1)), .0004, hole=rrect(.0172, .0152, .0015, 2, s, t))       # raised rim
            q = Rec(f"SW_{arg}_Cap" if arg else f"Key_{sd}{nm}", g, 3.0, g[0], [(arg, "loc", None, [(100, (0, 0, 0)), (200, (0, 0, -.0016))])] if arg else None, proto="mfdkey")
            q.box((0, 0, .0011), (.0160, .0140, .0026), "keycap", ch=.0009); q.box((0, 0, .00242), (.0009, .0048, .0002), "white", ch=.00003)
            if arg: button_point(arg, g[0] + np.array(L.P_N) * .003, .010)


def display_keys(sd):
    """(name, u, v) of the bezel keys of one half, v from the screen centre: 12 along top and bottom, 12 down the outer side."""
    nx, ny = L.MFD_KEYS; sw, sh = L.MFD_SCREEN; u0 = L.MFD[sd]["u"]; o = L.MFD_KEY_OUT
    for i in range(nx):
        s = u0 - sw / 2 + sw * (i + .5) / nx
        yield f"T{i}", s, sh / 2 + o; yield f"B{i}", s, -sh / 2 - o
    for i in range(ny): yield f"S{i}", (-1 if sd == "L" else 1) * (sw + o), -sh / 2 + sh * (i + .5) / ny


POINTS = {}        # connectors: name -> (position, half size, (R, U, N) or None)
def button_point(arg, p, half): POINTS[f"PNT_{arg}"] = (tuple(p), half)


def side_display():
    d = L.RC_DISPLAY; f = surf_frame("rfwd", d["s"], d["t"]); r = Rec("RC_Display", f, dens=2.0); w, h = d["w"], d["h"]
    r.prism(rrect(w + .040, h + .048, .006, 4), .018, "plastic", ch=.003, hole=rrect(w + .003, h + .003, .002, 4)); r.box((0, 0, .006), (w + .004, h + .004, .006), "screen", ch=.0002)
    for n, ds, dt in [(k, -w / 2 + w * (i + .5) / 5, sy * (h / 2 + .011)) for k, sy in (("T", 1), ("B", -1)) for i in range(5)] + [("L", sx * (w / 2 + .0095), -h / 2 + h * (i + .5) / 7) for sx in (-1, 1) for i in range(7)]:
        r.prism(rrect(.0135, .0130, .002, 2, ds, dt), .0022, "white" if n == "B" else "keycap", ((0, 0, .018), (1, 0, 0), (0, 1, 0), (0, 0, 1)), .0008)
        if n != "B": r.box((ds, dt, .02025), (.006, .0008, .0002), "white", ch=.00003); r.box((ds, dt, .02025), (.0008, .006, .0002), "white", ch=.00003)
    for sx in (-1, 1): r.lathe([(0, .008), (.004, .008), (.005, .006), (.010, .006)], "plastic", (sx * (w / 2 + .010), -h / 2 - .014, .016), (0, 0, 1), 18, 10, .08)
    r.decal("sn", (.030, h / 2 + .030, .0010), (1, .1, 0), (-.1, 1, 0), .9)


# ================================================================ controls
def switches():
    for arg, (kind, sk, s, t, _) in L.SWITCHES.items():
        f = surf_frame(sk, s, t, .0018 if sk == "ufcp" else .0); red = arg in L.GUARDED; O = np.array(f[0]); N = np.array(f[3])
        if kind in ("sw2", "sw3"):
            b = Rec(f"SW_{arg}_Base", f, 2.6, proto="swguard" if red else "swbase")
            b.lathe([(0, .0082), (.0016, .0082), (.0017, .0064), (.0042, .0064), (.0046, .0058), (.0046, .0052), (.0085, .0050), (.0088, .0036), (.0070, .0032)], ["steel", "steel", "alu", "alu", "steel", "steel", "steel", "dark"], (0, 0, 0), (0, 0, 1), 6 * 4)
            if red:
                for sx in (-1, 1): b.prism([(-.019, 0), (.019, 0), (.019, .008), (.010, .021), (-.012, .021), (-.019, .012)], .0022, "plastic", ((sx * .0118 - .0011, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)), .0005)
                b.box((0, .0195, .010), (.0236, .002, .020), "plastic", ch=.0005); b.box((0, .015, .0205), (.0236, .010, .0018), "plastic", ch=.0004)
                for q_ in (-.0065, .0065): b.box((q_, .015, .0217), (.0088, .0078, .0006), "white", ch=.0001); b.box((q_, .015, .0221), (.0066, .0056, .0006), "red", ch=.0001)
            A = rad(24); m = Rec(f"SW_{arg}_Bat", f, 3.2, O + N * .006, [(arg, "rot", (-1, 0, 0), [(100, -A), (200, A)])], proto="swbatr" if red else "swbat")
            m.lathe([(.003, .0024), (.012, .0025), (.0155, .0036), (.0165, .0042), (.026, .0046), (.028, .0040), (.0288, .0022)], ["steel", "steel", "steel"] + ["red" if red else "amber"] * 3, (0, 0, 0), (0, 0, 1), 14)
            button_point(arg, O + N * .016, .014)
        elif kind == "btn":
            b = Rec(f"SW_{arg}_Ring", f, 2.6, proto="btnring"); b.prism(rrect(.0205, .0205, .003, 3), .0060, "plastic", ch=.0010, hole=rrect(.0158, .0158, .002, 3))
            m = Rec(f"SW_{arg}_Cap", f, 3.0, O, [(arg, "loc", None, [(100, (0, 0, 0)), (200, (0, 0, -.0025))])], proto="btncapr" if red else "btncap")
            m.prism(rrect(.0152, .0152, .002, 3), .0078, "red" if red else "keycap", ch=.0014)
            if red:
                g = Rec(f"SW_{arg}_Guard", f, 2.4, proto="btnguard")
                for sx in (-1, 1): g.prism([(-.014, 0), (.014, 0), (.014, .010), (.008, .014), (-.010, .014), (-.014, .008)], .002, "plastic", ((sx * .0128 - .001, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)), .0005)
            button_point(arg, O + N * .008, .014)
        elif kind == "knob":
            small = sk == "ufcp"; R = .0098 if small else .0115
            b = Rec(f"SW_{arg}_Seat", f, 2.0, proto=f"knseat{small}"); b.lathe([(0, R + .0022), (.0012, R + .0022), (.0016, R + .0008)], "plastic" if small else "alu", (0, 0, 0), (0, 0, 1), 24)
            m = Rec(f"SW_{arg}_Knob", f, 2.8, O, [(arg, "rot", (0, 0, 1), [(100, rad(135)), (200, rad(-135))])], proto=f"knob{small}")
            m.lathe([(.0016, R), (.0035, R), (.0045, R * .90), (.0135, R * .86), (.0155, R * .82), (.0158, R * .74), (.0150, R * .70)], ["plastic"] * 4 + ["steel" if small else "plastic"] * 2, (0, 0, 0), (0, 0, 1), 24, 12, .02 if small else .16)
            m.lathe([(.0148, R * .66), (.0152, R * .64)], "plastic", (0, 0, 0), (0, 0, 1), 24); m.box((0, R * .52, .0155), (.0012, R * (.4 if small else .8), .0008), "white", ch=.0001)
            button_point(arg, O + N * .010, .014)
        else:                                                                    # gear lever: black arm, grey round handle with a pale face
            b = Rec(f"SW_{arg}_Gate", f, 1.8); b.prism(rrect(.020, .062, .004, 3), .006, "plastic", ch=.001, hole=rrect(.0115, .053, .003, 3)); b.box((0, 0, .0005), (.0125, .054, .0008), "dark")
            A = rad(26); m = Rec(f"SW_{arg}_Lever", f, 2.4, O - N * .010, [(arg, "rot", (-1, 0, 0), [(100, A), (200, -A)])])
            m.box((0, 0, .030), (.0085, .014, .080), "plastic", ch=.0016); m.cyl((-.0060, 0, .070), (.0060, 0, .070), .0095, "steel")
            m.lathe([(0, .0150), (.0015, .0180), (.0040, .0190), (.0120, .0190), (.0145, .0178), (.0152, .0140), (.0146, .0135), (.0146, .0040), (.0165, .0036)], ["steel", "knobgrey", "knobgrey", "knobgrey", "knobgrey", "knobgrey", "knobgrey", "steel"], (0, 0, .074), (0, .10, 1), 28, 14, .035)
            button_point(arg, O + N * .078, .024)


def dummies():
    """Fixed controls of the photographed panels that have no function here: 2 x 2 key block, key column, toggles."""
    r = Rec("Fixed_Controls", dens=2.4)
    for i, (s, t) in enumerate(((.094, .2385), (.129, .2385), (.094, .2045), (.129, .2045))):
        f = surf_frame("lfwd", s, t); r.prism(rrect(.0315, .0305, .003, 3), .0085, "keycap", f, .0012); r.decal(f"k{i}", np.array(f[0]) + np.array(f[3]) * .0087, f[1], f[2])
    for t in (.030, .064): f = surf_frame("lfwd", .168, t); r.prism(rrect(.0205, .0205, .003, 3), .0060, "plastic", f, .001); r.prism(rrect(.0152, .0152, .002, 3), .0078, "keycap", f, .0014)
    for key, s, t, tip in (("knee", .054, .052, "amber"), ("knee", .083, .052, "amber"), ("lfwd", .122, .082, "steel")):
        f = surf_frame(key, s, t); O, X, Y, N = (np.array(v) for v in f)
        r.lathe([(0, .0082), (.0016, .0082), (.0017, .0064), (.0042, .0064), (.0046, .0058), (.0046, .0052), (.0085, .0050), (.0088, .0036)], ["steel", "steel", "alu", "alu", "steel", "steel", "steel"], O, N, 24)
        r.lathe([(.003, .0024), (.012, .0025), (.0155, .0036), (.0165, .0042), (.026, .0046), (.028, .0040), (.0288, .0022)], ["steel"] * 3 + [tip] * 3, O + N * .006, unit(N - Y * .44), 14)


def console_fittings():
    """Small hardware of the consoles: scale ticks round the knobs, unlit status lamps, module pull handles, edge rails."""
    r = Rec("Console_Fittings", dens=2.2)
    for arg, (kind, sk, s, t, _) in L.SWITCHES.items():
        if sk != "rcon": continue
        O, X, Y, N = (np.array(v, float) for v in surf_frame(sk, s, t))
        if kind == "knob":
            for k in range(11):
                a = rad(-135 + 27 * k + 90); d = X * math.cos(a) + Y * math.sin(a); big = k % 5 == 0
                r.box(O + d * .0172 + N * .0003, (.0042 if big else .0026, .0009 if big else .0006, .0006), "white", (d, np.cross(N, d), N), .0001)
        elif kind == "btn":
            c = O + X * .0170 + Y * .0085; r.lathe([(0, .0036), (.0022, .0036), (.0028, .0028)], "steel", c, N, 14); r.lathe([(.0010, .0026), (.0030, .0024), (.0040, .0012)], "knobgrey", c, N, 12)
    for t in (.7275, .4475, .1555):                                           # folding handles that pull a module out of the console
        O, X, Y, N = (np.array(v, float) for v in surf_frame("rcon", .095, t))
        for sx in (-1, 1): r.box(O + X * sx * .024 + N * .0018, (.0055, .0050, .0036), "steel", (X, Y, N), .0008)
        r.tube([O - X * .024 + N * .0026, O - X * .021 - Y * .0062 + N * .0026, O + X * .021 - Y * .0062 + N * .0026, O + X * .024 + N * .0026], .0013, "steel", 8, 4)
    for sk, L_ in (("rcon", .73), ("lcon", .30)):                            # bright worn edge strip on the pilot's side
        S = L.SURFACES[sk]; W = S["W"]; inner = 0 if abs(L.point(S, 0, .1)[2]) < abs(L.point(S, W, .1)[2]) else W; sg = 1 if inner == 0 else -1
        a, b = (np.array(L.point(S, inner + sg * .0022, t, .0006), float) for t in (.010, L_)); r.box((a + b) / 2, (np.linalg.norm(b - a), .0036, .0012), "alu", (b - a, S["R"], S["N"]), .0004)


def lamp(arg, f, w, h, button=None):
    """Annunciator: black housing, unlit legend, and the lit legend that slides out in front of it at arg = 1."""
    O = np.array(f[0]); N = np.array(f[3]); btn = [(button, "loc", None, [(100, (0, 0, 0)), (200, (0, 0, -.003))])] if button else None
    r = Rec(f"Lamp_{arg}_Housing", f, 2.0); r.prism(rrect(w + .0055, h + .0055, .0015, 2), .0050, "plastic", ch=.0008, hole=rrect(w, h, .0008, 2)); u0, v0, u1, v1 = L.lamp_uv(arg)
    for lit in (0, 1):
        m = Rec(f"Lamp_{arg}_{'On' if lit else 'Off'}", f, 1, O, None if not lit else [(arg, "loc", None, [(100, (0, 0, -.0030)), (200, (0, 0, .0004))])], glass="lamp_on" if lit else "lamp_off")
        m.v = [np.array(p) for p in ((-w / 2, -h / 2, .0036), (w / 2, -h / 2, .0036), (w / 2, h / 2, .0036), (-w / 2, h / 2, .0036))]; m.f = [(0, 1, 2, 3)]; m.m = ["lamp"]; m.uv[0] = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        if btn and not lit: m.anim = btn
    if button: button_point(button, O + N * .008, .018)


def annunciators():
    for arg, (sk, s, t, w, h) in L.HOOD_LAMPS.items(): lamp(arg, surf_frame(sk, s, t), w, h, L.MASTER_CAUTION_BTN if arg == 224 else None)
    g = L.LAMP_GRID
    for i, arg in enumerate(a for a in L.LAMP_ORDER if a not in L.HOOD_LAMPS):
        lamp(arg, surf_frame(g["surface"], g["s0"] + g["ds"] * (i % g["cols"]), g["t0"] + g["dt"] * (i // g["cols"])), g["w"], g["h"])


def head_buttons(m, C, N, R, U):
    """Switches on the stick head: red button, square trim hat, white button, two fluted knobs (Dubai photo)."""
    at = lambda a, b, c=0: C + R * a + U * b + N * c
    m.lathe([(0, .0115), (.007, .0115), (.0085, .0100), (.0085, .0085), (.004, .0085)], "plastic", at(-.027, .016, -.004), N, 20); m.lathe([(0, .0078), (.007, .0078), (.0085, .0060)], "red", at(-.027, .016, -.004), N, 18)
    m.lathe([(0, .0115), (.004, .0115), (.0045, .0085), (.007, .0080), (.0075, .0060), (.011, .0055)], "plastic", at(0, .012, -.002), N, 24, 12, .06); m.box(at(0, .012, .012), (.0105, .0105, .007), "steel", (R, U, N), .0016); m.box(at(0, .012, .0158), (.0045, .0045, .0010), "dark", (R, U, N), .0003)
    m.lathe([(0, .0105), (.006, .0105), (.0075, .0090), (.0076, .0070), (.004, .0070)], "steel", at(.028, .014, -.004), N, 20); m.lathe([(0, .0066), (.008, .0066), (.0095, .0050)], "knobgrey", at(.028, .014, -.004), N, 18)
    m.lathe([(0, .0145), (.006, .0145), (.008, .0125), (.0082, .0108), (.0100, .0100), (.0102, .0082), (.0118, .0074), (.0120, .0056), (.0134, .0048), (.0136, .0020)], ["plastic"] * 8 + ["steel"], at(-.026, -.017, -.004), N, 28, 14, .05)
    m.lathe([(0, .0125), (.005, .0125), (.009, .0095), (.0095, .0070)], "plastic", at(.022, -.017, -.003), N, 24, 6, .12); m.decal("man", at(.030, -.002, .0036), R, U, .9)


def stick():
    P0 = np.array([.515, -.645, 0.0]); r = Rec("Stick_Base", dens=1.0); r.box((.53, -.775, 0), (.20, .16, .17), "tealdk", ch=.008); r.lathe([(0, .068), (.05, .062), (.06, .056)], "frame", P0 + (0, -.110, 0), (0, 1, 0), 28)
    r.lathe([(0, .075), (.012, .075), (.016, .062), (.030, .058), (.036, .064), (.048, .054), (.054, .060), (.066, .048), (.072, .053), (.084, .040), (.090, .044), (.102, .030), (.104, .026)], "rubber", P0 + (0, -.055, 0), (0, 1, 0), 28)
    R14 = rad(12); m = Rec("Stick", None, 2.4, P0, None, parent=("Stick_Pitch", P0, 231, (0, 0, 1), R14)); m.anim = [(232, "rot", (1, 0, 0), [(0, -R14), (100, 0.0), (200, R14)])]
    m.tube([P0, P0 + (0, .12, 0), P0 + (-.004, .22, 0)], .0165, "plastic", 16); m.lathe([(0, .021), (.003, .024), (.022, .024), (.025, .020)], "frame", P0 + (-.004, .205, 0), (0, 1, 0), 20, 10, .06)
    # hand grip: oval, leaning, thicker in the middle, thumb and finger swells
    base = P0 + (-.004, .228, 0); ys = np.linspace(0, 1, 15); rows = []
    for k in ys:
        c = base + (.020 * math.sin(k * 2.6) - .006 * k, .225 * k, 0); a = .0158 + .0036 * math.sin(k * math.pi) + .0030 * math.sin(k * 14) * (.15 < k < .85) + .004 * (k > .9); b = .0122 + .0024 * math.sin(k * math.pi)
        rows.append([c + (a * math.copysign(abs(math.cos(q)) ** .85, math.cos(q)), 0, b * math.copysign(abs(math.sin(q)) ** .85, math.sin(q))) for q in np.linspace(0, 2 * math.pi, 21)[:-1]])
    n = 20; V = [p for rr in rows for p in rr]; F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(14) for j in range(n)] + [tuple(reversed(range(n))), tuple(14 * n + j for j in range(n))]; m.shell(V, F, "grip")
    m.box(base + (-.014, .004, 0), (.052, .013, .042), "grip", ch=.005)                                     # palm rest
    m.lathe([(0, .0075), (.003, .0085), (.007, .0085), (.009, .006)], "steel", base + (-.004, .165, -.0135), (0, .1, -1), 16); m.lathe([(0, .0085), (.006, .0085)], "plastic", base + (-.004, .165, -.0085), (0, .1, -1), 16)      # side button
    top = base + (-.004, .228, 0); m.box(top + (.004, .010, 0), (.032, .058, .040), "grip", ((1, -.25, 0), (.25, 1, 0), (0, 0, 1)), .013)
    N = unit((-.93, .36, 0)); R = np.array([0, 0, 1.]); U = unit(np.cross(N, R)); U = U if U[1] > 0 else -U; C = top + N * .018 + (0, .032, 0)
    m.prism(rrect(.082, .062, .030, 8), .028, "grip", (C - N * .034, R, U, N), .008); m.prism([(.0, -.010), (.034, -.006), (.036, .006), (.0, .010)], .026, "grip", (base + (.010, .100, -.013), (1, 0, 0), (0, 1, 0), (0, 0, 1)), .004); head_buttons(m, C + N * .001, N, R, U)
    m.prism([(.040, .004), (.092, -.004), (.096, .002), (.094, .010), (.044, .018)], .010, "plastic", (C - N * .026, R, U, N), .002)       # paddles to the right and up (photo)
    m.prism([(.030, .030), (.040, .030), (.042, .062), (.038, .068), (.032, .066)], .010, "plastic", (C - N * .028, R, U, N), .002)
    # trigger: curved blade in a guard, thumb rest, grip half seam with its screws, cable clamp, collar bolts
    m.tube([top + (.026, -.002, 0), top + (.036, -.012, 0), top + (.036, -.028, 0), top + (.029, -.040, 0)], (.0050, .0062, .0058, .0040), "red", 12, 5)
    for sz in (-1, 1): m.tube([top + (.018, -.004, sz * .0125), top + (.046, -.010, sz * .0125), top + (.047, -.034, sz * .0125), top + (.018, -.046, sz * .0125)], .0020, "steel", 8, 5)
    m.prism([(-.020, .118), (-.006, .114), (.010, .120), (.012, .127), (-.004, .131), (-.020, .128)], .012, "plastic", (base + (0, 0, .011), (1, 0, 0), (0, 1, 0), (0, 0, 1)), .003)
    for sz in (-1, 1):
        for h in (.030, .092, .150): m.screw(base + (.020 * math.sin(h / .225 * 2.6) + .002, h, sz * (.0118 + .0024 * math.sin(h / .225 * math.pi))), (0, 0, sz), .0026)
    m.tube([base + (.0175 + .020 * math.sin(k * 2.6) - .006 * k + .0036 * math.sin(k * math.pi), .225 * k, 0) for k in np.linspace(.04, .52, 9)], .0010, "dark", 6, 2)
    for h in (.085, .165): m.lathe([(0, .0185), (.001, .0195), (.007, .0195), (.008, .0185)], "alu", P0 + (-.002 * h / .1, h, 0), (0, 1, 0), 24); m.box(P0 + (.019, h + .004, .008), (.010, .007, .012), "alu", ch=.001)
    for a in range(4): m.screw(P0 + (-.004 + .024 * math.cos(a * math.pi / 2 + .5), .2175, .024 * math.sin(a * math.pi / 2 + .5)), (math.cos(a * math.pi / 2 + .5), 0, math.sin(a * math.pi / 2 + .5)), .0030)
    m.tube([P0 + (.020, .08, .010), P0 + (.030, .16, .014), P0 + (.022, .23, .012)], .0045, "rubber", 8)


def throttle():
    T = L.THROTTLE; S = L.SURFACES["lcon"]; P0 = np.array(L.point(S, *T["pivot_st"], -.050)); q = Rec("Throttle_Quadrant", dens=1.4); z0 = P0[2]
    for sd, w0 in ((-1, .034), (1, .030)):                                      # curved covers either side of the lever slot
        A = np.linspace(rad(-42), rad(42), 33); z1, z2 = z0 + sd * .010, z0 + sd * (.010 + w0)
        q.slab([[(P0[0] + .112 * math.sin(a), P0[1] + .100 * math.cos(a) - .038, z) for z in np.linspace(z1, z2, 4)] for a in A], (0, -.026, 0), "deck")
        for a in np.linspace(rad(-26), rad(26), 4): q.box((P0[0] + .112 * math.sin(a), P0[1] + .100 * math.cos(a) - .038, (z1 + z2) / 2), (.0022, .0024, w0 - .004), "deck", ((math.cos(a), -math.sin(a), 0), (math.sin(a), math.cos(a), 0), (0, 0, 1)), .0006)
    q.box((P0[0], S["O"][1] + .0005, z0), (.24, .001, .020), "dark")
    m = Rec("Throttle", None, 2.4, P0, [(233, "rot", (0, 0, -1), [(100, rad(-20)), (200, rad(20))])]); G_ = P0 + (.012, .222, -.050)
    m.prism([(-.012, 0), (.012, 0), (.016, .080), (.024, .130), (.026, .200), (.010, .235), (-.018, .230), (-.024, .180), (-.018, .110)], .020, "plastic", (P0 + (0, .0, -.010), (1, 0, 0), (0, 1, 0), (0, 0, 1)), .003)
    m.lathe([(0, .036), (.004, .041), (.010, .042), (.014, .037), (.030, .034), (.034, .0335), (.036, .035), (.060, .0355), (.062, .034), (.064, .0355), (.080, .0365), (.089, .0400), (.0955, .0455), (.1005, .0525), (.1020, .0525), (.103, .040)],
            ["leather"] * 13 + ["alu", "plastic"], G_ + (0, 0, -.045), (0, 0, 1), 32)
    face = G_ + (0, 0, .061); m.lathe([(0, .036), (.008, .034), (.010, .030)], "plastic", face, (0, 0, 1), 28)
    b = lambda a, h, c=.010: face + (a, h, c)
    m.lathe([(0, .0105), (.006, .0105), (.007, .008)], "plastic", b(.008, .014), (0, 0, 1), 20); m.box(b(.008, .014, .020), (.011, .011, .008), "steel", ch=.0018); m.box(b(.008, .014, .0243), (.005, .005, .001), "dark", ch=.0002)
    m.lathe([(0, .0085), (.006, .0085), (.008, .0065)], "steel", b(-.010, -.010), (0, 0, 1), 18); m.lathe([(0, .0085), (.005, .0085), (.006, .007)], "plastic", b(.014, -.012), (0, 0, 1), 18, 9, .1); m.lathe([(0, .006), (.007, .006), (.008, .004)], "steel", b(-.016, .012), (0, 0, 1), 14)
    m.lathe([(0, .0075), (.006, .0075), (.007, .006)], "steel", G_ + (.012, .034, .045), (.25, 1, 0), 16)
    for y in (.110, .140): m.lathe([(0, .0085), (.004, .0085), (.0055, .007)], "plastic" if y < .12 else "steel", P0 + (.004, y, .010), (0, 0, 1), 18)
    for a, h, kr in ((.026, .004, .0042), (-.002, .027, .0045), (.022, .024, .0040), (-.024, .000, .0045), (.002, -.026, .0050)): m.lathe([(0, kr + .0012), (.0025, kr + .0012), (.0027, kr), (.0075, kr), (.0085, kr * .7)], ["plastic", "plastic", "keycap", "keycap"], b(a, h), (0, 0, 1), 14)
    # face screws, castellated hat rim, thumb wheel in its slot, seam of the leather with its stitches, arm rivets and lightening recess
    for a in range(6): m.screw(face + (.0325 * math.cos(a * math.pi / 3 + .35), .0325 * math.sin(a * math.pi / 3 + .35), .0082), (0, 0, 1), .0022)
    for a in range(4): m.box(b(.008 + .0088 * math.cos(a * math.pi / 2), .014 + .0088 * math.sin(a * math.pi / 2), .0172), (.0030, .0030, .0030), "steel", ch=.0006)
    m.box(b(-.0245, .0165, .0085), (.0060, .0180, .0030), "dark", ch=.0008); m.lathe([(0, .0068), (.0008, .0075), (.0036, .0075), (.0044, .0068)], "knobgrey", b(-.0267, .0165, .0080), (1, 0, 0), 24, 12, .08)
    top_ = lambda z, r=.0360: G_ + (-.020, math.sqrt(r * r - .020 ** 2), z)
    m.tube([top_(z, .0372) for z in np.linspace(-.026, .012, 6)], .0008, "dark", 6, 2)
    for z in np.linspace(-.025, .011, 13):
        for sx in (-1, 1): m.box(top_(z, .0373) + (sx * .0022, sx * .0012, 0), (.0028, .0005, .0007), "steel", ((.86, .5, 0), (-.5, .86, 0), (0, 0, 1)), .0001)
    for a in np.linspace(0, 2 * math.pi, 41)[:-1]: m.box(G_ + (.0515 * math.cos(a), .0515 * math.sin(a), .0562), (.0040, .0018, .0016), "plastic", ((math.cos(a), math.sin(a), 0), (-math.sin(a), math.cos(a), 0), (0, 0, 1)), .0004)
    for y, x in ((.030, 0), (.060, .001), (.188, -.012), (.188, .012)): m.screw(P0 + (x, y, .0100), (0, 0, 1), .0030)
    m.prism(rrect(.010, .034, .004, 3, .001, .083), .0012, "dark", (P0 + (0, 0, .0094), (1, 0, 0), (0, 1, 0), (0, 0, 1)), .0002)
    # detent lift: ribbed lever under the drum
    m.tube([P0 + (.020, .150, .004), P0 + (.034, .158, .004), P0 + (.050, .160, .004)], .0040, "steel", 10); m.box(P0 + (.054, .1605, .004), (.018, .0075, .026), "plastic", ch=.002)
    for x in (.0485, .0525, .0565, .0605): m.box(P0 + (x, .1648, .004), (.0014, .0012, .022), "plastic", ch=.0003)
    # end stops and a scale beside the slot
    for x in (-.118, .118): q.box((P0[0] + x, S["O"][1] + .003, z0), (.010, .008, .030), "alu", ch=.0015); q.screw((P0[0] + x, S["O"][1] + .007, z0 + .009), (0, 1, 0), .0026); q.screw((P0[0] + x, S["O"][1] + .007, z0 - .009), (0, 1, 0), .0026)
    m.box(P0 + (-.032, .165, .0), (.010, .050, .016), "plastic", ch=.003); global GRIP; GRIP = tuple(G_)


def loops():
    """K-36 ejection handles: two red bars with a line of holes, standing out of black pouches between the knees."""
    r = Rec("Eject_Handles", dens=3.2)
    for sd in (-1, 1):
        c = np.array([.455, -.478, sd * .090]); X = unit((-.14 * sd, -.13 * sd, 1)); Y = unit((-.22, 1, .16 * sd)); Y = unit(Y - X * (X @ Y)); Z = unit(np.cross(X, Y))
        out = rrect(.150, .160, .052, 11, 0, .094); inn = rrect(.116, .126, .036, 11, 0, .094); r.prism(out, .0125, "red", (c - Z * .00625, X, Y, Z), .0028, hole=inn)
        for a, b in [(q * x, y) for q in (-1, 1) for x, y in ((.0665, .070), (.0665, .088), (.0665, .106), (.0660, .124), (.0585, .1465), (.0425, .1610))]:
            for s in (-1, 1): r.lathe([(0, .0036), (.0004, .0036), (.0004, .0002)], "dark", c + X * a + Y * b + Z * s * .0061, Z * s, 12)
        n = -Z if Z[0] > 0 else Z; r.decal("eject", c + Y * .1655 + n * .00655, np.cross(Y, n), Y, 1.08)
        rows = []                                                              # open pouch of folded black sheet, a V seen from the seat (photo)
        for k in (0, .004, .5, .75, .92, 1.0):
            w_, d_ = .010 + .074 * k + .001 * (k == 1), .010 + .010 * k; m_ = -sd * .058 * (1 - k); y_ = -.125 + .175 * k; ring = rrect(2 * w_, 2 * d_, min(d_ * .6, .009), 3, m_, 0); rows.append([c + X * a + Y * (y_ + .010 * sd * a / w_ * k) + Z * b for a, b in ring + ring[:1]])
        rows = np.array(rows); mid = rows[:, :-1].mean(1, keepdims=True); d = mid - rows; r.slab(rows, d / np.linalg.norm(d, axis=2, keepdims=True) * .0022, "pouch")
    r.tube([(.446, -.350, -.028), (.436, -.340, -.008), (.436, -.348, .010), (.446, -.340, .030)], .0034, "web", 8); r.tube([(.440, -.358, -.016), (.431, -.349, .003), (.440, -.344, .022)], .003, "web", 8)


def seat():
    rng = np.random.default_rng(5); FW = ((.085, .018, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)); r = Rec("Seat_Pan", FW, dens=2.0); YS = -.510
    def pad(xs, zs, height, mat, low):
        """Cushion: height field with rounded borders, closed below."""
        T = [[(x, height(x, z), z) for z in zs] for x in xs]; r.slab(T, 0, mat) if False else None
        n, m = len(xs), len(zs); V = [p for row in T for p in row] + [(x, low, z) for x in xs for z in zs]; k = n * m; F = []
        for i in range(n - 1):
            for j in range(m - 1): F.append((i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j))
        rim = [i * m for i in range(n)] + [(n - 1) * m + j for j in range(1, m)] + [i * m + m - 1 for i in range(n - 2, -1, -1)] + [j for j in range(m - 2, 0, -1)]
        for a, b in zip(rim, rim[1:] + rim[:1]): F.append((a, b, b + k, a + k))
        r.shell(V, F + [tuple(k + i for i in rim)], mat)
    edge = lambda u: max(0.0, 1 - max(0, abs(u) - .90) ** 2 / .0102) ** .5
    def h(x, z):
        u, v = z / .205, (x - .036) / .281; notch = math.exp(-((z / .066) ** 4)) * smooth(.20, .32, x); seam = sum(math.exp(-((z - q) / .0050) ** 2) for q in (-.150, -.075, 0, .075, .150))
        return YS - .040 + .040 * edge(u) * edge(v) + .010 * (v ** 2) * (abs(z) > .05) + .010 * smooth(.10, .18, abs(z)) - .0045 * seam - .050 * notch + .0008 * math.sin(41 * x + 23 * z) + .0005 * math.sin(97 * z - 61 * x)
    pad(np.r_[np.linspace(-.245, .285, 38), .297, .304, .310, .315, .317], np.r_[-.205, -.2035, -.200, -.195, np.linspace(-.1875, .1875, 101), .195, .200, .2035, .205], h, "khaki", YS - .09)
    e = [(x, h(x, -.2025) + .0012, -.2030) for x in np.linspace(-.24, .306, 26)] + [(.3125, h(.3125, z) + .0012, z) for z in np.linspace(-.196, .196, 61)] + [(x, h(x, .2025) + .0012, .2030) for x in np.linspace(.306, -.24, 26)]; r.tube(e, .0026, "khaki", 8, 1)      # piping sewn to the border
    for sd in (-1, 1):                                                          # thigh bolsters, camouflage cloth pads, side frames
        pad(np.linspace(.06, .30, 16), np.linspace(sd * .205, sd * .250, 9)[::sd], lambda x, z: YS + .028 * edge((x - .18) / .125) * edge((abs(z) - .2275) / .024), "olive", YS - .07)
        r.box((-.02, -.660, sd * .233), (.52, .20, .016), "tealdk", ch=.004); r.box((-.16, -.545, sd * .236), (.22, .13, .012), "tealdk", ch=.004)
        r.box((.262, -.500, sd * .222), (.012, .110, .062), "olive", ((1, .12, 0), (-.12, 1, 0), (0, 0, 1)), .004); r.box((.258, -.452, sd * .222), (.018, .020, .064), "plastic", ((1, .12, 0), (-.12, 1, 0), (0, 0, 1)), .003)      # leg guards (photo: olive flap with a black clip)
        r.tube([(.20, -.60, sd * .215), (.215, -.53, sd * .213), (.222, -.475, sd * .210)], .006, "steel", 10, flat=(.005, .008))
    r.box((-.02, -.68, 0), (.54, .16, .44), "tealdk", ch=.006)
    b = Rec("Seat_Back", dens=.8); lean = rad(13); bu = np.array([-math.sin(lean), math.cos(lean), 0]); bn = np.array([math.cos(lean), math.sin(lean), 0]); O = np.array([-.235, -.52, 0])
    rows = [[O + bu * t + bn * (.045 * edge(z / .20) * edge((t - .33) / .34) + .008 * math.cos(t * 19) - .004 * (abs((abs(z) % .08) - .04) < .004)) + (0, 0, z) for z in np.linspace(-.2, .2, 25)] for t in np.linspace(0, .66, 26)]; b.sheet(rows, "khaki")
    b.box(O + bu * .34 - bn * .02, (.72, .47, .04), "tealdk", (bu, (0, 0, 1), bn), .006); b.box((-.44, .18, 0), (.15, .24, .34), "tealdk", ch=.012); b.box((-.365, .20, 0), (.05, .16, .26), "olive", ch=.016); b.box((-.42, .315, 0), (.13, .03, .28), "tealdk", ch=.006)
    for sd in (-1, 1): b.tube([(-.41, FY + .05, sd * .19), (-.41, .28, sd * .19)], .019, "steel", 14, 1)
    s = Rec("Harness", FW, dens=2.4)                                                # light webbing with grey pads across the cushion (photo)
    def strap(pts, w, mat, th=.0028, lift=.004):
        P = np.array([(x, h(x, z) + lift if y is None else y, z) for x, y, z in pts]); from cockpit.meshlib import smooth_path; C = np.array(smooth_path(P, 7)); L_, R_, nn = [], [], []
        for i, p in enumerate(C):
            d = unit(C[min(i + 1, len(C) - 1)] - C[max(i - 1, 0)]); e = np.array([d[0], 0, d[2]])
            if np.linalg.norm(e) > .35 or not L_: q = unit(np.cross(e, (0, 1, 0)))          # keeps its direction where the strap hangs down
            L_.append(p - q * w / 2); R_.append(p + q * w / 2); nn.append(unit(np.cross(q, d)) * th)
        n = np.array(nn)[:, None, :]; s.slab([[a, a * .75 + b * .25, (a + b) / 2, a * .25 + b * .75, b] for a, b in zip(L_, R_)], n, mat)
    def cushion(pts, w, th, lift):
        """Sewn pad: rounded cross-section, sunken seam line all round, slight puckers along it."""
        from cockpit.meshlib import smooth_path; C = np.array(smooth_path([(x, h(x, z) + lift, z) for x, y, z in pts], 12)); n = len(C); A = np.linspace(-1, 1, 21); rows = []
        for i, p in enumerate(C):
            d = unit(C[min(i + 1, n - 1)] - C[max(i - 1, 0)]); q = unit(np.cross(d, (0, 1, 0))); e = min(i, n - 1 - i) / 3; row = []
            for a in A:
                m = min((1 - abs(a)) * w / .0165, e * .9); f = min(1, m) ** .5; seam = .0016 * math.exp(-((m - 1.0) / .20) ** 2); row.append(p + q * a * w / 2 + (0, th * f - seam + .0005 * math.sin(i * 2.1 + a * 5) * (m > .5), 0))
            rows.append(row)
        rows = np.array(rows); base = np.array([[(x, h(x, z) - .003, z) for x, y, z in r] for r in rows]); s.slab(rows, base - rows, "pad")
        for i in (5, n - 6):                                                    # seams across both ends
            for a in range(3, 17): p0, p1 = rows[i, a] + (0, .0004, 0), rows[i, a + 1] + (0, .0004, 0); d = p1 - p0; q = unit(np.cross(d, (0, 1, 0))) * .00055; u_, v_ = p0 + d * .15, p0 + d * .75; s.shell([u_ - q, v_ - q, v_ + q, u_ + q], [(0, 1, 2, 3)], "web", False)
        for a in (3, 17):                                                       # dashed seams
            for i in range(4, n - 5, 1):
                p0, p1 = rows[i, a], rows[i + 1, a]; d = p1 - p0
                for g0, g1 in ((.05, .40), (.55, .90)): q = unit(np.cross(d, (0, 1, 0))) * .00055; u_, v_ = p0 + d * g0 + (0, .0004, 0), p0 + d * g1 + (0, .0004, 0); s.shell([u_ - q, v_ - q, v_ + q, u_ + q], [(0, 1, 2, 3)], "web", False)
    for sd in (-1, 1):
        strap([(-.225, None, sd * .150), (-.12, None, sd * .140), (.00, None, sd * .118), (.12, None, sd * .100), (.25, None, sd * .092), (.300, None, sd * .091), (.320, YS - .002, sd * .091), (.3275, YS - .030, sd * .092), (.3275, YS - .070, sd * .094), (.3275, YS - .150, sd * .096)], .045, "web")
        cushion([(.135, None, sd * .099), (.185, None, sd * .095), (.235, None, sd * .092), (.292, None, sd * .091)], .074, .0068, .006)
        s.decal("strap", (-.150, h(-.15, sd * .143) + .0085, sd * .143), (.2 * sd, 0, 1), (1, 0, 0), .9)
        s.box((-.205, h(-.2, sd * .15) + .006, sd * .149), (.030, .007, .052), "steel", ch=.002)
    s.lathe([(0, .012), (.012, .012), (.014, .024), (.022, .025), (.027, .021), (.029, .012)], ["steel", "steel", "red", "red", "red"], (.085, YS + .010, .234), (-.1, 1, -.1), 28); s.decal("o2", (.0825, YS + .0395, .2315), (0, .1, 1), (1, .1, 0), .80)      # emergency oxygen
    s.tube([(-.24, -.40, -.27), (-.12, -.46, -.245), (.02, -.50, -.240), (.06, -.60, -.235)], .014, "rubber", 12); t = Rec("Oxygen_Hose", dens=1.8)
    for x in (-.30, .20): t.lathe([(0, .0145), (.006, .0145), (.008, .0110), (.024, .0110), (.026, .0125), (.034, .0125), (.035, .009)], ["steel"] * 6, (x, con_top(x) + .003, .432), (0, 1, 0), 18)
    t.tube([(-.30, con_top(-.30) + .030, .432), (-.285, -.335, .433), (-.20, -.312, .436), (-.05, -.306, .437), (.10, -.312, .436), (.185, -.335, .433), (.20, con_top(.20) + .030, .432)], .0085, "hosepink", 12)


def pedals():
    for sd in (-1, 1):
        m = Rec(f"Pedal_{'L' if sd < 0 else 'R'}", None, .9, (0, 0, 0), [(235, "loc", None, [(0, (-.05 * sd, 0, 0)), (100, (0, 0, 0)), (200, (.05 * sd, 0, 0))])])
        ax = (unit((-.94, .34, 0)), unit((.34, .94, 0)), (0, 0, 1)); m.box((.92, -.70, .135 * sd), (.014, .20, .105), "alu", ax, .003); m.box((.905, -.79, .135 * sd), (.03, .02, .11), "steel", ax, .003)
        for k in range(7): m.box((.913 + .0085 * k - .0265, -.70 + .0235 * k - .07, .135 * sd), (.006, .006, .090), "dark", ax, .001)
        m.tube([(.96, -.62, .135 * sd), (1.02, -.50, .135 * sd), (1.06, -.42, .135 * sd)], .013, "alu", 12); m.box((.95, -.665, .080 * sd), (.10, .14, .006), "alu", ch=.002)


BOW_PATH = ((-.33, .350), (-.10, .420), (.10, .500), (.25, .615), (.34, .690))      # inner edge of the front bow: height, x (measured on the photo)
def bow_point(t, dx, inset):
    """Front bow: it rakes forward towards the top, inside the windscreen frame of the exterior model."""
    x = .5
    for _ in range(12): p = canopy_point(x, t, inset); x = float(np.interp(p[1], *zip(*BOW_PATH))) - G.canopy_lean(x + OX, max(math.sin(t), 0) ** (2 / 2.4))
    p = canopy_point(x, t, inset); return (p[0] + dx, p[1], p[2])


def bows():
    wx = (0.0, .098); ax = [x - OX for x in G.FRAME_X["canopy_aft"]]; ts = np.linspace(0, math.pi, 97)
    for nm, (x0, x1), dep in (("Bow_Front", wx, .046), ("Bow_Aft", ax, .040)):
        r = Rec(nm, dens=1.3); pt = (lambda t, a, d: bow_point(t, a, d)) if nm == "Bow_Front" else (lambda t, a, d: canopy_point(x0 + a, t, d)); w = x1 - x0
        sec = [(0, .004), (0, dep * .55), (.004, dep * .72), (.016, dep), (w - .012, dep), (w - .003, dep * .8), (w, dep * .6), (w, .004)]
        r.sheet([[pt(t, a, d) for a, d in sec] for t in ts], "frame")
        if nm == "Bow_Front":
            for a, d in ((-.005, .016), (-.006, .027), (w + .004, .014)): r.tube([pt(t, a, d) for t in ts[1:-1]], .0036, "rubber", 8, 2)
            for t in ts[8:-8:8]:
                p = np.array(pt(t, .034, dep)); q = np.array(pt(t, .034, dep + .01)); r.screw(p, q - p, .0036)
            for t, sd in ((rad(42), 1), (rad(138), -1)):                         # hand-hold brackets on the bow (photo)
                p = np.array(pt(t, 0, dep + .010)); q = unit(p - np.array(pt(t, 0, dep))); a = unit(np.cross(q, (1, 0, 0))); r.box(p + (.014, 0, 0), (.040, .046, .010), "frame", ((1, 0, 0), a, q), .002); r.box(p + (-.004, 0, 0) - q * .012, (.006, .046, .026), "frame", ((1, 0, 0), a, q), .001); r.cyl(p + (.012, 0, 0), p + (.012, 0, 0) + q * .006, .005, "steel")
    for k, t in enumerate((math.pi * .5, math.pi * .27, math.pi * .73)):         # rear-view mirrors
        p = np.array(bow_point(t, -.004, .072 if k else .066)); N = unit(np.array(L.EYE) - p); U = unit(np.array([0, 1, 0]) - N * N[1]); R = np.cross(U, N); w = .120 if k == 0 else .080
        r = Rec(f"Mirror_{k}_Body", (p, R, U, N), 1.2); r.prism(rrect(w + .012, .052, .010, 4), .014, "plastic", ((0, 0, -.014), (1, 0, 0), (0, 1, 0), (0, 0, 1)), .002); r.cyl((0, .02, -.010), (0, .034, -.022), .006, "steel")
        g = Rec(f"Mirror_{k}", (p, R, U, N), glass="mirror"); q = rrect(w, .040, .006, 4); g.v = [np.array((a, b, .0004)) for a, b in q]; g.f = [tuple(range(len(q)))]; g.m = ["mirror"]; g.anim = [(16, "move", None, [(100, (0, 0, 0)), (200, (0, 0, -.009))])]      # mirrors off: glass sinks into the black frame
    c = Rec("Compass_Shade", dens=1.0)                                           # black visor on the bow over the HUD (photo)
    c.slab([[(.672 + .075 * k, .338 - .020 * k - .9 * z * z, z) for z in np.linspace(-.105, .105, 9)] for k in (0, .5, 1)], (0, .005, 0), "black", "rubber")


def connectors():
    S = L.SURFACES["ufcp"]; u = L.UFCP_SCREEN
    pt = lambda p, h: (tuple(p), h)
    for suf, (ds, dt) in (("CENTER", (0, 0)), ("DOWN", (0, -.04)), ("RIGHT", (.04, 0))): POINTS[f"PNT_UFCP_{suf}"] = pt(L.point(S, u["s"] + ds, u["t"] + dt, .0066), .005)
    for sd, m in L.MFD.items():
        for suf, (ds, dt) in (("CENTER", (0, 0)), ("DOWN", (0, -.10)), ("RIGHT", (.10, 0))): POINTS[f"PNT_MFI_{sd}_{suf}"] = pt(L.ppos(m["u"] + ds, m["v"] + dt, L.MFD_OFF - .0022), .01)
    d = L.RC_DISPLAY; S = L.SURFACES["rfwd"]
    for suf, (ds, dt) in (("CENTER", (0, 0)), ("DOWN", (0, -.05)), ("RIGHT", (.05, 0))): POINTS[f"PNT_RCD_{suf}"] = pt(L.point(S, d["s"] + ds, d["t"] + dt, .0098), .005)
    X, Y, H = L.HUD_X, L.HUD_Y, L.HUD_HALF
    for suf, p in (("CENTER", (X, Y, 0)), ("DOWN", (X, Y - H, 0)), ("RIGHT", (X, Y, H))): POINTS[f"PNT_HUD_{suf}"] = pt(p, .01)


def build():
    tub(); sill_gear(); shroud(); hud(); ufcp(); panels(); display(); side_display(); switches(); dummies(); console_fittings(); annunciators(); stick(); throttle(); loops(); seat(); pedals(); bows(); connectors()
