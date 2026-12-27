"""Paints the S-70 wingman's skin: SU57/Textures/su57_s70_{diff,nrm,RoughMet}.dds.

    .venv/Scripts/python.exe tools/drone/make_s70_textures.py

Everything is drawn or computed here; no photograph or stock texture is used.
"""
import os, sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import paths
from drone import s70_shape as S
from exterior.make_textures import save_dds
from weapons.make_missile_textures import noise

W, H = S.W, S.H; HH = H // 2


def px(x, z, up):
    u, v = S.uv((x, 0, z), up); return u * W, (1 - v) * H


def main():
    groove = Image.new("L", (W, H)); g = ImageDraw.Draw(groove); dec = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(dec); tone = Image.new("L", (W, H), 128); t = ImageDraw.Draw(tone); r = np.random.default_rng(70)
    col = np.empty((H, W, 3), np.float32); rough = np.full((H, W), .46, np.float32); ao = np.ones((H, W), np.float32)
    row, cn = np.mgrid[0:H, 0:W]; upm = row < HH; x = S.XF - ((row % HH) + .5) / HH * (S.XF - S.XA); z = ((cn + .5) / W - .5) * 2 * S.ZM * np.where(upm, 1, -1); a = np.abs(z)
    s = (S.le(z) - x) / np.maximum(S.le(z) - S.te(z), .05); col[:] = np.where(upm[..., None], (92, 98, 106), (112, 118, 126))
    # ---- edges: absorbing strips along the leading and trailing edges
    dl, dt = (S.le(z) - x) * .66, (x - S.te(z)) * .85; edge = (dl < .26) | (dt < .16) | (a > S.HALF - .22); col[edge] = (74, 78, 84); rough[edge] = .62
    def line(pts, up, w=3, c=230, both=True):
        for sg in ((1, -1) if both else (1,)): g.line([px(X, sg * Z, up) for X, Z in pts], fill=c, width=w)
    at = lambda q, zz: (float(S.le(zz) - q * (S.le(zz) - S.te(zz))), zz)
    def saw(x0, x1, z0, z1, up, both=True, n=3, k=.12):
        """Door outline with saw-tooth front and rear edges."""
        zs = np.linspace(z0, z1, 2 * n + 1); f = [(x0 + (k if i % 2 else 0), q) for i, q in enumerate(zs)]; b = [(x1 - (k if i % 2 else 0), q) for i, q in enumerate(zs)][::-1]; line(f + b + f[:1], up, 4, 255, both)
    for up in (True, False):
        for off in (.26,): line([(float(S.le(q)) - off / .66, q) for q in np.linspace(0, S.HALF - .3, 60)], up)
        line([(float(S.te(q)) + .16 / .85, q) for q in np.linspace(.75, S.HALF - .3, 60)], up)
        for q in (.30, .52, .70): line([at(q, k) for k in np.linspace(1.15 if up else 2.5, S.HALF - .25, 50)], up, 2, 190)
        for q in (2.6, 4.2, 5.9, 7.6): line([at(k, q) for k in np.linspace(.07, .98, 30)], up, 2 if q != 4.2 else 4, 200)
        z0, z1, h = S.ELEVON; line([at(1, z0), at(h, z0), at(h, z1), at(1, z1)], up, 5, 255)
        for i in range(26):                                                            # panels differ a little in tone
            zz, q = r.uniform(1.2, 9), r.uniform(.1, .8); w, l = r.uniform(.5, 1.6), r.uniform(.4, 1.3); X = at(q, zz)[0]
            for sg in (1, -1): v = int(128 + r.normal(0, 9)); c = [px(*p, up) for p in ((X, sg * zz), (X - .3 * w, sg * (zz + w)), (X - l - .3 * w, sg * (zz + w)), (X - l, sg * zz))]; t.polygon(c, fill=v)
        for q in np.r_[np.linspace(.12, .95, 64)]:                                     # fasteners along the ribs
            for zz in (2.6, 4.2, 5.9, 7.6):
                for sg in (1, -1): cx, cy = px(at(q, zz)[0], sg * (zz + .035), up); g.ellipse((cx - 2, cy - 2, cx + 2, cy + 2), outline=150)
    # upper side: joints of the engine fairing, service hatches, cooling grilles
    for X in (1.2, -.6, -2.6, -4.4): _, _, w = S.fairing(X); line([(X, float(-w)), (X, float(w))], True, 3, 220, False)
    line([(2.4, 1.05), (-1, 1.12), (-4.5, .78), (-6.2, .62)], True, 3, 220); saw(4.9, 3.7, -.55, .55, True, False, 2, .08); saw(1.1, .1, 1.5, 2.3, True)
    for sg in (1, -1):
        for i in range(9): cx = -2.2 - .07 * i; g.line([px(cx, sg * 1.35, True), px(cx, sg * 1.75, True)], fill=255, width=4)
    # underside: gear doors (as build_s70.py), two bays, hatches
    for n, (_, hg, *_r) in S.GEAR.items(): dz = .30 if n == "Nose" else .36; saw(hg[0] + 1.75, hg[0] - .35, hg[2] - dz, hg[2] + dz, False, False, 2, .07); g.line([px(hg[0] + 1.7, hg[2], False), px(hg[0] - .3, hg[2], False)], fill=255, width=4)
    saw(1.55, -3.0, .12, 1.35, False, True, 3, .14); saw(4.6, 3.9, .6, 1.2, False, True, 2, .07); saw(-3.6, -4.6, -.5, .5, False, False, 2, .08)
    # ---- markings
    def star(X, Z, up, R):
        for k, c in ((1.0, (222, 222, 218, 235)), (.86, (150, 32, 34, 240))):
            p = []
            for i in range(10): q = np.pi * i / 5; e = R * k * (1 if i % 2 == 0 else .382); p.append(px(X + e * np.cos(q), Z + e * np.sin(q), up))
            d.polygon(p, fill=c)
    for sg in (1, -1): star(-3.6, sg * 6.7, True, .42); star(-3.6, sg * 6.7, False, .42)
    def text(s_, X, Z, up, hm, c=(206, 208, 206, 225)):
        f = ImageFont.truetype("C:/Windows/Fonts/bahnschrift.ttf", 160); b = f.getbbox(s_); im = Image.new("L", (b[2] - b[0] + 8, b[3] - b[1] + 8)); ImageDraw.Draw(im).text((4 - b[0], 4 - b[1]), s_, font=f, fill=c[3]); hp = hm / (S.XF - S.XA) * HH; wp = hm * im.width / im.height / (2 * S.ZM) * W
        im = im.resize((max(1, int(wp)), max(1, int(hp))), Image.LANCZOS); l = Image.new("RGBA", im.size, (*c[:3], 0)); l.putalpha(im); cx, cy = px(X, Z, up); dec.alpha_composite(l, (int(cx - im.width / 2), int(cy - im.height / 2)))
    text("70", 3.0, 1.75, True, .42); text("70", 3.0, -1.75, True, .42)
    for X, Z in ((.6, 1.9), (-1.5, 3.2), (-2.6, 5.0)):
        for sg in (1, -1): text("НЕ СТАНОВИТЬСЯ", X, sg * Z, True, .07, (190, 60, 50, 210)); text("ОТКР.", X, sg * Z, False, .06, (40, 42, 46, 210))
    # ---- put together: paint, wear, dirt drawn back by the air, soot at the nozzle
    G = np.asarray(groove, np.float32) / 255; T = np.asarray(tone, np.float32) - 128; col += ndimage.gaussian_filter(T, 1)[..., None] * .55; grain = noise((H, W), 2.2, 2.2, 1); cloud = noise((H, W), 90, 120, 2); streak = noise((H, W), 5, 90, 3)
    col *= (1 + .010 * grain + .028 * cloud + .018 * streak)[..., None]; dirt = np.clip(ndimage.gaussian_filter1d(G, 26, axis=0) * 1.7, 0, 1); col *= (1 - .16 * dirt)[..., None]; rough += .035 * cloud + .05 * dirt
    soot = np.clip((-4.6 - x) / 2.2, 0, 1) * np.exp(-(a / .8) ** 2); col *= (1 - .45 * soot)[..., None]; rough += .15 * soot
    D = np.asarray(dec, np.float32); k = D[..., 3:] / 255 * np.clip(.92 + .10 * grain, .5, 1)[..., None]; col = col * (1 - k) + D[..., :3] * k; col *= (1 - .60 * G)[..., None]
    w = np.vectorize(lambda q: S.fairing(q)[2])(np.linspace(S.XF, S.XA, HH).clip(-6.3, 2.75)); near = np.exp(-np.clip(np.abs(a - np.tile(w, 2)[:, None]) / .22, 0, 9)) * upm * (x < 2.9); ao -= .38 * near; ao -= .25 * G
    h = -ndimage.gaussian_filter(G, .9) * 2.4 + T * .012 + noise((H, W), 60, 60, 5) * .10; gy, gx = np.gradient(h); n = np.dstack([-gx * .9, gy * .9, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    # shares of the sheet outside the outline take the paint colour, so that no edge shows at a distance
    im = lambda q: Image.fromarray(np.uint8(np.clip(q, 0, 255)))
    met = np.full_like(ao, .04); out = os.path.join(paths.MOD_TEXTURES, "su57_s70_")
    save_dds(out + "diff.dds", im(col), "DXT1"); save_dds(out + "RoughMet.dds", im(np.dstack([ao, np.clip(rough, .1, 1), met]) * 255), "DXT1"); save_dds(out + "nrm.dds", im((n * .5 + .5) * 255), "DXT1"); print("S-70 skin written, wing area %.1f m2" % S.area())


if __name__ == "__main__": main()
