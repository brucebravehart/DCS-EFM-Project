"""Shapes and texture layout of the Su-57's own weapons (numpy only; used by make_missile_textures.py and build_missiles.py).

Own designs after public photographs and drawings, no stock geometry. Axes as in DCS: x forward, y up, z right. The body
axis runs `drop` below the model origin, so the origin is the suspension point on top of the body, halfway along it.
Texture: 4096 x 1024. The body fills the upper BODY_V of the sheet: u from tail to nose, v around (0 bottom, .25 right,
.5 top, .75 left). The fins lie below it, one rectangle per kind (all four fins and both faces share it).
"""
import math

import numpy as np

W, H, BODY_V = 4096, 1024, 0.62          # the body uses v = 1 - BODY_V .. 1
SEG = 48


def ogive(x0, x1, r, n=16, tip=0.0, p=0.62):
    """Nose profile from the full radius at x0 to the tip at x1."""
    t = np.linspace(0, 1, n) ** 0.8
    return [(x0 + (x1 - x0) * a, max(tip, r * (1 - a ** 1.75) ** p if a < 1 else tip)) for a in t]


def fin(name, x_le, root, tip_chord, r0, r1, sweep, thick, **k):
    """Fin: root leading edge at x_le, chord root -> tip_chord, from radius r0 to r1, tip leading edge swept back by sweep."""
    return dict(name=name, x=x_le, root=root, tip=tip_chord, r0=r0, r1=r1, sweep=sweep, t=thick, ang=k.get("ang", (45, 135, 225, 315)), shaft=k.get("shaft", 0), fold=k.get("fold", 0), **{a: b for a, b in k.items() if a not in ("ang", "shaft", "fold")})


# prof: (x, radius) tail -> nose. Tunnels: (x0, x1, angle, width, height). rings: section joints. zones: (x0, x1, colour key)
DESIGNS = {
    "r77m": dict(
        L=3.71, r=.100, drop=.115, title="Р-77М",
        prof=[(-1.855, .078), (-1.835, .086), (-1.80, .0965), (-1.74, .100)] + ogive(1.27, 1.855, .100, 20, .006),
        nozzle=.060, rings=(-1.74, -1.30, -.98, .30, .55, .78, 1.02, 1.27),
        zones=[(1.27, 1.80, "radome"), (1.80, 2, "tip")], bands=[(.36, .39, "black"), (-.90, -.875, "black")],
        fins=[fin("strake", .10, 1.02, .70, .096, .190, .30, .010), fin("tail", -1.34, .36, .19, .112, .330, .15, .018, shaft=.024)],
        tunnels=[(-1.28, .74, 270, .046, .014)], lugs=(.36, -.42), windows=[(.86, .94)]),
    "r74m2": dict(
        L=2.90, r=.085, drop=.105, title="Р-74М2",
        prof=[(-1.45, .066), (-1.435, .076), (-1.40, .083), (-1.36, .085), (1.04, .085), (1.12, .0835), (1.24, .076), (1.335, .066), (1.345, .062)] + [(1.345 + .062 * math.sin(a) * 1.55, .062 * math.cos(a)) for a in np.linspace(.12, 1.56, 10)],
        nozzle=.050, rings=(-1.36, -.86, .02, .34, .66, 1.04, 1.24),
        zones=[(1.345, 2, "glass"), (1.325, 1.345, "steel")], bands=[(.36, .385, "black"), (-.02, .0, "black")],
        fins=[fin("vane", 1.215, .055, .03, .074, .128, .025, .005), fin("destab", 1.03, .135, .055, .083, .165, .085, .007),
              fin("canard", .86, .175, .075, .094, .235, .105, .011, shaft=.016), fin("wing", -.88, .46, .21, .083, .255, .25, .010, aileron=.07)],
        tunnels=[(-.84, .64, 0, .034, .011), (-.84, .64, 180, .034, .011)], lugs=(.28, -.46), windows=[(.50, .56)], paddles=True),
    "r37m": dict(
        L=4.20, r=.190, drop=.205, title="Р-37М",
        prof=[(-2.10, .150), (-2.08, .163), (-2.02, .178), (-1.90, .190)] + ogive(1.10, 2.10, .190, 24, .010, .70),
        nozzle=.112, rings=(-1.90, -1.42, -1.14, .06, .36, .66, 1.10),
        zones=[(1.10, 2.04, "radome"), (2.04, 3, "tip")], bands=[(.10, .14, "black"), (.60, .63, "black"), (-1.10, -1.07, "black")],
        fins=[fin("strake", .28, 1.30, .80, .186, .345, .42, .016), fin("tail", -1.45, .50, .24, .205, .500, .22, .026, shaft=.036, fold=.33)],
        tunnels=[(-1.38, .62, 270, .085, .026), (-1.38, -.2, 0, .050, .014)], lugs=(.42, -.60), windows=[(.76, .88)]),
    "kh58ushk": dict(
        L=4.19, r=.190, drop=.205, title="Х-58УШК",
        prof=[(-2.095, .140), (-2.075, .152), (-2.00, .170), (-1.84, .186), (-1.72, .190)] + ogive(1.32, 2.095, .190, 22, .022, .66),
        nozzle=.100, rings=(-1.72, -1.36, -1.02, .30, .62, .98, 1.32),
        zones=[(1.32, 2.02, "radome_dark"), (2.02, 3, "tip")], bands=[(.34, .38, "black"), (-1.00, -.97, "black"), (.92, .95, "yellow")],
        fins=[fin("wing", .46, 1.18, .34, .186, .585, .78, .024, fold=.375), fin("tail", -1.42, .46, .21, .200, .455, .22, .024, shaft=.034, fold=.32)],
        tunnels=[(-1.00, .92, 270, .110, .040), (-1.00, .28, 180, .046, .014)], lugs=(.38, -.62), windows=[]),
    "fab500": dict(
        L=2.43, r=.200, drop=.215, title="ФАБ-500 М-62",
        prof=[(-1.215, .060), (-1.21, .072), (-.95, .118), (-.65, .162), (-.38, .190), (-.18, .200), (.48, .200)] + [(.48 + .60 * t, .200 * (1 - t ** 2.1) ** .60 if t < .94 else .068) for t in np.linspace(.06, .97, 14)] + [(1.085, .062), (1.09, .036), (1.17, .033), (1.20, .026), (1.215, .012)],
        nozzle=0, rings=(-.18, .48), zones=[(1.086, 2, "brass")], bands=[],
        fins=[fin("tail", -.62, .56, .42, .110, .272, .14, .008)], tunnels=[], lugs=(.125, -.125), windows=[], nose_ring=(.86, .152)),
}



def folded(d):
    """The missile as it hangs in a bay: the outer fin halves lie flat against the inner ones."""
    fins = []
    for f in d["fins"]:
        k = (f["fold"] - f["r0"]) / (f["r1"] - f["r0"])
        fins.append({**f, "r1": f["fold"], "tip": f["root"] + (f["tip"] - f["root"]) * k, "sweep": f["sweep"] * k, "t": f["t"] * 1.9, "fold": 0})
    return {**d, "fins": fins}


DESIGNS["kh58ushk_f"] = {**folded(DESIGNS["kh58ushk"]), "tex": "kh58ushk"}        # same texture sheet as the open one


def fin_rects(d):
    """Texture rectangle (u0, v0, u1, v1) per kind of fin, side by side under the body."""
    n = len(d["fins"]); w = 0.90 / n
    return {f["name"]: (.005 + i * w, .02, .005 + (i + 1) * w - .01, 1 - BODY_V - .02) for i, f in enumerate(d["fins"])}


MISC = (.915, .02, .995, .345)           # plain metal corner: nozzle, lugs, shafts, base


class Mesh:
    def __init__(s): s.v, s.f, s.uv, s.flat, s.hard = [], [], [], [], False      # hard: every bevel keeps its edge

    def quad(s, P, uv):
        b = len(s.v); s.v += [tuple(map(float, p)) for p in P]; s.f.append(tuple(range(b, b + len(P)))); s.uv += [tuple(map(float, q)) for q in uv]; s.flat.append(s.hard)

    def grid(s, G, U, close=False):
        G, U = np.asarray(G, float), np.asarray(U, float)
        for i in range(G.shape[0] - 1):
            for j in range(G.shape[1] - 1):
                s.quad((G[i, j], G[i, j + 1], G[i + 1, j + 1], G[i + 1, j]), (U[i, j], U[i, j + 1], U[i + 1, j + 1], U[i + 1, j]))


def misc_uv(a, b): return MISC[0] + (MISC[2] - MISC[0]) * (a % 1.0001), MISC[1] + (MISC[3] - MISC[1]) * (b % 1.0001)


def build(key, seg=SEG):
    """Mesh of one weapon, y already lowered by `drop`."""
    d = DESIGNS[key]; m = Mesh(); L, R = d["L"], d["r"]; pt = lambda x, r, a: (x, r * math.sin(a), r * math.cos(a))
    bu = lambda x, a: ((x + L / 2) / L, 1 - BODY_V + BODY_V * a)
    # ---- body: extra stations keep the shading of the long cylinder even
    prof = []
    for (x0, r0), (x1, r1) in zip(d["prof"], d["prof"][1:]):
        n = max(1, int((x1 - x0) / .30)); prof += [(x0 + (x1 - x0) * k / n, r0 + (r1 - r0) * k / n) for k in range(n)]
    prof.append(d["prof"][-1]); fr = np.linspace(0, 1, seg + 1); ang = (fr * 360 - 90) * math.pi / 180
    m.grid([[pt(x, r, a) for a in ang] for x, r in prof], [[bu(x, f) for f in fr] for x, r in prof])
    xn, rn = prof[-1]; m_ = [(xn + rn * .5, 0, 0)]
    for a, b in zip(ang[:-1], ang[1:]): m.quad((pt(xn, rn, a), pt(xn, rn, b), m_[0]), (bu(xn, .3), bu(xn, .31), bu(xn, .305)))
    # ---- base and nozzle
    xb, rb = prof[0]
    if d["nozzle"]:
        q = d["nozzle"]; rows = [(xb, rb), (xb - .004, rb - .006), (xb - .004, q * 1.10), (xb - .012, q * 1.06), (xb - .012, q), (xb + .06, q * .70), (xb + .13, q * .42), (xb + .22, q * .38)]
    else: rows = [(xb, rb), (xb - .01, rb * .7)]
    m.grid([[pt(x, r, a) for a in ang] for x, r in rows], [[misc_uv(f * .98, .05 + .9 * i / len(rows)) for f in fr] for i, (x, r) in enumerate(rows)])
    xe, re = rows[-1]
    for a, b in zip(ang[:-1], ang[1:]): m.quad((pt(xe, re, a), pt(xe, re, b), (xe, 0, 0)), (misc_uv(.1, .96), misc_uv(.12, .96), misc_uv(.11, .98)))
    if d.get("paddles"):                                              # gas vanes in the nozzle and their actuator bumps
        for g in (0, 90, 180, 270): box(m, (xb - .015, 0, 0), (.050, .006, .030), math.radians(g), .036)
    # ---- fins
    rect = fin_rects(d)
    for f in d["fins"]:
        u0, v0, u1, v1 = rect[f["name"]]
        for g in f["ang"]: add_fin(m, f, math.radians(g), (u0, v0, u1, v1), R)
    # ---- cable tunnels, lugs, nose ring
    for x0, x1, g, w, h in d["tunnels"]: tunnel(m, x0, x1, math.radians(g), w, h, R, bu, g)
    for x in d["lugs"]:
        box(m, (x, 0, 0), (.085, .012, .034), math.pi / 2, R + .004)
        for s in (-1, 1): box(m, (x + s * .022, 0, 0), (.012, .020, .016), math.pi / 2, R + .013)
    if "nose_ring" in d:                                              # ballistic ring welded round the nose of the M-62
        x, r = d["nose_ring"]; rr = [(x - .014, r - .004), (x - .012, r + .026), (x + .012, r + .026), (x + .016, r - .010)]
        m.grid([[pt(a, b, q) for q in ang] for a, b in rr], [[bu(x + .002 * i, f) for f in fr] for i in range(4)])
    m.v = [(x, y - d["drop"], z) for x, y, z in m.v]; return m


def frame(a):
    """Radial and tangential unit vectors at angle a (0 = right, 90 = top)."""
    return np.array([0, math.sin(a), math.cos(a)]), np.array([0, math.cos(a), -math.sin(a)])


def box(m, c, size, a, r, uv=None):
    """Bevelled block of size (along x, radial, tangential) standing at radius r in the direction a."""
    er, et = frame(a); ex = np.array([1., 0, 0]); c = np.array(c, float) + er * r; l, h, w = size; b = min(l, h, w) * .22
    ring = lambda hx, hw, y: [c + ex * p + et * q + er * y for p, q in ((-hx, -hw), (hx, -hw), (hx, hw), (-hx, hw), (-hx, -hw))]
    rows = [ring(l / 2, w / 2, -h / 2), ring(l / 2, w / 2, h / 2 - b), ring(l / 2 - b, w / 2 - b, h / 2)]
    m.grid(rows, [[misc_uv(.05 + .2 * j, .05 + .12 * i) for j in range(5)] for i in range(3)]); q = rows[-1][:4]; m.quad(q, [misc_uv(.1, .1), misc_uv(.4, .1), misc_uv(.4, .3), misc_uv(.1, .3)])


def tunnel(m, x0, x1, a, w, h, R, bu, deg):
    """Raised cable tunnel along the body with sloped ends."""
    er, et = frame(a); fa = ((deg + 90) % 360) / 360
    sec = [(-.5, 0), (-.46, .6), (-.30, 1), (.30, 1), (.46, .6), (.5, 0)]; xs = [x0, x0 + h * 2.4, x1 - h * 2.4, x1]; rows, uv = [], []
    n = max(2, int((x1 - x0) / .3)); xs = [x0] + list(np.linspace(xs[1], xs[2], n)) + [x1]
    for x in xs:
        k = 0 if x in (x0, x1) else 1; rows.append([np.array([x, 0, 0]) + et * q * w + er * (math.sqrt(R * R - (q * w) ** 2) - .003 + p * h * k) for q, p in sec])
        uv.append([bu(x, min(max(fa + .035 - q * w / (2 * math.pi * R), .001), .999)) for q, p in sec])
    m.grid(rows, uv)


def add_fin(m, f, a, rect, R):
    """Fin with a hexagonal section (sharp bevelled edges), rounded tip and, for the moving ones, a gap and a shaft."""
    er, et = frame(a); u0, v0, u1, v1 = rect; S = [(0, 0), (.10, 1), (.72, 1), (1, .10)]
    ks = [0, .5, .94, 1]
    if f["fold"]: q = (f["fold"] - f["r0"]) / (f["r1"] - f["r0"]); ks = [0, q * .5, q - .012, q + .012, (q + 1) / 2, .96, 1]
    for sg in (1, -1):
        rows, uv = [], []
        for k in ks:
            r = f["r0"] + (f["r1"] - f["r0"]) * k; le = f["x"] - f["sweep"] * k; ch = f["root"] + (f["tip"] - f["root"]) * k; th = f["t"] / 2 * (1 - .45 * k) * (.25 if k == 1 else 1)
            rows.append([np.array([le - ch * c, 0, 0]) + er * r + et * sg * th * t for c, t in S]); uv.append([(u1 - (f["x"] - le + ch * c) / f["root"] / max(1, (f["sweep"] + f["tip"]) / f["root"]) * (u1 - u0), v0 + (v1 - v0) * k) for c, t in S])
        m.hard = True; m.grid(rows, uv)
        for i in (0, -1): b = [np.array([(rows[i][0] + rows[i][-1])[0] / 2, 0, 0]) + er * (f["r0"] if i == 0 else f["r1"])] * 4; m.grid([rows[i], b], [uv[i], uv[i]])
    m.hard = False
    if f["shaft"]:
        c = f["x"] - f["root"] * .55; n = 14; q = np.linspace(0, 2 * math.pi, n + 1); rr = f["shaft"]
        ring = lambda r, k: [np.array([c, 0, 0]) + er * r + (np.array([1., 0, 0]) * math.cos(t) + et * math.sin(t)) * rr * k for t in q]
        m.grid([ring(R - .004, 1.5), ring(R + .004, 1.4), ring(R + .005, 1), ring(f["r0"] + .012, 1)], [[misc_uv(.05 + .9 * j / n, .3 + .1 * i) for j in range(n + 1)] for i in range(4)])
    if f["fold"]:                                                     # hinge knuckles on the fold line
        k = (f["fold"] - f["r0"]) / (f["r1"] - f["r0"]); le = f["x"] - f["sweep"] * k; ch = f["root"] + (f["tip"] - f["root"]) * k
        for t in np.linspace(.22, .78, 4):
            box(m, (le - ch * t, 0, 0), (ch * .09, .016, f["t"] * 1.25), a, f["fold"])
