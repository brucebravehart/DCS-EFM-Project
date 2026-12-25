"""Mesh library of the cockpit builder: plain Python / numpy geometry in the DCS cockpit frame (x fwd, y up, z right, m).

A Rec is one future Blender object: triangles / polygons with a surface key per face (see surfaces.py), an optional pivot
and animation, and a texel-density weight for the baked atlas. Shapes are appended through its frame, so a part can be
written in local coordinates (a, b, c) and placed on any panel. Closed shapes are always wound outwards; open sheets
face the pilot's eye (DCS culls back faces).
"""
import math
import numpy as np
from cockpit import layout as L

RECS = []


def unit(v):
    v = np.asarray(v, float); return v / np.linalg.norm(v)


def perp(a):
    a = unit(a); q = np.cross(a, (0, 1, 0) if abs(a[1]) < 0.9 else (1, 0, 0)); q /= np.linalg.norm(q); return q, np.cross(a, q)


def smooth_path(pts, n=6):
    """Catmull-Rom curve through pts."""
    P = [np.array(p, float) for p in pts]; P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]; C = []
    for i in range(1, len(P) - 2):
        for t in np.linspace(0, 1, n, endpoint=i == len(P) - 3):
            a, b, c, d = P[i - 1:i + 3]
            C.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return C


class Rec:
    def __init__(s, name, frame=None, dens=1.0, pivot=None, anim=None, parent=None, proto=None, angle=32, glass=None):
        """frame = (O, X, Y, Z) in DCS coordinates; anim = [(arg, 'rot', axis, [(frame, angle)]) | (arg, 'loc', None,
        [(frame, offset)])], axis / offset in the same local frame. proto: parts with the same key share one baked UV
        island (identical local geometry). glass: a non-baked material key for the whole object."""
        s.name, s.dens, s.pivot, s.anim, s.parent, s.proto, s.angle, s.glass = name, dens, pivot, anim, parent, proto, angle, glass
        s.O, s.A = (np.zeros(3), np.eye(3)) if frame is None else (np.array(frame[0], float), np.array(frame[1:4], float))
        s.v, s.f, s.m, s.uv = [], [], [], {}      # uv: face index -> (kind, [(u, v)]) for plates and decals
        RECS.append(s)

    # ------------------------------------------------------------ basics
    def w(s, p): return s.O + np.asarray(p, float) @ s.A

    def shell(s, V, F, mat, closed=True, away=None):
        """Append faces; closed shells are turned outwards by their signed volume, open ones towards the pilot or, with
        away = point, away from that point."""
        V = np.asarray(V, float).reshape(-1, 3); b = len(s.v); mats = mat if isinstance(mat, list) else [mat] * len(F)
        if closed:
            c = V.mean(0); vol = 0.0
            for f in F:
                for k in range(1, len(f) - 1): vol += np.dot(V[f[0]] - c, np.cross(V[f[k]] - c, V[f[k + 1]] - c))
            if vol < 0: F = [tuple(reversed(f)) for f in F]
        else:
            W = V @ s.A + s.O; G = []
            for f in F:
                n = np.zeros(3)
                for k in range(1, len(f) - 1): n += np.cross(W[f[k]] - W[f[0]], W[f[k + 1]] - W[f[0]])
                G.append(tuple(reversed(f)) if n @ (np.array(L.EYE) - W[list(f)].mean(0) if away is None else W[list(f)].mean(0) - np.array(away)) < 0 else tuple(f))
            F = G
        s.v += list(V); s.f += [tuple(b + i for i in f) for f in F]; s.m += mats; return s

    def sheet(s, rows, mat, closed=False, away=None):
        """Open grid of points facing the pilot."""
        R = np.asarray(rows, float); n, m = R.shape[:2]
        return s.shell(R.reshape(-1, 3), [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(n - 1) for j in range(m - 1)], mat, closed, away)

    def slab(s, rows, thick, mat, edge=None):
        """Closed sheet: grid thickened by the vector (or per-point array) `thick`."""
        R = np.asarray(rows, float); n, m = R.shape[:2]; T = R + np.asarray(thick, float); V = np.concatenate([R.reshape(-1, 3), T.reshape(-1, 3)]); k = n * m; F, M = [], []
        for i in range(n - 1):
            for j in range(m - 1):
                q = (i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1); F += [q, tuple(k + x for x in reversed(q))]; M += [mat, mat]
        rim = [i * m for i in range(n)] + [(n - 1) * m + j for j in range(1, m)] + [i * m + m - 1 for i in range(n - 2, -1, -1)] + [j for j in range(m - 2, 0, -1)]
        for a, b in zip(rim, rim[1:] + rim[:1]): F.append((b, a, a + k, b + k)); M.append(edge or mat)
        return s.shell(V, F, M)

    # ------------------------------------------------------------ solids
    def box(s, c, size, mat, axes=None, ch=0.0008):
        """Box with chamfered edges: centre, full size along the local axes (or the given axes)."""
        X = np.eye(3) if axes is None else np.array([unit(a) for a in axes]); h = np.array(size, float) / 2; ch = min(ch, h.min() * 0.45)
        V, at = [], {}
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    for a in range(3):
                        p = np.array([sx, sy, sz]) * (h - ch); p[a] = (sx, sy, sz)[a] * h[a]; at[sx, sy, sz, a] = len(V); V.append(p)
        F = []
        for a in range(3):
            b, c_ = (a + 1) % 3, (a + 2) % 3
            for sg in (-1, 1):
                q = []
                for u, w in ((-1, -1), (1, -1), (1, 1), (-1, 1)): k = [0, 0, 0]; k[a], k[b], k[c_] = sg, u, w; q.append(at[(*k, a)])
                F.append(tuple(q if sg > 0 else reversed(q)))
            for u in (-1, 1):                                   # edge chamfers along axis a
                for w in (-1, 1):
                    k0 = [0, 0, 0]; k1 = [0, 0, 0]; k0[a], k1[a] = -1, 1; k0[b] = k1[b] = u; k0[c_] = k1[c_] = w
                    q = [at[(*k0, b)], at[(*k1, b)], at[(*k1, c_)], at[(*k0, c_)]]; F.append(tuple(q if u * w < 0 else reversed(q)))
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1): q = [at[sx, sy, sz, a] for a in range(3)]; F.append(tuple(q if sx * sy * sz > 0 else reversed(q)))
        return s.shell(np.array(V) @ X + np.array(c, float), F, mat)

    def prism(s, poly, depth, mat, frame=((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)), ch=0.0008, side=None, hole=None):
        """Extruded outline poly [(a, b)] from height 0 to depth along the frame's third axis, front edge chamfered.
        hole: second outline with the same number of points (a frame-shaped part)."""
        O, X, Y, Z = (np.array(v, float) for v in frame); P = np.array(poly, float); area = np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
        if area < 0: P = P[::-1]
        n = len(P); at = lambda q, z: O + q[:, :1] * X + q[:, 1:] * Y + z * Z
        def inset(q, d):
            e = np.roll(q, -1, 0) - q; e /= np.linalg.norm(e, axis=1)[:, None] + 1e-12; nn = np.stack([-e[:, 1], e[:, 0]], 1); a, b = np.roll(nn, 1, 0), nn
            return q + d * (a + b) / np.maximum(1 + np.sum(a * b, 1), 0.35)[:, None]
        side = side or mat; ring = lambda i: [i * n + k for k in range(n)]
        V = [at(P, 0), at(P, depth - ch), at(inset(P, ch), depth)]; F, M = [], []
        for i in (0, 1):
            for k in range(n): F.append((i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k)); M.append(side)
        if hole is None: F += [tuple(reversed(ring(0))), tuple(ring(2))]; M += [side, mat]
        else:
            H = np.array(hole, float)
            if np.sum(H[:, 0] * np.roll(H[:, 1], -1) - np.roll(H[:, 0], -1) * H[:, 1]) < 0: H = H[::-1]
            H = np.roll(H, -int(np.argmin(np.linalg.norm(H - P[0], axis=1))), 0)
            V += [at(H, 0), at(H, depth - ch), at(inset(H, -ch), depth)]
            for i in (3, 4):
                for k in range(n): F.append((i * n + (k + 1) % n, i * n + k, (i + 1) * n + k, (i + 1) * n + (k + 1) % n)); M.append(side)
            for k in range(n):
                k1 = (k + 1) % n; F += [(2 * n + k, 2 * n + k1, 5 * n + k1, 5 * n + k), (k1, k, 3 * n + k, 3 * n + k1)]; M += [mat, side]
        return s.shell(np.concatenate(V), F, M)

    def lathe(s, prof, mat, o=(0, 0, 0), ax=(0, 0, 1), seg=20, flute=0, fd=0.06, up=None):
        """Body of revolution prof = [(distance along ax, radius)]; mat may be a list per profile segment. flute: number of
        grip flutes of relative depth fd."""
        o = np.array(o, float); ax = unit(ax); a, b = perp(ax)
        if up is not None: b = unit(np.array(up, float) - ax * np.dot(up, ax)); a = np.cross(b, ax)
        seg = max(seg, flute * 4); t = np.arange(seg) * 2 * np.pi / seg; V, F, M = [], [], []
        for d, r in prof:
            rr = r * (1 - (fd * (0.5 - 0.5 * np.cos(flute * t)) if flute and r > 0 else 0)) * np.ones(seg)
            V.append(o + ax * d + rr[:, None] * (np.cos(t)[:, None] * a + np.sin(t)[:, None] * b))
        for i in range(len(prof) - 1):
            for k in range(seg): F.append((i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k)); M.append(mat[i] if isinstance(mat, list) else mat)
        n = len(prof) - 1; F += [tuple(reversed(range(seg))), tuple(n * seg + k for k in range(seg))]; M += [mat[0], mat[-1]] if isinstance(mat, list) else [mat] * 2
        return s.shell(np.concatenate(V), F, M)

    def cyl(s, p0, p1, r, mat, r1=None, seg=16, ch=0.0006, **k):
        p0, p1 = np.array(p0, float), np.array(p1, float); D = np.linalg.norm(p1 - p0); r1 = r if r1 is None else r1; c = min(ch, D * .3, r * .4, r1 * .4)
        return s.lathe([(0, r - c), (c, r), (D - c, r1), (D, r1 - c)], mat, p0, p1 - p0, seg, **k)

    def tube(s, pts, r, mat, seg=10, n=6, flat=None, up=(0, 1, 0)):
        """Tube through pts (smoothed when n > 1); r number or list per input point. flat = (ry, rz): an oval / bar section,
        the first radius along `up`."""
        P = np.array(smooth_path(pts, n) if n > 1 else pts, float); N = len(P)
        R = np.interp(np.linspace(0, 1, N), np.linspace(0, 1, len(r)), r) if isinstance(r, (list, tuple)) else np.full(N, float(r))
        t = np.arange(seg) * 2 * np.pi / seg; V = []; prev = None
        for i, p in enumerate(P):
            d = unit(P[min(i + 1, N - 1)] - P[max(i - 1, 0)])
            if flat: b = np.array(up, float); b = unit(b - d * (b @ d)); a = np.cross(b, d)
            else: a = perp(d)[0] if prev is None else unit(prev - d * (prev @ d)); prev = a; b = np.cross(d, a)
            if flat:
                e = 0.45; ca, sa = np.cos(t), np.sin(t); V.append(p + flat[1] * (np.sign(ca) * abs(ca) ** e)[:, None] * a + flat[0] * (np.sign(sa) * abs(sa) ** e)[:, None] * b)
            else: V.append(p + R[i] * (np.cos(t)[:, None] * a + np.sin(t)[:, None] * b))
        F = [(i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k) for i in range(N - 1) for k in range(seg)]
        return s.shell(np.concatenate(V), F + [tuple(reversed(range(seg))), tuple((N - 1) * seg + k for k in range(seg))], mat)

    def coil(s, pts, R, r, turns, mat, seg=6):
        """Coiled cord / spring of radius R round a smooth path."""
        C = np.array(smooth_path(pts, 12)); D = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; n = int(turns * 10); Q = []; prev = None
        for k in range(n + 1):
            q = D[-1] * k / n; p = np.array([np.interp(q, D, C[:, i]) for i in range(3)]); h = D[-1] * 0.02
            d = unit(np.array([np.interp(min(q + h, D[-1]), D, C[:, i]) - np.interp(max(q - h, 0), D, C[:, i]) for i in range(3)]))
            a = perp(d)[0] if prev is None else unit(prev - d * (prev @ d)); prev = a; w = 2 * np.pi * turns * k / n
            Q.append(p + R * (math.cos(w) * a + math.sin(w) * np.cross(d, a)))
        return s.tube(Q, r, mat, seg, n=1)

    def screw(s, p, n, r=0.0028, mat="steel"):
        """Domed screw head on a surface."""
        return s.lathe([(0, r), (r * .35, r), (r * .6, r * .7), (r * .62, r * .16)], mat, p, n, 10)

    def decal(s, name, c, right, up, scale=1.0):
        """Small painted label (layout.DECALS) floating 0.2 mm above a surface at c."""
        _, w, h, *_ = L.DECALS[name]; x, y, pw, ph = L.decal_rects()[name]; r = unit(right) * w * scale / 2000; u = unit(up) * h * scale / 2000; c = np.array(c, float); N = L.DECAL_ATLAS
        b = len(s.f); W = [c - r - u, c + r - u, c + r + u, c - r + u]; uv = [(x / N, 1 - (y + ph) / N), ((x + pw) / N, 1 - (y + ph) / N), ((x + pw) / N, 1 - y / N), (x / N, 1 - y / N)]
        s.v += W; k = len(s.v) - 4; s.f.append((k, k + 1, k + 2, k + 3)); s.m.append("decal"); s.uv[b] = uv; return s

    def plate(s, key):
        """Painted face of a layout surface (its own atlas): one quad."""
        S = L.SURFACES[key]; c = [(0, 0), (S["W"], 0), (S["W"], S["H"]), (0, S["H"])]; b = len(s.f); k = len(s.v)
        W = [np.array(L.point(S, *q)) for q in c]; q = [0, 1, 2, 3]
        if np.cross(W[1] - W[0], W[2] - W[0]) @ np.array(S["N"]) < 0: q = q[::-1]
        s.v += W; s.f.append(tuple(k + i for i in q)); s.m.append("plate"); s.uv[b] = [L.plate_uv(key, *c[i]) for i in q]; return s


def surf_frame(key, s, t, off=0.0):
    """Frame of a control on a layout surface: a = along R (right), b = along U (up / forward), c = out of the panel."""
    S = L.SURFACES[key]; return (L.point(S, s, t, off), S["R"], S["U"], S["N"])


def rrect(w, h, r, n=4, cx=0.0, cy=0.0):
    """Rounded rectangle outline."""
    return [(cx + sx * (w / 2 - r) + r * math.cos(a0 + math.pi / 2 * k / n), cy + sy * (h / 2 - r) + r * math.sin(a0 + math.pi / 2 * k / n))
            for sx, sy, a0 in ((1, 1, 0), (-1, 1, math.pi / 2), (-1, -1, math.pi), (1, -1, 1.5 * math.pi)) for k in range(n + 1)]
