"""Generate the Su-57 base mesh (OBJ + MTL) from geometry.py (three-view based), parts split for DCS animation args.
UVs use one planform atlas: top view -> v in [0, 0.5], bottom view -> v in [0.5, 1], fins in a side-view
island; this matches make_textures.py so the camo/panel lines line up across parts.
Usage: python tools/exterior/make_mesh.py  -> SU57/Shapes/Source/su57_base.obj + .mtl (+ preview png)
"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # tools/
from common import paths
from exterior.geometry import *

OUT = paths.SHAPES_SRC
os.makedirs(OUT, exist_ok=True)

def atlas_uv(p, top):
    x, y, z = p
    u = (X_NOSE - x) / L                     # nose at u=0
    v = 0.25 + z / (4 * Z_HALF * 1.02)       # z in [-Z_HALF, Z_HALF] -> [0.005, 0.495]
    return (u, v if top else v + 0.5)

class Part:
    def __init__(s, name, mat="SU57_Airframe", pivot=None, axis=None, arg=None):
        s.name, s.mat, s.pivot, s.axis, s.arg = name, mat, pivot, axis, arg
        s.v, s.uv, s.f = [], [], []
    def quad_grid(s, P, uvfun, top=True, skip=None):
        """P: (nu, nv, 3) grid, faces between neighbours; uvfun(point, top) where top = upper surface flag.
        skip(centroid) -> True leaves that quad out (cut-outs). Degenerate quads (collapsed points) are dropped."""
        nu, nv = P.shape[:2]; base = len(s.v)
        Tp = np.broadcast_to(top, (nu, nv))
        for i in range(nu):
            for j in range(nv):
                s.v.append(P[i, j]); s.uv.append(uvfun(P[i, j], bool(Tp[i, j])))
        for i in range(nu - 1):
            for j in range(nv - 1):
                q = (P[i, j], P[i + 1, j], P[i + 1, j + 1], P[i, j + 1])
                if skip is not None and skip(sum(q) / 4): continue
                if np.linalg.norm(np.cross(q[2] - q[0], q[3] - q[1])) < 1e-9: continue
                k = base + i * nv + j
                s.f.append((k, k + nv, k + nv + 1, k + 1))
        return base
    def fan(s, ring, centre, uvfun):
        base = len(s.v); s.v.append(centre); s.uv.append(uvfun(centre, True))
        for p in ring: s.v.append(p); s.uv.append(uvfun(p, True))
        n = len(ring)
        for k in range(n):
            s.f.append((base, base + 1 + k, base + 1 + (k + 1) % n))

# ---------------------------------------------------------------- fuselage loft
def stations():
    xs = [np.linspace(10.0, -10.1, 240), np.linspace(10.0, 9.4, 14), np.linspace(4.05, 3.85, 5),
          np.linspace(2.55, 1.45, 12), np.linspace(2.25, 0.45, 16), np.linspace(-5.05, -5.50, 8),
          np.linspace(NACELLE_END + .45, NACELLE_END - .05, 16), [NACELLE_END + 0.005, NACELLE_END - 0.005], np.linspace(-9.7, -10.1, 6),
          [CANOPY["x0"], CANOPY["x1"]]]
    xs = np.unique(np.round(np.concatenate(xs), 4))[::-1]
    keep = [xs[0]]
    for x in xs[1:]:
        if keep[-1] - x > 0.004: keep.append(x)
    return np.array(keep)

def loft_fuselage(n_up=72, n_lo=76):
    p = Part("Fuselage")
    xs = stations(); rows, tops = [], []
    for x in xs:
        R = fuselage_section(x, n_up, n_lo)                       # right half: top centre -> chine -> bottom centre
        Lh = R[::-1].copy(); Lh[:, 0] *= -1                       # left half: bottom centre -> chine -> top centre
        ring = np.vstack([R, Lh[1:]])                             # closed (first == last at top centre)
        rows.append(np.c_[np.full(len(ring), x), ring[:, 1], ring[:, 0]])
        k = len(R); flag = np.zeros(len(ring), bool); flag[:n_up] = True; flag[k - 1 + n_lo - 1:] = True
        tops.append(flag)
    G = np.array(rows); top = np.array(tops)
    o = COCKPIT_OPEN
    def cockpit_hole(c):
        return (o["x1"] < c[0] < o["x0"] and c[1] > o["y"] and abs(c[2]) < min(o["hw"], 0.80 * canopy_half_width(c[0])))
    p.quad_grid(G, atlas_uv, top, skip=cockpit_hole)
    return p

# ---------------------------------------------------------------- canopy, frames, IRST, cockpit well, intakes
def canopy_rows(x0, x1, n=40, e=2.4, lift=0.0, na=33, amax=None):
    """Canopy surface rows; amax(x) limits the arc to a strip above the right sill (for the painted rails)."""
    def pt(x, t):
        yn = max(np.sin(t), 0) ** (2 / e); x = min(x + canopy_lean(x, yn), CANOPY["x0"] - 0.001)
        hw = max(canopy_half_width(x), 0.004) + lift; top = canopy_top(x) + lift; yb = canopy_sill(x) - 0.03
        return (x, yb + (top - yb) * yn, hw * np.sign(np.cos(t)) * abs(np.cos(t)) ** (2 / e))
    return np.array([[pt(x, t) for t in np.linspace(0, amax(x) if amax else np.pi, na)] for x in np.linspace(x0, x1, n)])

CANOPY_SPLIT = 6.03                       # windscreen (fixed) / canopy (opens) seam, inside the windscreen arch
CANOPY_PIVOT = np.array([4.30, 1.02, 0.0])
def canopy_parts():
    ws = Part("Windscreen_Glass", mat="SU57_Glass"); ws.quad_grid(canopy_rows(CANOPY["x0"] - 0.001, CANOPY_SPLIT, 18), lambda p, n: (0, 0))
    cg = Part("Canopy_Glass", mat="SU57_Glass", arg=38, pivot=CANOPY_PIVOT, axis=np.array([0, 0, 1.0]))
    cg.quad_grid(canopy_rows(CANOPY_SPLIT, CANOPY_GLASS_AFT, 24), lambda p, n: (0, 0))
    ca = Part("Canopy_Aft", arg=38, pivot=CANOPY_PIVOT, axis=np.array([0, 0, 1.0]))        # painted rear of the canopy
    ca.quad_grid(canopy_rows(CANOPY_GLASS_AFT, CANOPY["x1"] + 0.001, 16), atlas_uv)
    rails = []
    for nm, xa, xb, extra in (("Windscreen_Rail", CANOPY["x0"] - 0.02, CANOPY_SPLIT, {}),
                              ("Canopy_Rail", CANOPY_SPLIT, CANOPY_GLASS_AFT, dict(arg=38, pivot=CANOPY_PIVOT, axis=np.array([0, 0, 1.0])))):
        r = Part(nm, **extra)
        for sgn in (1, -1):                                       # frame strip along the glass sill
            rise = lambda x: 0.10 + (0.62 * np.clip((5.72 - x) / 0.70, 0, 1) ** 2.2 if nm == "Canopy_Rail" else 0.0)       # climbs behind the pilot
            R = canopy_rows(xa, xb, 28, lift=0.006, na=9, amax=rise)
            G = R.copy(); G[:, :, 2] *= sgn
            r.quad_grid(G if sgn > 0 else G[:, ::-1], atlas_uv)
        rails.append(r)
    wf = Part("Windscreen_Frame")
    wf.quad_grid(canopy_rows(*FRAME_X["windscreen"][::-1], 4, lift=0.012), atlas_uv)
    cf = Part("Canopy_Frame", arg=38, pivot=CANOPY_PIVOT, axis=np.array([0, 0, 1.0]))
    cf.quad_grid(canopy_rows(*FRAME_X["canopy_aft"][::-1], 4, lift=0.012), atlas_uv)
    return [ws, cg, wf, cf, ca, *rails]

def irst():
    """IRST ball ahead of the windscreen, right of the centre line."""
    p = Part("IRST", mat="SU57_Sensor")
    c, r = np.array(IRST["c"]), IRST["r"]
    th = np.linspace(-0.2, np.pi / 2, 10); ph = np.linspace(0, 2 * np.pi, 25)
    G = np.array([[c + r * np.array([np.cos(t) * np.cos(f), np.sin(t), np.cos(t) * np.sin(f)]) for f in ph] for t in th])
    p.quad_grid(G[:, ::-1], lambda pt, n: (0, 0))
    return p

def cockpit_well():
    """Dark open-top box under the cockpit opening so external views don't look through the hull."""
    p = Part("Cockpit_Well", mat="SU57_Nozzle")
    o = COCKPIT_OPEN
    x0, x1, z, y0, y1 = o["x0"] + 0.05, o["x1"] - 0.05, o["hw"] + 0.10, -0.05, 0.40
    c = [(x0, y0, -z), (x0, y0, z), (x1, y0, z), (x1, y0, -z), (x0, y1, -z), (x0, y1, z), (x1, y1, z), (x1, y1, -z)]
    for q in ((0, 1, 2, 3), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
        G = np.array([[c[q[0]], c[q[1]]], [c[q[3]], c[q[2]]]], dtype=float)
        p.quad_grid(G, lambda pt, n: (0.5, 0.5))
    return p

WEDGE_H = 0.13
def duct_rings(n=64, nx=26, x_fwd=0.0):
    """Intake duct sections (nx, n, 3), right side: the opening outline on the lip plane, blending aft into the
    circle of the compressor face. x_fwd > 0 adds a first ring that far ahead of the lip (used as a cutter)."""
    c0 = np.array([1.40, -0.55]); P = c0 + (INTAKE - c0) * 0.99; k = len(P)             # leaves a sharp lip a few mm thick
    d = np.hypot(*(np.roll(P, -1, 0) - P).T); cnt = np.maximum(1, np.floor(d / d.sum() * n)).astype(int)
    while cnt.sum() < n: cnt[np.argmax(d / cnt)] += 1
    while cnt.sum() > n: cnt[np.argmin(np.where(cnt > 1, d / cnt, 9))] -= 1
    A = np.vstack([P[i] + (P[(i + 1) % k] - P[i]) * np.arange(cnt[i])[:, None] / cnt[i] for i in range(k)])      # every corner is a point
    th = np.unwrap(np.arctan2(A[:, 1] - c0[1], A[:, 0] - c0[0]))
    B = np.c_[DUCT["c"][0] + DUCT["r"] * np.cos(th), DUCT["c"][1] + DUCT["r"] * np.sin(th)]
    rows = []
    if x_fwd: rows.append([(intake_lip_x(y, z) + x_fwd, y, z) for z, y in A])
    for t in np.linspace(0, 1, nx) ** 1.5:                       # the walls draw in just behind the lip, inside the hull skin
        k = t * t * (3 - 2 * t); q = min(t / .09, 1); C = c0 + (A - c0) * [1 - .10 * q * q * (3 - 2 * q), 1 - .03 * q]; C = C + (B - C) * k
        wedge = WEDGE_H * np.interp(t, [0, .035, .16, .30, .62], [0, 0, 1, 1, 0]) * np.clip(1 - np.abs(A[:, 1] + .43) / .24, 0, 1) * (A[:, 0] < .99)
        C[:, 0] += wedge                                         # the inner wall kinks into a flat-sided ridge (intake photos)
        rows.append([((1 - t) * (intake_lip_x(ya, za) - 0.002) + t * DUCT["x_end"], y, z) for (z, y), (za, ya) in zip(C, A)])
    return np.array(rows)

def duct(side):
    """Inside of the intake duct with the compressor face at its end."""
    p = Part("Duct_" + ("R" if side > 0 else "L"))
    G = duct_rings(x_fwd=0.03); G = np.concatenate([G, G[:, :1]], 1); G[:, :, 2] *= side
    p.quad_grid(G, atlas_uv)
    end = G[-1, :-1]; p.fan(list(end), end.mean(0), atlas_uv)
    return p

# ---------------------------------------------------------------- lifting surfaces
def panel_surface(part, P, eta, xi0, xi1, side, nu, nv, ycurve=None, caps=(True, True)):
    """Top + bottom skin of panel P over span fraction eta=(a, b) and chord fractions xi0(eta)..xi1(eta)
    (callables), NACA thickness of the full local chord, cosine spacing chordwise. Optional end caps."""
    e = np.linspace(*eta, nu); s01 = 0.5 * (1 - np.cos(np.linspace(0, np.pi, nv)))
    def pt(ee, cc, sgn):
        x, z = P.point(ee, cc); ch = P.chord(ee)
        y = P.y + (z - P.edge("le", 0)[1]) * np.tan(np.radians(P.dih)) + sgn * airfoil_half_thickness(cc, P.t) * ch
        return (x, y, side * z)
    grids = {}
    for sgn in (1, -1):
        G = np.array([[pt(ee, xi0(ee) + c * (xi1(ee) - xi0(ee)), sgn) for c in s01] for ee in e])
        grids[sgn] = G
        part.quad_grid(G if sgn * side > 0 else G[:, ::-1], atlas_uv, sgn > 0)
    for k, want in zip((0, -1), caps):                       # close the span ends (tip, cut lines)
        if want:
            C = np.array([grids[1][k], grids[-1][k]])
            part.quad_grid(C if (k == -1) == (side > 0) else C[:, ::-1], atlas_uv, True)
    return part

def spar_face(part, P, eta, xi, side, fwd):
    """Closes the cut of a panel along chord fraction xi(eta): rounded and facing forward (fwd = 1) or flat aft (-1)."""
    G = []
    for e in np.linspace(*eta, 30):
        c = xi(e); x, z = P.point(e, c); h = airfoil_half_thickness(c, P.t) * P.chord(e); y = P.y + (z - P.edge("le", 0)[1]) * np.tan(np.radians(P.dih))
        G.append([(x + (0.010 * (1 - k * k) if fwd > 0 else 0), y + k * h, side * z) for k in (1, .5, 0, -.5, -1)])
    G = np.array(G); n = np.cross(G[0, 1] - G[0, 0], G[1, 0] - G[0, 0])
    part.quad_grid(G if n[0] * fwd > 0 else G[:, ::-1], atlas_uv, True); return part

def const(v): return lambda e: v
def hinge_axis(P, eta0, eta1, xi_fn, side):
    a = P.point(eta0, xi_fn(eta0)); b = P.point(eta1, xi_fn(eta1))
    A = np.array([a[0], P.y, side * a[1]]); B = np.array([b[0], P.y, side * b[1]])
    return A, (B - A) / np.linalg.norm(B - A)

def wing_parts(side):
    s = "R" if side > 0 else "L"; arg = 12 if side > 0 else 11
    e0, e1 = wing_eta(LEF_HINGE[0, 0]), wing_eta(LEF_HINGE[-1, 0]); w = Part("Wing_" + s)
    panel_surface(w, WING, (0, e0), const(0.0), wing_xi_hinge, side, 6, 30, caps=(False, True))
    panel_surface(w, WING, (e0, e1), wing_xi_lef, wing_xi_hinge, side, 36, 26, caps=(False, False)); spar_face(w, WING, (e0, e1), wing_xi_lef, side, 1)
    panel_surface(w, WING, (e1, 1), const(0.0), wing_xi_hinge, side, 10, 30, caps=(True, True))
    q = 0.012 / (LEF_HINGE[-1, 0] - LEF_HINGE[0, 0]); gap = lambda e: max(wing_xi_lef(e) - 0.0016, 0.004)      # leading-edge flap: droops with the LEVCON (same argument)
    lef = panel_surface(Part("Wing_Slat_" + s, arg=14 if side > 0 else 13), WING, (e0 + q, e1 - q), const(0.0), gap, side, 30, 14, caps=(True, True))
    spar_face(lef, WING, (e0 + q, e1 - q), gap, side, -1); lef.pivot, lef.axis = hinge_axis(WING, e0, e1, wing_xi_lef, side)
    parts = [w, lef]
    for name, z0, z1 in (("Flaperon_", FLAP_HINGE[0, 0], FLAP_SPLIT_Z), ("Flaperon_Out_", FLAP_SPLIT_Z, FLAP_HINGE[-1, 0])):
        e0, e1 = wing_eta(z0 + 0.01), wing_eta(z1 - 0.01)
        p = panel_surface(Part(name + s, arg=arg), WING, (e0, e1), wing_xi_hinge, const(1.0), side, 14, 8, caps=(True, True))
        p.pivot, p.axis = hinge_axis(WING, e0, e1, wing_xi_hinge, side)
        parts.append(p)
    return parts

def simple_panel(name, P, side, nu, nv, pivot_xi=None, arg=None, axis=None):
    p = panel_surface(Part(name, arg=arg), P, (0, 1), const(0.0), const(1.0), side, nu, nv)
    if pivot_xi is not None:
        p.pivot, p.axis = hinge_axis(P, 0.0, 1.0, const(pivot_xi), side)
        if axis is not None: p.axis = np.array(axis, float)
    return p

def fin(side):
    p = Part("Fin_" + ("R" if side > 0 else "L"), arg=18 if side > 0 else 17)
    nu, nv = 22, 28; cant = np.radians(FIN["cant"])
    for sgn in (1, -1):
        G = np.zeros((nu, nv, 3))
        for i, hh in enumerate(np.linspace(-0.08, 1, nu)):            # root sunk into the boom
            hh_ = max(hh, 0.0)
            le = FIN["root_x_le"] + hh_ * (FIN["tip_x_le"] - FIN["root_x_le"]); te = FIN["root_x_te"] + hh_ * (FIN["tip_x_te"] - FIN["root_x_te"])
            for j, cc in enumerate(0.5 * (1 - np.cos(np.linspace(0, np.pi, nv)))):
                x = le - cc * (le - te); h = hh * FIN["height"]; th = sgn * airfoil_half_thickness(cc, FIN["t"]) * (le - te)
                G[i, j] = (x, FIN["y"] + h * np.cos(cant) - th * np.sin(cant) * side, side * (FIN["root_z"] + h * np.sin(cant)) + th * np.cos(cant))
        if sgn * side < 0: G = G[:, ::-1]
        def uvf(pt, n):   # side-view island in the empty top-view area ahead of the wing tips
            h = (pt[1] - FIN["y"]) / np.cos(cant)
            return (0.02 + (FIN["root_x_le"] - pt[0]) * 0.055 + (FIN_INNER_DU if sgn * side < 0 else 0), (0.01 if side > 0 else 0.38) + h * 0.045)
        p.quad_grid(G, uvf)
        rows_ = G if sgn * side > 0 else G[:, ::-1]
        if sgn == 1: top_tip, top_root = rows_[-1], rows_[0]
        else: bot_tip, bot_root = rows_[-1], rows_[0]
    p.quad_grid(np.array([top_tip, bot_tip]), lambda pt, n: (0.03, 0.2))     # tip and root caps (closed shell)
    p.quad_grid(np.array([top_root, bot_root]), lambda pt, n: (0.03, 0.2))
    p.pivot = np.array([FIN["root_x_le"] - 0.42 * (FIN["root_x_le"] - FIN["root_x_te"]), FIN["y"], side * FIN["root_z"]])
    p.axis = np.array([0, np.cos(cant), side * np.sin(cant)])
    return p

def boom(side):
    """Tail boom carrying fin and stabilator, outboard of the nacelle (superellipse sections)."""
    p = Part("Boom_" + ("R" if side > 0 else "L"))
    xs = np.r_[np.linspace(BOOM_X[0], BOOM_X[0] - 0.4, 8), np.linspace(BOOM_X[0] - 0.45, BOOM_X[1], 60)]
    # flat-sided section: ridge under the fin root, outer chine, flat bottom (corners get split into hard edges)
    sec = [(0, 0), (0, .45), (.10, .80), (.42, 1.0), (.55, 1.0), (1.0, .42), (1.0, .30), (.86, 0), (0, 0)]
    T_ = np.concatenate([np.linspace(sec[k], sec[k + 1], 5, endpoint=False) for k in range(8)] + [np.array([[0, 0]])]); rows = []
    for x in xs:
        zi, zo, yt, yb = f(BOOM_INNER, x), f(BOOM_OUTER, x), f(BOOM_TOP, x), f(BOOM_BOT, x)
        rows.append([(x, yb + v * (yt - yb), side * (zi + u * (zo - zi))) for u, v in T_[::-1]])
    G = np.array(rows)
    p.quad_grid(G if side > 0 else G[:, ::-1], atlas_uv, G[:, :, 1] >= np.array([f(BOOM_TOP, x) + f(BOOM_BOT, x) for x in xs])[:, None] / 2)
    return p

def barrel(side):
    """Bare-metal engine section between the painted nacelle and the nozzle: a clean round shell just outside the hull."""
    p = Part("Barrel_" + ("R" if side > 0 else "L")); a = np.linspace(0, 2 * np.pi, 73); rows = []
    for x in np.r_[np.linspace(BARREL_X + 0.02, NACELLE_END, 54)]:
        yt, yb, w = float(f(HUMP_TOP, x)) + 0.008, float(f(NAC_BOT, x)) - 0.006, float(lerp(x, -4.67, -5.63, 0.60, 0.628))
        yc, h = (yt + yb) / 2, (yt - yb) / 2; e = 2 / 2.05
        z = float(f(HUMP_ZC, x)) + w * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** e; y = yc + h * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** e
        skin = section_surfaces(x, np.clip(z, .84, 2.04))[1] - .006; y = np.where(np.sin(a) < 0, np.minimum(y, skin), y)      # underneath it follows the flat belly of the cowl
        rows.append([(x, q, side * r) for q, r in zip(y, z)])
    G = np.array(rows); p.quad_grid(G if side > 0 else G[:, ::-1], atlas_uv); return p

def nozzle_ring(side):
    """Fixed dark collar between the cowl and the swinging nozzle."""
    N = NOZZLE; p = Part("Barrel_Ring_" + ("R" if side > 0 else "L"), mat="SU57_Nozzle"); t = np.linspace(0, 2 * np.pi, 73); x0, x1, r = N["x_ring"], N["x"], N["r_in"]
    prof = [(x0 + .10, r - .03, 0), (x0 + .02, r + .012, .010), (x0 - .09, r + .016, .035), (x0 - .10, r + .004, .040), (x0 - .27, r + .004, .068), (x1 + .02, r - .004, .072), (x1 + .02, r - .05, .076)]
    G = np.array([[(x, N["y"] + q * np.sin(a), side * N["z"] + q * np.cos(a)) for a in t] for x, q, _ in prof]); nv = len(t)
    for i, (_, _, u) in enumerate(prof):
        for j in range(nv): p.v.append(G[i, j]); p.uv.append((u, t[j] / (2 * np.pi)))
    for i in range(len(prof) - 1):
        for j in range(nv - 1): a = i * nv + j; p.f.append((a, a + nv, a + nv + 1, a + 1))
    return p

def nozzle(side):
    """Vectoring nozzle: 16 overlapping outer petals with a serrated exit, inner petals and the jet pipe, closed behind
    the turbine. Pivot at the nozzle root (TVC). u runs along the profile, v around the axis."""
    p = Part("Nozzle_" + ("R" if side > 0 else "L"), mat="SU57_Nozzle", arg=None)
    N = NOZZLE; x0, x1, ri, ro = N["x"], N["x_exit"], N["r_in"], N["r_out"]; NP = 16; k = 10
    t = np.linspace(0, 2 * np.pi, NP * k + 1); ph = (t * NP / (2 * np.pi)) % 1.0          # 0..1 across one petal
    ridge = np.where(ph < 0.16, 1.0, 0.0) + np.where((ph >= 0.16) & (ph < 0.24), (0.24 - ph) / 0.08, 0.0)
    saw = np.abs(ph - 0.5) * 2                                                         # 1 at the gaps, 0 mid petal
    # x, radius, petal relief (m), serration (m), u
    # the outside is one convex curve: nearly parallel at the collar, then drawn in towards a thick, light inner lip (photos)
    c = lambda x: ro + .012 + (ri - .012 - ro) * (1 - ((x0 - x) / (x0 - x1)) ** 1.9)
    prof = [(x0 + 0.16, ri - .075, 0, 0, 0.076), (x0 + .05, ri - .022, 0, 0, 0.082), (x0 - .06, c(x0 - .06), 0, 0, 0.09), (x0 - 0.24, c(x0 - .24), .004, 0, 0.17), (x0 - 0.26, c(x0 - .26) + .006, .007, 0, 0.18),
            (x0 - 0.44, c(x0 - .44) + .006, .009, 0, 0.27), (x0 - 0.46, c(x0 - .46), .009, 0, 0.28), (x0 - .64, c(x0 - .64), .010, 0, 0.35),
            (x0 - .82, c(x0 - .82), .010, 0, 0.42), (x0 - 1.0, c(x0 - 1.0), .010, 0, 0.48), (x1 + 0.12, c(x1 + .12), .010, .0, 0.54), (x1, ro + .008, .004, 0, 0.60),
            (x1 - .004, ro - 0.040, .0, 0, 0.625), (x1 + 0.16, ro - 0.062, -.006, 0, 0.68), (x1 + 0.42, ro - 0.075, -.008, 0, 0.78),
            (x1 + 0.62, ro - 0.035, -.004, 0, 0.86), (x1 + 1.05, ro + 0.02, 0, 0, 0.92), (x1 + 1.70, ro + 0.02, 0, 0, 0.945),
            (x1 + 1.71, 0.0, 0, 0, 1.0)]                                                  # turbine and flame holders: details.py
    G = np.array([[(x + ser * saw[i], N["y"] + (r + rel * (ridge[i] - 0.3)) * np.sin(a),
                    side * N["z"] + (r + rel * (ridge[i] - 0.3)) * np.cos(a)) for i, a in enumerate(t)] for x, r, rel, ser, _ in prof])
    U = np.array([[(u, a / (2 * np.pi)) for a in t] for *_, u in prof])
    nu, nv = G.shape[:2]
    for i in range(nu):
        for j in range(nv): p.v.append(G[i, j]); p.uv.append(tuple(U[i, j]))
    for i in range(nu - 1):
        for j in range(nv - 1):
            a = i * nv + j
            if i == nu - 2: p.f.append((a, a + nv, a + 1))
            else: p.f.append((a, a + nv, a + nv + 1, a + 1))
    p.pivot = np.array([x0, N["y"], side * N["z"]])
    return [p]

def main():
    parts = [loft_fuselage(), *canopy_parts(), irst(), cockpit_well()]
    for side, s in ((1, "R"), (-1, "L")):
        parts += wing_parts(side)
        parts += [duct(side), barrel(side), nozzle_ring(side),
            simple_panel("LEVCON_" + s, LEVCON, side, 12, 18, pivot_xi=1.0, arg=14 if side > 0 else 13),
            simple_panel("Stab_" + s, STAB, side, 18, 26, pivot_xi=STAB_PIVOT_XI, arg=16 if side > 0 else 15, axis=(0, 0, 1)),
            fin(side), boom(side), *nozzle(side)]

    # ---- write OBJ/MTL ----
    with open(f"{OUT}/su57_base.mtl", "w") as m:
        for mat, tex in (("SU57_Airframe", "su57_airframe"), ("SU57_Nozzle", "su57_nozzle")):
            m.write(f"newmtl {mat}\nKd 1 1 1\nmap_Kd ../../Liveries/Su-57/default/{tex}_diff.dds\n"
                    f"norm ../../Liveries/Su-57/default/{tex}_nrm.dds\n\n")
        m.write("newmtl SU57_Sensor\nKd 0.2 0.2 0.2\nnewmtl SU57_Glass\nKd 0.35 0.30 0.20\nd 0.35\n")
    with open(f"{OUT}/su57_base.obj", "w") as o:
        o.write("# Su-57 base mesh, DCS frame (x fwd, y up, z right), metres. Generated by tools/exterior/make_mesh.py\n"
                "# Shape traced from 'Sukhoi T-50 3-view.svg' (XaHyMaH, Wikimedia Commons, CC BY-SA 3.0)\nmtllib su57_base.mtl\n")
        vo = to = 0; tris = 0
        for p in parts:
            o.write(f"o {p.name}\n")
            if p.arg is not None: o.write(f"# arg {p.arg}\n")
            if p.pivot is not None: o.write(f"# pivot {p.pivot[0]:.3f} {p.pivot[1]:.3f} {p.pivot[2]:.3f}" + (f" axis {p.axis[0]:.3f} {p.axis[1]:.3f} {p.axis[2]:.3f}" if p.axis is not None else "") + "\n")
            o.write(f"usemtl {p.mat}\n")
            for v in p.v: o.write(f"v {v[0]:.4f} {v[1]:.4f} {v[2]:.4f}\n")
            for t in p.uv: o.write(f"vt {t[0]:.5f} {1 - t[1]:.5f}\n")
            for fc in p.f:
                o.write("f " + " ".join(f"{vo + k + 1}/{to + k + 1}" for k in fc) + "\n"); tris += len(fc) - 2
            vo += len(p.v); to += len(p.uv)
    print(f"{len(parts)} parts, {vo} vertices, ~{tris} triangles -> {OUT}/su57_base.obj")


if __name__ == "__main__":
    main()
