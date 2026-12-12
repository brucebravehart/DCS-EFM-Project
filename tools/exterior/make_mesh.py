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
    xs = [np.linspace(10.0, -10.1, 200), np.linspace(10.0, 9.4, 14), np.linspace(4.05, 3.85, 5),
          np.linspace(2.55, 1.45, 12), np.linspace(2.25, 0.45, 16), np.linspace(-5.40, -5.90, 8),
          np.linspace(-7.60, -7.80, 9), [NACELLE_END + 0.005, NACELLE_END - 0.005], np.linspace(-9.7, -10.1, 6),
          [CANOPY["x0"], CANOPY["x1"]]]
    xs = np.unique(np.round(np.concatenate(xs), 4))[::-1]
    keep = [xs[0]]
    for x in xs[1:]:
        if keep[-1] - x > 0.004: keep.append(x)
    return np.array(keep)

def loft_fuselage(n_up=56, n_lo=52):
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
        return (o["x1"] < c[0] < o["x0"] and c[1] > o["y"] and abs(c[2]) < min(o["hw"], 0.92 * canopy_half_width(c[0])))
    p.quad_grid(G, atlas_uv, top, skip=cockpit_hole)
    return p

# ---------------------------------------------------------------- canopy, frames, IRST, cockpit well, intakes
def canopy_rows(x0, x1, n=40, e=2.4, lift=0.0, na=33):
    rows = []
    for x in np.linspace(x0, x1, n):
        hw = max(canopy_half_width(x), 0.004) + lift; top = canopy_top(x) + lift; yb = canopy_sill(x) - 0.03
        a = np.linspace(0, np.pi, na)
        rows.append([(x, yb + (top - yb) * np.sin(t) ** (2 / e), hw * np.sign(np.cos(t)) * abs(np.cos(t)) ** (2 / e)) for t in a])
    return np.array(rows)

CANOPY_SPLIT = 6.03                       # windscreen (fixed) / canopy (opens) seam, inside the windscreen arch
CANOPY_PIVOT = np.array([4.30, 1.02, 0.0])
def canopy_parts():
    ws = Part("Windscreen_Glass", mat="SU57_Glass"); ws.quad_grid(canopy_rows(CANOPY["x0"] - 0.001, CANOPY_SPLIT, 18), lambda p, n: (0, 0))
    cg = Part("Canopy_Glass", mat="SU57_Glass", arg=38, pivot=CANOPY_PIVOT, axis=np.array([0, 0, 1.0]))
    cg.quad_grid(canopy_rows(CANOPY_SPLIT, CANOPY["x1"] + 0.001, 30), lambda p, n: (0, 0))
    wf = Part("Windscreen_Frame")
    wf.quad_grid(canopy_rows(*FRAME_X["windscreen"][::-1], 4, lift=0.012), atlas_uv)
    cf = Part("Canopy_Frame", arg=38, pivot=CANOPY_PIVOT, axis=np.array([0, 0, 1.0]))
    cf.quad_grid(canopy_rows(*FRAME_X["canopy_aft"][::-1], 4, lift=0.012), atlas_uv)
    return [ws, cg, wf, cf]

def irst():
    """IRST ball ahead of the windscreen, right of the centre line."""
    p = Part("IRST", mat="SU57_Glass")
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

def intake(side):
    """Dark intake face on the raked lip plane, shaped like the opening in the front view."""
    p = Part("Intake_" + ("R" if side > 0 else "L"), mat="SU57_Nozzle")
    ring = [np.array([intake_lip_x(y) + 0.012, y, side * z]) for z, y in INTAKE]
    c = sum(ring) / len(ring)
    p.fan(ring if side > 0 else ring[::-1], c, lambda pt, n: (0.5, 0.5))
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

def const(v): return lambda e: v
def hinge_axis(P, eta0, eta1, xi_fn, side):
    a = P.point(eta0, xi_fn(eta0)); b = P.point(eta1, xi_fn(eta1))
    A = np.array([a[0], P.y, side * a[1]]); B = np.array([b[0], P.y, side * b[1]])
    return A, (B - A) / np.linalg.norm(B - A)

def wing_parts(side):
    s = "R" if side > 0 else "L"; arg = 12 if side > 0 else 11
    parts = [panel_surface(Part("Wing_" + s), WING, (0, 1), const(0.0), wing_xi_hinge, side, 46, 30)]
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
    a = np.linspace(0, 2 * np.pi, 41); e = 3.6; rows = []
    for x in xs:
        zi, zo, yt, yb = f(BOOM_INNER, x), f(BOOM_OUTER, x), f(BOOM_TOP, x), f(BOOM_BOT, x)
        zc, hw, yc, hh = (zi + zo) / 2, max((zo - zi) / 2, 1e-4), (yt + yb) / 2, max((yt - yb) / 2, 1e-4)
        rows.append([(x, yc + hh * np.sign(np.sin(t)) * abs(np.sin(t)) ** (2 / e), side * (zc + hw * np.sign(np.cos(t)) * abs(np.cos(t)) ** (2 / e))) for t in a])
    G = np.array(rows)
    p.quad_grid(G if side > 0 else G[:, ::-1], atlas_uv, G[:, :, 1] >= np.array([f(BOOM_TOP, x) + f(BOOM_BOT, x) for x in xs])[:, None] / 2)
    return p

def nozzle(side):
    """Converging outer petals, exit lip, inner wall and a dark turbine face; pivot at the nozzle root (TVC)."""
    p = Part("Nozzle_" + ("R" if side > 0 else "L"), mat="SU57_Nozzle", arg=None)
    N = NOZZLE; x0, x1, ri, ro = N["x"], N["x_exit"], N["r_in"], N["r_out"]
    prof = [(x0 + 0.12, ri * 0.97), (x0 - 0.05, ri), (x0 - 0.30, ri * 0.97), (x0 - 0.65, (ri + ro) / 2 + 0.02),
            (x1, ro), (x1 - 0.01, ro - 0.025), (x1 + 0.05, ro - 0.05), (x1 + 0.45, ro - 0.06), (x0 - 0.25, ro - 0.10), (x0 - 0.25, 0.0)]
    t = np.linspace(0, 2 * np.pi, 49)
    G = np.array([[(x, N["y"] + r * np.sin(a), side * N["z"] + r * np.cos(a)) for a in t] for x, r in prof])
    if side < 0: G = G[:, ::-1]
    p.quad_grid(G, lambda pt, n: ((pt[0] - x1) / (x0 - x1 + 0.2), np.arctan2(pt[1] - N["y"], pt[2] - side * N["z"]) / (2 * np.pi) + 0.5))
    p.pivot = np.array([x0, N["y"], side * N["z"]])
    return p

parts = [loft_fuselage(), *canopy_parts(), irst(), cockpit_well()]
for side, s in ((1, "R"), (-1, "L")):
    parts += wing_parts(side)
    parts += [
        simple_panel("LEVCON_" + s, LEVCON, side, 12, 18, pivot_xi=1.0, arg=14 if side > 0 else 13),
        simple_panel("Stab_" + s, STAB, side, 18, 26, pivot_xi=STAB_PIVOT_XI, arg=16 if side > 0 else 15, axis=(0, 0, 1)),
        fin(side), boom(side), nozzle(side), intake(side)]

# ---- write OBJ/MTL ----
with open(f"{OUT}/su57_base.mtl", "w") as m:
    for mat, tex in (("SU57_Airframe", "su57_airframe"), ("SU57_Nozzle", "su57_nozzle")):
        m.write(f"newmtl {mat}\nKd 1 1 1\nmap_Kd ../../Liveries/Su-57/default/{tex}_diff.dds\n"
                f"norm ../../Liveries/Su-57/default/{tex}_nrm.dds\n\n")
    m.write("newmtl SU57_Glass\nKd 0.35 0.30 0.20\nd 0.35\n")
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
