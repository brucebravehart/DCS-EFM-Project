"""Pictures used by the cockpit displays: dial faces, compass rose, range-ring grid, aircraft outlines (projected from our
own exterior mesh), attitude ball. Writes Cockpit/Textures/su57_mfi_sym.dds, su57_mfi_ball.dds and
Cockpit/Scripts/MFI/sprites.lua (texture coordinates).    python tools/cockpit/make_display_art.py"""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # tools/
from common import paths
from exterior.make_textures import save_dds

N, Q = 2048, 2                                                    # atlas size, supersampling
PALE = (200, 208, 195)
WHITE, GREEN, DGREEN, RED, AMBER, CYAN = (226, 238, 230), (96, 255, 96), (50, 150, 66), (255, 72, 56), (255, 190, 50), (120, 220, 255)
FONT = os.path.join(paths.ROOT, ".venv", "Lib", "site-packages", "matplotlib", "mpl-data", "fonts", "ttf", "DejaVuSans-Bold.ttf")      # free licence; only used inside the pictures
P = {}                                                            # name -> RGBA picture


class Pic:
    """Square drawing board, coordinates -1..1 with y up; straight alpha."""
    def __init__(s, px, h=None): s.w, s.h = px * Q, (h or px) * Q; s.im = Image.new("RGBA", (s.w, s.h), (0, 0, 0, 0)); s.d = ImageDraw.Draw(s.im); s.k = s.w / 2; s.px = px
    def p(s, x, y): return s.w / 2 + x * s.k, s.h / 2 - y * s.k
    def line(s, pts, c, w): s.d.line([s.p(*q) for q in pts], fill=c, width=max(1, round(w * s.k)), joint="curve")
    def ring(s, r, c, w, a0=0, a1=360, x=0, y=0): (cx, cy), R = s.p(x, y), r * s.k; s.d.arc((cx - R, cy - R, cx + R, cy + R), a0 - 90, a1 - 90, fill=c, width=max(1, round(w * s.k)))
    def text(s, x, y, t, h, c, rot=0):
        f = ImageFont.truetype(FONT, int(h * s.k)); b = f.getbbox(t); im = Image.new("RGBA", (b[2] - b[0] + 8, b[3] - b[1] + 8), (*c[:3], 0)); ImageDraw.Draw(im).text((4 - b[0], 4 - b[1]), t, font=f, fill=c)
        if rot: im = im.rotate(-rot, expand=True, resample=Image.BICUBIC)
        cx, cy = s.p(x, y); s.im.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))
    def done(s, name, glow=.35):
        a = np.asarray(s.im.resize((s.w // Q, s.h // Q), Image.BOX), np.float32); al = a[..., 3:] / 255; pre = np.dstack([a[..., :3] * al, a[..., 3:]])
        g = np.dstack([(.6 * ndimage.gaussian_filter(pre[..., i], 2.2) + .4 * ndimage.gaussian_filter(pre[..., i], 7)) for i in range(4)]); pre = np.maximum(pre, g * glow * 2)          # light bleeding round bright lines, as an LCD shows on photos
        al = np.maximum(pre[..., 3:], 1e-3) / 255; P[name] = Image.fromarray(np.uint8(np.clip(np.dstack([pre[..., :3] / al, pre[..., 3:]]), 0, 255)))


def dial(name, lo, hi, major, minor, sweep, start=None, div=1, red=None, amber=None, title="", fmt="{:.0f}", c=GREEN, size=512):
    b = Pic(size); start = -sweep / 2 if start is None else start; ang = lambda v: start + sweep * (v - lo) / (hi - lo); full = abs(sweep - 360) < 1
    b.d.ellipse([*b.p(-.96, .96), *b.p(.96, -.96)], fill=(6, 16, 10, 190)); b.ring(.955, c, .022)
    for rng, col in ((amber, AMBER), (red, RED)):
        if rng: b.ring(.90, col, .060, ang(rng[0]), ang(rng[1]))
    n = int(round((hi - lo) / minor))
    for i in range(n + (0 if full else 1)):
        v = lo + i * minor; a = math.radians(ang(v)); M = abs(v / major - round(v / major)) < 1e-6; r0 = .74 if M else .84; b.line([(r0 * math.sin(a), r0 * math.cos(a)), (.95 * math.sin(a), .95 * math.cos(a))], WHITE if M else c, .026 if M else .016)
        if M: b.text(.565 * math.sin(a), .565 * math.cos(a), fmt.format(v / div), .165, WHITE)
    b.done(name)


def outline(name, w, h, u, v, span, cx=0.0, bold=False):
    """Hidden-line look: silhouette of the exterior mesh plus the edges of its parts, on a dark green fill."""
    V, F, own, part = [], [], [], ""
    for l in open(os.path.join(paths.SHAPES_SRC, "su57_base.obj"), encoding="utf-8"):
        if l.startswith("v "): V.append([float(t) for t in l.split()[1:4]])
        elif l.startswith("o "): part = l.split()[1]
        elif l.startswith("f "): F.append([int(t.split("/")[0]) - 1 for t in l.split()[1:]]); own.append(part)
    V = np.array(V); K = w * Q / span; x = w * Q / 2 + (V[:, u[0]] * u[1] - cx) * K; y = h * Q / 2 - V[:, v[0]] * v[1] * K; dep = [a for a in range(3) if a not in (u[0], v[0])][0]
    own = ["Nozzle" if q[:6] in ("Nozzle", "Barrel") else q for q in own]; names = sorted(set(own)); order = np.argsort([V[f, dep].mean() for f in F]); idm = Image.new("L", (w * Q, h * Q), 0); d = ImageDraw.Draw(idm)
    for i in order: f = F[i]; d.polygon([(x[j], y[j]) for j in f], fill=1 + names.index(own[i]) * 7 % 250)
    a = ndimage.median_filter(np.asarray(idm), 11); e = np.zeros(a.shape, bool); e[1:] |= a[1:] != a[:-1]; e[:, 1:] |= a[:, 1:] != a[:, :-1]; sil = a > 0; o = sil ^ ndimage.binary_erosion(sil, iterations=9 if bold else 5); e = ndimage.binary_dilation(e, iterations=1) & sil
    out = np.zeros((h * Q, w * Q, 4), np.uint8); out[sil] = (10, 44, 20, 210); out[e] = (*DGREEN, 90 if bold else 255); out[o] = (*GREEN, 255); b = Pic(w, h); b.im = Image.fromarray(out); b.d = ImageDraw.Draw(b.im); b.done(name, .25)


def art():
    b = Pic(1024)                                                  # EW rings: thin, nearly equal, plain cross (night photo)
    for i in range(1, 7): b.ring(.97 * i / 6, (*PALE, 235), .0046)
    for q in (((-.97, 0), (-.08, 0)), ((.08, 0), (.97, 0)), ((0, .08), (0, .97)), ((0, -.97), (0, -.08))): b.line(q, (*PALE, 200), .0042)
    b.done("rings")
    b = Pic(1536, 1034); k = 1 / 1.36                              # tactical plot, cut off by its frame: 1.36 page units = half width
    for i in range(1, 12): b.ring(.86 / 6 * i * k, (*PALE, 230), .0034)
    for q in (((-1, 0), (-.08, 0)), ((.08, 0), (1, 0)), ((0, .08), (0, .7)), ((0, -.7), (0, -.08))): b.line(q, (*PALE, 200), .0030)
    for t in range(0, 360, 30): a = math.radians(t); b.line([(.86 * k * math.sin(a), .86 * k * math.cos(a)), (.895 * k * math.sin(a), .895 * k * math.cos(a))], WHITE, .0040)
    b.done("plot")
    g = np.linspace(-2, 2, 256); d = np.abs(np.maximum(np.abs(g[None]), np.abs(g[:, None])) - 1.5)      # halo of a square frame, line at 1/8 from the edge, cut in 8 parts by display_elements.frame
    q = np.hypot(np.maximum(np.abs(g[None]) - 1.5, 0), np.maximum(np.abs(g[:, None]) - 1.5, 0)); d = np.where(q > 0, q, d); al = 78 * np.clip(1 - d / .5, 0, 1) ** 2.2
    for n, c in (("halo_g", GREEN), ("halo_y", (240, 226, 70))): P[n] = Image.fromarray(np.uint8(np.dstack([np.full_like(al, v) for v in c] + [al])))
    b = Pic(1024); b.ring(.97, GREEN, .008); b.ring(.70, (*DGREEN, 255), .004)      # compass rose
    for k in range(72):
        a = math.radians(k * 5); M = k % 6 == 0; r = .87 if M else .91 if k % 2 == 0 else .94; b.line([(r * math.sin(a), r * math.cos(a)), (.97 * math.sin(a), .97 * math.cos(a))], WHITE if M else GREEN, .009 if M else .005)
        if M: t = {0: "С", 9: "В", 18: "Ю", 27: "З"}.get(k // 2, str(k // 2)); b.text(.79 * math.sin(a), .77 * math.cos(a), t, .135, AMBER if len(t) == 1 and not t.isdigit() else WHITE, k * 5)
    b.done("rose")
    outline("plan", 768, 1024, (2, 1), (0, 1), 16.2); outline("side", 1024, 320, (0, 1), (1, 1), 21.0); outline("front", 1024, 256, (2, 1), (1, 1), 15.0, bold=True)
    dial("d_n2", 0, 110, 20, 5, 270, red=(103, 110), amber=(98, 103)); dial("d_egt", 0, 1200, 200, 50, 270, div=100, red=(1000, 1200), amber=(930, 1000))
    dial("d_ias", 0, 1600, 200, 50, 270, div=100, red=(1450, 1600)); dial("d_alt", 0, 1000, 100, 20, 360, start=0, div=100); dial("d_nz", -3, 9, 1, .5, 270, red=(8.5, 9), amber=(8, 8.5))
    b = Pic(512); r = np.hypot(*np.meshgrid(np.linspace(-1, 1, 512 * Q), np.linspace(-1, 1, 512 * Q))); y = np.linspace(1, -1, 512 * Q)[:, None]      # ball shading: dark limb, soft highlight
    al = np.where(r < 1, 235 * np.clip((r - .55) / .45, 0, 1) ** 2.6, 0); hl = np.clip(1 - np.hypot(np.linspace(-1, 1, 512 * Q)[None] + .28, y - .42) / .62, 0, 1) ** 2 * 70 * (r < 1); A = np.maximum(al, hl); c = np.where(hl > al, 255, 0); b.im = Image.fromarray(np.uint8(np.dstack([c, c, c, A]))); b.done("shade", 0)


def ball():
    """Attitude strip, +-90 deg at 10 px per degree: sky towards white at the horizon, orange-brown ground (night photo)."""
    W, H = 1024, 2048; y = (H / 2 - np.arange(H * Q) / Q - .5) / 10.0; t = np.clip(np.abs(y) / 60, 0, 1)[:, None] ** .8
    c = np.where(y[:, None] > 0, (1 - t) * np.array((214, 236, 255)) + t * np.array((22, 92, 190)), (1 - t) * np.array((236, 158, 52)) + t * np.array((92, 44, 10))); im = Image.fromarray(np.uint8(np.repeat(c[:, None], W * Q, 1))); d = ImageDraw.Draw(im); f = ImageFont.truetype(FONT, 34 * Q); X = W * Q / 2; Y = lambda v: (H / 2 - v * 10) * Q
    for v in range(-90, 91, 5):
        if v == 0: d.rectangle((0, Y(0) - 3 * Q, W * Q, Y(0) + 3 * Q), fill=(255, 255, 255)); continue
        w = (120 if v % 10 == 0 else 60) * Q; k = (18, 34, 70) if v > 0 else (255, 246, 226); d.line((X - w, Y(v), X + w, Y(v)), fill=k, width=5 * Q)
        if v % 10 == 0:
            for s in (-1, 1): d.text((X + s * (w + 40 * Q), Y(v)), str(abs(v)), font=f, fill=k, anchor="mm")
    save_dds(os.path.join(paths.COCKPIT_TEX, "su57_mfi_ball.dds"), im.resize((W, H), Image.BOX), "DXT1")


def main():
    art(); ball(); at = Image.new("RGBA", (N, N), (0, 0, 0, 0)); lay = {"rings": (0, 0), "rose": (1024, 0), "plan": (0, 1024), "d_n2": (768, 1024), "d_egt": (1280, 1024), "side": (768, 1536), "front": (768, 1856)}; b = Image.new("RGBA", (N, 512), (0, 0, 0, 0)); c = Image.new("RGBA", (N, N), (0, 0, 0, 0)); lay2 = {"d_ias": (0, 0), "d_alt": (512, 0), "d_nz": (1024, 0), "shade": (1536, 0)}; out = ["-- Generated by tools/cockpit/make_display_art.py: sprite -> texture, u0, v0, u1, v1 (v down)", "SPRITES = {"]
    P["front"] = P["front"].crop((0, 32, 1024, 224))
    for tex, im, L_ in (("SU57_SYM", at, lay), ("SU57_SYM2", b, lay2), ("SU57_SYM3", c, {"plot": (0, 0), "halo_g": (1600, 0), "halo_y": (1600, 300)})):
        for n, (x, y) in L_.items(): w, h = P[n].size; im.paste(P[n], (x, y)); out.append(f'\t{n} = {{ "{tex}", {x / im.width:.6f}, {y / im.height:.6f}, {(x + w) / im.width:.6f}, {(y + h) / im.height:.6f} }},')
    save_dds(os.path.join(paths.COCKPIT_TEX, "su57_mfi_sym.dds"), at, "DXT5"); save_dds(os.path.join(paths.COCKPIT_TEX, "su57_mfi_sym2.dds"), b, "DXT5"); save_dds(os.path.join(paths.COCKPIT_TEX, "su57_mfi_sym3.dds"), c.crop((0, 0, N, 1024 + 1024)), "DXT5"); open(os.path.join(paths.MOD, "Cockpit", "Scripts", "MFI", "sprites.lua"), "w", encoding="utf-8", newline="\r\n").write("\n".join(out + ["}", ""])); print("display art written")


if __name__ == "__main__":
    main()
