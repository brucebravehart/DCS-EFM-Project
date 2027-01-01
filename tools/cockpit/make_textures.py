"""Paints the Su-57 cockpit artwork: the panel plates (one atlas: paint, legends, height, roughness, backlight), the small
labels, the annunciator atlas and the cloth / webbing height tiles used by the bake in build_cockpit.py.

    python tools/cockpit/make_textures.py         (needs numpy, scipy, pillow; run before build_cockpit.py)

Layout comes from layout.py. Every plate is painted twice: colour and a height map in millimetres; the normal map is
derived from the height, so edges, screw slots, engraved legends and switch washers catch the light. Results go to
Shape/Source/tex; build_cockpit.py adds the baked ambient occlusion and writes the shipped files to Cockpit/Textures.
"""
import math, os, sys
import numpy as np
from scipy.ndimage import gaussian_filter
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # tools/
from common import paths
from cockpit import layout as L

OUT = os.path.join(paths.COCKPIT_SRC, "tex")
rng = np.random.default_rng(57)
TEAL, PLATE, LEGEND = (68, 92, 105), (77, 103, 116), (238, 241, 236)
BLACK = (25, 26, 28)
PPM, SS = L.PLATE_PPM, 2                    # texels per metre, supersampling while drawing
K = PPM * SS


def font(mm, bold=False):
    win = os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts"); px = max(7, int(mm / 1000 * K * 1.78))
    f = ImageFont.truetype(os.path.join(win, "bahnschrift.ttf"), px)
    try: f.set_variation_by_axes([600 if bold else 480, 82])
    except Exception: pass
    return f


def noise(h, w, scale, seed):
    """Smooth value noise in -1..1."""
    r = np.random.default_rng(seed).normal(0, 1, (max(2, int(h / scale) + 3), max(2, int(w / scale) + 3))).astype(np.float32)
    a = np.asarray(Image.fromarray(r).resize((w, h), Image.BICUBIC)); return a / (np.abs(a).max() + 1e-6)


class Paint:
    """Drawing surface of one plate: colour, height (mm), roughness, metal, glow, paint-free mask."""
    def __init__(s, w, h, base, rough):
        s.w, s.h = int(round(w * K)), int(round(h * K)); s.H = h; new = lambda m, v: Image.new(m, (s.w, s.h), v)
        s.c, s.z, s.r, s.m, s.g, s.e = new("RGB", base), new("F", 0.0), new("L", rough), new("L", 0), new("L", 0), new("L", 0)      # e: engraved text
        s.D = {k: ImageDraw.Draw(getattr(s, k)) for k in "czrmg"}

    def px(s, a, b): return a * K, (s.H - b) * K

    def rr(s, a0, b0, a1, b1, rad, color=None, z=None, rough=None, metal=None):
        (x0, y1), (x1, y0) = s.px(a0, b0), s.px(a1, b1); q = (x0, y0, x1, y1); r = rad * K
        if color: s.D["c"].rounded_rectangle(q, r, fill=color)
        if z is not None: s.D["z"].rounded_rectangle(q, r, fill=z)
        if rough is not None: s.D["r"].rounded_rectangle(q, r, fill=rough)
        if metal is not None: s.D["m"].rounded_rectangle(q, r, fill=metal)

    def disc(s, a, b, r, color=None, z=None, rough=None, metal=None):
        x, y = s.px(a, b); q = (x - r * K, y - r * K, x + r * K, y + r * K)
        for k, v in (("c", color), ("z", z), ("r", rough), ("m", metal)):
            if v is not None: s.D[k].ellipse(q, fill=v)

    def screw(s, a, b, r=.0026):
        t = rng.uniform(0, math.pi); s.disc(a, b, r * 1.28, None, -.35); s.disc(a, b, r, (150, 153, 152), .10, 80, 235); s.disc(a, b, r * .8, (166, 168, 166), .16, 72, 240)
        x, y = s.px(a, b); d = r * K * .86; q = (x - d * math.cos(t), y - d * math.sin(t), x + d * math.cos(t), y + d * math.sin(t)); w = int(r * K * .34)
        s.D["c"].line(q, (34, 36, 37), w); s.D["z"].line(q, -.55, w); s.D["m"].line(q, 40, w)

    def text(s, a, b, t, mm=2.5, anchor="mm", bold=False, rot=0, glow=True, color=LEGEND):
        f = font(mm, bold); x, y = s.px(a, b)
        box = ImageDraw.Draw(Image.new("L", (1, 1))).multiline_textbbox((0, 0), t, font=f, anchor="la", align="center", spacing=f.size * .10); w, h = int(box[2] - box[0]) + 6, int(box[3] - box[1]) + 6
        m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).multiline_text((3 - box[0], 3 - box[1]), t, font=f, fill=255, align="center", spacing=f.size * .10)
        if rot: m = m.rotate(rot, expand=True, resample=Image.BICUBIC); w, h = m.size
        p = (int(x - {"l": 0, "m": w / 2, "r": w}[anchor[0]]), int(y - {"t": 0, "m": h / 2, "b": h}[anchor[1]]))
        s.c.paste(color, p, m); s.e.paste(255, p, m); s.r.paste(150, p, m)
        if glow: s.g.paste(255, p, m)

    def line(s, pts, mm=.45, color=LEGEND, glow=True):
        q = [s.px(*p) for p in pts]; w = max(2, int(mm / 1000 * K)); s.D["c"].line(q, color, w, "curve"); s.D["z"].line(q, -.10, w)
        if glow: s.D["g"].line(q, 255, w)

    def arc(s, a, b, r, t0, t1, mm=.6): s.line([(a + r * math.sin(math.radians(t)), b + r * math.cos(math.radians(t))) for t in np.linspace(t0, t1, 24)], mm)


def plate_title(p, a0, a1, b, t):
    """Section title with the white brackets running down both sides, as on the photographed panels."""
    f = font(2.9, True); w = ImageDraw.Draw(p.c).textlength(t, font=f) / K; c = (a0 + a1) / 2; p.text(c, b, t, 2.9, bold=True)
    for sg, e in ((-1, a0), (1, a1)):
        if (e - c) * sg > w / 2 + .006 and t == "ДОЗАПРАВКА": p.line([(c + sg * (w / 2 + .003), b), (e, b), (e, b - .006)], .45)


def switch_marks(p, sk):
    for arg, (kind, k, s, t, label) in L.SWITCHES.items():
        if k != sk: continue
        if kind in ("sw2", "sw3"):
            red = arg in L.GUARDED; p.disc(s, t, .0100, (150, 153, 150), .15, 85, 220); p.disc(s, t, .0088, (120, 123, 121), .05, 100, 220)
            if red: p.rr(s - .0165, t - .0235, s + .0165, t + .0265, .002, (28, 29, 31), .35, 130)
            up = .0300 if red else .0170
            p.text(s, t + up + .0008, label, 3.9)
            if not red and sk != "knee": p.text(s + .0120, t + .0065, "ВКЛ", 1.9, "lm"); p.text(s + .0125, t - .0065, "ОТКЛ" if kind == "sw2" else "АВТ", 1.9, "lm")
        elif kind == "btn": p.rr(s - .0125, t - .0125, s + .0125, t + .0125, .003, tuple(int(v * .72) for v in TEAL), -.2); p.text(s, t + (.0250 if arg in L.GUARDED else .0182), label, 3.6)
        elif kind == "knob":
            small = sk == "ufcp"; r = .0145 if small else .0165; p.arc(s, t, r, -135, 135, .55)
            for q in range(-135, 136, 45): a = math.radians(q); p.line([(s + r * math.sin(a), t + r * math.cos(a)), (s + (r + .0018) * math.sin(a), t + (r + .0018) * math.cos(a))], .45)
            p.text(s, t + r + (.0036 if small else .0062), label, 2.7 if small else 3.8)


def paint_plate(key):
    S = L.SURFACES[key]; w, h = S["W"], S["H"]; dark = key == "ufcp"; p = Paint(w, h, BLACK if dark else TEAL, 122 if dark else 138)
    if not dark:
        for (sk, a0, a1, b0, b1, title) in L.SUBPANELS:
            if sk != key: continue
            p.rr(a0 - .0012, b0 - .0012, a1 + .0012, b1 + .0012, .0035, (38, 55, 61), -.8); p.rr(a0, b0, a1, b1, .0030, PLATE, .55); q = .0052
            for a in (a0 + q, a1 - q):
                for b in ((b0 + q, b1 - q) if b1 - b0 < .13 else (b0 + q, (b0 + b1) / 2, b1 - q)): p.screw(a, b)
            if not title: continue
            if a1 - a0 > .075: plate_title(p, a0 + .012, a1 - .012, b1 - .0062, title)
            else: p.text(a0 + .0062 if key == "lcon" else (a0 + a1) / 2, (b0 + b1) / 2 if key == "lcon" else b1 - .006, title, 2.7, bold=True, rot=90 if key == "lcon" else 0)
    if key == "lcon":
        a0, a1 = L.THROTTLE["s"]; b0, b1 = L.THROTTLE["t"]; p.rr(a0 - .002, b0, a1 + .002, b1, .004, (56, 84, 93), -.3); c = L.THROTTLE["pivot_st"][0]; p.rr(c - .009, b0 + .012, c + .009, b1 - .012, .006, (10, 11, 12), -2.0, 190)
        for fr, tx in ((.90, "ФОРСАЖ"), (.66, "МАКС"), (.13, "МГ")): b = b0 + (b1 - b0) * fr; p.line([(a0 + .004, b), (a0 + .016, b)], .6); p.text(a0 + .010, b + .0035, tx, 2.0)
        for a, r in ((.055, .017), (.140, .013)):                      # oxygen flow indicator and regulator dial
            p.disc(a, .046, r + .002, (150, 152, 150), .5, 90, 200); p.disc(a, .046, r, (16, 17, 18), -.4, 60)
            for q in range(-120, 121, 30): t = math.radians(q); p.line([(a + r * .72 * math.sin(t), .046 + r * .72 * math.cos(t)), (a + r * .92 * math.sin(t), .046 + r * .92 * math.cos(t))], .5)
            p.line([(a, .046), (a - r * .5, .046 + r * .45)], .9)
        p.text(.055, .0215, "ПОТОК", 2.2); p.text(.140, .0215, "О2  кгс/см²", 2.2)
    if key == "rcon":
        for i in range(8):                                             # radio panel: key block and a frequency window
            a, b = .040 + .022 * (i % 4), .060 + .026 * (i // 4); p.rr(a - .009, b - .010, a + .009, b + .010, .002, (30, 31, 33), .9, 130); p.text(a, b, ("УКВ", "КВ", "СПУ", "АРК", "1", "2", "3", "АВАР")[i], 2.0)
        p.rr(.032, .118, .118, .136, .002, (12, 13, 14), -.4, 45); p.disc(.150, .075, .014, (24, 25, 27), 1.2, 130); p.arc(.150, .075, .0175, -135, 135); p.text(.150, .1005, "ГРОМК", 2.4); p.line([(.150, .078), (.150, .088)], 1.0)
        for a, tx in ((.055, "ОТКЛ"), (.125, "НОРМ")): p.text(a, .240, tx, 2.4)
        p.rr(.035, .190, .080, .222, .002, (28, 29, 31), .6, 130); p.text(.0575, .206, "СБРОС\nТАБЛО", 2.4); p.rr(.105, .190, .150, .222, .002, (28, 29, 31), .6, 130); p.text(.1275, .206, "КОНТРОЛЬ\nЛАМП", 2.4)
    if key == "rfwd":
        for a, b in ((.008, .008), (w - .008, .008), (.008, h - .008), (w - .008, h - .008), (.008, h / 2), (w - .008, h / 2)): p.screw(a, b, .003)
    if key == "lfwd":
        p.text(.112, .1815, "ИЗЛУЧЕНИЕ", 3.0); p.line([(.061, .262), (.061, .114), (.150, .114)], .7); p.disc(.095, .040, .0095, (38, 55, 61), -1.2)      # dividers and capped hole (photo)
        p.rr(.154, .012, .183, .158, .003, (30, 42, 47), -.5)
    if key == "lwing":
        p.rr(.0245, .024, .0695, .132, .008, TEAL, 1.2); p.rr(.0375, .045, .0565, .119, .004, (18, 19, 20), -1.2, 150)
        p.text(.0305, .110, "УБР", 2.2, rot=90); p.text(.0305, .056, "ВЫП", 2.2, rot=90); p.rr(.0730, .020, .0885, .036, .001, (30, 31, 33), .8); p.rr(.0748, .0218, .0867, .0342, .001, (120, 92, 30), .4, 80); p.text(.081, .041, "ТОРМ", 1.9)
    if key in ("lstrip", "rstrip"):
        p.rr(.003, .003, w - .003, h - .003, .004, PLATE, .3)
        for a in (.009, w - .009): p.screw(a, .010); p.screw(a, h - .010)
        if key == "lstrip":
            x = L.SWITCHES[112][2]; p.text(x + (-.034 if key == "rstrip" else .034), .066, "ПК+ОГНЕТ", 2.3); p.text(L.HOOD_LAMPS[225][1], .012, "ПОЖАР", 2.2); p.rr(.118, .022, .152, .058, .002, (30, 30, 32), .5); p.text(.135, .013, "СМ ОТКАЗ", 2.4)
            for i in range(5): p.line([(.121 + .0062 * i, .025), (.125 + .0062 * i, .055)], 2.2, (196, 160, 34), False)
        else:
            x = L.SWITCHES[113][2]; p.text(x + (-.034 if key == "rstrip" else .034), .066, "ПК+ОГНЕТ", 2.3); p.text(L.HOOD_LAMPS[226][1], .012, "ПОЖАР", 2.2); p.text(.045, .012, "ВНИМАНИЕ", 2.2)
            for i in range(4): a, b = .078 + .0 * i + .017 * (i % 2), .031 + .020 * (i // 2); p.rr(a - .0075, b - .0088, a + .0075, b + .0088, .0015, (30, 38, 42), -.5, 70)
    if key == "ufcp":
        for a in (.024, .266): p.text(a, .0095, "СИНЕ +ТВ" if a < .1 else "ЗЕЛ/КРАС", 1.9)
    switch_marks(p, key)
    if key == "knee": x = L.SWITCHES[155][2]; p.line([(.139, .104), (.139, .010)], .7); p.text(.054, .069, "ПОДСВ", 2.6); p.text(.083, .069, "ЗАПР", 2.6)
    # finish: soft bevels, brush-painted unevenness, scuffed edges, dirt round raised parts
    n = (p.w // SS, p.h // SS); f = lambda im: np.asarray(im.resize(n, Image.BOX), np.float32)
    z, c, r, m, g = f(p.z) - .10 * f(p.e) / 255, f(p.c), f(p.r), f(p.m), f(p.g); H, W_ = z.shape
    blur = gaussian_filter
    zz = blur(z, .8); fine = np.random.default_rng(len(key)).normal(0, 1, z.shape).astype(np.float32); peel = blur(fine, 2.2) * 2.2
    edge = np.clip(zz - blur(zz, 5), -1, 1); wear = np.clip(edge * 2.6 - .25 + .55 * noise(H, W_, 14, 3) + .25 * noise(H, W_, 90, 4), 0, 1) * (z > .2) * (m < 40); dirt = np.clip(-edge * 1.2, 0, 1)
    si = Image.new("L", n, 0); sd = ImageDraw.Draw(si); q = np.random.default_rng(len(key) + 40)                  # fine scratches and small chips
    for _ in range(int(n[0] * n[1] / 16000)): x, y, a, l = q.uniform(0, n[0]), q.uniform(0, n[1]), q.normal(.4, .5), q.exponential(22); sd.line((x, y, x + l * math.cos(a), y + l * math.sin(a)), fill=int(q.uniform(30, 130)), width=1)
    for _ in range(int(n[0] * n[1] / 60000)): x, y, l = q.uniform(0, n[0]), q.uniform(0, n[1]), q.uniform(1, 3.2); sd.ellipse((x - l, y - l * .7, x + l, y + l * .7), fill=230)
    scr = np.asarray(si, np.float32) / 255 * (z > -.2) * (m < 40)
    tone = 1 + .035 * noise(H, W_, 260, 5) + .022 * noise(H, W_, 40, 6) + .012 * blur(fine, .7); c = c * tone[..., None]; grime = np.clip(noise(H, W_, 120, 7) * .5 + noise(H, W_, 24, 8) * .4 - .25, 0, 1)[..., None]
    c = c * (1 - .34 * grime) * (1 - .45 * dirt[..., None]); w_ = np.clip(wear * .95 + scr * .5, 0, 1)[..., None]; c = c * (1 - w_) + np.array((150, 164, 166) if not dark else (92, 94, 96)) * w_
    r = r + 16 * noise(H, W_, 60, 9) + 10 * blur(fine, 1.0) + 22 * grime[..., 0] - 14 * wear; gy, gx = np.gradient(zz + .010 * peel); mm = 1000 / PPM
    nn = np.stack([-gx / mm, gy / mm, np.ones_like(gx)], -1); nn /= np.linalg.norm(nn, axis=-1, keepdims=True)
    g = np.maximum(g, .30 * blur(g, 2.0)); glow = g[..., None] / 255 * np.array((255, 176, 104))
    u8 = lambda a: np.uint8(np.clip(a, 0, 255) + .5); return u8(c), u8((nn * .5 + .5) * 255), u8(np.stack([np.full_like(r, 255), r, m], -1)), u8(glow)


def plates():
    N = L.PLATE_ATLAS; at = [np.zeros((N, N, 3), np.uint8) for _ in range(4)]
    for a, v in zip(at, (TEAL, (128, 128, 255), (255, 115, 0), (0, 0, 0))): a[:] = v
    for key, (x, y) in L.PLATE_RECT.items():
        for a, im in zip(at, paint_plate(key)):
            h, w = im.shape[:2]; q = 5; e = np.pad(im, ((q, q), (q, q), (0, 0)), "edge"); a[y - q:y + h + q, x - q:x + w + q] = e
    for a, n in zip(at, ("diff", "nrm", "orm", "glow")): Image.fromarray(a).save(os.path.join(OUT, f"plates_{n}.png"), compress_level=1)


def decals():
    N = L.DECAL_ATLAS; im = Image.new("RGB", (N, N), (30, 30, 32)); d = ImageDraw.Draw(im)
    for n, (x, y, w, h) in L.decal_rects().items():
        t, _, mmh, fg, bg = L.DECALS[n]; d.rectangle((x - 2, y - 2, x + w + 2, y + h + 2), fill=bg); q = 200; path = os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts", "bahnschrift.ttf")
        while q > 8:
            f = ImageFont.truetype(path, q); b = d.multiline_textbbox((0, 0), t, font=f, align="center", spacing=q * .12)
            if b[2] - b[0] < w * .90 and b[3] - b[1] < h * .80: break
            q -= 2
        d.multiline_text((x + w / 2, y + h / 2), t, font=f, fill=fg, anchor="mm", align="center", spacing=q * .12)
    a = np.asarray(im, np.float32); a = a * (1 + .05 * noise(N, N, 30, 1)[..., None]); Image.fromarray(np.uint8(np.clip(a, 0, 255))).save(os.path.join(OUT, "decals.png"), compress_level=1)


def lamps():
    cols, rows = L.LAMP_ATLAS; cw, ch = 256, 128; colour = {"red": (255, 70, 48), "amber": (255, 186, 60), "green": (110, 255, 130)}; path = os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts", "bahnschrift.ttf")
    for lit in (False, True):
        im = Image.new("RGB", (cols * cw, rows * ch), (12, 12, 13)); d = ImageDraw.Draw(im)
        for i, arg in enumerate(L.LAMP_ORDER):
            text, col = L.LAMPS[arg]; c = colour[col]; x0, y0 = (i % cols) * cw, (i // cols) * ch
            cell = Image.fromarray(np.uint8(np.clip(np.array(c) * (.34 - .20 * np.hypot((np.mgrid[0:ch, 0:cw][1] - cw / 2) / (cw / 2), (np.mgrid[0:ch, 0:cw][0] - ch / 2) / (ch / 2))[..., None]) if lit else np.full((ch, cw, 3), (34, 36, 37)), 0, 255))); im.paste(cell, (x0, y0))
            f = ImageFont.truetype(path, 46); t = text if d.textlength(text, font=f) < cw - 24 else text.replace(" ", "\n", 1); q = 46
            while d.multiline_textbbox((0, 0), t, font=f)[2] > cw - 20: q -= 2; f = ImageFont.truetype(path, q)
            d.multiline_text((x0 + cw / 2, y0 + ch / 2), t, font=f, fill=tuple(min(255, int(v * .55 + 130)) for v in c) if lit else (92, 95, 96), anchor="mm", align="center", spacing=2)
        if lit: im = ImageChops.screen(im, im.filter(ImageFilter.GaussianBlur(7)).point(lambda v: v * .6))
        im.save(os.path.join(OUT, "lamps_on.png" if lit else "lamps_off.png"))


def tiles():
    """Seamless height tiles for the bake: knitted cushion cloth, belt webbing, plain weave."""
    N = 512; y, x = np.mgrid[0:N, 0:N] / N * 2 * np.pi; s = lambda a: Image.fromarray(np.uint8(np.clip(a, 0, 1) * 255))
    n = 16; knit = np.abs(np.sin(x * n / 2 + (np.floor(y * n / np.pi / 2) % 2) * np.pi / 2)) ** .7 * np.abs(np.sin(y * n)) ** .6; s(.12 + .55 * np.abs(np.sin(y * n)) ** .8 + .33 * knit).save(os.path.join(OUT, "t_knit.png"))
    n = 12; web = .5 + .5 * np.sin(y * n + 2.2 * np.abs(((x * 3 / np.pi) % 2) - 1) * np.pi); s(.2 + .7 * web * (.75 + .25 * np.sin(x * 48))).save(os.path.join(OUT, "t_web.png"))
    n = 32; a = np.sin(x * n) * np.sin(y * n); s(.5 + .35 * a + .1 * np.sin(x * n * 2)).save(os.path.join(OUT, "t_weave.png"))


def pack():
    """After the bake: occlusion into the plates, everything to Cockpit/Textures as DDS with mipmaps (called by build_cockpit.py)."""
    from concurrent.futures import ProcessPoolExecutor
    from exterior.make_textures import save_dds
    BK = os.path.join(paths.COCKPIT_SRC, "bake"); T = lambda n: os.path.join(paths.COCKPIT_TEX, "su57_cpt_" + n + ".dds"); rgb = lambda p: Image.open(p).convert("RGB"); jobs = []
    for a in ("atlas0", "atlas1"):
        for k, o, f in (("diff", "diff", "DXT1"), ("orm", "RoughMet", "DXT1"), ("nrm", "nrm", "DXT5"), ("glow", "glow", "DXT1")): jobs.append((T(f"{a}_{o}"), rgb(os.path.join(BK, f"{a}_{k}.png")), f))
    art = lambda n: rgb(os.path.join(OUT, n + ".png")); N = L.PLATE_ATLAS; ao = np.asarray(rgb(os.path.join(BK, "plates_orm.png")).resize((N, N), Image.BICUBIC), np.float32)[..., 0] / 255
    d = np.asarray(art("plates_diff")) * (.62 + .38 * ao)[..., None]; o = np.asarray(art("plates_orm")).copy(); o[..., 0] = ao * 255
    jobs += [(T("plates_diff"), Image.fromarray(np.uint8(d)), "DXT1"), (T("plates_RoughMet"), Image.fromarray(o), "DXT1"), (T("plates_nrm"), art("plates_nrm"), "DXT5"), (T("plates_glow"), art("plates_glow"), "DXT1"), (T("decals"), art("decals"), "DXT1")]
    with ProcessPoolExecutor(6) as ex: list(ex.map(save_dds, *zip(*jobs)))
    for n in ("off", "on"): Image.open(os.path.join(OUT, f"lamps_{n}.png")).save(os.path.join(paths.COCKPIT_TEX, f"su57_cpt_lamps_{n}.png"))


def hud_coating():
    """Coated combiner glass: a hint of violet at the top and green at the lower edge. DCS lights this layer like paint, so more than
    a few percent of it covers the outside world and the symbols (0.18: a pink and green pane)."""
    n = 64; t = np.linspace(0, 1, n)[:, None]; u = np.linspace(-1, 1, n)[None]; k = np.clip((t - .42) / .4 + .10 * u, 0, 1)[..., None]
    q = [np.interp(k[..., 0], (0, .45, .8, 1), v) for v in ((120, 100, 80, 60), (108, 118, 126, 128), (124, 126, 116, 90))]; c = np.dstack(q); a = np.interp(k[..., 0], (0, .45, .8, 1), (9, 5, 5, 10)); Image.fromarray(np.uint8(np.dstack([c, a])), "RGBA").save(os.path.join(paths.COCKPIT_TEX, "su57_cpt_hudglass_dirt.png"))


def main():
    if "--pack" in sys.argv: return pack()
    os.makedirs(OUT, exist_ok=True); plates(); decals(); lamps(); tiles(); hud_coating(); print("cockpit artwork written to", OUT)


if __name__ == "__main__":
    main()
