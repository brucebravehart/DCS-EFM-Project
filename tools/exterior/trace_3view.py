"""Trace the Su-57 (T-50) three-view line drawing into station tables for geometry.py.

Source drawing: "Sukhoi T-50 3-view.svg" by XaHyMaH, Wikimedia Commons, CC BY-SA 3.0
    https://commons.wikimedia.org/wiki/File:Sukhoi_T-50_3-view.svg
The drawing itself is not part of this repository. Download it and run (needs numpy + svgpathtools):
    python tools/exterior/trace_3view.py path/to/Sukhoi_T-50_3-view.svg      -> writes su57_outlines.py next to this file

Frames: the drawing's top view (group g4705, nose right), side view (g3153) and front view (g4787) are scaled so
the top-view length is 20.1 m (published length), nose at x = +10.0. Output is in the DCS model frame
(x fwd, y up, z right, metres). y = 0 is the drawing's wing-root plane (Y_DATUM below). Side and front views
share the drawing's vertical baseline. Paths are picked by their index inside each view group (see PICK).
"""
import os, re, sys, json
import numpy as np
import xml.etree.ElementTree as ET
from svgpathtools import parse_path

NS = "{http://www.w3.org/2000/svg}"
VIEWS = {"g4705": "top", "g3153": "side", "g4787": "front"}
LENGTH, X_NOSE = 20.1, 10.0
Y_DATUM = -17.28 / 0.0102500       # drawing units of the wing-root plane (front view wing line at the root)

def _mat(t):
    M = np.eye(3)
    for name, args in re.findall(r"(\w+)\s*\(([^)]*)\)", t or ""):
        a = [float(x) for x in re.split(r"[ ,]+", args.strip()) if x]
        if name == "matrix": m = np.array([[a[0], a[2], a[4]], [a[1], a[3], a[5]], [0, 0, 1]])
        elif name == "translate": m = np.array([[1, 0, a[0]], [0, 1, a[1] if len(a) > 1 else 0], [0, 0, 1]])
        elif name == "scale": m = np.diag([a[0], a[1] if len(a) > 1 else a[0], 1])
        else: raise ValueError(name)
        M = M @ m
    return M

def load(svg):
    """{view: [polyline (n, 2) in drawing units, ...]} in document order."""
    out = {v: [] for v in VIEWS.values()}
    def walk(el, M, view):
        M = M @ _mat(el.get("transform"))
        view = VIEWS.get(el.get("id"), view)
        if el.tag == NS + "path" and view:
            p = parse_path(el.get("d")); pts = []
            for seg in p:
                for t in np.linspace(0, 1, max(4, int(seg.length() / 1.5))):
                    z = seg.point(t); pts.append((z.real, z.imag))
            out[view].append((M @ np.c_[np.array(pts), np.ones(len(pts))].T)[:2].T)
        for c in el: walk(c, M, view)
    walk(ET.parse(svg).getroot(), np.eye(3), None)
    return out

def to_model(paths):
    """Convert to metres: top -> (x, z), side -> (x, y), front -> (z, y) with +z = right wing."""
    T = np.concatenate(paths["top"]); S = np.concatenate(paths["side"]); F = np.concatenate(paths["front"])
    s = LENGTH / (T[:, 0].max() - T[:, 0].min())
    cy, sx, fx = (T[:, 1].min() + T[:, 1].max()) / 2, S[:, 0].max(), (F[:, 0].min() + F[:, 0].max()) / 2
    yd = Y_DATUM * 0.0102500 / s if False else -17.28 / s   # datum fixed in metres at the drawing scale
    m = {"top":   [np.c_[X_NOSE - (T[:, 0].max() - P[:, 0]) * s, (P[:, 1] - cy) * s] for P in paths["top"]],
         "side":  [np.c_[X_NOSE - (sx - P[:, 0]) * s, -P[:, 1] * s + 17.28] for P in paths["side"]],
         "front": [np.c_[-(P[:, 0] - fx) * s, -P[:, 1] * s + 17.28] for P in paths["front"]]}   # viewer's right = left wing
    return m, s

def cut(P, x):
    """All ordinates where polyline P (columns a, b) crosses the vertical line a = x."""
    a, b = P[:, 0], P[:, 1]; hits = []
    for i in range(len(P) - 1):
        a0, a1 = a[i], a[i + 1]
        if (a0 - x) * (a1 - x) <= 0 and a0 != a1:
            t = (x - a0) / (a1 - a0); hits.append(b[i] + t * (b[i + 1] - b[i]))
    return hits

def sample(P, xs, pick):
    rows = []
    for x in xs:
        h = cut(P, x)
        if h: rows.append((round(float(x), 3), round(float(pick(h)), 3)))
    return rows

def main(svg, dst):
    m, s = to_model(load(svg))
    top, side, front = m["top"], m["side"], m["front"]
    st = lambda a, b, step: np.round(np.arange(a, b - 1e-9, -step), 3)
    T = {}
    T["NOSE_EDGE"]   = sample(top[0], np.r_[10.0, 9.98, 9.95, st(9.9, 4.0, 0.1), 3.96], lambda h: max(abs(v) for v in h))
    T["STING_EDGE"]  = sample(top[0], np.r_[st(-7.80, -10.05, 0.1), -10.1], lambda h: min(abs(v) for v in h))
    T["SIDE_UP_FWD"] = sample(side[1], np.r_[10.0, 9.98, 9.95, st(9.9, -1.85, 0.1)], max)
    T["SIDE_LO_FWD"] = sample(side[1], np.r_[10.0, 9.98, 9.95, st(9.9, 1.55, 0.1)], min)
    T["SIDE_UP_AFT"] = sample(side[2], st(-0.9, -8.7, 0.1), max)
    T["SIDE_LO_AFT"] = sample(side[2], st(2.15, -8.7, 0.1), min)
    T["STING_UP"]    = sample(side[0], np.r_[st(-8.75, -10.05, 0.1), -10.09], max)
    T["STING_LO"]    = sample(side[0], np.r_[st(-8.75, -10.05, 0.1), -10.09], min)
    T["CHINE_Y"]     = sample(side[5], st(9.95, -5.5, 0.25), lambda h: float(np.mean(h)))
    T["CANOPY_HW"]   = sample(top[36], np.r_[7.46, st(7.4, 4.25, 0.1), 4.21], lambda h: max(abs(v) for v in h))
    T["CANOPY_SILL"] = sample(side[24], np.r_[7.46, st(7.4, 4.25, 0.1), 4.2], min)
    T["CANOPY_TOP"]  = sample(side[1], np.r_[7.46, st(7.4, 4.25, 0.1), 4.2], max)
    T["BOOM_IN"]     = sample(top[6], st(-3.95, -9.3, 0.1), lambda h: min(abs(v) for v in h))
    T["BOOM_OUT"]    = sample(top[6], st(-3.95, -5.35, 0.1), lambda h: max(abs(v) for v in h))
    T["BOOM_UP"]     = sample(side[32], st(-3.95, -9.3, 0.1), max)
    T["BOOM_LO"]     = sample(side[32], st(-3.95, -9.3, 0.1), min)
    # front-view silhouette (right half) and the right intake opening, as (z, y) polylines
    def poly(P, keep):
        P = P[keep(P)]; return [(round(float(z), 3), round(float(y), 3)) for z, y in P[:: max(1, len(P) // 60)]]
    T["FRONT_OUTLINE"] = poly(front[2], lambda P: P[:, 0] >= -1e-3)
    T["INTAKE_OPENING"] = poly(front[6], lambda P: np.ones(len(P), bool))
    with open(dst, "w") as f:
        f.write('"""Generated by trace_3view.py from "Sukhoi T-50 3-view.svg" (XaHyMaH, Wikimedia Commons, CC BY-SA 3.0).\n'
                'DCS model frame, metres. Station tables are (x, value); FRONT_OUTLINE / INTAKE_OPENING are (z, y)."""\n')
        f.write(f"SCALE_M_PER_UNIT = {s:.7f}\n")
        for k, v in T.items():
            f.write(f"{k} = {json.dumps(v)}\n")
    print("wrote", dst, {k: len(v) for k, v in T.items()})

if __name__ == "__main__":
    main(sys.argv[1], os.path.join(os.path.dirname(os.path.abspath(__file__)), "su57_outlines.py"))
