"""Parametric Su-57 airframe geometry (DCS model frame: x fwd, y up, z right; metres).
Shared by make_mesh.py (OBJ) and make_textures.py (UV-space panel lines / camo masks).
Dimensions from public data: length 20.1 m, span 14.1 m, height 4.6 m, wing area 78.8 m^2.
"""
import numpy as np

X_NOSE, X_TAIL = 10.0, -10.5   # atlas extent (stab tips reach -10.4); airframe length 20.1
L = X_NOSE - X_TAIL
Z_HALF = 7.05

# Fuselage stations: x, half-width, top height, bottom depth, centre y, superellipse exponent
# (exponent < 2 gives the chined, faceted cross-section of the forebody).
FUSE = np.array([
    [10.00, 0.00, 0.00, 0.00, -0.05, 1.8],
    [ 9.70, 0.20, 0.16, 0.15, -0.04, 1.7],
    [ 9.00, 0.42, 0.32, 0.30, -0.02, 1.6],
    [ 8.20, 0.60, 0.46, 0.45,  0.02, 1.6],
    [ 7.50, 0.72, 0.55, 0.55,  0.05, 1.7],
    [ 5.50, 0.95, 0.75, 0.62,  0.10, 1.8],   # cockpit
    [ 3.50, 1.55, 0.72, 0.55,  0.05, 2.2],   # LEVCON roots
    [ 1.50, 2.30, 0.62, 0.40,  0.00, 2.6],
    [-1.50, 2.55, 0.55, 0.36,  0.00, 2.8],   # widest: flat lifting body between the nacelles
    [-4.50, 2.45, 0.45, 0.34,  0.00, 2.8],
    [-7.00, 2.20, 0.35, 0.30, -0.05, 2.6],
    [-8.60, 1.95, 0.30, 0.26, -0.10, 2.4],
])

# Engine nacelles under the lifting body: x, centre y, centre |z|, half-width, half-height, exponent.
# Front (x = 3.2) is the intake face; they end at the nozzle (NOZZLE below).
NACELLE = np.array([
    [ 3.20, -0.42, 1.42, 0.50, 0.40, 3.2],
    [ 2.60, -0.44, 1.45, 0.60, 0.48, 3.0],
    [ 0.00, -0.45, 1.50, 0.64, 0.50, 2.8],
    [-4.00, -0.40, 1.52, 0.62, 0.50, 2.6],
    [-7.00, -0.25, 1.55, 0.58, 0.52, 2.2],
    [-8.60, -0.15, 1.55, 0.56, 0.56, 2.0],
])
INTAKE_X = 3.20

# Planform panels (LE root, TE root, LE tip, TE tip as (x, z)), thickness ratio, root y, dihedral (deg)
WING  = dict(root_z=2.3, tip_z=7.05, root_le=1.5, root_te=-7.0, tip_le=-3.8, tip_te=-6.0, t=0.045, y=0.0, dih=-2.0)
LEVCON = dict(root_z=1.55, tip_z=2.35, root_le=4.6, root_te=1.6, tip_le=1.9, tip_te=1.5, t=0.03, y=0.05, dih=0.0)
STAB  = dict(root_z=2.0, tip_z=4.35, root_le=-6.7, root_te=-9.9, tip_le=-9.0, tip_te=-10.4, t=0.04, y=-0.05, dih=0.0)
FIN   = dict(root_x_le=-5.2, root_x_te=-9.3, tip_x_le=-8.0, tip_x_te=-9.9, height=2.45, root_z=1.6, y=0.45, cant=26.0, t=0.04)
NOZZLE = dict(x=-8.60, len=1.3, r_in=0.55, r_out=0.50, y=-0.15, z=1.55)
CANOPY = dict(x0=7.4, x1=3.7, y=0.80, w=0.48, h=0.55)
FLAPERON_FRAC = 0.24   # aft fraction of local chord, outboard 75% of span

def superellipse(n_pts, a, b_top, b_bot, e):
    t = np.linspace(0, 2 * np.pi, n_pts, endpoint=False)
    c, s = np.cos(t), np.sin(t)
    z = a * np.sign(c) * np.abs(c) ** (2 / e)
    y = np.where(s >= 0, b_top, b_bot) * np.sign(s) * np.abs(s) ** (2 / e)
    return z, y

def fuselage_halfwidth(x):
    return np.interp(-x, -FUSE[:, 0], FUSE[:, 1])

def panel_outline(p):
    """Planform corners (x, z) for the right-hand side."""
    return [(p["root_le"], p["root_z"]), (p["tip_le"], p["tip_z"]), (p["tip_te"], p["tip_z"]), (p["root_te"], p["root_z"])]


def pchip(xq, x, y):
    """Monotone cubic (Fritsch-Carlson) interpolation; x ascending. No overshoot between stations."""
    x = np.asarray(x, float); y = np.asarray(y, float); xq = np.asarray(xq, float)
    h = np.diff(x); d = np.diff(y) / h
    m = np.zeros_like(y)
    for k in range(1, len(x) - 1):
        if d[k - 1] * d[k] > 0:
            w1, w2 = 2 * h[k] + h[k - 1], h[k] + 2 * h[k - 1]
            m[k] = (w1 + w2) / (w1 / d[k - 1] + w2 / d[k])
    m[0], m[-1] = d[0], d[-1]
    i = np.clip(np.searchsorted(x, xq) - 1, 0, len(x) - 2)
    t = (xq - x[i]) / h[i]
    h00, h10, h01, h11 = 2*t**3 - 3*t**2 + 1, t**3 - 2*t**2 + t, -2*t**3 + 3*t**2, t**3 - t**2
    return h00 * y[i] + h10 * h[i] * m[i] + h01 * y[i + 1] + h11 * h[i] * m[i + 1]

def table_at(T, x):
    """Smoothly interpolated row of a station table (column 0 = x, descending) at x."""
    xs = T[::-1, 0]
    return [float(pchip(x, xs, T[::-1, k])) for k in range(1, T.shape[1])]

def fuselage_section(x, n=112, rmax=4.0, steps=500):
    """Closed cross-section (z, y) of body + nacelles at station x: outermost boundary of the union of
    superellipses, sampled along rays from the body centre and resampled to n points of equal arc length.
    Point 0 is on the +z side at body-centre height; points run towards +y (top) like superellipse()."""
    a, bt, bb, yc, e = table_at(FUSE, x)
    if a < 1e-3:
        return np.zeros(n), np.full(n, yc)
    shapes = [(0.0, yc, a, bt, bb, e)]
    if NACELLE[-1, 0] <= x <= INTAKE_X + 1e-6:
        ny, nz, na, nb, ne = table_at(NACELLE, x)
        ramp = np.clip((INTAKE_X - x) / 0.25, 0.25, 1.0) ** 0.5        # short rounded lip at the intake
        for sz in (1, -1):
            shapes.append((sz * nz, ny, na * ramp, nb * ramp, nb * ramp, ne))
    th = np.linspace(0, 2 * np.pi, 720, endpoint=False)
    r = np.linspace(0, rmax, steps)[:, None]
    Z, Y = r * np.cos(th), yc + r * np.sin(th)
    F = np.full(Z.shape, np.inf)
    for (cz, cy, sa, st, sb, se) in shapes:
        bb_ = np.where(Y >= cy, st, sb)
        F = np.minimum(F, (np.abs(Z - cz) / sa) ** se + (np.abs(Y - cy) / bb_) ** se - 1.0)
    inside = F < 0
    last = steps - 1 - np.argmax(inside[::-1], axis=0)               # outermost inside sample per ray
    rr = r[last, 0] + 0.5 * rmax / (steps - 1)
    pz, py = rr * np.cos(th), yc + rr * np.sin(th)
    seg = np.hypot(np.diff(np.append(pz, pz[0])), np.diff(np.append(py, py[0])))
    s = np.concatenate([[0], np.cumsum(seg)])
    q = np.linspace(0, s[-1], n, endpoint=False)
    return np.interp(q, s, np.append(pz, pz[0])), np.interp(q, s, np.append(py, py[0]))

def airfoil_half_thickness(c, t):
    """NACA 4-digit thickness distribution (rounded leading edge), closed trailing edge; c in [0, 1]."""
    return 5 * t * (0.2969 * np.sqrt(c) - 0.1260 * c - 0.3516 * c**2 + 0.2843 * c**3 - 0.1036 * c**4)
