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
    [10.00, 0.02, 0.02, 0.02, -0.05, 1.6],
    [ 9.00, 0.42, 0.32, 0.30, -0.02, 1.6],
    [ 7.50, 0.72, 0.55, 0.55,  0.05, 1.7],
    [ 5.50, 0.95, 0.75, 0.70,  0.10, 1.8],   # cockpit
    [ 3.50, 1.55, 0.72, 0.80,  0.05, 2.2],   # LEVCON / intake lips
    [ 1.50, 2.30, 0.62, 0.85,  0.00, 2.6],
    [-1.50, 2.55, 0.55, 0.85,  0.00, 2.8],   # widest: blended nacelles
    [-4.50, 2.45, 0.45, 0.80,  0.00, 2.8],
    [-7.00, 2.20, 0.35, 0.70, -0.05, 2.6],
    [-8.60, 1.95, 0.30, 0.55, -0.10, 2.4],
])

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
