"""Shape of the S-70 Okhotnik wingman (roadmap AV-20), shared by build_s70.py and make_s70_textures.py. Plain Python + numpy.

DCS frame: x forward, y up, z right, metres. The planform (about 13.6 m long, 19.4 m span, W-shaped trailing edge) is estimated
from published dimensions and general appearance; no drawing or other mod's model is used.
"""
import numpy as np

HALF = 9.7
LE = [(0.0, 6.9), (9.35, -4.35), (9.7, -5.0)]                               # (z, x) leading edge
TE = [(0.0, -6.35), (0.75, -6.35), (4.2, -3.45), (9.35, -5.95), (9.7, -5.55)]
ELEVON = (4.9, 9.0, 0.80)                                                     # z inner, z outer, hinge at this part of the chord
GROUND = -2.15                                                                # ground with the gear down
# name: (gear arg, hinge, wheel centre, radius, width, wheels, roll arg)
GEAR = {"Nose": (0, (3.55, -0.10, 0.0), (3.35, GROUND + .31, 0.0), .31, .17, 2, 76),
        "Left": (5, (-1.75, -0.05, -2.05), (-1.95, GROUND + .47, -2.05), .47, .28, 1, 77),
        "Right": (3, (-1.75, -0.05, 2.05), (-1.95, GROUND + .47, 2.05), .47, .28, 1, 78)}
# engine fairing on the back, from the intake lip to the nozzle: x, centre y, half height, half width
FAIRING = [(2.75, .93, .28, .92), (2.3, .93, .36, .97), (1.2, .84, .52, 1.02), (-.6, .60, .72, 1.00), (-2.6, .36, .76, .88), (-4.4, .20, .68, .70), (-5.8, .12, .60, .60), (-6.3, .10, .575, .575)]
NOZZLE = [(-6.3, .575), (-6.75, .55), (-7.15, .49)]
NOZ_Y = .10

le = lambda z: np.interp(np.abs(z), *zip(*LE))
te = lambda z: np.interp(np.abs(z), *zip(*TE))


def thick(z):
    """Largest height above / depth below the wing plane at span position z."""
    a = np.sqrt(np.asarray(z) ** 2 + .36) - .6 * np.exp(-np.abs(z)); c = le(a) - te(np.abs(z));      # rounded over the centre line
    b = np.exp(-(a / 1.9) ** 2)
    return .050 * c + .16 * b, .036 * c + .13 * b


def section(s):
    """Height along the chord (0 = leading edge, 1 = trailing edge), largest value 1. Sharp leading edge."""
    s = np.clip(s, 0, 1); return np.clip((s ** .72) * (1 - s) ** .95 / .3385, 0, None)


def skin(s, z, upper):
    """Point of the skin (x, y) at part s of the chord."""
    u, lo = thick(z); f = section(s); droop = -.02 * np.abs(z) * .5
    return le(z) - s * (le(z) - te(z)), droop + f * (u if upper else -lo)


def skin_y(x, z, upper): return skin((le(z) - x) / (le(z) - te(z)), z, upper)[1]


def fairing(x):
    """Centre y, half height, half width of the engine fairing at x, smooth through the table."""
    t = np.array(FAIRING)[::-1]; X = t[:, 0]; k = int(np.clip(np.searchsorted(X, x) - 1, 0, len(X) - 2)); h = X[k + 1] - X[k]; p = (x - X[k]) / h
    m = np.gradient(t[:, 1:], X, axis=0); a, b = t[k, 1:], t[k + 1, 1:]
    return (2 * p ** 3 - 3 * p ** 2 + 1) * a + (p ** 3 - 2 * p ** 2 + p) * h * m[k] + (3 * p ** 2 - 2 * p ** 3) * b + (p ** 3 - p ** 2) * h * m[k + 1]


# ---- texture sheet: upper half = seen from above, lower half = seen from below, nose up in both
W = H = 4096; XF, XA = 7.2, -7.3; ZM = 9.9


def uv(p, upper):
    """Blender uv (v up) of a point; the lower side is turned round so that no lettering is mirrored."""
    u = .5 + (p[2] if upper else -p[2]) / (2 * ZM); v = (p[0] - XA) / (XF - XA) * .5
    return u, v + (.5 if upper else 0)


def area():
    z = np.linspace(0, HALF, 2000); return 2 * np.trapezoid(le(z) - te(z), z)
