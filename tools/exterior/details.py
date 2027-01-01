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


# ---------------------------------------------------------------- engine, seen through the intake and the nozzle
def blade_row(m, x, r0, r1, n, chord, a0, a1, mat, thick=.10, rows=5, phase=0.0):
    """Ring of n twisted aerofoil blades about the x axis; a0 / a1 = blade angle from the axis at root and tip (deg)."""
    prof = [(-.5, 0), (-.25, .8), (.1, 1), (.5, 0), (.1, -.35), (-.25, -.3)]            # chord fraction, thickness fraction
    for k in range(n):
        q = 2 * math.pi * k / n + phase; er, et = np.array([0, math.cos(q), math.sin(q)]), np.array([0, -math.sin(q), math.cos(q)]); G = []
        for s in np.linspace(0, 1, rows):
            r = r0 + (r1 - r0) * s; a = math.radians(a0 + (a1 - a0) * s); c = chord * (1 - .12 * s); h = c * thick * (1 - .5 * s)
            d, w = np.array([math.cos(a), 0, 0]) + et * math.sin(a), np.array([-math.sin(a), 0, 0]) + et * math.cos(a)
            G.append([np.array([x, 0, 0]) + er * r + d * u * c + w * v * h for u, v in prof])
        m.grid(G, mat, close=True)
    return m


def fan_static(r):
    """Fixed front of the engine about the x axis, x = 0 at the back wall of the duct: casing ring, inlet guide vanes, nose cone."""
    m = M(); m.lathe([(.27, r * .999), (.265, r * .972), (.14, r * .968), (.135, r * .999)], "SU57_FanCase", ax=(1, 0, 0), seg=48)
    blade_row(m, .205, r * .30, r * .975, 23, .085, 0, 6, "SU57_FanCase", .16, 3)
    m.lathe([(.13, r * .30), (.24, r * .325), (.30, r * .285), (.37, r * .20), (.42, r * .10), (.44, 0)], "SU57_FanCase", ax=(1, 0, 0), seg=32)
    return m


def radar_blocker(r):
    """Grid of rings and plates ahead of the engine that hides the fan from radar."""
    m = M()
    for q in (.24, .46, .70, .985): m.lathe([(.13, r * q), (0, r * q), (0, r * q - .010), (.13, r * q - .010), (.13, r * q)], "SU57_FanCase", ax=(1, 0, 0), seg=40)
    for ra, rb, n in ((.24, .46, 8), (.46, .70, 12), (.70, .985, 20)): blade_row(m, .065, r * ra, r * rb, n, .12, 0, 0, "SU57_FanCase", .05, 2)
    return m


def fan_rotor(r):
    m = blade_row(M(), .075, r * .30, r * .985, 31, .105, 28, 58, "SU57_Fan"); m.lathe([(.01, r * .30), (.13, r * .31)], "SU57_Fan", ax=(1, 0, 0), seg=32); return m


def turbine_rotor(r):
    m = blade_row(M(), 0, r * .46, r * .985, 47, .075, -20, -48, "SU57_Turbine"); m.lathe([(-.045, r * .46), (.045, r * .46)], "SU57_Turbine", ax=(1, 0, 0), seg=32); return m


def turbine_static(r):
    """Fixed parts behind the turbine (x = 0 at the rotor, aft is negative): exhaust cone, struts, two rings of flame holders,
    cooling rings of the jet pipe."""
    m = M(); T = "SU57_Turbine"
    m.lathe([(-.05, r * .46), (-.13, r * .45), (-.24, r * .33), (-.36, r * .17), (-.44, r * .05), (-.45, 0)], T, ax=(1, 0, 0), seg=32)
    blade_row(m, -.115, r * .42, r * .99, 13, .11, 0, 0, T, .22, 2)
    for q in (.44, .74):                                                               # V-shaped gutters, open side aft
        m.lathe([(-.250, r * q), (-.292, r * (q + .055)), (-.288, r * (q + .035)), (-.262, r * q), (-.288, r * (q - .035)), (-.292, r * (q - .055)), (-.250, r * q)], T, ax=(1, 0, 0), seg=40)
    for k in range(12):
        a = 2 * math.pi * (k + .5) / 12; c, s = math.cos(a), math.sin(a); m.tube((-.268, r * .74 * c, r * .74 * s), (-.235, r * .99 * c, r * .99 * s), .010, T, seg=6)
        if k % 2: m.tube((-.268, r * .44 * c, r * .44 * s), (-.268, r * .74 * c, r * .74 * s), .009, T, seg=6)
    for x in (-.34, -.42, -.50): m.lathe([(x + .012, r * 1.0), (x, r * .965), (x - .012, r * 1.0)], T, ax=(1, 0, 0), seg=40)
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
def rear_deck():
    """Equipment shelf behind the seat, relative to the cockpit's origin."""
    m = M()
    m.box((-.62, .02, 0), (.52, .10, .66), "SU57_CptPanel", (0, 0, 5)); m.box((-.58, .11, .15), (.26, .11, .17), "SU57_CptBlack"); m.box((-.60, .10, -.15), (.22, .09, .20), "SU57_SeatFrame")
    for s in (1, -1): m.tube((-.44, .06, s * .26), (-.80, .09, s * .22), .012, "SU57_Steel", seg=8); m.box((-.70, .09, s * .02), (.05, .05, .02), "SU57_Strut")
    m.hose([(-.46, .08, .06), (-.55, .17, .02), (-.68, .14, -.03), (-.80, .10, -.05)], .012, "SU57_CptBlack")
    return m


def glare_deck():
    """Matt black deck between the glare shield and the windscreen frame (aircraft frame). It closes the view into the nose bay:
    rows from the arch forward; edge = opening in the skin (half width, height), middle under the glare shield, then down to the skin."""
    m = M(); rows = []
    for x, w, ye, yc in ((6.20, .50, .57, .80), (6.32, .495, .56, .80), (6.42, .485, .555, .80), (6.48, .475, .56, .795), (6.56, .455, .575, .775), (6.64, .43, .59, .755), (6.72, .43, .58, .735), (6.80, .425, .575, .71), (6.86, .40, .58, .695), (6.91, .35, .60, .68), (6.95, .28, .63, .665), (6.99, .12, .64, .65)):
        rows.append([(x, ye - .02 + (yc - ye + .02) * (1 - abs(q) ** 4) ** .8, w * q) for q in np.linspace(-1, 1, 25)])
    m.grid(rows, "SU57_CptBlack")
    for s in (1, -1): m.box((6.60, .762, s * .13), (.022, .006, .20), "SU57_CptPanel", (0, s * 8, -12), .3)            # demister slots
    return m


def wing_pylon(L, top, w=.058):
    """Pylon of length L from the wing (y = top) down to the store (y = 0), with ejector shoe, sway braces and lugs."""
    m = M(); rows = []
    sec = np.array([(0, 0), (.02, .34), (.07, .66), (.16, .92), (.30, 1), (.62, 1), (.82, .62), (.95, .18), (1, .03)])
    for y, x0, x1, k in ((top, .50, -.50, 1), (.10, .44, -.47, 1), (.045, .405, -.455, .92), (.03, .395, -.450, .60)):
        a = [(L * (x0 + (x1 - x0) * c), y, w * k * t) for c, t in sec]; rows.append(a + [(p[0], p[1], -p[2]) for p in a[-2:0:-1]])
    m.grid(rows, "SU57_PaintLight", close=True); m.cap(rows[-1], "SU57_PaintLight", True)
    m.box((0, .028, 0), (min(1.05, L * .52), .052, .078), "SU57_Strut", (0, 0, 0), .25)                          # ejector beam
    for x in (.33, -.33):
        for s in (1, -1): m.tube((x, .045, s * .03), (x, .006, s * .105), .011, "SU57_Steel", seg=8); m.lathe([(0, .0), (0, .020), (.012, .022), (.014, 0)], "SU57_Dark", (x, .010, s * .105), (0, -1, 0), 12)
    for x in (.125, -.125): m.box((x, .000, 0), (.055, .018, .020), "SU57_Steel")
    for s in (1, -1):                                                                                          # service panels
        for x, l in ((.42, .16), (.05, .24), (-.40, .20)): m.box((x * L * .5, (top + .10) / 2, s * (w - .001)), (l, max(.05, (top - .10) * .55), .006), "SU57_PaintLight", (0, 0, 0), .3)
    return m


# ---------------------------------------------------------------- probes, turret, antennas, wicks (world DCS frame)
def sensors(G):
    m = M(); sk = lambda x, z, up=True: float(G.section_surfaces(x, np.array([abs(z)]))[0 if up else 1][0])
    # infrared jammer turret on the spine behind the canopy
    x, y = 3.66, sk(3.66, 0)
    m.lathe([(-.06, .175), (.006, .172), (.014, .16), (.010, .02)], "SU57_PaintDark", (x, y, 0), (0, 1, 0), 28); m.ellipsoid((x, y + .008, 0), (.088, .055, .088), "SU57_Sensor", 9, 24, 0, 90)
    for s in (1, -1):                                                   # raised cooling scoop ahead of each engine cover
        x, z = -4.25, 1.02; y = sk(x, z); m.ellipsoid((x - .03, y, s * z), (.13, .045, .075), "SU57_White", 8, 14); m.box((x + .085, y + .012, s * z), (.03, .045, .085), "SU57_Dark")
    x, y = 6.35, sk(6.35, 0, False)                                     # the second jammer turret, under the nose
    m.lathe([(-.03, .150), (.008, .147), (.016, .136), (.012, .02)], "SU57_PaintDark", (x, y, 0), (0, -1, 0), 28); m.ellipsoid((x, y - .010, 0), (.075, .050, .075), "SU57_White", 9, 24, -90, 0)
    ic = G.IRST["c"]                                                    # housing under the search-and-track ball
    m.lathe([(-.18, .165), (.0, .150), (.045, .128), (.05, .11)], "SU57_PaintDark", (ic[0] - .01, ic[1] - .06, ic[2]), (0.12, 1, 0), 28)
    for s in (1, -1):                                                   # air data probes, angle-of-attack vanes
        x, z = 6.12, .78; y = sk(x, z, False) - .05
        m.tube((x, y - .02, s * z), (x - .02, y + .045, s * (z + .075)), .012, "SU57_Steel", seg=8); m.tube((x - .06, y + .045, s * (z + .075)), (x + .17, y + .045, s * (z + .075)), .010, "SU57_Steel", .006, 8)
        x, z = 6.02, .74; y = sk(x, z, False); m.lathe([(0, .035), (.012, .03), (.014, 0)], "SU57_Steel", (x, y - .004, s * z), (0, .8, s * .6), 14); m.box((x - .03, y - .03, s * (z + .01)), (.06, .05, .008), "SU57_Steel", (s * 30, 0, 0))
        x, z = 3.34, .21; y = sk(x, z); m.lathe([(0, .05), (.02, .046), (.03, .03), (.032, 0)], "SU57_White", (x, y - .004, s * z), (0, 1, s * .3), 14)
    def plate(cx, cz, pts, t, mat, top=True):                           # thin antenna cover following the skin
        G_ = [[(cx + a * k, sk(cx + a * k, cz + b * k, top) + (t if top else -t) * h, cz + b * k) for a, b in pts + pts[:1]] for k, h in ((1.04, -1), (1, .6), (.86, 1), (.45, 1), (.02, 1))]
        m.grid(G_, mat)
    hexa = lambda r: [(r * math.cos(a), r * math.sin(a)) for a in np.arange(6) * math.pi / 3]
    for x, z in ((8.02, 0), (7.74, -.31), (7.74, .42)): plate(x, z, hexa(.105), .006, "SU57_PaintLight")      # AIST-50 antennas ahead of the windscreen
    y = sk(4.02, 0); m.lathe([(-.02, .135), (.008, .132), (.014, .11), (.015, 0)], "SU57_PaintLight", (4.02, y, 0), (0, 1, 0), 28)      # satellite antenna
    sq = lambda r: [(r, r), (r, -r), (-r, -r), (-r, r)]                 # ultraviolet warning sensor on the back: low pyramid with a dark window
    plate(-5.05, 0, sq(.17), .030, "SU57_PaintLight"); y = sk(-5.05, 0) + .031; m.box((-5.05, y, 0), (.13, .010, .13), "SU57_Sensor")
    y = G.belly_y(1.58, 2.60); m.box((1.60, y + .015, -2.60), (.09, .035, .055), "SU57_Sensor", (0, 0, 18))      # landing sensor window, tip of the left side bay
    return m


def irst_shield(r):
    """Coated back of the search-and-track ball: a half shell just outside it, behind the glass while the sensor works."""
    m = M(); q = r * 1.03; T = np.linspace(-.15, math.pi / 2, 10); P = np.linspace(math.pi * .5, math.pi * 1.5, 17)
    m.grid([[(q * math.cos(t) * math.cos(f), q * math.sin(t), q * math.cos(t) * math.sin(f)) for f in P] for t in T], "SU57_PaintDark")
    return m


GUN_C = (3.80, .045, .905)          # GSh-30-1: axis of the fairing at the right LEVCON root, at the joint of the turning nose


def gun_fairing():
    """(fixed part, turning nose), relative to GUN_C. Closed, the nose hides the muzzle; it turns about its long axis into the hull."""
    m = M(); cap = M(); R = .098
    m.lathe([(-1.15, .004), (-1.0, .030), (-.80, .062), (-.55, .088), (-.30, R), (0, R), (0, .088), (-.10, .088)], "SU57_PaintLight", ax=(1, 0, 0), seg=36)
    m.lathe([(-.10, .088), (-.10, 0)], "SU57_Dark", ax=(1, 0, 0), seg=28)
    m.lathe([(-.10, .024), (.13, .024), (.13, .016), (.02, .015), (.02, 0)], "SU57_Steel", ax=(1, 0, 0), seg=18)
    for k in range(5):                                                  # louvres that let the gas out
        x = -.12 - .055 * k
        for a0 in (28, 122): m.grid([[(x - d - .4 * abs(t - .5) * .02, (R + .0015) * math.sin(math.radians(a0 + 30 * t)), (R + .0015) * math.cos(math.radians(a0 + 30 * t))) for t in np.linspace(0, 1, 6)] for d in (0, .022)], "SU57_Dark")
    rows = [[(x, r * math.sin(a), r * math.cos(a)) for a in np.linspace(0, math.pi, 21)] for x, r in ((.003, R), (.08, .095), (.16, .083), (.23, .063), (.29, .037), (.325, .015), (.335, .001))]
    cap.grid(rows, "SU57_PaintLight"); return m, cap


def wicks(points, length=.08):
    """Static discharge wicks: thin rods trailing aft from the given points."""
    m = M()
    for p in points: m.tube(p, (p[0] - length, p[1] - .004, p[2]), .0022, "SU57_PaintLight", .001, 4)
    return m
