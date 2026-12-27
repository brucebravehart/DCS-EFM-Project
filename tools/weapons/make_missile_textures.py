"""Paints the textures of the Su-57's own weapons: SU57/Textures/su57_<weapon>_{diff,nrm,RoughMet}.dds.

    .venv/Scripts/python.exe tools/weapons/make_missile_textures.py

Everything is computed or drawn here (paint, wear, joints, screws, stencils); no photograph or stock texture is used.
"""
import math, os, sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import paths
from exterior.make_textures import save_dds
from weapons import missile_shapes as S

W, H = S.W, S.H; BH = int(round(H * S.BODY_V)); FONT = "C:/Windows/Fonts/bahnschrift.ttf"
# colour (sRGB), roughness, metal
PAINT = {"r77m": ((134, 142, 147), .38, .0), "r74m2": ((172, 175, 172), .36, .0), "r37m": ((152, 158, 160), .38, .0), "kh58ushk": ((126, 133, 131), .40, .0), "fab500": ((62, 69, 60), .58, .0)}
FINC = {"r77m": (112, 119, 124), "r74m2": (158, 162, 160), "r37m": (124, 130, 134), "kh58ushk": (142, 148, 145), "fab500": (58, 65, 56)}
ZONE = {"radome": ((190, 184, 168), .30, 0), "radome_dark": ((74, 68, 61), .34, 0), "tip": ((120, 122, 122), .25, .9), "glass": ((22, 20, 26), .05, .55), "steel": ((150, 150, 148), .25, 1), "brass": ((150, 128, 78), .32, 1)}
BAND = {"black": (30, 31, 33), "yellow": (206, 160, 40), "red": (160, 34, 30)}


def noise(shape, sx, sy, seed):
    """Smooth noise, unit deviation; made on a coarse sheet when the grains are large."""
    k = max(1, int(min(sx, sy) / 3)); h, w = shape[0] // k + 8, shape[1] // k + 8
    a = ndimage.gaussian_filter(np.random.default_rng(seed).standard_normal((h, w)).astype(np.float32), (sy / k, sx / k)); a /= a.std() + 1e-9
    return ndimage.zoom(a, k, order=1)[:shape[0], :shape[1]] if k > 1 else a[:shape[0], :shape[1]]


def text(d, s, px): f = ImageFont.truetype(FONT, px); b = f.getbbox(s); im = Image.new("L", (b[2] - b[0] + 4, b[3] - b[1] + 4)); ImageDraw.Draw(im).text((2 - b[0], 2 - b[1]), s, font=f, fill=255); return im


def paint(key):
    d = S.DESIGNS[key]; L, R = d["L"], d["r"]; pu, pv = W / L, BH / (2 * math.pi * R); base, rough0, met0 = PAINT[key]; seed = sum(map(ord, key))
    X = lambda x: (x + L / 2) * pu; row = lambda deg: BH - ((deg + 90) % 360) / 360 * BH
    hgt = np.zeros((H, W), np.float32); col = np.empty((H, W, 3), np.float32); rough = np.full((H, W), rough0, np.float32); met = np.full((H, W), met0, np.float32); ao = np.ones((H, W), np.float32)
    x = (np.arange(W) + .5) / pu - L / 2; col[:] = base; col[BH:] = FINC[key]
    # ---- sections of the body differ a little in tone
    r = np.random.default_rng(seed); edges = [-9, *d["rings"], 9]
    for a, b in zip(edges, edges[1:]): m = (x >= a) & (x < b); col[:BH, m] *= r.normal(1, .022); rough[:BH, m] += r.normal(0, .02)
    for a, b, k in d["zones"]: m = (x >= a) & (x < b); c, ro, me = ZONE[k]; col[:BH, m] = c; rough[:BH, m] = ro; met[:BH, m] = me
    for a, b, k in d["bands"]: col[:BH, (x >= a) & (x < b)] = BAND[k]
    # ---- drawn layers: grooves (depth), raised parts, decals
    g = Image.new("L", (W, H)); dg = ImageDraw.Draw(g); up = Image.new("L", (W, H)); du = ImageDraw.Draw(up); dec = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dd = ImageDraw.Draw(dec)
    for q in d["rings"]:
        dg.line((X(q), 0, X(q), BH), fill=255, width=4); nscr = 12 if R < .15 else 20
        for s in (-1, 1):
            for i in range(nscr):
                cx, cy, e = X(q) + s * .013 * pu, (i + .5) / nscr * BH, .0034
                dg.ellipse((cx - e * pu, cy - e * pv, cx + e * pu, cy + e * pv), outline=190, width=1); dg.line((cx - e * pu * .7, cy, cx + e * pu * .7, cy), fill=230, width=1)
    if key == "fab500":                                                # weld beads instead of screws
        for q in d["rings"]: du.line((X(q), 0, X(q), BH), fill=200, width=9)
        dg.rectangle((0, 0, W, BH), fill=0)
        for a in (60, 240): du.line((X(-.18), row(a), X(.48), row(a)), fill=150, width=6)
    def hatch(x0, x1, deg, w, screws=True):
        cy = row(deg); h = w / 2 * pv; dg.rounded_rectangle((X(x0), cy - h, X(x1), cy + h), radius=8, outline=235, width=3)
        if screws:
            for t in np.linspace(.12, .88, max(2, int((x1 - x0) / .035))):
                for s in (-1, 1): cx, yy = X(x0 + (x1 - x0) * t), cy + s * (h - 9); dg.ellipse((cx - 3, yy - 3, cx + 3, yy + 3), outline=200)
    if key != "fab500":
        q = d["rings"]; n = len(q)
        for i, (a, b) in enumerate(zip(q[1:-1], q[2:])):
            if b - a > .20:
                for deg in ((66, 246) if i % 2 else (-26, 206)): hatch(a + .05, min(b - .05, a + .05 + .17), deg, min(.07, R * .55))
        for a, b in d["windows"]:                                      # fuze aerials: dark plastic strips
            for deg in (0, 90, 180, 270) if R < .15 else (0, 60, 120, 180, 240, 300):
                if deg in (90, 270) and R > .15: continue
                cy, h = row(deg + (22 if R < .15 else 0)), .016 * pv; dd.rounded_rectangle((X(a), cy - h, X(b), cy + h), 6, fill=(52, 48, 44, 255)); dg.rounded_rectangle((X(a) - 3, cy - h - 3, X(b) + 3, cy + h + 3), 7, outline=220, width=3)
    # ---- stencils: read from the right side with the nose on the right; turned round on the left side
    ink = (34, 35, 38, 235) if key != "fab500" else (196, 198, 190, 225); no = f"№ {r.integers(1000, 9999)}-{r.integers(10, 99)}"
    red = (172, 36, 32, 235)
    def stencil(s, xc, deg, hm, c=ink):
        px = max(10, int(hm * pv)); im = text(dd, s, px); im = im.resize((max(1, int(im.width * pu / pv)), im.height), Image.LANCZOS)
        a = np.asarray(im, np.float32) / 255; a = a * (np.clip(noise(a.shape, 3, 3, len(s) + int(deg)) * .5 + 1.2, .35, 1)); im = Image.fromarray(np.uint8(a * c[3]))
        if 90 < deg % 360 < 270: im = im.transpose(Image.ROTATE_180)
        lay = Image.new("RGBA", im.size, (*c[:3], 0)); lay.putalpha(im); dec.alpha_composite(lay, (int(X(xc) - im.width / 2), int(np.clip(row(deg) - im.height / 2, 0, BH - im.height))))
    big = .046 if R < .15 else .080
    body = {"r77m": (.05, -.62), "r74m2": (-.30, -.60), "r37m": (-.18, -.80), "kh58ushk": (.12, -.60), "fab500": (.16, .16)}[key]
    for deg, sg in ((30 if key != "fab500" else 10, 1), (150 if key != "fab500" else 170, -1)):
        stencil(d["title"], body[0], deg, big); stencil(no, body[0] , deg - sg * (18 if R < .15 else 15), big * .42)
        stencil({"r77m": "МАССА 210 КГ   ВЧ СНАРЯЖЕНА", "r74m2": "МАССА 105 КГ   ВЧ СНАРЯЖЕНА", "r37m": "МАССА 510 КГ   ВЧ СНАРЯЖЕНА", "kh58ushk": "МАССА 650 КГ   ВЧ СНАРЯЖЕНА", "fab500": "ТГАФ-5М   500 КГ"}[key], body[1] if key != "fab500" else -.02, deg - sg * (4 if key != "fab500" else 24), big * .36)
        if key != "fab500":
            stencil("НЕ БРАТЬСЯ", d["rings"][-1] - .10, deg - sg * 12, big * .34, red); stencil("НЕ КРАСИТЬ", d["rings"][-1] + .10, deg, big * .30, (90, 60, 50, 220))
            for q in d["lugs"]: stencil("▲", q, deg + sg * 34, big * .5, red)
            stencil("ОСТОРОЖНО: ГАЗЫ", d["rings"][1] - .14, deg, big * .30, red)
    # ---- moulded and folded lines of the fins
    rect = S.fin_rects(d); fuv = {}
    for f in d["fins"]:
        u0, v0, u1, v1 = rect[f["name"]]; ex = max(1, (f["sweep"] + f["tip"]) / f["root"]); x0, x1, y0, y1 = u0 * W, u1 * W, (1 - v1) * H, (1 - v0) * H
        P = lambda c, k: (x1 - (f["sweep"] * k + (f["root"] + (f["tip"] - f["root"]) * k) * c) / f["root"] / ex * (x1 - x0), y1 - k * (y1 - y0)); fuv[f["name"]] = (P, f)
        for c in (.10, .72): dg.line((P(c, 0), P(c, 1)), fill=60, width=2)
        for c in (.2, .35, .5, .64): cx, cy = P(c, .10); dg.ellipse((cx - 5, cy - 5, cx + 5, cy + 5), outline=200, width=2)
        if f["fold"]: k = (f["fold"] - f["r0"]) / (f["r1"] - f["r0"]); dg.line((P(0, k), P(1, k)), fill=255, width=5); [dg.line((P(0, k + s), P(1, k + s)), fill=90, width=2) for s in (-.05, .05)]
        if f.get("aileron"): dg.line((P(.80, .25), P(.80, .92)), fill=255, width=4); dg.line((P(.80, .25), P(1, .25)), fill=255, width=4)
    gr, ra = np.asarray(g, np.float32) / 255, np.asarray(up, np.float32) / 255; D = np.asarray(dec, np.float32); al = D[..., 3:] / 255; dark = al[..., 0]
    hgt += -gr * .0011 + ndimage.gaussian_filter(ra, 2) * .0025
    # ---- wear: streaks along the airflow, handling grime, chips along joints and fin edges, soot at the tail
    st, big_n, mid, fine = noise((H, W), 160, 2.2, seed + 1), noise((H, W), 220, 60, seed + 2), noise((H, W), 26, 18, seed + 3), noise((H, W), 1.6, 1.6, seed + 4)
    painted = met < .5; wear = 1 + .022 * st * .6 + .030 * big_n * .6 + .016 * mid + .010 * fine; near = ndimage.gaussian_filter(gr, (7, 7)); near /= max(near.max(), 1e-6)
    chips = (near > .16) & (mid + .8 * fine > 2.05) & painted; ao *= 1 - .55 * np.clip(ndimage.gaussian_filter(gr, 2.2) * 2.4, 0, 1)
    col = col * (1 - al) + D[..., :3] * al; col *= wear[..., None]; col *= (1 - .30 * near[..., None] * np.clip(.7 + .4 * mid, 0, 1)[..., None]); col *= (1 - .50 * gr)[..., None]
    col[chips] = (128, 128, 124); met = np.where(chips, .85, met); rough = np.where(chips, .35, rough)
    if key == "fab500":                                                # cast and stored in the open: rust and a rough skin
        rust = np.clip(noise((H, W), 9, 9, seed + 5) + .8 * mid - 1.9, 0, 1); col = col * (1 - rust[..., None] * .5) + np.array([84, 62, 46]) * rust[..., None] * .5; hgt += .00022 * mid + .00012 * fine; rough += .12 * rust
    else: hgt += .000035 * fine + .00010 * big_n
    soot = np.zeros((H, W), np.float32); soot[:BH] = np.clip((-x - L / 2 + .22) / .22, 0, 1) ** 2 if d["nozzle"] else 0; col *= (1 - .55 * soot * np.clip(.8 + .3 * st, 0, 1))[..., None]; rough += .15 * soot
    for q in (f for f in d["fins"]):                                   # contact shadow of the fin roots on the body
        a0, a1 = X(q["x"] - q["root"]), X(q["x"])
        for deg in q["ang"]:
            yy = np.arange(BH); dist = np.abs((yy - row(deg) + BH / 2) % BH - BH / 2) / pv; k = 1 - .45 * np.exp(-(dist / (.018 if R < .15 else .03)) ** 2); xa = 1 / (1 + np.exp(-(np.arange(W) - a0) / 14)) / (1 + np.exp((np.arange(W) - a1) / 14)); ao[:BH] *= 1 - (1 - k)[:, None] * xa[None]
    for P, f in fuv.values():                                          # worn leading edges, darker roots
        m = Image.new("L", (W, H)); ImageDraw.Draw(m).line((P(0, 0), P(0, 1)), fill=255, width=9); e = np.asarray(m) > 0; e &= mid + fine > .2; col[e] = (150, 150, 147); met[e] = .8; rough[e] = .3
        q = np.clip(1 - (P(0, 0)[1] - np.arange(H)) / 46, 0, 1); s = slice(int(min(P(1, 0)[0], P(1, 1)[0])) - 6, int(P(0, 0)[0]) + 6); ao[BH + 8:, s] *= (1 - .45 * q[BH + 8:, None] ** 2)
    # ---- plain metal corner
    u0, v0, u1, v1 = S.MISC; s = np.s_[int((1 - v1) * H) - 8:, int(u0 * W) - 8:]; col[s] = np.array([98, 96, 93]) * wear[s][..., None]; met[s] = .9; rough[s] = .42 + .04 * mid[s]
    k = int((1 - v0) * H) - int((1 - v1) * H); col[int((1 - v1) * H) - 8:int((1 - v1) * H) + int(k * .45), int(u0 * W) - 8:] *= .33
    rough = np.clip(rough + .035 * big_n * .6 + .030 * st * .4 + .02 * mid + .22 * near * painted - .05 * dark, .05, .95)
    if key == "r74m2": q = x > 1.345; rough[:BH, q] = .05; col[:BH, q] = (20, 18, 25)
    gy, gx = np.gradient(ndimage.gaussian_filter(hgt, .7)); nm = np.stack([-gx * pu * 1.6, gy * pv * 1.6, np.ones_like(hgt)], -1); nm /= np.linalg.norm(nm, axis=-1, keepdims=True)
    u8 = lambda a: Image.fromarray(np.clip(a + .5, 0, 255).astype(np.uint8)); out = lambda k: os.path.join(paths.MOD_TEXTURES, f"su57_{key}_{k}.dds")
    save_dds(out("diff"), u8(col), "DXT1"); save_dds(out("nrm"), u8((nm * .5 + .5) * 255), "DXT5"); save_dds(out("RoughMet"), u8(np.stack([ao, rough, met], -1) * 255), "DXT1")
    return key


if __name__ == "__main__":
    with ProcessPoolExecutor(5) as ex: print("painted", list(ex.map(paint, [k for k, d in S.DESIGNS.items() if "tex" not in d])))
