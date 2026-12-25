"""Small exterior parts for build_exterior.py: landing gear, cockpit interior with pilot, sensors, probes, static
wicks. Shapes are made from a few primitives (tube, box, lathe, loft) in the DCS frame (x fwd, y up, z right), with
points relative to the object's origin. Proportions were read off photos of the Su-57 / T-50 (docs/DESIGN_REPORT.md)."""
import math
import numpy as np


class M:
    """Mesh under construction: vertices (DCS, relative to the object's origin), faces and a material name per face."""
    def __init__(s): s.v, s.f, s.m = [], [], []

    def grid(s, G, mat, close=False):
        """Quads between the rings of G (rows, points, 3); close joins the last point of a ring to the first."""
        G = np.asarray(G, float); nu, nv = G.shape[:2]; b = len(s.v); s.v += [tuple(p) for r in G for p in r]
        for i in range(nu - 1):
            for j in range(nv if close else nv - 1):
                k = (j + 1) % nv
                s.f.append((b + i * nv + j, b + i * nv + k, b + (i + 1) * nv + k, b + (i + 1) * nv + j)); s.m.append(mat)
        return s

    def cap(s, ring, mat, flip=False):
        b = len(s.v); s.v += [tuple(p) for p in ring]; q = list(range(b, b + len(ring)))
        s.f.append(tuple(q[::-1] if flip else q)); s.m.append(mat); return s

    def lathe(s, prof, mat, o=(0, 0, 0), ax=(0, 0, 1), seg=20, mats=None):
        """Body of revolution: prof = [(distance along the axis, radius), ...]."""
        o = np.array(o, float); ax = np.array(ax, float); ax /= np.linalg.norm(ax)
        a = np.cross(ax, (0, 1, 0) if abs(ax[1]) < 0.9 else (1, 0, 0)); a /= np.linalg.norm(a); b = np.cross(ax, a)
        t = np.arange(seg) * 2 * np.pi / seg
        R = [[o + ax * d + r * (a * math.cos(q) + b * math.sin(q)) for q in t] for d, r in prof]
        for i in range(len(R) - 1): s.grid([R[i], R[i + 1]], mats[i] if mats else mat, close=True)
        return s

    def tube(s, p0, p1, r0, mat, r1=None, seg=12):
        p0, p1 = np.array(p0, float), np.array(p1, float); L = np.linalg.norm(p1 - p0); r1 = r0 if r1 is None else r1
        return s.lathe([(0, 0), (0, r0 * 0.92), (min(0.006, L * 0.1), r0), (L - min(0.006, L * 0.1), r1), (L, r1 * 0.92), (L, 0)],
                       mat, p0, p1 - p0, seg)

    def hose(s, pts, r, mat, seg=8, n=8):
        """Tube along a smooth curve through pts (Catmull-Rom)."""
        P = [np.array(p, float) for p in pts]; P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]; C = []
        for i in range(1, len(P) - 2):
            for t in np.linspace(0, 1, n, endpoint=i == len(P) - 3):
                a, b, c, d = P[i - 1:i + 3]
                C.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
        R = []
        for i, c in enumerate(C):
            d = C[min(i + 1, len(C) - 1)] - C[max(i - 1, 0)]; d /= np.linalg.norm(d) + 1e-9
            a = np.cross(d, (0.3, 0.2, 0.93)); a /= np.linalg.norm(a); b = np.cross(d, a)
            R.append([c + r * (a * math.cos(q) + b * math.sin(q)) for q in np.arange(seg) * 2 * np.pi / seg])
        return s.grid(R, mat, close=True)

    def box(s, c, size, mat, rot=(0, 0, 0), bevel=0.12):
        """Bevelled box, rot = degrees about x, y, z."""
        h = np.array(size, float) / 2; b = min(h) * bevel * 2
        a, e, g = np.radians(rot); Rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
        Ry = np.array([[math.cos(e), 0, math.sin(e)], [0, 1, 0], [-math.sin(e), 0, math.cos(e)]])
        Rz = np.array([[math.cos(g), -math.sin(g), 0], [math.sin(g), math.cos(g), 0], [0, 0, 1]]); R = Rz @ Ry @ Rx
        def ring(hx, hz, y): return [np.array(c) + R @ np.array(p) for p in
                                     ((-hx, y, -hz + b), (-hx, y, hz - b), (-hx + b, y, hz), (hx - b, y, hz), (hx, y, hz - b), (hx, y, -hz + b), (hx - b, y, -hz), (-hx + b, y, -hz))]
        rows = [ring(h[0] - b, h[2] - b, -h[1]), ring(h[0], h[2], -h[1] + b), ring(h[0], h[2], h[1] - b), ring(h[0] - b, h[2] - b, h[1])]
        s.cap(rows[0], mat); s.grid(rows, mat, close=True); s.cap(rows[-1], mat, True); return s

    def ellipsoid(s, c, r, mat, n=14, seg=20, t0=-90, t1=90, rot_z=0):
        g = math.radians(rot_z); rows = []
        for t in np.radians(np.linspace(t0, t1, n)):
            row = []
            for q in np.arange(seg) * 2 * np.pi / seg:
                x, y, z = r[0] * math.cos(t) * math.cos(q), r[1] * math.sin(t), r[2] * math.cos(t) * math.sin(q)
                row.append((c[0] + x * math.cos(g) - y * math.sin(g), c[1] + x * math.sin(g) + y * math.cos(g), c[2] + z))
            rows.append(row)
        return s.grid(rows, mat, close=True)

    def mirrored(s):
        o = M(); o.v = [(x, y, -z) for x, y, z in s.v]; o.f = [tuple(f[::-1]) for f in s.f]; o.m = list(s.m); return o


# ---------------------------------------------------------------- wheels
def wheel(m, c, r, w, side=1, seg=48):
    """Tyre with rounded shoulders and grooves, rim, brake drum and spokes; the hub faces `side`."""
    h = w / 2; o = (c[0], c[1], c[2]); g = 0.010; f = .80 if r < .4 else .97; R0 = r
    tyre = [(-h * .70, r * .66), (-h * .90, r * .69), (-h, r * .76), (-h * .97, r * .87), (-h * .80, r * .955), (-h * .60, r * .985)]
    for z in (-0.42, -0.14, 0.14, 0.42):
        tyre += [(h * z - 0.006, r * (1 - .02 * z * z)), (h * z - 0.005, r - g), (h * z + 0.005, r - g), (h * z + 0.006, r * (1 - .02 * z * z))]
    tyre += [(-d, q) for d, q in tyre[:6][::-1]]
    tyre = [(-h * .60, r * .66 * f)] + tyre + [(h * .60, r * .66 * f)]; m.lathe(tyre, "SU57_Tire", o, (0, 0, 1), seg); r = r * f
    for sd in (1, -1):
        rim = [(h * .70, r * .66), (h * .80, r * .63), (h * .74, r * .585), (h * .34, r * .56), (h * .28, r * .46), (h * .44, r * .44), (h * .48, r * .30),
               (h * .36, r * .28), (h * .40, r * .15), (h * .62, r * .13), (h * .62, 0)]          # dished steel disc
        m.lathe([(d * sd, q) for d, q in rim], "SU57_Hub", o, (0, 0, 1), seg,
                mats=["SU57_Hub"] * 8 + ["SU57_Dark"] * 3)
        for k in range(10):                                   # rim bolts and vent holes
            a = 2 * math.pi * k / 10; q = r * .37; e = (o[0] + q * math.cos(a), o[1] + q * math.sin(a))
            m.tube((*e, o[2] + sd * h * .40), (*e, o[2] + sd * h * .475), r * .030, "SU57_Dark", seg=8)
            a += .3; e = (o[0] + r * .21 * math.cos(a), o[1] + r * .21 * math.sin(a)); m.tube((*e, o[2] + sd * h * .32), (*e, o[2] + sd * h * .43), r * .018, "SU57_Steel", seg=6)
    return m


# Every gear piece is relative to the leg's hinge, gear down. dy = wheel centre below the hinge.
def nose_leg(dy, skin=None):
    """Fixed part of the nose leg: cylinder, trunnion, drag brace, steering unit, lights, small leg door."""
    m = M(); yb = -dy + 0.52
    m.tube((0, 0.06, 0), (0.0, yb, 0), 0.115, "SU57_Strut", seg=16)
    m.box((-.02, -.92, 0), (.22, .14, .30), "SU57_Strut"); m.tube((.10, -.50, -.10), (.10, yb + .02, -.10), .035, "SU57_Primer"); m.tube((-.11, -.46, .09), (-.10, yb + .05, .09), .028, "SU57_Strut"); m.box((.12, yb + .10, 0), (.10, .12, .12), "SU57_Primer")
    m.hose([(.10, -.45, .12), (.17, -.7, .14), (.12, -.95, .13), (.14, yb, .10)], .013, "SU57_Tire"); m.hose([(.0, -.4, -.16), (.06, -.75, -.19), (.0, yb, -.13)], .012, "SU57_Steel")
    for s in (1, -1):
        q = [(.36, -.68), (-.32, -.68), (-.36, -.84), (-.20, -.98), (.20, -.98), (.40, -.80)]                      # faceted leg door
        for o in (.215, .197): b = len(m.v); m.v += [(x, y, s * (o - .10 * max(-.80 - y, 0))) for x, y in q]; m.f.append(tuple(range(b, b + 6)) if (o > .2) == (s < 0) else tuple(range(b + 5, b - 1, -1))); m.m.append("SU57_PaintDark")
        m.tube((-.20, -1.16, s * .06), (.26, -1.10, s * .06), .017, "SU57_Primer", seg=8); m.box((.02, -1.22, s * .10), (.20, .13, .09), "SU57_Strut"); m.hose([(.05, -1.0, s * .11), (.13, -1.2, s * .12), (.07, -1.42, s * .10), (.0, -1.5, s * .08)], .014, "SU57_Tire")
        m.box((.10, -.97, s * .10), (.13, .16, .08), "SU57_Strut")
    m.lathe([(0, 0), (0, .098), (.07, .098), (.07, .078)], "SU57_Strut", (0, yb, 0), (0, 1, 0), 16)
    m.lathe([(0, .078), (0, .092), (.05, .092), (.05, .078)], "SU57_Strut", (0, -.42, 0), (0, 1, 0), 16)
    m.tube((0, 0, -.27), (0, 0, .27), 0.05, "SU57_Strut")                                      # trunnion
    for s in (1, -1):
        m.tube((0, -.36, s * .06), (0.02, -.05, s * .24), 0.024, "SU57_Strut")
        m.box((.02, yb + .13, s * .115), (.16, .10, .07), "SU57_Strut")                         # steering jacks
        m.tube((-.08, yb + .13, s * .13), (.14, yb + .13, s * .13), .024, "SU57_Steel")
    for s in (1, -1):                                                                           # landing / taxi light
        m.lathe([(0, 0), (.0, .05), (.07, .082), (.10, .085), (.10, .076)], "SU57_Hub", (.09, -1.13, s * .145), (1, -.06, 0), 18)
        m.lathe([(0, .076), (.012, 0)], "SU57_Lens", (.185, -1.1355, s * .145), (1, -.06, 0), 18)
        m.tube((0, -1.11, 0), (.10, -1.11, s * .13), .016, "SU57_Strut", seg=8)
    if skin:                                                                    # closes the aft end of the well when up, flush with the skin
        g = [[(skin(3.60 - ly, abs(z)) - .007 - .12, ly, z) for z in np.linspace(-.30, .30, 9)] for ly in np.linspace(-.24, .41, 5)]
        m.grid(g, "SU57_PaintBelly"); m.grid(g[::-1], "SU57_PaintBelly")
    m.hose([(-.05, .02, .07), (-.09, -.25, .09), (-.085, -.5, .085), (-.06, yb + .02, .08)], .010, "SU57_Tire")
    m.hose([(-.05, .02, -.05), (-.10, -.28, -.07), (-.08, -.52, -.07), (-.05, yb, -.06)], .008, "SU57_Steel")
    return m


def brace(nose):
    """Folding drag brace, relative to its upper hinge on the airframe (BRACE_X ahead of the leg's hinge)."""
    m = M()
    if nose:
        for s in (1, -1): m.tube((0, 0, s * .16), (1.25, -.45, s * .06), .042, "SU57_Strut")
        m.tube((.80, -.29, -.10), (.80, -.29, .10), .03, "SU57_Strut")
    else:
        m.tube((0, 0, -.05), (-.74, -.45, 0), .040, "SU57_Strut"); m.tube((-.12, -.02, .04), (-.77, -.33, .02), .024, "SU57_Steel")
    return m


BRACE_X = {True: -1.25, False: .82}


def nose_slide(dy):
    """Sliding part above the steering fork: chrome piston."""
    m = M(); m.tube((0, -dy + .16, 0), (0, -dy + .80, 0), .052, "SU57_Steel", seg=16); return m


def nose_wheels(r, w):
    m = M()
    for s in (1, -1): wheel(m, (0, 0, s * .175), r, w, s)
    return m


def nose_fork(r, w, trail=0.0):
    """Axle, fork, torque links and the mud guard, relative to the wheel centre."""
    m = M()
    t = trail
    m.tube((t, 0, -.27), (t, 0, .27), .034, "SU57_Steel"); m.tube((0, .10, 0), (0, .30, 0), .078, "SU57_Strut", seg=16); m.box((t * .5, .06, 0), (abs(t) + .10, .10, .09), "SU57_Strut", (0, 0, 24))
    m.tube((.02, .30, 0), (t * .9, .03, 0), .046, "SU57_Strut"); m.lathe([(0, 0), (0, .10), (.05, .10), (.05, 0)], "SU57_Primer", (0, .30, 0), (0, 1, 0), 16)
    for s in (1, -1):
        m.tube((.05, .14, s * .05), (.21, .30, s * .02), .022, "SU57_Primer"); m.tube((.21, .30, s * .02), (.05, .48, s * .05), .022, "SU57_Primer")
    m.hose([(-.06, .46, .06), (-.2, .36, .09), (-.16, .16, .07), (t, .05, .06)], .010, "SU57_Tire")
    for s in (1, -1):                                                                            # slatted guards beside the wheels
        for k in range(5): m.box((t - .10 - .035 * k, -.02 - .052 * k, s * .268), (.20, .034, .050), "SU57_Primer", (0, 0, -8), .2)
        m.box((t - .17, -.13, s * .250), (.10, .27, .016), "SU57_Primer", (0, 0, -34)); m.tube((t, 0, s * .23), (t, 0, s * .27), .030, "SU57_Primer", seg=10)
    return m


def main_leg(dy, dz):
    """Fixed part of a right main leg: cylinder, trunnion, side and drag braces, actuator, lines."""
    m = M(); yb = -dy + .50
    m.tube((0, .06, 0), (0, yb, 0), .165, "SU57_Strut", seg=18); m.box((.10, -.42, 0), (.16, .34, .20), "SU57_Strut"); m.tube((.17, -.2, -.08), (.13, yb, -.08), .042, "SU57_Strut"); m.box((-.12, yb + .06, .10), (.12, .16, .12), "SU57_Primer")
    m.hose([(.16, -.1, .10), (.24, -.4, .13), (.20, -.7, .13), (.16, yb - .05, .12)], .016, "SU57_Tire"); m.tube((-.10, -.62, 0), (-.34, -.10, 0), .036, "SU57_Strut"); m.box((-.05, -.55, 0), (.26, .16, .24), "SU57_Strut"); m.tube((-.17, -.25, .03), (-.17, yb, .03), .045, "SU57_Strut"); m.tube((-.17, yb - .16, .03), (-.17, yb, .03), .028, "SU57_Steel")
    m.lathe([(0, 0), (0, .150), (.09, .150), (.09, .126)], "SU57_Strut", (0, yb, 0), (0, 1, 0), 18)
    m.lathe([(0, .126), (0, .145), (.06, .145), (.06, .126)], "SU57_Strut", (0, -.34, 0), (0, 1, 0), 18)
    m.tube((0, 0, -.16), (0, 0, .14), .075, "SU57_Strut")
    m.tube((0, -.40, -.08), (.02, .05, -.42), .034, "SU57_Strut"); m.tube((-.06, -.42, -.05), (-.16, .02, -.10), .026, "SU57_Strut")
    m.box((.0, yb + .16, .11), (.13, .20, .06), "SU57_Strut")
    m.hose([(-.10, .05, .05), (-.15, -.25, .10), (-.14, -.55, .10), (-.12, yb + .02, .09)], .013, "SU57_Tire")
    m.hose([(.04, .05, .10), (.06, -.2, .15), (.06, -.5, .15), (.05, yb, .13)], .010, "SU57_Steel")
    m.hose([(-.08, .05, -.05), (-.14, -.3, -.07), (-.13, -.6, -.06), (-.10, yb, -.04)], .009, "SU57_Tire")
    return m


def main_slide(dy):
    m = M(); m.tube((0, -dy - .02, 0), (0, -dy + .85, 0), .080, "SU57_Steel", seg=18); m.tube((.10, -dy, .02), (.10, -dy + .55, .02), .040, "SU57_Strut"); return m


def main_axle(r, w, dz):
    """Axle, torque links and brake lines, relative to the strut axis at wheel height; the wheel is dz outboard."""
    m = M()
    m.lathe([(-.13, 0), (-.13, .095), (.16, .095), (.20, .076)], "SU57_Strut", (0, 0, 0), (0, 1, 0), 18)
    m.tube((0, 0, -.12), (0, 0, dz - .05), .070, "SU57_Strut", seg=14)
    for s in (1, -1):
        m.tube((-.07, .05, s * .05), (-.29, .26, s * .02), .024, "SU57_Strut"); m.tube((-.29, .26, s * .02), (-.09, .50, s * .05), .024, "SU57_Strut")
    m.lathe([(0, 0), (0, r * .48), (.10, r * .48), (.10, 0)], "SU57_Dark", (0, 0, dz - w * .62), (0, 0, 1), 24)          # brake pack
    m.hose([(-.10, .50, .09), (-.27, .36, .14), (-.17, .14, .13), (-.05, .02, dz - w * .55)], .010, "SU57_Tire")
    m.hose([(.10, .50, .10), (.22, .34, .15), (.14, .14, .14), (.05, .02, dz - w * .55)], .010, "SU57_Tire")
    return m


# ---------------------------------------------------------------- cockpit interior and pilot (seen through the glass)
def cockpit_fittings(o):
    """Coaming, HUD, side consoles, seat and rear deck, relative to the eye point o = COCKPIT_ORIGIN."""
    m = M()
    for a, b in (((.52, -.30), (.98, -.38)),):                                                    # coaming
        rows = []
        for x, top, hw in ((.50, -.27, .30), (.58, -.24, .33), (.75, -.29, .30), (.95, -.37, .26), (1.25, -.43, .20), (1.55, -.46, .12)):
            rows.append([(x, top - .30, -hw)] + [(x, top - .10 * abs(t) ** 3, hw * t) for t in np.linspace(-1, 1, 11)] + [(x, top - .30, hw)])
        m.grid(rows, "SU57_CptBlack")
    m.grid([[(.50, -.235 - .10 * abs(t) ** 3, .30 * t) for t in np.linspace(-1, 1, 11)], [(.52, -.58, .30 * t) for t in np.linspace(-1, 1, 11)]], "SU57_CptPanel")
    for s in (1, -1):
        m.box((.515, -.40, s * .135), (.02, .20, .25), "SU57_CptBlack"); m.box((.504, -.40, s * .135), (.01, .165, .21), "SU57_CptScreen")
        m.box((.05, -.55, s * .37), (.95, .16, .17), "SU57_CptPanel"); m.box((.10, -.465, s * .37), (.62, .012, .13), "SU57_CptBlack")
        m.box((.02, -.40, s * .30), (.10, .11, .045), "SU57_CptBlack")
        m.tube((.60, -.21, s * .075), (.70, -.015, s * .085), .008, "SU57_CptBlack", seg=8)
    m.box((.62, -.20, 0), (.20, .07, .17), "SU57_CptBlack")
    m.box((.665, -.045, 0), (.006, .19, .165), "SU57_HudGlass", (0, 0, 32), .3)
    # K-36 type seat: pan, back, side frames, head box, straps
    m.box((-.04, -.70, 0), (.46, .16, .44), "SU57_SeatFrame"); m.box((-.02, -.60, 0), (.42, .07, .36), "SU57_Seat", (0, 0, 4), .4)
    m.box((-.30, -.28, 0), (.12, .72, .36), "SU57_Seat", (0, 0, 14), .3)
    for s in (1, -1): m.box((-.33, -.20, s * .205), (.10, .95, .045), "SU57_SeatFrame", (0, 0, 14)); m.tube((-.40, -.55, s * .16), (-.27, .28, s * .13), .030, "SU57_Steel")
    m.box((-.325, .10, 0), (.13, .23, .30), "SU57_SeatFrame", (0, 0, 14), .25); m.box((-.255, .08, 0), (.07, .19, .23), "SU57_Seat", (0, 0, 14), .4)
    m.box((-.66, -.02, 0), (.50, .10, .56), "SU57_CptPanel", (0, 0, 6)); m.box((-.62, .06, .12), (.24, .12, .16), "SU57_CptBlack"); m.box((-.64, .06, -.12), (.22, .10, .18), "SU57_SeatFrame")
    return m


def pilot():
    """Pilot in a white helmet, dark visor, oxygen mask and olive suit, relative to the eye point."""
    m = M()
    m.ellipsoid((-.045, .035, 0), (.150, .150, .128), "SU57_White", 16, 24); m.box((-.05, .165, 0), (.20, .03, .05), "SU57_White", (0, 0, -6), .4)
    m.ellipsoid((-.005, .030, 0), (.128, .098, .112), "SU57_Visor", 12, 22, -45, 48)
    m.ellipsoid((.075, -.085, 0), (.075, .062, .055), "SU57_CptBlack", 10, 14, rot_z=-20)
    m.hose([(.12, -.11, 0), (.16, -.24, .03), (.06, -.38, .08), (-.06, -.46, .14)], .021, "SU57_CptBlack")
    m.tube((-.08, -.18, 0), (-.06, -.06, 0), .065, "SU57_Suit")
    m.ellipsoid((-.13, -.34, 0), (.135, .255, .205), "SU57_Suit", 14, 22, rot_z=10)
    m.ellipsoid((-.045, -.36, 0), (.085, .15, .15), "SU57_Seat", 10, 18, rot_z=10)
    for s in (1, -1):
        m.tube((-.12, -.22, s * .19), (.02, -.44, s * .27), .062, "SU57_Suit", .052); m.tube((.02, -.44, s * .27), (.27, -.42, s * .25), .052, "SU57_Suit", .040)
        m.ellipsoid((.31, -.415, s * .245), (.055, .038, .042), "SU57_CptBlack", 8, 12)
        m.tube((-.02, -.55, s * .10), (.42, -.50, s * .13), .085, "SU57_Suit", .070)
        m.box((-.045, -.26, s * .075), (.012, .30, .045), "SU57_CptPanel", (0, 0, 12))
    return m


# ---------------------------------------------------------------- probes, turret, antennas, wicks (world DCS frame)
def sensors(G):
    m = M(); sk = lambda x, z, up=True: float(G.section_surfaces(x, np.array([abs(z)]))[0 if up else 1][0])
    # infrared jammer turret on the spine behind the canopy
    x, y = 3.86, sk(3.86, 0)
    m.lathe([(-.06, .175), (.006, .172), (.014, .16), (.014, .135)], "SU57_PaintDark", (x, y, 0), (0, 1, 0), 28); m.ellipsoid((x, y + .012, 0), (.140, .040, .140), "SU57_White", 9, 24, 0, 90)
    for s in (1, -1):                                                   # raised cooling scoop ahead of each engine cover
        x, z = -4.25, 1.02; y = sk(x, z); m.ellipsoid((x - .03, y, s * z), (.13, .045, .075), "SU57_White", 8, 14); m.box((x + .085, y + .012, s * z), (.03, .045, .085), "SU57_Dark")
    ic = G.IRST["c"]                                                    # housing under the search-and-track ball
    m.lathe([(-.18, .165), (.0, .150), (.045, .128), (.05, .11)], "SU57_PaintDark", (ic[0] - .01, ic[1] - .06, ic[2]), (0.12, 1, 0), 28)
    for s in (1, -1):                                                   # air data probes, angle-of-attack vanes
        x, z = 6.12, .78; y = sk(x, z, False) - .05
        m.tube((x, y - .02, s * z), (x - .02, y + .045, s * (z + .075)), .012, "SU57_Steel", seg=8); m.tube((x - .06, y + .045, s * (z + .075)), (x + .17, y + .045, s * (z + .075)), .010, "SU57_Steel", .006, 8)
        x, z = 6.02, .74; y = sk(x, z, False); m.lathe([(0, .035), (.012, .03), (.014, 0)], "SU57_Steel", (x, y - .004, s * z), (0, .8, s * .6), 14); m.box((x - .03, y - .03, s * (z + .01)), (.06, .05, .008), "SU57_Steel", (s * 30, 0, 0))
        x, z = 3.50, .21; y = sk(x, z); m.lathe([(0, .05), (.02, .046), (.03, .03), (.032, 0)], "SU57_White", (x, y - .004, s * z), (0, 1, s * .3), 14)
    return m


def wicks(points, length=.08):
    """Static discharge wicks: thin rods trailing aft from the given points."""
    m = M()
    for p in points: m.tube(p, (p[0] - length, p[1] - .004, p[2]), .0022, "SU57_PaintLight", .001, 4)
    return m
