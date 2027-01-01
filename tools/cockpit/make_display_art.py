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
PALE = (112, 142, 126)
WHITE, GREEN, DGREEN, RED, AMBER, CYAN = (232, 242, 236), (110, 220, 135), (52, 104, 72), (255, 76, 62), (255, 186, 60), (110, 205, 245)
FONT = os.path.join(paths.ROOT, ".venv", "Lib", "site-packages", "matplotlib", "mpl-data", "fonts", "ttf", "DejaVuSans-Bold.ttf")      # free licence (Bitstream Vera / DejaVu), also for our display font
FONT_R = FONT.replace("-Bold", "")
P = {}                                                            # name -> RGBA picture


class Pic:
    """Square drawing board, coordinates -1..1 with y up; straight alpha."""
    def __init__(s, px, h=None): s.w, s.h = px * Q, (h or px) * Q; s.im = Image.new("RGBA", (s.w, s.h), (0, 0, 0, 0)); s.d = ImageDraw.Draw(s.im); s.k = s.w / 2; s.px = px
    def p(s, x, y): return s.w / 2 + x * s.k, s.h / 2 - y * s.k
    def line(s, pts, c, w): s.d.line([s.p(*q) for q in pts], fill=c, width=max(1, round(w * s.k)), joint="curve")
    def ring(s, r, c, w, a0=0, a1=360, x=0, y=0): (cx, cy), R = s.p(x, y), r * s.k; s.d.arc((cx - R, cy - R, cx + R, cy + R), a0 - 90, a1 - 90, fill=c, width=max(1, round(w * s.k)))
    def text(s, x, y, t, h, c, rot=0):
        f = ImageFont.truetype(FONT_R, int(h * s.k)); b = f.getbbox(t); im = Image.new("RGBA", (b[2] - b[0] + 8, b[3] - b[1] + 8), (*c[:3], 0)); ImageDraw.Draw(im).text((4 - b[0], 4 - b[1]), t, font=f, fill=c)
        if rot: im = im.rotate(-rot, expand=True, resample=Image.BICUBIC)
        cx, cy = s.p(x, y); s.im.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))
    def done(s, name, glow=.35):
        a = np.asarray(s.im.resize((s.w // Q, s.h // Q), Image.BOX), np.float32); al = a[..., 3:] / 255; pre = np.dstack([a[..., :3] * al, a[..., 3:]])
        g = np.dstack([(.6 * ndimage.gaussian_filter(pre[..., i], 2.2) + .4 * ndimage.gaussian_filter(pre[..., i], 7)) for i in range(4)]); pre = np.maximum(pre, g * glow * 2)          # light bleeding round bright lines, as an LCD shows on photos
        al = np.maximum(pre[..., 3:], 1e-3) / 255; P[name] = Image.fromarray(np.uint8(np.clip(np.dstack([pre[..., :3] / al, pre[..., 3:]]), 0, 255)))


def dial(name, lo, hi, major, minor, sweep, start=None, div=1, red=None, amber=None, title="", fmt="{:.0f}", c=GREEN, size=512):
    b = Pic(size); start = -sweep / 2 if start is None else start; ang = lambda v: start + sweep * (v - lo) / (hi - lo); full = abs(sweep - 360) < 1
    for r_, g_ in ((.97, 26), (.955, 13), (.80, 15), (.62, 17), (.42, 19)): b.d.ellipse([*b.p(-r_, r_), *b.p(r_, -r_)], fill=(20, 50, 28, 255) if r_ == .97 else (0, 0, 0, 255))      # black face, thin rim
    b.ring(.90, DGREEN, .012, ang(lo), ang(hi) if not full else ang(lo) + 360)
    for rng, col in ((amber, AMBER), (red, RED)):
        if rng: b.ring(.90, col, .040, ang(rng[0]), ang(rng[1]))
    n = int(round((hi - lo) / minor))
    for i in range(n + (0 if full else 1)):
        v = lo + i * minor; a = math.radians(ang(v)); M = abs(v / major - round(v / major)) < 1e-6; r0 = .77 if M else .845; b.line([(r0 * math.sin(a), r0 * math.cos(a)), (.90 * math.sin(a), .90 * math.cos(a))], WHITE if M else (150, 190, 164), .016 if M else .009)
        if M: b.text(.60 * math.sin(a), .60 * math.cos(a), fmt.format(v / div), .165, (214, 228, 219))
    b.done(name, .10)


def outline(name, w, h, u, v, span, cx=0.0, bold=False):
    """Shaded picture of our own exterior mesh seen along one axis: lit from the upper left, thin panel edges, bright outline."""
    V, F, own, part = [], [], [], ""
    for l in open(os.path.join(paths.SHAPES_SRC, "su57_base.obj"), encoding="utf-8"):
        if l.startswith("v "): V.append([float(t) for t in l.split()[1:4]])
        elif l.startswith("o "): part = l.split()[1]
        elif l.startswith("f "): F.append([int(t.split("/")[0]) - 1 for t in l.split()[1:]]); own.append(part)
    V = np.array(V); K = w * Q / span; dep = [a for a in range(3) if a not in (u[0], v[0])][0]; X = V[:, u[0]] * u[1] - cx; Y = V[:, v[0]] * v[1]; x, y = w * Q / 2 + X * K, h * Q / 2 - Y * K
    own = ["Nozzle" if q[:6] in ("Nozzle", "Barrel") else q for q in own]; names = sorted(set(own)); order = np.argsort([V[f, dep].mean() for f in F]); idm = Image.new("L", (w * Q, h * Q), 0); d = ImageDraw.Draw(idm); sh = Image.new("L", idm.size, 0); ds = ImageDraw.Draw(sh)
    A = np.stack([X, Y, V[:, dep]], 1); L_ = np.array((-.45, .55, .70)); L_ /= np.linalg.norm(L_)
    for i in order:
        f = F[i]; n = np.cross(A[f[1]] - A[f[0]], A[f[2]] - A[f[0]]); q = np.linalg.norm(n); n = n / q if q > 1e-12 else np.array((0, 0, 1.)); n = -n if n[2] < 0 else n; g = 40 + 200 * max(0, float(n @ L_)) ** 1.3; g *= .45 if own[i] == "Nozzle" else .30 if "anopy" in own[i] else 1
        pts = [(x[j], y[j]) for j in f]; d.polygon(pts, fill=1 + names.index(own[i]) * 7 % 250); ds.polygon(pts, fill=int(g))
    a = ndimage.median_filter(np.asarray(idm), 11); e = np.zeros(a.shape, bool); e[1:] |= a[1:] != a[:-1]; e[:, 1:] |= a[:, 1:] != a[:, :-1]; sil = a > 0; o = sil ^ ndimage.binary_erosion(sil, iterations=5 if bold else 3)
    t = ndimage.gaussian_filter(ndimage.median_filter(np.asarray(sh), 5).astype(float), 2.0)[..., None] / 255; col = (1 - t) * np.array((12, 26, 22)) + t * np.array((150, 190, 176)); out = np.dstack([col, np.where(sil, 255, 0)]); out[e & sil, :3] *= .45; out[o] = (168, 214, 188, 255)
    b = Pic(w, h); b.im = Image.fromarray(out.clip(0, 255).astype(np.uint8)); b.d = ImageDraw.Draw(b.im); b.done(name, 0)


def rrect(w, h, r, x0=0, y0=0, x1=None, y1=None):
    """Signed distance (px) to a rounded rectangle, negative inside."""
    x1, y1 = x1 or w, y1 or h; X, Y = np.meshgrid(np.arange(w) + .5, np.arange(h) + .5); dx = np.abs(X - (x0 + x1) / 2) - (x1 - x0) / 2 + r; dy = np.abs(Y - (y0 + y1) / 2) - (y1 - y0) / 2 + r
    return np.hypot(np.maximum(dx, 0), np.maximum(dy, 0)) + np.minimum(np.maximum(dx, dy), 0) - r


def ui_art():
    """Parts of the user interface: panels, keys and value fields (stretched in 9 parts by display_elements.panel), the screen
    ground, the radar search sector and the own-aircraft mark."""
    def plate(name, w, h, r, top, bot, edge, ew=2.0, ea=255, fa=245, head=0, headc=None, under=None):
        D = rrect(w, h, r, 1, 1, w - 1, h - 1); t = np.linspace(0, 1, h)[:, None, None]; c = np.array(top) * (1 - t) + np.array(bot) * t; c = np.repeat(c, w, 1)
        if head: c[:head] = np.array(headc) * np.linspace(1.12, .88, head)[:, None, None]; c[head - 1:head + 1] = edge
        if under: c[-7:-2] = under
        k = np.clip(1.5 - np.abs(D + ew / 2) / ew * 1.5, 0, 1)[..., None]; c = c * (1 - k) + np.array(edge) * k; al = np.clip(.5 - D, 0, 1) * (fa + (ea - fa) * k[..., 0]); P[name] = Image.fromarray(np.dstack([c, al]).clip(0, 255).astype(np.uint8))
    K0 = (0, 0, 0)                                                 # unlit: a lit "black" glows at night
    plate("panel", 256, 256, 14, K0, K0, (44, 82, 63), fa=255); plate("panelh", 256, 256, 14, K0, K0, (44, 82, 63), fa=255, head=72, headc=K0)
    plate("key", 128, 64, 10, K0, K0, (50, 86, 68), fa=255); plate("keyon", 128, 64, 10, (42, 112, 76), (22, 66, 46), (130, 226, 160), under=(150, 245, 180))
    plate("field", 128, 64, 8, K0, K0, (62, 110, 84), fa=255); plate("alert", 128, 64, 8, (196, 40, 32), (138, 20, 18), (255, 130, 112)); plate("caution", 128, 64, 8, (224, 160, 40), (176, 116, 18), (255, 214, 120))
    n, m = 512, 896; y, x = np.mgrid[0:n, 0:m]; dx, dy = x + .5 - m / 2, n - .5 - y; r = np.hypot(dx, dy) / n; a = np.abs(np.degrees(np.arctan2(dx, dy)))      # sector +-60 deg, apex at the bottom centre, radius = height
    w_ = np.where((r < .995) & (a < 60), 16 + 46 * r ** 2, 0); w_ = np.maximum(w_, 150 * np.clip(1.4 - np.abs(a - 60) * np.radians(1) * r * n / 1.2, 0, 1) * (r < .995)); P["sector"] = Image.fromarray(np.dstack([np.full((n, m), c) for c in (90, 220, 150)] + [w_]).astype(np.uint8))
    m = P["plan"].getchannel("A").resize((192, 256), Image.LANCZOS); im = np.asarray(m, float); ed = np.clip(ndimage.gaussian_filter(im, 1.2) - ndimage.minimum_filter(im, 7) * .85, 0, 255); P["own"] = Image.fromarray(np.dstack([np.full(im.shape, v) for v in (236, 246, 240)] + [np.maximum(np.clip(ed * 1.6, 0, 255), im * .35)]).astype(np.uint8))


def font():
    """Our own display font: DejaVu Sans, narrowed to an even width, in the grid of the stock font (7 x 7 cells, 96 x 146 px,
    capitals 95 px high). Writes su57_font_en / _ru / _ex.dds and Cockpit/Scripts/MFI/font.lua."""
    sets = {"en": " *+-./0123456789:ABCDEFGHIJKLMNOPQRSTUVWXYZ[]>o^%", "ru": "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ", "ex": "абвгдеёжзийклмнопрстуфхцчшщъыьэюя°=(),<_"}
    k = 4; f = ImageFont.truetype(FONT_R, round(130 * k)); step = 1024 / 7; lua = ["-- Generated by tools/cockpit/make_display_art.py: character codes of our display font (Unicode), one picture per set", "SU57_FONT_SETS = {"]
    for n, chars in sets.items():
        at = Image.new("L", (1024, 1024), 0)
        for i, c in enumerate(chars):
            if c == " ": continue
            b = f.getbbox(c, anchor="ls"); g = Image.new("L", (b[2] - b[0] + 8 * k, 146 * k), 0); ImageDraw.Draw(g).text((4 * k - b[0], 121 * k), c, font=f, fill=255, anchor="ls", stroke_width=round(.7 * k), stroke_fill=255)
            w = (b[2] - b[0]) / k * .80; w = min(w, 74); W = max(1, round(g.width / (b[2] - b[0]) * w)); g = g.resize((W, 146), Image.LANCZOS); r, q = divmod(i, 7); at.paste(g, (round(q * step) + 43 - W // 2, round(r * step)))
        im = Image.new("RGBA", (1024, 1024), (255, 255, 255, 0)); im.putalpha(at); save_dds(os.path.join(paths.COCKPIT_TEX, f"su57_font_{n}.dds"), im, "DXT5"); lua.append(f"\t{n} = {{ {', '.join(str(ord(c)) for c in chars)} }},")
    open(os.path.join(paths.MOD, "Cockpit", "Scripts", "MFI", "font.lua"), "w", encoding="utf-8", newline="\r\n").write("\n".join(lua + ["}", ""]))


def art():
    b = Pic(1024)                                                  # EW rings: thin, nearly equal, plain cross (night photo)
    for i in range(1, 7): b.ring(.97 * i / 6, (*PALE, 235), .0046)
    for q in (((-.97, 0), (-.08, 0)), ((.08, 0), (.97, 0)), ((0, .08), (0, .97)), ((0, -.97), (0, -.08))): b.line(q, (*PALE, 200), .0042)
    b.done("rings", .10)
    b = Pic(1536, 1034); k = 1 / 1.36                              # tactical plot, cut off by its frame: 1.36 page units = half width
    for i in range(1, 12): b.ring(.86 / 6 * i * k, (*PALE, 230), .0034)
    for q in (((-1, 0), (-.08, 0)), ((.08, 0), (1, 0)), ((0, .08), (0, .7)), ((0, -.7), (0, -.08))): b.line(q, (*PALE, 200), .0030)
    for t in range(0, 360, 30): a = math.radians(t); b.line([(.86 * k * math.sin(a), .86 * k * math.cos(a)), (.895 * k * math.sin(a), .895 * k * math.cos(a))], WHITE, .0040)
    b.done("plot", .10)
    g = np.linspace(-2, 2, 256); d = np.abs(np.maximum(np.abs(g[None]), np.abs(g[:, None])) - 1.5)      # halo of a square frame, line at 1/8 from the edge, cut in 8 parts by display_elements.frame
    q = np.hypot(np.maximum(np.abs(g[None]) - 1.5, 0), np.maximum(np.abs(g[:, None]) - 1.5, 0)); d = np.where(q > 0, q, d); al = 78 * np.clip(1 - d / .5, 0, 1) ** 2.2
    for n, c in (("halo_g", GREEN), ("halo_y", (240, 226, 70))): P[n] = Image.fromarray(np.uint8(np.dstack([np.full_like(al, v) for v in c] + [al])))
    for name, size, card in (("rose", 1024, "СВЮЗ"), ("rose_en", 1000, "NESW")):                  # compass rose, one per cockpit language
      b = Pic(size); b.ring(.97, (120, 176, 142), .0050); b.ring(.70, (*DGREEN, 255), .0030)
      for k in range(72):
        a = math.radians(k * 5); M = k % 6 == 0; r = .87 if M else .91 if k % 2 == 0 else .94; b.line([(r * math.sin(a), r * math.cos(a)), (.97 * math.sin(a), .97 * math.cos(a))], WHITE if M else (140, 184, 156), .0065 if M else .0036)
        if M: t = dict(zip((0, 9, 18, 27), card)).get(k // 2, str(k // 2)); b.text(.79 * math.sin(a), .79 * math.cos(a), t, .115, CYAN if len(t) == 1 and not t.isdigit() else (214, 228, 219), k * 5)
      b.done(name, .10)
    outline("plan", 768, 1024, (2, 1), (0, 1), 16.2); outline("side", 1024, 320, (0, 1), (1, 1), 21.0); outline("front", 1024, 256, (2, 1), (1, 1), 15.0, bold=True)
    dial("d_n2", 0, 110, 20, 5, 270, red=(103, 110), amber=(98, 103)); dial("d_egt", 0, 1200, 200, 50, 270, div=100, red=(1000, 1200), amber=(930, 1000))
    dial("d_ias", 0, 1600, 200, 50, 270, div=100, red=(1450, 1600)); dial("d_alt", 0, 1000, 100, 20, 360, start=0, div=100); dial("d_kt", 0, 900, 100, 20, 270, div=100, red=(783, 900))      # d_kt: the airspeed dial in knots, same limit (1450 km/h)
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
    art(); ball(); ui_art(); font(); at = Image.new("RGBA", (N, N), (0, 0, 0, 0)); lay = {"rings": (0, 0), "rose": (1024, 0), "plan": (0, 1024), "d_n2": (768, 1024), "d_egt": (1280, 1024), "side": (768, 1536), "front": (768, 1856)}; b = Image.new("RGBA", (N, 512), (0, 0, 0, 0)); c = Image.new("RGBA", (N, N), (0, 0, 0, 0)); lay2 = {"d_ias": (0, 0), "d_alt": (512, 0), "d_kt": (1024, 0), "shade": (1536, 0)}; ui = Image.new("RGBA", (1024, 512), (0, 0, 0, 0)); out = ["-- Generated by tools/cockpit/make_display_art.py: sprite -> texture, u0, v0, u1, v1 (v down)", "SPRITES = {"]
    P["front"] = P["front"].crop((0, 32, 1024, 224))
    for tex, im, L_ in (("SU57_SYM", at, lay), ("SU57_SYM2", b, lay2), ("SU57_SYM3", c, {"plot": (0, 0), "halo_g": (1600, 0), "halo_y": (1600, 300), "sector": (0, 1100), "own": (1600, 600), "rose_en": (1040, 1040)}), ("SU57_UI", ui, {"panel": (0, 0), "panelh": (264, 0), "key": (528, 0), "keyon": (664, 0), "field": (528, 72), "alert": (664, 72), "caution": (800, 72)})):
        for n, (x, y) in L_.items(): w, h = P[n].size; im.paste(P[n], (x, y)); out.append(f'\t{n} = {{ "{tex}", {x / im.width:.6f}, {y / im.height:.6f}, {(x + w) / im.width:.6f}, {(y + h) / im.height:.6f} }},')
    save_dds(os.path.join(paths.COCKPIT_TEX, "su57_mfi_sym.dds"), at, "DXT5"); save_dds(os.path.join(paths.COCKPIT_TEX, "su57_mfi_sym2.dds"), b, "DXT5"); save_dds(os.path.join(paths.COCKPIT_TEX, "su57_mfi_ui.dds"), ui, "RAW"); save_dds(os.path.join(paths.COCKPIT_TEX, "su57_mfi_sym3.dds"), c.crop((0, 0, N, 1024 + 1024)), "DXT5"); open(os.path.join(paths.MOD, "Cockpit", "Scripts", "MFI", "sprites.lua"), "w", encoding="utf-8", newline="\r\n").write("\n".join(out + ["}", ""])); print("display art written")


if __name__ == "__main__":
    main()
