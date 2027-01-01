"""Procedural PBR textures of the Su-57 exterior, painted in 3D.

build_exterior.py writes su57_uv.npz: every triangle's UVs with its 3D position. This script rasterises that into a
position map per texture sheet, so each texel knows where on the aircraft it lies, and then paints by position:
  * the serial-style pixel camouflage (masks in tools/exterior/camo, read off photos; see SU57/Docs/CREDITS.md),
  * panel lines, fasteners, doors, stencils and markings drawn as plain top / bottom / side / fin views,
  * wear: panel-to-panel tone, streaks along the airflow, grime at gaps, bare hot metal around the engines.
Sheets: SU57_Airframe (su57_airframe_*) = fuselage, booms, ducts, frames; SU57_Wings (su57_wings_*) = flying surfaces,
fairings. Maps: _diff (sRGB), _RoughMet (R = occlusion, G = roughness, B = metallic), _nrm (OpenGL +Y). DDS with mipmaps.
Usage: python tools/exterior/make_textures.py [size=4096] [--default-only]     (after build_exterior.py)
"""
import os, sys, struct, time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # tools/
from common import paths
from exterior import geometry as G

SHEETS = {"SU57_Airframe": "su57_airframe", "SU57_Wings": "su57_wings"}
HERE = os.path.dirname(os.path.abspath(__file__)); CAMO = os.path.join(HERE, "camo")
OUT, PREV = paths.LIVERY, paths.LIVERY_PREVIEW

# ---------------------------------------------------------------- DDS with mipmaps
def save_dds(path, img, fmt):
    """fmt DXT1, DXT5 or RAW (uncompressed, for dark gradients). PIL writes one level; chain the levels ourselves so that DCS does not shimmer at distance."""
    import io
    levels, im = [], img
    while True:
        b = io.BytesIO(); w, h = im.size; p = im
        if w % 4 or h % 4: p = im.resize((max(4, w), max(4, h)))
        p.convert("RGB" if fmt == "DXT1" else "RGBA").save(b, "DDS", **({} if fmt == "RAW" else {"pixel_format": fmt})); raw = b.getvalue(); levels.append(raw[128:])
        if len(levels) == 1: head = bytearray(raw[:128])
        if w <= 4 and h <= 4: break
        im = im.resize((max(1, w // 2), max(1, h // 2)), Image.BOX)
    struct.pack_into("<I", head, 8, struct.unpack_from("<I", head, 8)[0] | 0x20000); struct.pack_into("<I", head, 28, len(levels))
    struct.pack_into("<I", head, 108, struct.unpack_from("<I", head, 108)[0] | 0x400008)
    for k in range(20):                                       # a viewer or virus scanner can hold the old file for a moment
        try:
            with open(path, "wb") as f: f.write(bytes(head)); [f.write(l) for l in levels]
            break
        except OSError:
            if k == 19: raise
            time.sleep(.5)

# ---------------------------------------------------------------- UV -> position map
def rasterise(U, attrs, idx, N):
    """Interpolated per-corner attributes and the triangle's part index for every texel centre inside a triangle."""
    out = [np.zeros((N, N, 3), np.float32) for _ in attrs]; part = np.full((N, N), -1, np.int16)
    px = np.stack([U[..., 0] * N - .5, (1 - U[..., 1]) * N - .5], -1)
    lo = np.floor(px.min(1)).astype(int); hi = np.ceil(px.max(1)).astype(int); span = (hi - lo).max(1) + 1
    size = 2 ** np.ceil(np.log2(np.maximum(span, 2))).astype(int)
    a, b, c = px[:, 0], px[:, 1], px[:, 2]; det = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    for s in np.unique(size):
        I = np.nonzero((size == s) & (np.abs(det) > 1e-9))[0]; gy, gx = np.mgrid[0:s, 0:s]; gx, gy = gx.ravel(), gy.ravel()
        for k in range(0, len(I), max(1, 4_000_000 // (s * s))):
            t = I[k:k + max(1, 4_000_000 // (s * s))]; X = lo[t, 0:1] + gx; Y = lo[t, 1:2] + gy
            dx, dy = X - a[t, 0:1], Y - a[t, 1:2]; d = det[t, None]
            w1 = (dx * (c[t, 1:2] - a[t, 1:2]) - dy * (c[t, 0:1] - a[t, 0:1])) / d; w2 = (dy * (b[t, 0:1] - a[t, 0:1]) - dx * (b[t, 1:2] - a[t, 1:2])) / d
            ok = (w1 >= -1e-3) & (w2 >= -1e-3) & (w1 + w2 <= 1.001) & (X >= 0) & (Y >= 0) & (X < N) & (Y < N)
            r, q = np.nonzero(ok); T, x, y = t[r], X[r, q], Y[r, q]; u1, u2 = w1[r, q, None], w2[r, q, None]
            for o, A in zip(out, attrs): o[y, x] = A[T, 0] * (1 - u1 - u2) + A[T, 1] * u1 + A[T, 2] * u2
            part[y, x] = idx[T]
    return out, part

# ---------------------------------------------------------------- drawings: orthographic views, metres -> pixels
Q = 220                                               # px per metre
FC = np.radians(G.FIN["cant"])
class View:
    """Line work and markings of one view. a = 10.2 - x (aft), b = the other axis from b0."""
    def __init__(s, a_len, b0, b1):
        s.b0, s.w, s.h = b0, int(a_len * Q), int((b1 - b0) * Q)
        s.H = Image.new("L", (s.w, s.h), 0); s.dh = ImageDraw.Draw(s.H)              # depth of gaps and lines
        s.R = Image.new("L", (s.w, s.h), 0); s.dr = ImageDraw.Draw(s.R)              # fasteners
        s.C = Image.new("RGBA", (s.w, s.h), (0, 0, 0, 0)); s.dc = ImageDraw.Draw(s.C)  # stencils, markings (all liveries)
        s.K = Image.new("I", (s.w, s.h), 0); s.dk = ImageDraw.Draw(s.K); s.n = 0      # panel ids (tone variation)
        s.D = Image.new("L", (s.w, s.h), 0); s.dd = ImageDraw.Draw(s.D)              # dielectric (radome) paint
        s.rng = np.random.default_rng(int(a_len * 100 + b1 * 10))
    def p(s, x, b): return ((10.2 - x) * Q, (b - s.b0) * Q)
    def line(s, pts, w=.0045, d=100): s.dh.line([s.p(*q) for q in pts], fill=d, width=max(1, round(w * Q)), joint="curve")
    def rivets(s, pts, step=.045, r=.0045, off=0.0):
        for (x0, b0), (x1, b1) in zip(pts, pts[1:]):
            L = np.hypot(x1 - x0, b1 - b0); n = max(int(L / step), 1); nx, nb = -(b1 - b0) / (L + 1e-9) * off, (x1 - x0) / (L + 1e-9) * off
            for t in (np.arange(n) + .5) / n:
                q = s.p(x0 + (x1 - x0) * t + nx, b0 + (b1 - b0) * t + nb); e = r * Q; s.dr.ellipse([q[0] - e, q[1] - e, q[0] + e, q[1] + e], fill=255)
    def panel(s, pts, w=.0045, d=95, riv=True, tone=True):
        P = list(pts) + [pts[0]]
        if tone: s.n += 1; s.dk.polygon([s.p(*q) for q in pts], fill=s.n)
        s.line(P, w, d)
        if riv:
            c = np.mean(pts, 0); s.rivets([tuple(c + (np.array(q) - c) * (1 - .035 / max(np.linalg.norm(np.array(q) - c), .05))) for q in P])
    def rect(s, x0, x1, b0, b1, **k): s.panel([(x0, b0), (x1, b0), (x1, b1), (x0, b1)], **k)
    def hexa(s, x, b, r, **k): s.panel([(x + r * np.cos(a), b + r * np.sin(a)) for a in np.arange(6) * np.pi / 3], **k)
    def seam(s, pts, w=.005, d=110): s.line(pts, w, d); s.rivets(pts, off=.022); s.rivets(pts, off=-.022)
    def poly(s, pts, rgba): s.dc.polygon([s.p(*q) for q in pts], fill=rgba)
    def cline(s, pts, rgba, w=.008): s.dc.line([s.p(*q) for q in pts], fill=rgba, width=max(1, round(w * Q)))
    def text(s, x, b, t, h, rgba, up=-1, mirror=False, outline=None, slant=0.0, face="arial.ttf", ow=.13):
        """Text of height h centred at (x, b). The views run aft to the right: mirror=True for surfaces read with
        the nose on the right (right side). up = +1 when b grows upwards, so the image has to be flipped."""
        k = 4; f = font(int(h * Q * k * 1.35), face); bb = f.getbbox(t, anchor="mm"); W, Hh = int((bb[2] - bb[0]) * 1.4) + 8, int((bb[3] - bb[1]) * 1.6) + 8
        def mask(sw=0):
            m = Image.new("L", (W, Hh), 0); ImageDraw.Draw(m).text((W / 2, Hh / 2), t, font=f, fill=255, anchor="mm", stroke_width=sw)
            if slant: m = m.transform(m.size, Image.AFFINE, (1, slant, -slant * Hh / 2, 0, 1, 0), Image.BICUBIC)
            if up > 0: m = m.transpose(Image.FLIP_TOP_BOTTOM)
            if mirror: m = m.transpose(Image.FLIP_LEFT_RIGHT)
            return m.resize((max(1, W // k), max(1, Hh // k)), Image.LANCZOS)
        q = s.p(x, b); at = (int(q[0] - W // k / 2), int(q[1] - Hh // k / 2))
        if outline:
            s.C.paste(Image.new("RGBA", (W // k, Hh // k), outline), at, mask(int(h * Q * k * ow)))
        if rgba is not None: s.C.paste(Image.new("RGBA", (W // k, Hh // k), rgba), at, mask())
    DIG = {"0": [[(0, 0), (1, 0), (1, 1), (0, 1), (0, 0)]], "5": [[(1, 1), (0, 1), (0, .55), (1, .55), (1, 0), (0, 0)]], "4": [[(.86, 0), (.86, 1), (.56, 1), (0, .40), (0, .26), (1, .26)]]}
    def number(s, x, b, t, h, inner, edge, right=False):
        """Outlined square digits (the serial jets' style), centred; right = read with the nose on the right."""
        w, gap_ = h * .62, h * .33; W = len(t) * w + (len(t) - 1) * gap_
        for wd, col in ((h * .22, edge), (h * .10, inner)):
            for i, ch in enumerate(t):
                for L_ in s.DIG[ch]:
                    q = [(x + (-1 if right else 1) * (W / 2 - i * (w + gap_) - u * w), b - h / 2 + v * h) for u, v in L_]
                    e = wd / 2; s.cline(q, col, wd)
                    for a_, b_ in q: s.poly([(a_ - e, b_ - e), (a_ + e, b_ - e), (a_ + e, b_ + e), (a_ - e, b_ + e)], col)
    def stencil(s, x, b, w=.16, lines=2, rgba=(60, 62, 66, 190), up=-1, mirror=False):
        words = ["НЕ СТАНОВИТЬСЯ", "ОТКР. ЗАКР.", "ГИДРО 280", "ШТУЦЕР", "СЛИВ ТОПЛИВА", "КОНТРОЛЬ", "ЗАЗЕМЛЕНИЕ", "НЕ БРАТЬСЯ"]
        for i in range(lines): s.text(x, b + up * -.028 * (i - (lines - 1) / 2) * -1, str(s.rng.choice(words)), w * .11, rgba, up, mirror)
    def mark(s, x, b, k=.045, rgba=(178, 70, 62, 130)):
        s.cline([(x - k, b - k), (x + k, b + k)], rgba, .010); s.cline([(x - k, b + k), (x + k, b - k)], rgba, .010)
    def hazard(s, x, b, r=.024):
        q = s.p(x, b); e = r * Q; s.dc.ellipse([q[0] - e, q[1] - e, q[0] + e, q[1] + e], fill=(150, 88, 48, 255))
        for a in (30, 150, 270): s.dc.pieslice([q[0] - e * .8, q[1] - e * .8, q[0] + e * .8, q[1] + e * .8], a - 28, a + 28, fill=(120, 26, 22, 255))
    def star(s, x, b, r, up, low_vis=False):
        P = lambda k: [s.p(x + (r * k if i % 2 == 0 else r * k * .392) * np.sin(i * np.pi / 5), b + up * (r * k if i % 2 == 0 else r * k * .392) * np.cos(i * np.pi / 5)) for i in range(10)]
        if low_vis: s.dc.polygon(P(1.0), fill=(92, 98, 104, 255)); s.dc.polygon(P(.78), fill=(124, 130, 136, 255)); return
        s.dc.polygon(P(1.30), fill=(150, 20, 28, 255)); s.dc.polygon(P(1.23), fill=(240, 240, 236, 255)); s.dc.polygon(P(1.0), fill=(150, 14, 24, 255))

_fonts = {}
def font(size, face="arial.ttf"):
    if (size, face) not in _fonts:
        try: _fonts[size, face] = ImageFont.truetype(face, size)
        except OSError: _fonts[size, face] = ImageFont.load_default(size)
    return _fonts[size, face]

def views():
    """All line work, once: top, bottom, left / right side, fin outer / inner faces."""
    T, B = View(20.6, -7.4, 7.4), View(20.6, -7.4, 7.4); SL, SR = View(20.6, -1.3, 1.8), View(20.6, -1.3, 1.8); FO, FI = View(20.6, -.2, 2.2), View(20.6, -.2, 2.2)
    wle = lambda z: G.WING.edge("le", G.wing_eta(z))[0]; wte = lambda z: G.WING.edge("te", G.wing_eta(z))[0]
    for V, top in ((T, True), (B, False)):
        for s in (1, -1):
            m = lambda *P: [(x, s * z) for x, z in P]
            tip = 6.40; V.line(m((wle(tip) + .02, tip), (wte(tip) - .02, tip)), .007, 170); V.rivets(m((wle(tip), tip), (wte(tip), tip)), off=.03); V.rivets(m((wle(tip), tip), (wte(tip), tip)), off=-.03)
            V.dd.polygon([V.p(*q) for q in m((wle(tip) + .1, tip), (wte(tip) - .1, tip), (-6.1, 7.3), (-4.0, 7.3))], fill=255)
            V.line(m((-4.85, 6.60), (-5.25, 6.60), (-5.18, 6.85), (-4.85, 6.85), (-4.85, 6.60)), .005, 90)
            spar = lambda f: (lambda z: wle(z) + (np.interp(z, G.FLAP_HINGE[:, 0], G.FLAP_HINGE[:, 1]) - wle(z)) * f)
            for f_, lo, hi in ((.36, 3.05, 6.25), (.66, 3.05, 6.25)): V.seam(m(*[(spar(f_)(z), z) for z in np.linspace(lo, hi, 8)]))
            for z in (3.55, 4.25, 4.95, 5.70): V.seam(m((wle(z) - .85 * (1 - (z - 3) / 6), z), (spar(1.0)(z) + .03, z)), .005, 120)
            V.line(m(*[(x + .02, z) for z, x in G.FLAP_HINGE]), .006, 200)
            for x, z, a, b in ((-3.0, 3.75, .36, .22), (-3.9, 4.6, .30, .18), (-4.4, 5.3, .24, .15), (-4.55, 3.8, .34, .24), (-2.2, 3.45, .24, .16)):
                V.panel(m((x + a / 2, z - b / 2), (x - a / 2, z - b / 2), (x - a / 2, z + b / 2), (x + a / 2, z + b / 2)), .005, 120)
            for x, z in ((-3.45, 4.1), (-4.9, 4.9), (-2.7, 3.3), (-4.2, 5.85)): V.hexa(x, s * z, .085)
            V.stencil(-3.2, s * 4.45, mirror=s > 0); V.stencil(-4.7, s * 5.0, mirror=s > 0)
            for x, z in ((-2.6, 3.9), (-4.1, 5.0), (-5.0, 3.6)): V.mark(x, s * z, .035, (170, 60, 55, 130))
            # stabiliser and LEVCON
            P = G.STAB; V.seam([(q[0], s * q[1]) for q in (P.point(e, .30 + .1 * e) for e in np.linspace(.08, .95, 6))]); V.seam([(q[0], s * q[1]) for q in (P.point(e, .72) for e in np.linspace(.05, .95, 6))], .005, 110)
            for e in (.33, .66): V.line([(q[0], s * q[1]) for q in (P.point(e, k) for k in (.08, .95))], .005, 110)
            V.mark(*(lambda q: (q[0], s * q[1]))(P.point(.55, .5)), .04, (170, 60, 55, 170)); q = P.point(.2, .45); V.hexa(q[0], s * q[1], .10)
            P = G.LEVCON; V.seam([(q[0], s * q[1]) for q in (P.point(e, .42) for e in np.linspace(.03, .97, 6))]); V.rivets([(q[0], s * q[1]) for q in (P.point(e, .9) for e in np.linspace(.03, .97, 6))])
            q = P.point(.55, .68); V.mark(q[0], s * q[1], .035); V.stencil(q[0] - .3, s * q[1], mirror=s > 0)
        for s in (1, -1): V.dd.polygon([V.p(x, s * z) for x, z in ((wle(3.16) + .1, 3.16), (wle(4.90) + .1, 4.90), (wle(4.90) - .16, 4.90), (wle(3.16) - .16, 3.16))], fill=150)      # L-band array in the wing's leading edge
        # leading-edge strips of LEVCON and stabiliser tips in radome paint (bottom photo)
        for s in (1, -1):
            P = G.LEVCON; q0 = [P.point(e, .0) for e in (0, 1)]; q1 = [P.point(e, .13) for e in (1, 0)]
            V.dd.polygon([V.p(x + (.1 if i < 2 else 0), s * z) for i, (x, z) in enumerate(q0 + q1)], fill=150)
    # ---- top of the body
    for x in (4.05, 2.75, 1.35, -.10, -1.55, -3.0): hw = min(G.fuselage_halfwidth(x) - .05, 2.75); T.seam([(x, -hw), (x, hw)], .004, 75)
    for z in (.62, 2.05):
        for s in (1, -1): T.seam([(x, s * z) for x in np.linspace(3.2 if z < 1 else 1.7, -4.55, 12)])
    for s in (1, -1):
        for x in (-1.9, -3.15): T.cline([(x, s * .72), (x, s * 2.0)], (150, 166, 170, 120), .010)
        for x, z in ((3.4, .5), (.6, .35), (-1.0, .3), (-2.5, .3), (-4.0, .3), (-3.6, 2.3), (.2, 2.45)): T.hexa(x, s * z, .075)
        for x, z in ((.75, 1.0), (-.8, 1.4), (-2.3, 1.4), (-3.8, 1.4)): T.stencil(x, s * z, rgba=(196, 200, 202, 150), mirror=s > 0)
        for x, z in ((-.35, .55), (-1.95, .9), (-3.1, .9), (1.5, .85)): T.cline([(x, s * z), (x - .16, s * (z + .03))], (214, 218, 218, 200), .014)
        for x, z, e, g in ((-2.0, 1.12, 9, (150, 158, 158, 255)), (.2, .95, 7, (150, 158, 158, 255))): q = T.p(x, s * z); T.dc.ellipse([q[0] - e, q[1] - e, q[0] + e, q[1] + e], fill=g)
        hx = lambda x0, z0, e: [(x0 + e * np.cos(a), s * z0 + e * np.sin(a)) for a in np.arange(6) * np.pi / 3]
        T.poly(hx(-4.42, 1.44, .115), (38, 44, 48, 255)); T.poly(hx(-4.42, 1.44, .10), (152, 156, 148, 255)); T.poly([(-4.16, s * 1.40), (-4.20, s * 1.50), (-4.33, s * 1.52), (-4.33, s * 1.45), (-4.25, s * 1.40)], (22, 25, 27, 255))
        for k in range(4): T.poly([(4.92 - .10 * k, s * .30), (4.87 - .10 * k, s * .30), (4.84 - .10 * k, s * .46), (4.89 - .10 * k, s * .46)], (22, 26, 30, 255))
        T.poly([(-5.08, s * 2.10), (-5.18, s * 2.28), (-6.02, s * 2.28), (-6.02, s * 2.08)], (206, 204, 192, 255)); T.poly([(-5.18, s * 2.13), (-5.24, s * 2.24), (-5.62, s * 2.24), (-5.62, s * 2.12)], (14, 15, 16, 255))
    for x, z in ((3.05, 0), (-2.0, 0), (-3.55, 1.40), (-3.55, -1.40)):                  # fuel fillers: dashed red circles
        for a in np.arange(10) * np.pi / 5: T.cline([(x + .10 * np.cos(q), z + .10 * np.sin(q)) for q in (a, a + .2, a + .4)], (168, 52, 48, 230), .012)
    for s in (1, -1):                                                                   # equipment bay covers on the shoulders; outlet mesh in the left one only
        c = .06; T.panel([(1.62, s * (1.38 + c)), (1.62 - c, s * 1.38), (.98 + c, s * 1.38), (.98, s * (1.38 + c)), (.98, s * (1.80 - c)), (.98 + c, s * 1.80), (1.62 - c, s * 1.80), (1.62, s * (1.80 - c))])
        T.poly([(4.12, s * .24), (3.92, s * .24), (3.90, s * .36), (4.10, s * .36)], (24, 27, 30, 255))      # avionics cooling outlets beside the satellite antenna
    T.poly([(1.46, -1.46), (1.10, -1.46), (1.16, -1.72), (1.52, -1.72)], (30, 33, 35, 255))
    for i in range(6):
        for j in range(4): x, z = 1.455 - i * .058 + j * .012, -1.485 - j * .062; T.poly([(x, z), (x - .02, z - .016), (x, z - .032), (x + .02, z - .016)], (108, 112, 112, 255))
    T.rect(.75, .38, -.98, -.76); T.poly([(.73, -.96), (.40, -.96), (.40, -.78), (.73, -.78)], (120, 112, 100, 255))
    for x0, x1, a in ((-6.0, -7.4, .32),): T.panel([(x0, -a), (x1, -a), (x1, a), (x0, a)])
    PL = [(-7.74, -.27), (-8.64, -.27), (-8.68, -.12), (-8.68, .10), (-8.65, .18), (-7.74, .18)]; T.poly(PL, (124, 130, 132, 255)); T.line(PL + PL[:1]); T.poly([(-8.2, -.58), (-8.6, -.58), (-8.6, -.42), (-8.2, -.42)], (104, 110, 112, 255)); T.poly([(-8.2, .30), (-8.6, .30), (-8.6, .46), (-8.2, .46)], (104, 110, 112, 255)); B.poly([(-8.2, -.10), (-8.6, -.10), (-8.6, .10), (-8.2, .10)], (104, 110, 112, 255)); T.poly([(-9.42 + .10 * np.cos(a), .10 * np.sin(a)) for a in np.arange(6) * np.pi / 3], (190, 192, 186, 255)); T.poly([(-8.72, .21), (-9.09, .21), (-9.09, .29), (-8.72, .29)], (58, 64, 66, 255))
    # ---- belly
    for x in (7.65, 6.35, 5.65, 3.0): hw = min(G.fuselage_halfwidth(x) - .05, .9); B.seam([(x, -hw), (x, hw)])
    B.line([(2.55, 0), (-7.45, 0)], .005, 130)
    for s in (1, -1):
        for x in (-.55, -1.75, -3.2): B.seam([(x, s * .70), (x, s * 1.72)], .006, 140)
        for x0, x1, a, b in ((-1.0, -1.6, .95, 1.6), (-1.95, -2.6, .95, 1.65), (-3.35, -4.0, .95, 1.75)):
            c = .09; B.panel([(x0, s * (a + c)), (x0 - c, s * a), (x1 + c, s * a), (x1, s * (a + c)), (x1, s * (b - c)), (x1 + c, s * b), (x0 - c, s * b), (x0, s * (b - c))])
        for x0, x1 in ((2.55, -2.12), (-2.78, -7.44)):                           # serrated outline around the main bays (the doors are real panels)
            n = 4; B.line([(x0 + (.11 if k % 2 else 0), s * .58 * k / n) for k in range(n + 1)] + [(x1 - (.11 if k % 2 else 0), s * .58 * (n - k) / n) for k in range(n + 1)], .007, 170)
        for P in (G.GEAR_OUT, G.GEAR_IN): B.line([(x, s * z) for x, z in P], .006, 170)
        for k in (0, -1): B.line([(G.GEAR_OUT[k, 0], s * G.GEAR_IN[k, 1]), (G.GEAR_OUT[k, 0], s * G.GEAR_OUT[k, 1])], .006, 170)
        for P in (G.LENS_IN, G.LENS_OUT): B.line([(x, s * z) for x, z in P], .005, 110)
        for x in (1.505, -1.475): B.line([(x, s * 2.49), (x, s * (G.f(G.LENS_OUT, x) - .02))], .006, 170)
        B.line([(4.125, 0), (4.125, s * .31), (3.555, s * .31), (3.555, 0)], .006, 170)
        for i in range(4):                                                          # bleed grid under the intake trunk
            for j in range(0): x, z = .06 - i * .10, 1.30 + j * .125; B.poly([(x, s * z), (x - .06, s * z), (x - .06, s * (z + .085)), (x, s * (z + .085))], (96, 97, 98, 235))
        B.poly([(-1.50, s * .24 - .05), (-1.88, s * .24 - .05), (-1.88, s * .24 + .05), (-1.50, s * .24 + .05)], (10, 10, 11, 255)); B.line([(-1.49, s * .24 - .06), (-1.89, s * .24 - .06), (-1.89, s * .24 + .06), (-1.49, s * .24 + .06), (-1.49, s * .24 - .06)], .008, 200)
        for x, z in ((6.9, .28), (5.0, .32), (2.6, .30), (-3.9, .33), (-6.6, .25)): B.hexa(x, s * z, .07)
        for x, z in ((4.6, .45), (2.4, .4), (-2.9, 1.2), (-.9, .33), (-5.0, .3)): B.stencil(x, s * z, mirror=s < 0, rgba=(150, 154, 160, 170))
        for x, z in ((7.95, .22), (-9.1, .13), (-9.3, .02)): B.hazard(x, s * z, .035)
        B.dd.polygon([B.p(x, s * z) for x, z in ((8.0, .40), (7.75, .62), (7.05, .70), (6.80, .55), (6.95, .40), (7.75, .30))], fill=255)
        B.star(-4.66, s * 5.86, .34, s)
    B.cline([(-3.3, 0.02), (-5.3, .02)], (176, 178, 170, 255), .018); B.dc.ellipse([B.p(5.35, 0)[0] - 12, B.p(5.35, 0)[1] - 12, B.p(5.35, 0)[0] + 12, B.p(5.35, 0)[1] + 12], fill=(12, 12, 13, 255))
    # ---- sides
    for V, mir in ((SL, False), (SR, True)):
        for x in (7.65, 6.75, 5.75, 4.85, 3.85, 3.05): V.seam([(x, -.62), (x, float(G.section_surfaces(x, np.array([0.]))[0][0]))])
        V.seam([(8.35, -.07), (3.2, -.055)], .005, 120)
        for x0, x1, a, b in ((7.5, 6.9, -.40, -.14), (6.55, 5.95, -.42, -.13), (5.55, 5.05, -.40, -.14), (4.65, 4.05, -.42, -.13), (7.45, 6.95, .02, .22), (6.5, 6.0, .02, .24), (5.6, 5.1, .03, .30), (4.0, 3.4, .02, .22)): V.rect(x0, x1, a, b, w=.005, d=130)
        for x, y in ((6.7, .10), (5.35, .45), (4.4, -.28)): V.hexa(x, y, .06)
        for x, y in ((7.2, -.27), (5.3, -.27), (4.35, -.05), (6.25, -.30), (3.6, .12)): V.stencil(x, y, up=1, mirror=mir)
        for x, y in ((5.85, -.05), (4.75, .08)): V.mark(x, y, .028)
        V.panel([(4.62, .30), (4.40, .30), (4.38, .44), (4.60, .44)]); V.poly([(4.57, .325), (4.44, .325), (4.43, .415), (4.56, .415)], (52, 48, 40, 255))      # ultraviolet warning sensor, side
        V.hazard(8.05, -.02, .03)
        for k in range(0): V.poly([(3.42, .33 + .032 * k), (2.98, .33 + .032 * k), (2.95, .347 + .032 * k), (3.39, .347 + .032 * k)], (48, 52, 56, 255))
        V.poly([(5.95, .335), (5.80, .335), (5.80, .395), (5.95, .395)], (70, 76, 82, 255))
        V.panel([(7.95, -.30), (7.70, -.12), (7.02, -.12), (6.80, -.28), (6.98, -.46), (7.70, -.46)], .007, 120); V.poly([(7.95, -.30), (7.70, -.12), (7.02, -.12), (6.80, -.28), (6.98, -.46), (7.70, -.46)], (188, 203, 194, 255)); V.dd.polygon([V.p(x, y) for x, y in ((7.95, -.30), (7.70, -.12), (7.02, -.12), (6.80, -.28), (6.98, -.46), (7.70, -.46))], fill=255)
    # ---- fins
    F = G.FIN; fle = lambda h: F["root_x_le"] + h / F["height"] * (F["tip_x_le"] - F["root_x_le"]); fte = lambda h: F["root_x_te"] + h / F["height"] * (F["tip_x_te"] - F["root_x_te"])
    for V in (FO, FI):
        V.dd.polygon([V.p(*q) for q in ((fle(1.63) + .1, 1.63), (fte(1.63) - .1, 1.63), (-7.1, 2.2), (-5.8, 2.2))], fill=255)
        V.line([(fle(1.63), 1.63), (fte(1.63), 1.63)], .008, 190); V.rivets([(fle(1.63), 1.63), (fte(1.63), 1.63)], off=.03); V.rivets([(fle(1.63), 1.63), (fte(1.63), 1.63)], off=-.03)
        V.seam([(fle(h) - .28, h) for h in (.03, 1.6)]); V.seam([(fte(h) + .42, h) for h in (.03, 1.6)])
        for h in (.42, .82, 1.22): V.seam([(fle(h) - .3, h), (fte(h) + .45, h)], .005, 110)
        V.rect(-5.7, -6.1, .12, .34); V.rect(-6.5, -6.9, 1.28, 1.5); V.hexa(-6.4, .6, .07)
    return dict(T=T, B=B, SL=SL, SR=SR, FO=FO, FI=FI)

# ---------------------------------------------------------------- liveries: (top/bottom light and dark, options)
def L(top_l, top_d, bot_l, bot_d, radome, **k): return dict(tl=top_l, td=top_d, bl=bot_l, bd=bot_d, rad=radome, **k)
LIVERIES = {
    "default": L((210, 208, 198), (45, 76, 92), (186, 184, 175), (78, 81, 95), (206, 213, 205), title="VKS pixel camouflage, 054", order=1, countries=("RUS",), bort="054", num="outline", camo="pixel"),
    "digital_grey": L((164, 171, 176), (94, 106, 116), (158, 161, 157), (98, 106, 113), (150, 158, 159), title="VKS pixel grey, red 52", cowl=True, order=2, countries=("RUS",), bort="52", num="red", camo="pixel"),
    "dark_grey_lowvis": L((92, 98, 106), (70, 76, 84), (124, 130, 136), (112, 118, 124), (112, 118, 122), title="Dark grey (low visibility)", order=3, countries=("RUS",), camo="splinter", seed=2, low=True),
    "arctic": L((224, 228, 230), (166, 174, 180), (214, 218, 220), (196, 202, 206), (206, 212, 212), title="Arctic white-grey splinter", order=4, countries=("RUS",), camo="splinter", seed=3),
    "t50_prototype": L((220, 224, 226), (84, 104, 134), (212, 218, 222), (200, 208, 214), (206, 200, 150), title="T-50 prototype, blue 51", order=5, countries=("RUS",), bort="51", num="blue", camo="core"),
    "aggressor_desert": L((186, 160, 122), (122, 96, 68), (170, 188, 200), (158, 176, 190), (178, 166, 138), title="Aggressor, desert, red 64", order=6, countries=None, bort="64", num="red", camo="pixel", low=True),
}

# x, z, half length, half width, colour
SENSORS = ((7.62, 0, .13, .12, (150, 148, 128, 255)), (7.12, 0, .15, .15, (34, 36, 38, 255)), (6.86, .12, .10, .09, (40, 42, 44, 255)), (6.90, -.17, .08, .08, (122, 126, 118, 255)), (5.92, 0, .15, .14, (44, 43, 40, 255)), (5.92, 0, .10, .09, (70, 66, 56, 255)), (5.66, .10, .06, .06, (122, 126, 118, 255)))
def markings(V, liv):
    """Livery-specific marks on copies of the marking layers."""
    import copy
    W = {}
    for k in V:
        v = copy.copy(V[k]); v.C = V[k].C.copy(); v.dc = ImageDraw.Draw(v.C); W[k] = v
    low = liv.get("low", False)
    for s in (1, -1):                                                              # bleed grilles behind the intakes, belly
        D = W["B"]; dk = (26, 28, 30, 255)
        if not liv.get("cowl"):                                                    # round cap in the bare-metal cowl
            H6 = lambda e: [(-5.12 + e * np.cos(a), s * 1.44 + e * np.sin(a)) for a in np.arange(6) * np.pi / 3 + np.pi / 6]; D.poly(H6(.185), (60, 58, 56, 255)); D.poly(H6(.17), (124, 122, 116, 255))
            for a in (0, 2.1, 4.2): q = D.p(-5.12 + .08 * np.cos(a), s * 1.44 + .08 * np.sin(a)); D.dc.ellipse([q[0] - 5, q[1] - 5, q[0] + 5, q[1] + 5], fill=(26, 25, 24, 255))
        if liv.get("cowl"):                                                        # production jet: a square of holes, small vents beside the bay
            D.poly([(.30, s * 1.08), (-.25, s * 1.08), (-.25, s * 1.62), (.30, s * 1.62)], (34, 36, 37, 255))
            for i in range(6):
                for j in range(6): x, z = .255 - i * .092, 1.12 + j * .092; D.poly([(x, s * z), (x - .024, s * z), (x - .024, s * (z + .024)), (x, s * (z + .024))], (128, 132, 128, 255))
            for i in range(4): x = .52 - i * .155; D.poly([(x, s * .74), (x - .13, s * .74), (x - .13, s * .84), (x, s * .84)], dk)
        elif liv.get("camo") in ("pixel", "core"):                                 # prototypes: slats
            for i in range(7): x = .62 - i * .105; D.poly([(x, s * 1.06), (x - .050, s * 1.06), (x - .050, s * 1.52), (x, s * 1.52)], dk)
    if liv.get("cowl"):                                                            # antennas and sensor windows under the nose (belly photo)
        D = W["B"]
        for x, z, a, b, c in SENSORS: D.poly([(x + a, z - b), (x - a, z - b), (x - a, z + b), (x + a, z + b)], c)
    for s in (1, -1): W["T"].star(-4.45, s * 5.60, .33, s, low)
    if low:
        for s in (1, -1): W["B"].star(-4.45, s * 5.70, .34, s, low)
    W["FO"].star(-6.20, .95, .21, 1, low)
    b, n = liv.get("bort"), liv.get("num")
    if b:
        fill, edge = dict(red=((178, 38, 40, 255), (232, 232, 228, 255)), blue=((44, 74, 142, 255), (236, 236, 232, 255)), outline=((50, 75, 86, 255), (186, 192, 192, 255)))[n]
        for k, m in (("SL", False), ("SR", True)):
            if n == "outline": W[k].number(4.155, .49, b, .268, fill, edge, m)
            else: W[k].text(3.95, .47, b, .27, fill, 1, m, edge, slant=.18)
        W["FO"].bort = (b, fill, edge, n)
    return W

def sample(im, a, b, order=1):
    A = np.asarray(im); h, w = A.shape[:2]; j, i = np.clip(a, 0, w - 1.001), np.clip(b, 0, h - 1.001)
    if order == 0: return A[np.round(i).astype(int).clip(0, h - 1), np.round(j).astype(int).clip(0, w - 1)]
    i0, j0 = i.astype(int), j.astype(int); fi, fj = (i - i0).astype(np.float32), (j - j0).astype(np.float32)
    if A.ndim == 3: fi, fj = fi[:, None], fj[:, None]
    A = A.astype(np.float32) if A.dtype != np.float32 else A
    return (A[i0, j0] * (1 - fj) + A[i0, j0 + 1] * fj) * (1 - fi) + (A[i0 + 1, j0] * (1 - fj) + A[i0 + 1, j0 + 1] * fj) * fi

def noise3(P, scale, seed, n=48):
    v = np.random.default_rng(seed).standard_normal((n, n, n)).astype(np.float32); q = (P / np.asarray(scale, np.float32)) % n
    i = q.astype(int); f = q - i; f = f * f * (3 - 2 * f); r = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                r = r + w * v[(i[:, 0] + dx) % n, (i[:, 1] + dy) % n, (i[:, 2] + dz) % n]
    return r

def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def paint_sheet(args):
    sheet, N, only_default = args; t0 = time.time(); base = SHEETS[sheet]
    d = np.load(os.path.join(paths.SHAPES_SRC, "su57_uv.npz")); U = d[sheet + "_U"]; names = [str(n) for n in d[sheet + "_names"]]
    (pos, nrm), part = rasterise(U, (d[sheet + "_P"], d[sheet + "_N"]), d[sheet + "_I"], N)
    e1, e2 = U[:, 1] - U[:, 0], U[:, 2] - U[:, 0]; g1, g2 = d[sheet + "_P"][:, 1] - d[sheet + "_P"][:, 0], d[sheet + "_P"][:, 2] - d[sheet + "_P"][:, 0]
    ppm = N * np.sqrt(np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]).sum() / np.linalg.norm(np.cross(g1, g2), axis=1).sum())
    M = part >= 0; P, Nn, K = pos[M], nrm[M], part[M]; del pos, nrm; Nn /= np.linalg.norm(Nn, axis=1, keepdims=True) + 1e-9
    x, y, z = P.T; az = np.abs(z)
    is_ = lambda *p: np.isin(K, [i for i, n in enumerate(names) if n.startswith(p)])
    fin, duct, frame, wing = is_("Fin_"), is_("Duct"), is_("Windscreen", "Canopy_Frame", "Canopy_Rail"), is_("Wing_", "Flaperon", "Stab", "LEVCON", "Fairing", "Door_Side", "Door_MainGear")
    V = views(); s = np.sign(z); s[s == 0] = 1
    # which drawing each texel uses
    h = (az - G.FIN["root_z"]) * np.sin(FC) + (y - G.FIN["y"]) * np.cos(FC); outer = (Nn[:, 2] * s) > 0
    side = ~fin & ~wing & (np.abs(Nn[:, 1]) < .62) & (x > 3.15) & (x < 9.3); up = Nn[:, 1] >= 0
    side |= is_('Fuselage') & (x > .95) & (x < 3.4) & (y > .10) & (Nn[:, 1] > 0) & (az < .97); up = np.where(wing, Nn[:, 1] > .25, up); sel = np.select([fin & outer, fin, side & (z < 0), side, up], [0, 1, 2, 3, 4], 5); keys = ["FO", "FI", "SL", "SR", "T", "B"]; bco = [h, h, y, y, z, z]
    def layer(W, attr, order=1, dim=None, dtype=np.float32):
        o = np.zeros((len(x), dim) if dim else len(x), dtype)
        for i, k in enumerate(keys):
            m = sel == i
            if m.any(): o[m] = sample(getattr(W[k], attr), (10.2 - x[m]) * Q, (bco[i][m] - W[k].b0) * Q, order)
        return o
    gap, riv, diel, pid = layer(V, "H") / 255, layer(V, "R") / 255, layer(V, "D") / 255, layer(V, "K", 0, dtype=np.int32)
    for a in (gap, riv, diel): a[duct] = 0
    # radome: slanted joint near x = 8.3; tail cone cap
    nose = smooth(8.27, 8.29, x + .10 * y); tail = smooth(-9.03, -9.05, x) * (az < .8); diel = np.maximum(diel, np.maximum(nose, np.where(wing | fin, 0, tail)))
    gap = np.maximum(gap, np.where((np.abs(x + .10 * y - 8.28) < .004) & ~wing & ~fin, .45, 0))
    gap = np.maximum(gap, np.where((np.abs(x + 9.04) < .006) & (az < .8) & ~wing & ~fin, .8, 0))
    # bare metal around the engines, with its ribs
    metal = is_("Barrel") | ~wing & ~fin & ~duct & ((x < G.BARREL_X) | (x < G.METAL_X) & (Nn[:, 1] < .1)) & (az > .88) & (az < 2.00) & ~is_("Boom", "Door", "Well"); rib_x = (G.BARREL_X - x)
    gap[metal] = 0; riv[metal] = 0; zone = metal & (rib_x < 1.75); ribs = np.where(zone, .5 + .5 * np.cos(2 * np.pi * rib_x / .066), 0).astype(np.float32); ang = np.arctan2(y, az - 1.44)
    AO = np.asarray(Image.open(os.path.join(paths.SHAPES_SRC, "bake", f"ao_{base[5:]}.png")).convert("L"), np.float32) / 255; AO = ndimage.zoom(ndimage.maximum_filter(AO, 3), N / AO.shape[0], order=1)[M]; AO = np.clip(.30 + .74 * AO, 0, 1)      # tools/exterior/bake_ao.py
    H = -gap * .0034 - riv * .0005 + ribs * .0022
    H[metal] -= .003 * ((np.abs(((rib_x[metal] - 1.75) / .42) % 1 - .5) > .485) & (rib_x[metal] > 1.7)) + .002 * (np.abs((ang[metal] / (np.pi / 8)) % 1 - .5) > .488)
    # intake lip gasket and hazard stripe
    lip = np.abs(x - G.intake_lip_x(np.clip(y, -.95, -.15), np.clip(az, .7, 2.0))) * .57; near = (az > .62) & (az < 2.1) & (y < -.12) & (y > -1.0) & (x < 2.2) & (x > .3) & ~wing
    face = near & ~duct & (lip < .03) & (Nn[:, 0] > .35); gasket = duct & (x > G.intake_lip_x(y, az) + .002) & ~duct; lipo = (G.intake_lip_x(y, az) - x) * .45; stripe = near & ~duct & ~wing & (lipo > .035) & (lipo < .080) & (Nn[:, 2] * s > .10) & (az > 1.5) & (y < -9)                    # (the dashes are geometry: build_exterior.add_small_parts)
    # noise, wear
    n1, n2 = noise3(P, (.9, .5, .5), 1), noise3(P, (.22, .12, .12), 2); streak, fine = noise3(P, (1.6, .05, .045), 3), noise3(P, (.030, .030, .030), 4)
    tone = np.random.default_rng(9).normal(0, 1, 4096).astype(np.float32)[(pid * 7 + sel * 131) % 4096] * (pid > 0)
    def spread(v, sg): f = np.zeros((N, N), np.float32); f[M] = v; w = ndimage.gaussian_filter(M.astype(np.float32), sg * ppm); return (ndimage.gaussian_filter(f, sg * ppm) / np.maximum(w, 1e-3))[M]
    dirt = np.clip(spread(gap, .018) * 2.2, 0, 1) * (.55 + .25 * n2).clip(.15, 1)
    soot = np.where(~wing & ~fin, smooth(-3.7, -4.4, x) * smooth(.60, .85, az) * (1 - smooth(2.0, 2.3, az)), 0) * .35
    wear = 1 + .042 * tone + .014 * n1 + .014 * n2 + .014 * streak + .008 * fine
    # satin paint over metal: skin panels differ a little in gloss, tilt and flatness, so reflections break up from panel to panel
    pick = lambda seed: np.random.default_rng(seed).normal(0, 1, 4096).astype(np.float32)[(pid * 7 + sel * 131) % 4096] * (pid > 0)
    rough = .43 + .035 * n1 + .030 * n2 + .035 * pick(21) + .020 * streak + .26 * dirt - .04 * diel; met = np.clip(.16 + .05 * pick(22) - .10 * dirt, 0, .3) * (1 - np.clip(diel, 0, 1))
    H = H - spread(gap, .014) * .0022 + np.where(duct, 0, .00055 * noise3(P, (.26, .22, .22), 31) + .00003 * fine); tilt = np.stack([pick(23), pick(24)], -1) * .011 * (~duct)[:, None]
    ao = 1 - np.clip(spread(gap, .008) * 1.2, 0, .55); depth = smooth(.2, -1.7, x); ao = np.where(duct, np.minimum(1 - .60 * depth, np.maximum(AO, .40)), ao * AO)
    # burnt bare metal: straw, brown and blue-grey patches, plates of different age, scuffs
    n5, n6, n7 = noise3(P, (.30, .5, .5), 5), noise3(P, (.10, .07, .07), 6), noise3(P, (.045, .030, .030), 7); heat = np.clip(.50 + .15 * n5 + .07 * n6 + .03 * n7 + .10 * noise3(P, (.016, .5, .5), 8), 0, 1)[:, None]
    kx, ka = np.floor(rib_x / np.where(rib_x > 1.75, .44, .58)).astype(int), np.floor(ang / (np.pi / 6)).astype(int); R_ = np.random.default_rng(3); plate = R_.normal(1, .06, 997)[(kx * 37 + ka * 11) % 997]; blue = R_.random(997)[(kx * 53 + ka * 29) % 997]
    mc = np.array([70, 63, 57], np.float32) * (1 - heat) + np.array([170, 158, 139], np.float32) * heat; mc = mc * np.where((blue > .8) & (rib_x < 1.75), .88, 1.0)[:, None] * np.select([rib_x < 1.44, rib_x < 2.38], [1.08, .98], .74)[:, None] * (1 - .72 * smooth(.02, -.40, y))[:, None]
    for r0, r1, a0, a1, k in ((.30, .48, 1.15, 1.45, 1.10), (.62, .92, 1.9, 2.3, .72), (1.55, 1.72, 1.2, 1.5, .70), (1.55, 1.72, 1.6, 1.9, .70), (1.86, 2.20, 1.3, 1.75, 1.08), (.55, .80, .75, 1.05, .8), (1.9, 2.1, 2.1, 2.4, .8)):      # access plates
        q = (rib_x > r0) & (rib_x < r1) & (ang > a0) & (ang < a1); mc[q] *= k; e = (rib_x > r0 - .012) & (rib_x < r1 + .012) & (ang > a0 - .02) & (ang < a1 + .02) & ~q; mc[e] *= .68
    for rj in (1.44, 2.38): mc[np.abs(rib_x - rj) < .012] *= .35; mc[(rib_x > rj + .012) & (rib_x < rj + .05)] *= 1.35
    wear_ = smooth(.2, 2.2, .5 * n6 + .9 * n5 + .7 * n7) * (rib_x < 2.38) * (y > 0); mc = mc * (1 + .38 * wear_[:, None]) + wear_[:, None] * (6, 6, 8)
    q = (rib_x > .42) & (rib_x < .66) & (np.hypot(rib_x - .54, (ang - 2.05) * .55) < .11); mc[q] = mc[q] * .3 + np.array([150, 104, 66.]) * .62      # round access cap
    mc *= (plate * (.86 + .16 * ribs * np.where(y < -.1, 2.4, np.clip(.6 + .5 * n5, .1, 1))) * (1 + .04 * n7) * (1 - .38 * smooth(1.7, 3.1, rib_x)))[:, None]
    MA = {k: np.asarray(Image.open(os.path.join(CAMO, k + ".png")), np.float32) / 255 for k in ("top", "bottom", "side_l", "side_r", "fin_out", "fin_in")}

    zs = np.linspace(2.9, 7.1, 40); xc = np.linspace(4.2, 7.47, 60); hc = [G.canopy_half_width(q) for q in xc]; sc = [G.canopy_sill(q) for q in xc]
    def pixel_camo():
        o = np.zeros(len(x), np.float32)
        for i, k in enumerate(("fin_out", "fin_in", "side_l", "side_r", "top", "bottom")):
            m = sel == i
            if not m.any(): continue
            xo = np.where((az[m] > .84) & (x[m] < -1.5), G.unaw(x[m]), x[m])                       # the camouflage was traced on the old stations
            if i < 2: a, b = (-4.6 - xo) * 80, (2.1 - h[m]) * 80
            elif i < 4: a, b = (10.1 - xo) * 50, (1.7 - y[m]) * 50
            else: a, b = (10.1 - xo) * 50, (z[m] + 7.3) * 50
            if i > 1: a, b = a * MA[k].shape[1] / 1020, b * MA[k].shape[1] / 1020
            ma = MA[k]; r_ = (80 if i < 2 else 50 * ma.shape[1] / 1020) / ppm; ma = ndimage.gaussian_filter(ma, .55 * r_)          # soft edge, one texel wide
            o[m] = sample(ma, a - .5, b - .5)
        boom = is_('Boom'); o[boom] = x[boom] > np.where((Nn[boom, 2] * s[boom] > .3), -6.77, -6.0); shelf = is_('Fuselage') & up & (x < -4.8) & (az > 2.02); o[shelf] = 0; o[is_('LEVCON')] = 0; hull = is_('Fuselage'); o[hull & up & (x > 2.2) & (x < 4.4) & (y < .12) & (az > .6)] = 0; o[hull & (np.abs(Nn[:, 1]) < .75) & ~up & (x > -.95) & (x < 1.8) & (az > 1.5)] = 0; o[(sel == 5) & (hull | is_('Fairing_Side', 'Side_Fairing')) & (x > -.35) & (x < 2.2) & (az > 1.93)] = 0; o[is_('Door_MainGear') & (x > -1.95)] = 0
        o[(sel == 5) & ((Nn[:, 1] > -.88) & (x > 2.6) & ~wing)] = 0
        le = np.interp(az, zs, [G.WING.edge('le', G.wing_eta(q))[0] for q in zs]); o[wing & (az > 3.0) & (x > le - .62 + .08 * (az - 3)) & (x > -4.3)] = 0      # leading-edge flap is plain
        return o
    def splinter(seed, n=150, share=.45):
        from scipy.spatial import cKDTree
        r = np.random.default_rng(seed); a = np.radians(r.uniform(-35, 35)); R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
        c = np.c_[r.uniform(-10.5, 10.3, n), r.uniform(-7.5, 7.5, n)]; _, i = cKDTree(c @ R).query(np.c_[x, z + y * .9 * s] @ R, p=1); return (r.random(n) < share)[i].astype(np.float32)
    def core():                                                     # first prototypes: blue-grey centre, white edges
        e = np.where(x > 2.2, G.f(G.EDGE, x) * .62, np.where(x > -4.6, np.minimum(G.f(G.EDGE, np.clip(x, -5, 10)) * .8 + np.clip(-x, 0, 3.2) * .75, 5.4), 2.35)); return ((az < e) & up & (x < 7.7) & (x > -8.8)).astype(np.float32)

    def compose(liv):
        W = markings(V, liv); dark = pixel_camo() if liv["camo"] == "pixel" else core() if liv["camo"] == "core" else splinter(liv["seed"])
        if liv["camo"] == "core": dark[fin & ~outer] = 0; dark[fin & outer] = 1
        wup = wing & (Nn[:, 1] > .25) & ~is_("Fairing", "Door_", "Cover"); lower = (~fin & ~up) if liv["camo"] != "pixel" else np.where(wing, ~wup, ~fin & (Nn[:, 1] < -.15))
        c = np.where(lower[:, None], np.array(liv["bl"]) + (np.array(liv["bd"], float) - liv["bl"]) * dark[:, None], np.array(liv["tl"]) + (np.array(liv["td"], float) - liv["tl"]) * dark[:, None]).astype(np.float32)
        md = is_("Door_MainGear", "Cover_MainGear"); c[md & (dark > .5) & (Nn[:, 1] > -.5)] = (np.array(liv["bd"], np.float32) + np.array(liv["td"], np.float32)) / 2
        c[frame] = np.array(liv["td"]) * .45 + np.array([36, 40, 43.]); k = diel[:, None]; c = c * (1 - k) + np.where((wing | fin)[:, None], np.array(liv["rad"], np.float32) * np.where(fin[:, None], (1.0, .99, .975), (.80, .84, .86)), np.array(liv["rad"], np.float32) * np.where((x < -8)[:, None], np.where((Nn[:, 1] < 0)[:, None], (.84, .82, .80), (.80, .84, .84)), 1.0)) * k
        light = 1 - .55 * np.clip((c.mean(1) - 70) / 110, 0, 1)                   # dark paint shows wear more
        c *= (1 + (wear - 1) * (.75 + .5 * light))[:, None]; c *= (1 - np.where(wing, .10, .20) * dirt - np.where(wing, .22, .40) * gap - .13 * riv)[:, None]; c *= (1 - soot * (.15 if liv.get("cowl") else 1))[:, None]
        c *= (.80 + .20 * np.where(duct, 1, AO))[:, None]
        inside = is_("Fuselage") & up & (x < 7.40) & (x > 4.95) & (az < np.interp(x, xc, hc) - .012) & (y > np.interp(x, xc, sc) - .06); c[inside] = (26, 29, 31)
        bu = np.where(is_("Boom"), (az - np.interp(x, G.BOOM_INNER[:, 0], G.BOOM_INNER[:, 1])) / (np.interp(x, G.BOOM_OUTER[:, 0], G.BOOM_OUTER[:, 1]) - np.interp(x, G.BOOM_INNER[:, 0], G.BOOM_INNER[:, 1]) + 1e-6), 9)
        c[(bu > .10 + .6 * np.clip(-4.1 - x, 0, 1)) & (bu < .72) & up & (x < -3.92) & (x > -4.70)] = (15, 17, 18)
        c[duct] = (np.array(liv["bl"], np.float32) * (.70, .74, .74) * (1 - .70 * np.clip(depth[duct], 0, 1) ** 1.5)[:, None])
        if duct.any():                                                            # blocker slots on the duct walls
            q = duct & (x < .95) & (x > -.75); a = ((x[q] / .095) % 1 > .34) & (((np.where(np.abs(Nn[q, 1]) > .6, az[q], y[q])) / .30) % 1 > .28); t = c[q]; t[a] *= .83; c[q] = t
            c[duct & (x < G.DUCT["x_end"] + .02)] = 9
        # intake lip, stripes
        c[face] = liv["bl"]; c[gasket] = (26, 27, 29)
        w = ((y[stripe] * 13) % 1) > .28; hue = smooth(-.72, -.40, y[stripe])[:, None]; c[stripe] = np.where(w[:, None], np.array([176, 34, 30]) * (1 - hue) + np.array([232, 158, 40]) * hue, (120, 92, 60))
        cowl = liv.get("cowl", False); bare = metal & (not cowl); c[bare] = mc[bare]; dec = layer(W, "C", 1, 4); a = dec[:, 3:] / 255 * (~duct & ~frame)[:, None]
        a[metal & (rib_x > .9)] = 0 if not cowl else a[metal & (rib_x > .9)]; c = c * (1 - a) + dec[:, :3] * a * (1 - .15 * dirt)[:, None]
        if "bort" in W["FO"].__dict__ and fin.any():                              # small number on the outer fin faces, read from outside
            b, fc, ec, kind = W["FO"].bort
            for sd, i in ((-1, False), (1, True)):
                F = View(20.6, -.2, 2.2); F.number(-6.18, .30, b, .15, fc, ec, i) if kind == 'outline' else F.text(-6.58, .36, b, .17, fc, 1, i, ec, slant=.18); m = fin & outer & (s == sd); q = sample(F.C, (10.2 - x[m]) * Q, (h[m] + .2) * Q); ak = q[:, 3:] / 255 * (.40 if kind == "outline" else 1); c[m] = c[m] * (1 - ak) + q[:, :3] * ak
        return np.clip(c, 0, 255)

    rough_c, met_c = np.where(metal, .46 + .03 * n1, rough), np.where(metal, .16, met)          # with painted cowls
    rough = np.where(metal, .38 + .05 * n6 + .12 * (1 - heat[:, 0]), rough); met = np.where(metal, .88, met); rough = np.where(frame, .34, rough); rough = np.where(gasket, .8, rough); rough = np.where(duct, .5, rough)
    idx = ndimage.distance_transform_edt(~M, return_distances=False, return_indices=True)     # bleed the islands outwards
    flat = np.zeros((N, N), np.int64); flat[M] = np.arange(len(x)); fill = flat[idx[0], idx[1]]; del idx
    hm = H[fill].astype(np.float32); hm = ndimage.gaussian_filter(hm, .6); gy, gx = np.gradient(hm); k = ppm * 2.4
    edge = ndimage.binary_erosion(M, iterations=2)
    def normals(gx, gy):
        nm = np.stack([-gx * k + tilt[:, 0][fill], gy * k + tilt[:, 1][fill], np.ones_like(hm)], -1); nm /= np.linalg.norm(nm, axis=-1, keepdims=True); nm[~edge] = (0, 0, 1); return nm
    nm = normals(gx, gy)
    if base == "su57_airframe":                                                   # painted cowls: smooth, with a few riveted joints
        joint = sum(np.exp(-((x - q) / .008) ** 2) for q in (-3.95, -4.75, -6.25)) * (metal & (np.sin(ang * 60) > 0)); Hc = np.where(metal, H * 0 - joint * .0012, H)
        gy, gx = np.gradient(ndimage.gaussian_filter(Hc[fill].astype(np.float32), .6)); nm_c = normals(gx, gy)
    u8 = lambda a: np.clip(a + .5, 0, 255).astype(np.uint8)
    jobs = [(f"{OUT}/{base}_nrm.dds", Image.fromarray(u8((nm * .5 + .5) * 255)), "DXT5"),
            (f"{OUT}/{base}_RoughMet.dds", Image.fromarray(u8(np.stack([ao, np.clip(rough, .12, .95), met], -1) * 255)[fill]), "DXT1")]
    rm = lambda r, m: Image.fromarray(u8(np.stack([ao, np.clip(r, .12, .95), m], -1) * 255)[fill])
    for name, liv in LIVERIES.items():
        if only_default and name != "default": continue
        im = Image.fromarray(u8(compose(liv))[fill]); out = os.path.join(os.path.dirname(OUT), name); os.makedirs(out, exist_ok=True)
        for k in range(20):                                   # preview picture; same lock as in save_dds
            try: im.resize((1024, 1024), Image.BOX).save(f"{PREV}/{base}_{name}.png"); break
            except OSError: time.sleep(.5)
        if liv.get("cowl") and base == "su57_airframe":
            f_ = lambda a: np.where(frame, .34, np.where(gasket, .8, np.where(duct, .5, a))); jobs.append((f"{out}/{base}_RoughMet.dds", rm(f_(rough_c), met_c).resize((N // 2, N // 2), Image.BOX), "DXT1")); jobs.append((f"{out}/{base}_nrm.dds", Image.fromarray(u8((nm_c * .5 + .5) * 255)).resize((N // 2, N // 2), Image.BOX), "DXT5"))
        jobs.append((f"{out}/{base}_diff.dds", im if name == "default" else im.resize((N // 2, N // 2), Image.BOX), "DXT1"))
    with ThreadPoolExecutor(4) as ex: list(ex.map(lambda j: save_dds(*j), jobs))
    return f"{sheet}: {ppm:.0f} px/m, {time.time() - t0:.0f} s"

def nozzle():
    """1024 x 1024 metal nozzle; u along the profile of make_mesh.nozzle (0 root .. 0.6 exit .. 1 turbine), v around."""
    n = 1024; u, v = np.meshgrid((np.arange(n) + .5) / n, 1 - (np.arange(n) + .5) / n); r = np.random.default_rng(8); NP = 16
    g = lambda sx, sy, s: (lambda a: a / a.std())(ndimage.gaussian_filter(np.random.default_rng(s).standard_normal((n, n)).astype(np.float32), (sy, sx), mode="wrap"))
    ph = (v * NP) % 1; petal = (v * NP).astype(int) % NP; gap = np.exp(-((np.minimum(ph, 1 - ph)) / .030) ** 2) + np.exp(-((ph - .24) / .012) ** 2) * .7
    band = sum(np.exp(-((u - c) / .0035) ** 2) for c in (.075, .175, .275)); tone = r.normal(1, .10, (4, NP))[np.digitize(u, (.08, .18, .28)).clip(0, 3), petal]
    tint = np.clip(.38 + .05 * g(26, 40, 1) + .13 * g(90, 3, 2) + .07 * g(60, 1.2, 6), 0, 1)[..., None]; col = np.array([26, 26, 27.]) * (1 - tint) + np.array([120, 107, 90.]) * tint
    hot = smooth(.40, .58, u) * (1 - smooth(.6, .62, u)); col = col * (1 - .55 * hot[..., None]) + np.array([34, 32, 34.]) * .55 * hot[..., None]
    inner = u > .605; ic = np.array([118, 104, 92.]) * (.62 + .16 * g(30, 3, 3) * .5)[..., None] * (1 - .9 * smooth(.80, .955, u))[..., None]; col = np.where(inner[..., None], ic, col)
    col *= (tone * (1 - .62 * np.clip(gap, 0, 1) * (u > .17) * (u < .9)) * (1 - .6 * np.clip(band, 0, 1)) * (1 + .05 * g(2, 2, 4)))[..., None]; col = np.where(u[..., None] > .948, np.array([30, 27, 25.]), col)
    ht = -np.clip(gap * (u > .17) + band, 0, 1); gy, gx = np.gradient(ndimage.gaussian_filter(ht, 1.0)); k = 2.2; nm = np.stack([-gx * k, gy * k, np.ones_like(ht)], -1); nm /= np.linalg.norm(nm, axis=-1, keepdims=True)
    u8 = lambda a: Image.fromarray(np.clip(a + .5, 0, 255).astype(np.uint8))
    rm = np.stack([1 - .5 * np.clip(gap, 0, 1) - .5 * smooth(.62, .92, u) * inner, np.clip(.40 + .05 * g(20, 20, 5) + .18 * hot + .15 * inner, .2, .9), np.full_like(u, .85) * (1 - .4 * inner)], -1)
    for suf, im, f in (("diff", u8(col), "DXT1"), ("nrm", u8((nm * .5 + .5) * 255), "DXT5"), ("RoughMet", u8(rm * 255), "DXT1")): save_dds(f"{OUT}/su57_nozzle_{suf}.dds", im, f); im.save(f"{PREV}/su57_nozzle_{suf}.png")
    return "nozzle done"

def descriptions():
    for name, liv in LIVERIES.items():
        out = os.path.join(os.path.dirname(OUT), name); os.makedirs(out, exist_ok=True); dflt = name == "default"
        rows = [f'\t{{ "{sh}", DIFFUSE, "{b}_diff", {"true" if dflt else "false"} }},' for sh, b in SHEETS.items()]
        if dflt: rows += [f'\t{{ "{sh}", {k}, "{b}_{f}", true }},' for sh, b in (*SHEETS.items(), ("SU57_Nozzle", "su57_nozzle")) for k, f in (("ROUGHNESS_METALLIC", "RoughMet"), ("NORMAL_MAP", "nrm"))] + ['\t{ "SU57_Nozzle", DIFFUSE, "su57_nozzle_diff", true },']
        if liv.get("cowl"): rows.append('\t{ "SU57_Airframe", ROUGHNESS_METALLIC, "su57_airframe_RoughMet", false },      -- painted engine cowls')
        if liv.get("cowl"): rows.append('\t{ "SU57_Airframe", NORMAL_MAP, "su57_airframe_nrm", false },')
        with open(f"{out}/description.lua", "w", encoding="utf-8") as fh:
            fh.write("-- Generated by tools/exterior/make_textures.py. Only the base colour is livery-specific; the other maps come from\n"
                     "-- the default livery (mounted as a texture path in entry.lua). In the other liveries the 4th field must be false:\n"
                     "-- true looks the name up on the global texture paths, which finds the default's file of the same name.\n"
                     "livery = {\n" + "\n".join(rows) + f'\n}}\nname = "{liv["title"]}"\n' + (("countries = { " + ", ".join(f'"{c}"' for c in liv["countries"]) + " }\n") if liv["countries"] else "") + f"order = {liv['order']}\n")

def pilot():
    """The pilot's baked sheets (build_pilot.py) as DDS."""
    for a, b, f in (("diff", "diff", "DXT1"), ("nrm", "nrm", "DXT5"), ("orm", "RoughMet", "DXT1")): save_dds(os.path.join(paths.MOD_TEXTURES, f"su57_pilot_{b}.dds"), Image.open(os.path.join(paths.SHAPES_SRC, "bake", f"pilot_{a}.png")).convert("RGB"), f)
    print("pilot done")


if __name__ == "__main__":
    if "--pilot" in sys.argv: pilot(); sys.exit()
    N = next((int(a) for a in sys.argv[1:] if a.isdigit()), 4096); only = "--default-only" in sys.argv
    os.makedirs(OUT, exist_ok=True); os.makedirs(PREV, exist_ok=True); descriptions()
    with ProcessPoolExecutor(3) as ex:
        jobs = [ex.submit(paint_sheet, (sh, N, only)) for sh in SHEETS] + [ex.submit(nozzle)]
        for j in jobs: print(j.result())
