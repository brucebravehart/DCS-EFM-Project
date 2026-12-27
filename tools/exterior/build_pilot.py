"""Pilot figure seen through the canopy (run inside Blender, before build_exterior.py; needs cockpit_su57.blend):

    blender --background --python tools/exterior/build_pilot.py

Limbs and torso are joined into one smooth body (voxel remesh), folds are pushed into the cloth near the joints, and the
kit is laid on top. Everything is unwrapped to one 2048 sheet and baked with the cockpit's bake materials. Writes
SU57/Shapes/Source/su57_pilot.blend and Source/bake/pilot_{diff,nrm,orm}.png (make_textures.py turns them into DDS).
Coordinates: the cockpit's frame in DCS axes (x forward, y up, z right).
"""
import math, os, sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from cockpit import bake as CB
from common import paths
from common.blender_edm import d2b

CB.MATS.update({
    "suit": ((70, 78, 66), .90, 0, dict(grain=("t_weave", .010, .16), mott=.20, cloth=1)),
    "vest": ((44, 49, 40), .86, 0, dict(grain=("t_weave", .016, .30), edge=((84, 88, 74), .35), mott=.18, cloth=1)),
    "strap": ((112, 110, 94), .82, 0, dict(grain=("t_weave", .014, .40), mott=.14, cloth=1)),
    "helmet": ((198, 200, 196), .26, 0, dict(grain=("noise", .0040, .012), edge=((120, 122, 120), .5), mott=.05)),
    "trim": ((34, 35, 36), .55, 0, dict(grain=("noise", .0012, .05), edge=((80, 80, 80), .4), mott=.08)),
    "visor": ((16, 15, 17), .05, .45, dict()),
    "mask": ((46, 52, 48), .58, 0, dict(grain=("noise", .0014, .05), edge=((90, 94, 90), .3), mott=.10)),
    "hose": ((38, 40, 39), .68, 0, dict(grain=("noise", .0015, .05), mott=.12)),
    "glove": ((48, 44, 38), .62, 0, dict(grain=("cells", .0034, .22), edge=((88, 80, 70), .4), mott=.14)),
    "boot": ((24, 23, 23), .50, 0, dict(grain=("cells", .0040, .20), edge=((66, 62, 58), .5), mott=.12)),
    "paper": ((206, 204, 192), .80, 0, dict(mott=.05)),
})
sc = bpy.context.scene; [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]; PARTS = []
V3 = lambda p: np.asarray(p, float)


def obj(name, V, F, mat=None):
    me = bpy.data.meshes.new(name); me.from_pydata([d2b(p) for p in V], [], F); ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    if mat: ob["mat"] = mat; PARTS.append(ob)
    return ob


def rings(R, cap=True, close=True):
    n = len(R[0]); V = [p for r in R for p in r]; m = n if close else n - 1
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(R) - 1) for j in range(m)]
    if cap: F += [tuple(range(n))[::-1], tuple(range((len(R) - 1) * n, len(R) * n))]
    return V, F


def capsule(p0, p1, r0, r1, n=20):
    p0, p1 = V3(p0), V3(p1); d = p1 - p0; L = np.linalg.norm(d); d /= L; a = np.cross(d, (0, 1, 0) if abs(d[1]) < .9 else (1, 0, 0)); a /= np.linalg.norm(a); b = np.cross(d, a); R = []
    st = [(-r0 * math.cos(q), r0 * math.sin(q)) for q in np.linspace(.15, math.pi / 2, 6)] + [(L * t, r0 + (r1 - r0) * t) for t in (.25, .5, .75)] + [(L + r1 * math.sin(q), r1 * math.cos(q)) for q in np.linspace(0, math.pi / 2 - .15, 6)]
    for h, r in st: R.append([p0 + d * h + r * (a * math.cos(q) + b * math.sin(q)) for q in np.arange(n) * 2 * math.pi / n])
    return rings(R)


def ell(c, r, tilt=0, n=24, lo=-88, hi=88, az=None):
    """Ellipsoid (or a patch of it: elevation lo..hi, azimuth -az..az about the nose), tilted nose up by tilt degrees."""
    g = math.radians(tilt); R = []; A = np.arange(n) * 2 * math.pi / n if az is None else np.radians(np.linspace(-az, az, n))
    for t in np.radians(np.linspace(lo, hi, 16)):
        row = []
        for q in A: x, y, z = r[0] * math.cos(t) * math.cos(q), r[1] * math.sin(t), r[2] * math.cos(t) * math.sin(q); row.append(V3(c) + (x * math.cos(g) - y * math.sin(g), x * math.sin(g) + y * math.cos(g), z))
        R.append(row)
    return R


def apply(ob, *mods):
    for kind, kw in mods:
        m = ob.modifiers.new(kind, kind); [setattr(m, k, v) for k, v in kw.items()]
        with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]): bpy.ops.object.modifier_apply(modifier=m.name)


def melt(name, prims, mat, voxel=.006, smooth=6, faces=6000, shape=None):
    """Join closed primitives into one smooth skin, push the folds in, reduce to `faces`."""
    V, F = [], []
    for v, f in prims: b = len(V); V += list(v); F += [tuple(b + i for i in q) for q in f]
    ob = obj(name, V, F); apply(ob, ("REMESH", dict(mode="VOXEL", voxel_size=voxel)), ("SMOOTH", dict(iterations=smooth, factor=.5)))
    if shape:
        me = ob.data; N = [v.normal.copy() for v in me.vertices]
        for v, n in zip(me.vertices, N): p = np.array((v.co.x, v.co.z, -v.co.y)); v.co += n * shape(p, np.array((n.x, n.z, -n.y)))
        apply(ob, ("SMOOTH", dict(iterations=1, factor=.35)))
    k = faces / max(1, sum(len(p.vertices) - 2 for p in ob.data.polygons)); apply(ob, ("DECIMATE", dict(ratio=min(1, k), use_collapse_triangulate=True))); ob["mat"] = mat; PARTS.append(ob); return ob


def tree(ob): bm = bmesh.new(); bm.from_mesh(ob.data); t = BVHTree.FromBMesh(bm); bm.free(); return t


def strap(name, pts, trees, w, th, mat, off=.003, steps=10):
    """Webbing laid over the body: a smooth path, dropped onto the nearest skin."""
    P = [V3(p) for p in pts]; P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]; C = []
    for i in range(1, len(P) - 2):
        for t in np.linspace(0, 1, steps, endpoint=i == len(P) - 3): a, b, c, d = P[i - 1:i + 3]; C.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    Q, N = [], []
    for c in C:
        best = None
        for t in trees:
            loc, n, _, dist = t.find_nearest(d2b(c))
            if loc is not None:
                k = (d2b(c) - loc).dot(n)
                if best is None or k < best[0]: best = (k, loc, n)
        loc, n = best[1], best[2]; Q.append(np.array((loc.x, loc.z, -loc.y))); N.append(np.array((n.x, n.z, -n.y)))
    Q, N = np.array(Q), np.array(N)
    for _ in range(4): Q[1:-1] = (Q[:-2] + 2 * Q[1:-1] + Q[2:]) / 4; N[1:-1] = (N[:-2] + N[1:-1] + N[2:]) / 3
    R = []
    for i in range(len(Q)):
        d = Q[min(i + 1, len(Q) - 1)] - Q[max(i - 1, 0)]; d /= np.linalg.norm(d); n = N[i] - d * (N[i] @ d); n /= np.linalg.norm(n); s = np.cross(d, n); o = Q[i] + n * off
        R.append([o - s * w / 2, o - s * w / 2 + n * th, o + s * w / 2 + n * th, o + s * w / 2])
    return obj(name, *rings(R), mat), Q, N


def block(name, c, size, mat, R=None, ch=.12):
    """Rounded block; R = 3x3 with its axes as rows."""
    h = V3(size) / 2; b = min(h) * ch * 2; R = np.eye(3) if R is None else np.asarray(R)
    ring = lambda hx, hz, y: [V3(c) + V3(p) @ R for p in ((-hx, y, -hz + b), (-hx, y, hz - b), (-hx + b, y, hz), (hx - b, y, hz), (hx, y, hz - b), (hx, y, -hz + b), (hx - b, y, -hz), (-hx + b, y, -hz))]
    return obj(name, *rings([ring(h[0] - b, h[2] - b, -h[1]), ring(h[0], h[2], -h[1] + b), ring(h[0], h[2], h[1] - b), ring(h[0] - b, h[2] - b, h[1])]), mat)


# ---------------------------------------------------------------- body
SH, EL, WR = {1: (-.125, -.150, .172), -1: (-.125, -.150, -.172)}, {1: (.055, -.405, .285), -1: (-.005, -.42, -.315)}, {1: (.375, -.285, .075), -1: (.150, -.275, -.350)}
HIP, KN, AN = {s: (.02, -.555, s * .095) for s in (1, -1)}, {s: (.470, -.415, s * .175) for s in (1, -1)}, {s: (.800, -.730, s * .140) for s in (1, -1)}
body = [rings(ell((-.105, -.275, 0), (.120, .175, .180), 8)), rings(ell((-.055, -.445, 0), (.120, .170, .162), 6)), rings(ell((-.02, -.56, 0), (.145, .105, .178))), capsule((-.115, -.16, 0), (-.070, -.045, 0), .070, .062), capsule((-.118, -.135, 0), (-.090, -.090, 0), .088, .080)]
for s in (1, -1): body += [capsule(SH[s], EL[s], .066, .052), capsule(EL[s], WR[s], .053, .036), capsule((-.12, -.15, s * .05), SH[s], .074, .067), capsule(HIP[s], KN[s], .090, .066), capsule(KN[s], AN[s], .066, .050)]
LIMBS = [(SH[s], EL[s]) for s in (1, -1)] + [(EL[s], WR[s]) for s in (1, -1)] + [(HIP[s], KN[s]) for s in (1, -1)] + [(KN[s], AN[s]) for s in (1, -1)]


def folds(p, n):
    best, who = 9, None
    for i, (a, b) in enumerate(LIMBS):
        a, b = V3(a), V3(b); L = np.linalg.norm(b - a); t = (p - a) @ (b - a) / L; d = np.linalg.norm(p - a - (b - a) / L * min(max(t, 0), L))
        if d < best: best, who = d, (i, t, L)
    q = Vector(p); w1, w2, w3 = noise.noise(q * 9), noise.noise(q * 24 + Vector((5, 1, 2))), noise.noise(q * 55 + Vector((1, 7, 3))); i, t, L = who; h = .0045 * w2 + .0018 * w3
    if best < .11 and not (abs(p[2]) < .13 and p[1] > -.52 and i < 2):
        j = math.exp(-(t / .075) ** 2) + math.exp(-((L - t) / .075) ** 2) * (1.15 if i not in (2, 3) else .8) + .22; ph = t / (.030 if i < 4 else .038) + 1.9 * w1 + .9 * w2
        h += .0062 * j * (abs(math.sin(math.pi * ph)) ** .6 - .62)
    else:                                                             # sagging cloth of the torso
        ph = (p[1] + .35 * abs(p[2]) + .10 * w1) / .046; h += .0052 * (abs(math.sin(math.pi * ph)) ** .6 - .6) * math.exp(-((p[1] + .46) / .10) ** 2)
    return h


suit = melt("Suit", body, "suit", .0055, 8, 9500, folds); TS = tree(suit)
# flotation and survival vest: a thicker shell over chest and shoulders, open at the neck and arms
v = [rings(ell((-.098, -.270, 0), (.140, .150, .186), 8)), rings(ell((-.055, -.385, 0), (.136, .110, .172), 6))] + [capsule((-.12, -.115, s * .075), (.010, -.205, s * .080), .036, .042) for s in (1, -1)] + [capsule((-.155, -.105, .06), (-.155, -.105, -.06), .040, .040)]
vest = melt("Vest", v, "vest", .006, 5, 3200, lambda p, n: .0035 * noise.noise(Vector(p) * 22) - .004 * math.exp(-(p[2] / .010) ** 2) * (n[0] > .2)); TV = tree(vest); BOTH = [TS, TV]


def on(p, trees=(TV,)):
    loc, n, _, _ = trees[0].find_nearest(d2b(p)); P, n = np.array((loc.x, loc.z, -loc.y)), np.array((n.x, n.z, -n.y)); up = np.array((0, 1., 0)) - n * n[1]; up /= np.linalg.norm(up); return P, n, up


for k, (p, sz) in enumerate((((.05, -.335, .085), (.026, .085, .070)), ((.05, -.335, -.085), (.026, .085, .070)), ((.055, -.245, -.100), (.022, .060, .050)), ((.03, -.420, .115), (.026, .055, .060)), ((.03, -.420, -.115), (.026, .055, .060)))):
    P, n, up = on(p); R = np.array((n, up, np.cross(n, up))); block(f"Pouch{k}", P + n * sz[0] * .4, sz, "vest", R, .22); block(f"Flap{k}", P + n * sz[0] * .95 + up * sz[1] * .24, (.007, sz[1] * .55, sz[2] * 1.03), "vest", R, .3); block(f"Snap{k}", P + n * (sz[0] * 1.0 + .003) + up * sz[1] * .06, (.004, .009, .009), "steel", R, .3)
P, n, up = on((.06, -.25, .105)); R = np.array((n, up, np.cross(n, up))); block("Radio", P + n * .016, (.030, .085, .042), "trim", R, .2); obj("Aerial", *capsule(P + n * .02 + up * .05, P + n * .03 + up * .10, .0035, .0022, 8), "trim")
# ---------------------------------------------------------------- harness
for s in (1, -1):
    strap(f"Shoulder{s}", [(-.24, -.03, s * .060), (-.13, -.07, s * .080), (-.02, -.13, s * .088), (.055, -.24, s * .070), (.075, -.35, s * .045), (.085, -.445, s * .022)], BOTH, .044, .0035, "strap", .004)
    strap(f"Lap{s}", [(-.02, -.60, s * .200), (.06, -.55, s * .150), (.105, -.49, s * .070), (.110, -.462, s * .025)], BOTH, .044, .0035, "strap", .004)
    P, n, up = on((.03, -.20, s * .078)); block(f"Adj{s}", P + n * .011, (.010, .026, .054), "steel", np.array((n, up, np.cross(n, up))), .25)
    strap(f"Gline{s}", [(HIP[s][0] + .10, -.44, s * .15), (.28, -.38, s * .175), (.40, -.345, s * .185)], [TS], .016, .006, "suit", .001)
    for t in (.80, .55): c = V3(KN[s]) * t + V3(HIP[s]) * (1 - t); d = V3(KN[s]) - V3(HIP[s]); d /= np.linalg.norm(d); a = np.cross(d, (0, 0, 1)); a /= np.linalg.norm(a); b = np.cross(d, a); r = .090; strap(f"Thigh{s}{t}", [c + r * (a * math.cos(q) + b * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 9)], [TS], .020, .003, "vest", .001, 4)
P, n, up = on((.10, -.455, 0)); fr = np.array((n, up, np.cross(n, up)))
obj("Buckle", *rings([[P + n * h + r * (up * math.cos(q) + fr[2] * math.sin(q)) for q in np.arange(24) * math.pi / 12] for h, r in ((.0, .036), (.018, .036), (.024, .031), (.024, .018), (.030, .016), (.030, .002))]), "steel")
strap("Chest", [(.05, -.262, .10), (.07, -.262, 0), (.05, -.262, -.10)], BOTH, .030, .0035, "strap", .006); block("ChestClip", on((.09, -.262, 0))[0] + V3((.012, 0, 0)), (.012, .036, .046), "steel", None, .3)
# ---------------------------------------------------------------- helmet (ZSh-7 pattern), visor, mask
HC, HT = V3((-.030, .125, 0)), -4; HR = (.146, .150, .124)
shell = ell(HC, HR, HT, 44, -52, 88); obj("Shell", *rings(shell), "helmet")
obj("Rim", *rings([[p + (V3((p[0] - HC[0], 0, p[2])) * k + V3((0, dy, 0))) for p in shell[0]] for k, dy in ((-.02, .010), (.030, .008), (.036, -.004), (.020, -.012), (-.04, -.012))]), "trim")
def patch(name, k, lo, hi, az, mat, th=.004):                          # double-walled patch of the shell, k times its size
    o, i = ell(HC, [q * k for q in HR], HT, 34, lo, hi, az), ell(HC, [q * k - th for q in HR], HT, 34, lo, hi, az); n = 34; R = [list(a) + list(b)[::-1] for a, b in zip(o, i)]; return obj(name, *rings(R), mat)
patch("Visor", 1.050, -30, 30, 78, "visor"); patch("VisorEdge", 1.056, -33, -29.5, 79, "trim", .008); patch("Cover", 1.085, 27, 74, 84, "helmet", .007); patch("CoverEdge", 1.092, 25, 28.5, 85, "trim", .010)
for s in (1, -1):
    c = HC + V3((-.012, .030, s * .128)); obj(f"Pivot{s}", *rings([[c + V3((r * math.cos(q), r * math.sin(q), s * h)) for q in np.arange(20) * math.pi / 10] for h, r in ((-.02, .030), (.008, .030), (.013, .025), (.013, .012), (.018, .010), (.018, .001))]), "trim")
    obj(f"Ear{s}", *rings(ell(HC + V3((-.028, -.052, s * .098)), (.056, .060, .036), 0, 24)), "helmet")
    obj(f"Bayonet{s}", *capsule(HC + V3((.055, -.085, s * .098)), HC + V3((.098, -.098, s * .066)), .0085, .0075, 10), "steel")
block("NVMount", HC + V3((.128, .088, 0)), (.022, .036, .046), "trim", [[.8, .6, 0], [-.6, .8, 0], [0, 0, 1]], .25)
for s in (1, -1): block(f"Sight{s}", HC + V3((.058, .105, s * .092)), (.050, .022, .020), "trim", None, .3)
MC = HC + V3((.108, -.092, 0))
melt("Mask", [rings(ell(MC, (.050, .056, .050), -18)), rings(ell(MC + V3((-.030, .012, 0)), (.050, .058, .062), -10)), capsule(MC + V3((.022, -.010, 0)), MC + V3((.046, -.022, 0)), .030, .027), capsule(MC + V3((.012, -.036, 0)), MC + V3((.020, -.066, .004)), .021, .020)], "mask", .004, 5, 1500)
obj("Valve", *rings([[MC + V3((.062, -.028, 0)) + V3((h * .92, -h * .4, 0)) + r * V3((.4 * math.cos(q), .92 * math.cos(q), math.sin(q))) for q in np.arange(20) * math.pi / 10] for h, r in ((-.02, .027), (.012, .027), (.016, .023), (.016, .012), (.012, .010), (.012, .001))]), "trim")
H = [V3(p) for p in (MC + V3((.020, -.064, .004)), MC + V3((.030, -.120, .020)), (.118, -.150, .040), (.105, -.245, .030), (.105, -.330, -.020), (.070, -.420, -.105), (-.02, -.50, -.20))]; P = [2 * H[0] - H[1]] + H + [2 * H[-1] - H[-2]]; C = []
for i in range(1, len(P) - 2):
    for t in np.linspace(0, 1, 16, endpoint=False): a, b, c, d = P[i - 1:i + 3]; C.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
R = []
for i, c in enumerate(C[:-1]):
    d = C[i + 1] - c; d /= np.linalg.norm(d); a = np.cross(d, (.2, .1, .97)); a /= np.linalg.norm(a); b = np.cross(d, a); r = .0175 + .0022 * (i % 2); R.append([c + r * (a * math.cos(q) + b * math.sin(q)) for q in np.arange(12) * math.pi / 6])
obj("Hose", *rings(R), "hose")
# ---------------------------------------------------------------- hands, boots, kneeboard
def hand(name, w, fwd, palm, curl, thumb):
    """Closed hand: w wrist, fwd pointing along the fingers, palm = direction the palm faces."""
    w, f, p = V3(w), V3(fwd), V3(palm); f /= np.linalg.norm(f); p -= f * (p @ f); p /= np.linalg.norm(p); s = np.cross(f, p) * thumb; Q = [capsule(w - f * .035, w + f * .012, .041, .034), capsule(w + f * .02 - s * .020, w + f * .070 - s * .022, .023, .022), capsule(w + f * .02 + s * .012, w + f * .075 + s * .018, .024, .022)]
    for i in range(4):
        b = w + f * (.080 + .004 * (i in (1, 2))) + s * (.030 - .020 * i); m = b + f * .022 * (1 - curl) + p * .034 * curl + f * .012; e = m + p * .024 - f * .030 * curl; Q += [capsule(b, m, .0115, .0108, 10), capsule(m, e, .0108, .0095, 10)]
    b = w + f * .030 + s * .036; m = b + f * .032 + s * .012 + p * .018; Q += [capsule(b, m, .0135, .012, 10), capsule(m, m + f * .022 + p * .020 - s * .004, .012, .010, 10)]; return melt(name, Q, "glove", .0035, 3, 1300, lambda q, n: .0010 * noise.noise(Vector(q) * 90))
hand("HandR", V3(WR[1]) + V3((.030, .012, -.012)), (.92, .30, -.25), (.10, -.45, -.88), .85, 1); hand("HandL", V3(WR[-1]) + V3((.020, .010, -.002)), (.90, .20, -.10), (.15, -.98, .1), .65, 1)
for s in (1, -1): a = V3(AN[s]); melt(f"Boot{s}", [capsule(V3(KN[s]) * .35 + a * .65, a, .062, .054), capsule(a + V3((-.02, -.055, 0)), a + V3((.16, -.005, 0)), .048, .042), capsule(a, a + V3((.02, -.05, 0)), .054, .05)], "boot", .006, 4, 700)
c = V3(KN[1]) * .68 + V3(HIP[1]) * .32; d = V3(KN[1]) - V3(HIP[1]); d /= np.linalg.norm(d); u = np.cross((0, 0, 1), d); u /= np.linalg.norm(u); R = np.array((d, u, np.cross(d, u))); block("Kneeboard", c + u * .096, (.200, .010, .125), "trim", R, .3); block("Paper", c + u * .1025 + d * -.006, (.165, .003, .108), "paper", R, .2)

# ---------------------------------------------------------------- one mesh, unwrap, bake
mats = {k: CB.bake_material(k) for k in {o["mat"] for o in PARTS}}
for o in PARTS:
    o.data.materials.clear(); o.data.materials.append(mats[o["mat"]][0]); o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons)); o.data.set_sharp_from_angle(angle=math.radians(180 if o["mat"] in ("suit", "glove", "mask", "boot") else 42))
    a = o.data.attributes.new("head", "INT", "FACE"); a.data.foreach_set("value", [int(o["mat"] in ("helmet", "visor", "mask", "trim", "steel"))] * len(o.data.polygons))
bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in PARTS]; bpy.context.view_layer.objects.active = suit; bpy.ops.object.join(); man = suit; man.name = "Pilot_Figure"
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=.002, area_weight=.3); bpy.ops.object.mode_set(mode="OBJECT")
uv = man.data.uv_layers.active; uv.name = "UVMap"; hd = man.data.attributes["head"].data
for p in man.data.polygons:                                           # finer texture on the head, which is what one sees
    if hd[p.index].value:
        for l in p.loop_indices: uv.data[l].uv = uv.data[l].uv * 1.7 + Vector((3, 0))
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(margin=.003, rotate=True); bpy.ops.object.mode_set(mode="OBJECT")
with bpy.data.libraries.load(os.path.join(paths.COCKPIT_SRC, "cockpit_su57.blend")) as (src, dst): dst.objects = [n for n in ("Seat_Pan", "Seat_Back") if n in src.objects]
for o in dst.objects: sc.collection.objects.link(o); o.animation_data_clear(); o.data.materials.clear()      # the seat shades the figure
pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "OPTIX"; pr.get_devices(); [setattr(d, "use", d.type == "OPTIX") for d in pr.devices]
sc.render.engine = "CYCLES"; sc.cycles.device = "GPU"; sc.cycles.use_denoising = False; bk = sc.render.bake; bk.margin = 10; bk.use_clear = True; bk.margin_type = "EXTEND"; out = os.path.join(paths.SHAPES_SRC, "bake"); os.makedirs(out, exist_ok=True)
for what, spp in (("diff", 32), ("orm", 48), ("nrm", 24)):
    im = bpy.data.images.new("pilot_" + what, 2048, 2048); im.colorspace_settings.name = "sRGB" if what == "diff" else "Non-Color"; [m[1](what, im) for m in mats.values()]
    bpy.ops.object.select_all(action="DESELECT"); man.select_set(True); bpy.context.view_layer.objects.active = man; sc.cycles.samples = spp
    bpy.ops.object.bake(type="NORMAL" if what == "nrm" else "EMIT"); im.filepath_raw = os.path.join(out, f"pilot_{what}.png"); im.file_format = "PNG"; im.save()
print("pilot:", len(man.data.polygons), "faces")
for o in list(bpy.data.objects):
    if o is not man: bpy.data.objects.remove(o)
man.data.materials.clear(); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(paths.SHAPES_SRC, "su57_pilot.blend"))
