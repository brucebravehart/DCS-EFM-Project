"""Matplotlib render of the textured base mesh (one texture sample per face) to check the UVs without Blender.

    python tools/exterior/preview_uv.py      -> SU57/Shapes/Source/su57_textured_preview.png
"""
import os, sys
import numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # tools/
from common import paths

SRC = paths.SHAPES_SRC + os.sep
tex = np.asarray(Image.open(os.path.join(paths.LIVERY_PREVIEW, "su57_airframe_diff.png")).convert("RGB")) / 255
V, T, objs = [], [], []
for l in open(SRC + "su57_base.obj"):
    t = l.split()
    if not t: continue
    if t[0] == "o": objs.append({"n": t[1], "f": []})
    elif t[0] == "usemtl": objs[-1]["m"] = t[1]
    elif t[0] == "v": V.append(list(map(float, t[1:])))
    elif t[0] == "vt": T.append(list(map(float, t[1:])))
    elif t[0] == "f": objs[-1]["f"].append([tuple(int(a) - 1 for a in x.split("/")) for x in t[1:]])
V, T = np.array(V), np.array(T)
fig = plt.figure(figsize=(14, 6))
for k, (el, az, title) in enumerate(((40, -130, "upper surfaces"), (-35, -60, "lower surfaces"))):
    ax = fig.add_subplot(1, 2, k + 1, projection="3d")
    for o in objs:
        polys, cols = [], []
        for f in o["f"]:
            vi = [a for a, b in f]; ti = [b for a, b in f]
            polys.append([(V[i][0], V[i][2], V[i][1]) for i in vi])
            if o["m"] == "SU57_Airframe":
                u, v = T[ti].mean(0); cols.append(tex[min(int((1 - v) * 1024), 1023), min(int(u * 1024), 1023)])
            else: cols.append((0.35, 0.33, 0.3) if "Nozzle" in o["n"] else (0.7, 0.6, 0.25))
        ax.add_collection3d(Poly3DCollection(polys, facecolors=cols, edgecolor="none"))
    ax.set_xlim(-10, 10); ax.set_ylim(-10, 10); ax.set_zlim(-5, 5); ax.view_init(el, az)
    ax.set_box_aspect((1, 1, .5)); ax.set_axis_off(); ax.set_title(title)
fig.tight_layout(); fig.savefig(SRC + "su57_textured_preview.png", dpi=100)
