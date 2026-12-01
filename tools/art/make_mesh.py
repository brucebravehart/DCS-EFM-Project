"""Generate a dimensionally correct Su-57 base mesh (OBJ + MTL) with parts split for DCS animation args.
UVs use one planform atlas: top view -> v in [0, 0.5], bottom view -> v in [0.5, 1], fins in a side-view
island; this matches make_textures.py so the camo/panel lines line up across parts.
Usage: python3 make_mesh.py  -> ../../SU57/Shapes/Source/su57_base.obj (+ preview png)
"""
import os, numpy as np
from geometry import *

OUT = "../../SU57/Shapes/Source"
os.makedirs(OUT, exist_ok=True)

def atlas_uv(p, top):
    x, y, z = p
    u = (X_NOSE - x) / L                     # nose at u=0
    v = 0.25 + z / (4 * Z_HALF * 1.02)       # z in [-7.05, 7.05] -> [0.005, 0.495]
    return (u, v if top else v + 0.5)

class Part:
    def __init__(s, name, mat="SU57_Airframe", pivot=None, axis=None, arg=None):
        s.name, s.mat, s.pivot, s.axis, s.arg = name, mat, pivot, axis, arg
        s.v, s.uv, s.f = [], [], []
    def quad_grid(s, P, uvfun, top=True):
        """P: (nu, nv, 3) grid, faces between neighbours; uvfun(point, top) where top = upper surface flag."""
        nu, nv = P.shape[:2]; base = len(s.v)
        T = np.broadcast_to(top, (nu, nv))
        for i in range(nu):
            for j in range(nv):
                s.v.append(P[i, j]); s.uv.append(uvfun(P[i, j], bool(T[i, j])))
        for i in range(nu - 1):
            for j in range(nv - 1):
                k = base + i * nv + j
                s.f.append((k, k + nv, k + nv + 1, k + 1))
        return base

def loft_fuselage(nsec=112):
    """Body + nacelles lofted through ~150 stations (denser at the nose, intakes and tail)."""
    p = Part("Fuselage")
    u = np.linspace(0, 1, 150)
    xs = X_NOSE - (X_NOSE - FUSE[-1, 0]) * u
    xs = np.unique(np.concatenate([xs, np.linspace(10.0, 8.6, 18), np.linspace(INTAKE_X + 0.05, INTAKE_X - 0.6, 10)]))[::-1]
    rows = []
    for x in xs:
        z, y = fuselage_section(x, nsec)
        rows.append(np.stack([np.full_like(z, x), y, z], 1))
    G = np.array(rows); G = np.concatenate([G, G[:, :1]], 1)           # close the ring
    yc = np.array([table_at(FUSE, x)[3] for x in xs])
    top = G[:, :, 1] >= yc[:, None]
    p.quad_grid(G, atlas_uv, top)
    # flat aft closing plate between nozzles (no open tube at the tail)
    last = G[-1, :-1]; c = last.mean(0); base = len(p.v)
    p.v.append(c); p.uv.append(atlas_uv(c, False))
    for k in range(len(last)):
        p.v.append(last[k]); p.uv.append(atlas_uv(last[k], last[k][1] >= yc[-1]))
    for k in range(len(last)):
        p.f.append((base, base + 1 + (k + 1) % len(last), base + 1 + k))
    return p

def intake(side):
    """Dark intake face at the nacelle mouth (the hull is closed behind it)."""
    p = Part("Intake_" + ("R" if side > 0 else "L"), mat="SU57_Nozzle")
    ny, nz, na, nb, ne = table_at(NACELLE, INTAKE_X)
    k = 0.5 * 0.97                                   # nacelle lip scale at the intake face (see fuselage_section)
    xf = INTAKE_X + 0.004
    t = np.linspace(0, 2 * np.pi, 49)
    ring = [(xf, ny + k * nb * np.sign(np.sin(a)) * abs(np.sin(a)) ** (2 / ne),
             side * nz + k * na * np.sign(np.cos(a)) * abs(np.cos(a)) ** (2 / ne)) for a in t]
    G = np.array([ring, [(xf, ny, side * nz)] * len(ring)])
    if side < 0: G = G[:, ::-1]
    p.quad_grid(G, lambda pt, n: (0.5, 0.5))
    return p

def irst():
    """IRST ball ahead of the windscreen, slightly right of the centre line."""
    p = Part("IRST", mat="SU57_Glass")
    r, c = 0.16, np.array([7.75, 0.50, 0.12])
    th = np.linspace(0, np.pi / 2, 9); ph = np.linspace(0, 2 * np.pi, 25)
    G = np.array([[c + r * np.array([np.cos(t) * np.cos(f), np.sin(t), np.cos(t) * np.sin(f)]) for f in ph] for t in th])
    p.quad_grid(G[:, ::-1], lambda pt, n: (0, 0))
    return p

def lifting_panel(name, P, eta=(0, 1), xi=(0, 1), side=1, nu=24, nv=28, pivot_xi=None, arg=None):
    """Panel with a NACA thickness distribution (rounded leading edge) over a planform; side=+1 right,
    -1 left. Cosine chordwise spacing clusters points at the leading edge. Returns top+bottom surfaces."""
    part = Part(name, arg=arg)
    e = np.linspace(*eta, nu)
    c = xi[0] + (xi[1] - xi[0]) * 0.5 * (1 - np.cos(np.linspace(0, np.pi, nv)))
    for sgn in (1, -1):
        G = np.zeros((nu, nv, 3))
        for i, ee in enumerate(e):
            z = P["root_z"] + ee * (P["tip_z"] - P["root_z"])
            le = P["root_le"] + ee * (P["tip_le"] - P["root_le"]); te = P["root_te"] + ee * (P["tip_te"] - P["root_te"])
            ch = le - te
            for j, cc in enumerate(c):
                th = sgn * airfoil_half_thickness(cc, P["t"]) * ch
                y = P["y"] + (z - P["root_z"]) * np.tan(np.radians(P["dih"])) + th
                G[i, j] = (le - cc * ch, y, side * z)
        if sgn * side < 0: G = G[:, ::-1]                                # keep outward winding
        part.quad_grid(G, atlas_uv, sgn > 0)
    if pivot_xi is not None:                                             # hinge line for control surfaces
        def at(ee):
            z = P["root_z"] + ee * (P["tip_z"] - P["root_z"])
            le = P["root_le"] + ee * (P["tip_le"] - P["root_le"]); te = P["root_te"] + ee * (P["tip_te"] - P["root_te"])
            return np.array([le - pivot_xi * (le - te), P["y"], side * z])
        a, b = at(eta[0]), at(eta[1]); part.pivot, part.axis = a, (b - a) / np.linalg.norm(b - a)
    return part

def fin(side):
    p = Part("Fin_" + ("R" if side > 0 else "L"), arg=18 if side > 0 else 17)
    nu, nv = 20, 28; cant = np.radians(FIN["cant"])
    for sgn in (1, -1):
        G = np.zeros((nu, nv, 3))
        for i, hh in enumerate(np.linspace(0, 1, nu)):
            le = FIN["root_x_le"] + hh * (FIN["tip_x_le"] - FIN["root_x_le"]); te = FIN["root_x_te"] + hh * (FIN["tip_x_te"] - FIN["root_x_te"])
            for j, cc in enumerate(0.5 * (1 - np.cos(np.linspace(0, np.pi, nv)))):
                x = le - cc * (le - te); h = hh * FIN["height"]; th = sgn * airfoil_half_thickness(cc, FIN["t"]) * (le - te)
                G[i, j] = (x, FIN["y"] + h * np.cos(cant) - th * np.sin(cant) * side, side * (FIN["root_z"] + h * np.sin(cant)) + th * np.cos(cant))
        if sgn * side < 0: G = G[:, ::-1]
        def uvf(pt, n):   # side-view island in the empty top-view area ahead of the wing tips
            h = (pt[1] - FIN["y"]) / np.cos(cant)
            return (0.02 + (FIN["root_x_le"] - pt[0]) * 0.055, (0.01 if side > 0 else 0.38) + h * 0.045)
        p.quad_grid(G, uvf)
    p.pivot = np.array([FIN["root_x_le"] - 0.45 * (FIN["root_x_le"] - FIN["root_x_te"]), FIN["y"], side * FIN["root_z"]])
    p.axis = np.array([0, np.cos(cant), side * np.sin(cant)])
    return p

def nozzle(side):
    """Outer petals (converging), trailing lip, inner wall and a dark turbine face."""
    p = Part("Nozzle_" + ("R" if side > 0 else "L"), mat="SU57_Nozzle", arg=None)
    x0, x1 = NOZZLE["x"] + 0.2, NOZZLE["x"] - NOZZLE["len"]
    # profile (x, r): outside front -> exit lip -> inside back to the turbine face
    prof = [(x0, NOZZLE["r_in"]), (x0 - 0.4, NOZZLE["r_in"] * 0.99), (x0 - 0.9, NOZZLE["r_out"] * 1.02),
            (x1, NOZZLE["r_out"]), (x1 - 0.01, NOZZLE["r_out"] - 0.03), (x1 + 0.05, NOZZLE["r_out"] - 0.06),
            (x1 + 0.6, NOZZLE["r_out"] - 0.08), (x0 - 0.3, NOZZLE["r_out"] - 0.14), (x0 - 0.3, 0.0)]
    t = np.linspace(0, 2 * np.pi, 49)
    G = np.array([[(x, NOZZLE["y"] + r * np.sin(a), side * NOZZLE["z"] + r * np.cos(a)) for a in t] for x, r in prof])
    if side < 0: G = G[:, ::-1]
    p.quad_grid(G, lambda pt, n: ((pt[0] - x1) / (NOZZLE["len"] + 0.2), np.arctan2(pt[1] - NOZZLE["y"], pt[2] - side * NOZZLE["z"]) / (2 * np.pi) + 0.5))
    p.pivot = np.array([NOZZLE["x"], NOZZLE["y"], side * NOZZLE["z"]])
    return p

def canopy():
    p = Part("Canopy_Glass", mat="SU57_Glass", arg=38)
    u = np.linspace(0, 1, 40); a = np.linspace(0, np.pi, 33)
    G = np.array([[(CANOPY["x0"] + uu * (CANOPY["x1"] - CANOPY["x0"]),
                    CANOPY["y"] + CANOPY["h"] * np.sin(np.pi * uu) ** 0.6 * np.sin(aa),
                    CANOPY["w"] * np.sin(np.pi * uu) ** 0.6 * np.cos(aa)) for aa in a] for uu in u])
    p.quad_grid(G, lambda pt, n: (0, 0))
    p.pivot = np.array([CANOPY["x1"], CANOPY["y"], 0]); p.axis = np.array([0, 0, 1])
    return p

parts = [loft_fuselage(), canopy(), irst()]
for side, s in ((1, "R"), (-1, "L")):
    parts += [
        lifting_panel("Wing_" + s, WING, (0, 1), (0, 1 - FLAPERON_FRAC), side),
        lifting_panel("Flaperon_" + s, WING, (0.25, 1), (1 - FLAPERON_FRAC, 1), side, nu=20, nv=10, pivot_xi=1 - FLAPERON_FRAC, arg=12 if side > 0 else 11),
        lifting_panel("Wing_Root_TE_" + s, WING, (0, 0.25), (1 - FLAPERON_FRAC, 1), side, nu=6, nv=10),
        lifting_panel("LEVCON_" + s, LEVCON, (0, 1), (0, 1), side, nu=10, nv=18, pivot_xi=1.0, arg=14 if side > 0 else 13),
        lifting_panel("Stab_" + s, STAB, (0, 1), (0, 1), side, nu=16, nv=24, pivot_xi=0.42, arg=16 if side > 0 else 15),
        fin(side), nozzle(side), intake(side)]

# ---- write OBJ/MTL ----
with open(f"{OUT}/su57_base.mtl", "w") as m:
    for mat, tex in (("SU57_Airframe", "su57_airframe"), ("SU57_Nozzle", "su57_nozzle")):
        m.write(f"newmtl {mat}\nKd 1 1 1\nmap_Kd ../../Liveries/Su-57/default/{tex}_diff.dds\n"
                f"norm ../../Liveries/Su-57/default/{tex}_nrm.dds\n\n")
    m.write("newmtl SU57_Glass\nKd 0.35 0.30 0.20\nd 0.35\n")
with open(f"{OUT}/su57_base.obj", "w") as o:
    o.write("# Su-57 base mesh, DCS frame (x fwd, y up, z right), metres. Generated by tools/art/make_mesh.py\nmtllib su57_base.mtl\n")
    vo = to = 0; tris = 0
    for p in parts:
        o.write(f"o {p.name}\n")
        if p.arg is not None: o.write(f"# arg {p.arg}\n")
        if p.pivot is not None: o.write(f"# pivot {p.pivot[0]:.3f} {p.pivot[1]:.3f} {p.pivot[2]:.3f}" + (f" axis {p.axis[0]:.3f} {p.axis[1]:.3f} {p.axis[2]:.3f}" if p.axis is not None else "") + "\n")
        o.write(f"usemtl {p.mat}\n")
        for v in p.v: o.write(f"v {v[0]:.4f} {v[1]:.4f} {v[2]:.4f}\n")
        for t in p.uv: o.write(f"vt {t[0]:.5f} {1 - t[1]:.5f}\n")
        for f in p.f:
            o.write("f " + " ".join(f"{vo + k + 1}/{to + k + 1}" for k in f) + "\n"); tris += 2
        vo += len(p.v); to += len(p.uv)
print(f"{len(parts)} parts, {vo} vertices, ~{tris} triangles -> {OUT}/su57_base.obj")

# ---- quick preview render ----
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
fig = plt.figure(figsize=(12, 5))
for k, (el, az, title) in enumerate(((90, -90, "top"), (18, -125, "3/4 view"))):
    ax = fig.add_subplot(1, 2, k + 1, projection="3d")
    for p in parts:
        V = np.array(p.v)
        polys = [[(V[i][0], V[i][2], V[i][1]) for i in f] for f in p.f]
        col = {"SU57_Nozzle": "#5b5550", "SU57_Glass": "#b8932f"}.get(p.mat, "#9aa6ae")
        ax.add_collection3d(Poly3DCollection(polys, facecolor=col, edgecolor="#55606a", linewidths=0.05, alpha=1))
    ax.set_xlim(-10.5, 10.5); ax.set_ylim(-10.5, 10.5); ax.set_zlim(-5, 5); ax.view_init(el, az)
    ax.set_box_aspect((1, 1, 0.5)); ax.set_axis_off(); ax.set_title(title)
fig.tight_layout(); fig.savefig(f"{OUT}/su57_base_preview.png", dpi=110)
