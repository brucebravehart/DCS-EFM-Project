"""Paints the Su-57 cockpit textures (panel plates with Russian legends, walls, floor, hood, seat, gauges,
annunciator atlas, MFD bezel) into SU57/Cockpit/Textures. Layout comes from layout.py.

    python tools/cockpit/make_textures.py         (needs numpy + pillow)

Run it before tools/cockpit/build_cockpit.py, which maps these images onto the geometry.
"""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # tools/
from common import paths
from cockpit import layout as L

TEX = paths.COCKPIT_TEX
rng = np.random.default_rng(57)

# Su-57 cockpit colours: blue-turquoise panels, black display bezels, light grey-blue frames, white legends
PANEL = (92, 130, 140)       # lighter blue-grey, closer to the Dubai 2025 photo
PANEL_DK = (70, 104, 114)
CONSOLE = (82, 118, 128)
LEGEND = (236, 240, 236)

def font(px, bold=True):
    win = os.environ.get("WINDIR", "C:/Windows")
    for n in (("arialbd.ttf", "segoeuib.ttf") if bold else ("arial.ttf", "segoeui.ttf")):
        try: return ImageFont.truetype(os.path.join(win, "Fonts", n), max(6, int(px)))
        except OSError: pass
    return ImageFont.load_default()

def pot(n): return 2 ** max(6, int(round(math.log2(max(n, 1)))))

def grain(img, amount=6, blur=1.2):
    a = np.asarray(img).astype(float)
    n = rng.normal(0, amount, a.shape[:2])
    n = np.asarray(Image.fromarray(np.uint8(np.clip(n + 128, 0, 255))).filter(ImageFilter.GaussianBlur(blur))).astype(float) - 128
    a[..., :3] += n[..., None]
    return Image.fromarray(np.uint8(np.clip(a, 0, 255)), img.mode)

def save(img, name, size=None):
    if size: img = img.resize(size, Image.LANCZOS)
    img.save(os.path.join(TEX, name + ".png"))

def screw(d, x, y, r):
    d.ellipse((x - r, y - r, x + r, y + r), fill=(40, 44, 46), outline=(150, 160, 160))
    d.line((x - r * 0.7, y, x + r * 0.7, y), fill=(15, 15, 15), width=max(1, int(r * 0.35)))

def centred(d, xy, text, f, fill):
    w = d.textlength(text, font=f); d.text((xy[0] - w / 2, xy[1]), text, font=f, fill=fill)

# ---------------------------------------------------------------- panel surfaces
PPM = 2400          # pixels per metre while painting

def paint_surface(key):
    S = L.SURFACES[key]
    W, H = int(S["W"] * PPM), int(S["H"] * PPM)
    base = CONSOLE if key in ("lcon", "rcon") else PANEL
    img = Image.new("RGB", (W, H), base)
    d = ImageDraw.Draw(img)
    px = lambda s, t: (s * PPM, (S["H"] - t) * PPM)
    # border bevel
    d.rectangle((0, 0, W - 1, H - 1), outline=(30, 50, 55), width=6)
    d.rectangle((6, 6, W - 7, H - 7), outline=(110, 150, 156), width=2)
    for (sk, s0, s1, t0, t1, title) in L.SUBPANELS:
        if sk != key: continue
        (x0, y1), (x1, y0) = px(s0, t0), px(s1, t1)
        d.rectangle((x0, y0, x1, y1), fill=PANEL_DK if key in ("lcon", "rcon") else (60, 100, 108),
                    outline=(25, 40, 44), width=4)
        d.rectangle((x0 + 4, y0 + 4, x1 - 4, y1 - 4), outline=(105, 145, 150), width=2)
        for sx, sy in ((x0 + 14, y0 + 14), (x1 - 14, y0 + 14), (x0 + 14, y1 - 14), (x1 - 14, y1 - 14)):
            screw(d, sx, sy, 7)
        f = font(0.0085 * PPM)
        tw = d.textlength(title, font=f)
        cx = (x0 + x1) / 2
        if tw < (x1 - x0) - 60:
            d.text((cx - tw / 2, y0 + 10), title, font=f, fill=LEGEND)
            yl = y0 + 10 + f.size * 0.6
            d.line((x0 + 30, yl, cx - tw / 2 - 10, yl), fill=LEGEND, width=3)
            d.line((cx + tw / 2 + 10, yl, x1 - 30, yl), fill=LEGEND, width=3)
        else:   # narrow column: vertical title
            tmp = Image.new("RGBA", (int(tw) + 8, f.size + 8), (0, 0, 0, 0))
            ImageDraw.Draw(tmp).text((4, 2), title, font=f, fill=LEGEND + (255,))
            tmp = tmp.rotate(90, expand=True)
            img.paste(tmp, (int(x0 + 10), int((y0 + y1) / 2 - tmp.height / 2)), tmp)
    # switch legends and position marks
    fl = font(0.0068 * PPM)
    for arg, (kind, sk, s, t, label) in L.SWITCHES.items():
        if sk != key: continue
        x, y = px(s, t)
        r = 0.011 * PPM if kind != "gear" else 0.03 * PPM
        d.ellipse((x - r, y - r, x + r, y + r), outline=(20, 30, 32), width=3)
        if kind in ("sw2", "sw3"):     # ON / OFF ticks
            d.text((x - 0.004 * PPM, y - r - fl.size - 2), "ВКЛ", font=font(0.0045 * PPM), fill=LEGEND)
        if label:
            # below the throw of a toggle lever, which would hide its own legend in the aft (off) position
            centred(d, (x, y + r + 4 + (0.006 * PPM if kind in ("sw2", "sw3") else 0)), label, fl, LEGEND)
        if arg in L.GUARDED:            # red/black stripes around guarded controls
            for k in range(-3, 3):       # red/black stripes above the guarded switch
                d.line((x + k * 14, y - r * 1.9, x + k * 14 + 7, y - r * 1.9), fill=(200, 30, 30), width=8)
    if key == L.THROTTLE["surface"]:
        (x0, y1), (x1, y0) = px(L.THROTTLE["s"][0], L.THROTTLE["t"][0]), px(L.THROTTLE["s"][1], L.THROTTLE["t"][1])
        d.rectangle((x0, y0, x1, y1), fill=(20, 22, 24), outline=(120, 130, 130), width=4)
        cx = (x0 + x1) / 2
        d.rectangle((cx - 8, y0 + 40, cx + 8, y1 - 40), fill=(5, 5, 5))
        fg = font(0.006 * PPM)
        for frac, txt in ((0.12, "ФОРСАЖ"), (0.35, "МАКС"), (0.88, "МГ")):
            yy = y0 + (y1 - y0) * frac
            d.line((x0 + 10, yy, cx - 18, yy), fill=LEGEND, width=3)
            d.text((cx + 16, yy - fg.size / 2), txt, font=fg, fill=LEGEND)
    if key == "lcon":       # oxygen: small round flow indicator + lever
        x, y = px(0.06, 0.045); r = 0.018 * PPM
        d.ellipse((x - r, y - r, x + r, y + r), fill=(15, 15, 15), outline=(140, 140, 140), width=4)
        centred(d, (x, y + r + 4), "О2", fl, LEGEND)
    if key == "rcon":       # surround of the console display
        x0, y0 = px(L.RC_DISPLAY["s"] - L.RC_DISPLAY["w"] / 2 - 0.018, L.RC_DISPLAY["t"] + L.RC_DISPLAY["h"] / 2 + 0.018)
        x1, y1 = px(L.RC_DISPLAY["s"] + L.RC_DISPLAY["w"] / 2 + 0.018, L.RC_DISPLAY["t"] - L.RC_DISPLAY["h"] / 2 - 0.018)
        d.rectangle((x0, y0, x1, y1), fill=(12, 12, 14))
    if key == "panel":
        for side, m in L.MFD.items():   # dark surround behind the bezels
            cs, ct = m["u"] + L.PANEL_HALF_U, m["v"] - L.PANEL_V[0]
            hw, hh = L.MFD_BEZEL[0] / 2 + 0.006, L.MFD_BEZEL[1] / 2 + 0.006
            (x0, y1), (x1, y0) = px(cs - hw, ct - hh), px(cs + hw, ct + hh)
            d.rectangle((x0, y0, x1, y1), fill=(18, 20, 22))
    if key == "lwing":
        _, _, gs, gt, _ = L.SWITCHES[120]
        x, y = px(gs, gt); r = 0.030 * PPM        # gear lever gate
        d.rectangle((x - r * 0.45, y - r * 1.25, x + r * 0.45, y + r * 1.25), fill=(15, 15, 15), outline=(200, 40, 40), width=6)
        fg = font(0.0055 * PPM)
        d.text((x + r * 0.6, y - r * 1.2), "УБР", font=fg, fill=LEGEND)
        d.text((x + r * 0.6, y + r * 0.9), "ВЫП", font=fg, fill=LEGEND)
    if key == "ufcp":            # up-front panel display (photo): black frame, green menu text
        (x0, y1), (x1, y0) = px(0.050, 0.008), px(0.210, 0.088)
        d.rectangle((x0 - 14, y0 - 14, x1 + 14, y1 + 14), fill=(18, 19, 21), outline=(70, 74, 76), width=4)
        d.rectangle((x0, y0, x1, y1), fill=(4, 10, 6))
        # no painted text: the live page is drawn by the UFCP indicator (Cockpit/Scripts/UFCP/UFCP_page.lua)
        for s_ in (0.024, 0.236):  # knob scales either side
            for t_ in (0.025, 0.062):
                x, y = px(s_, t_); r = 0.016 * PPM
                for k in range(7):
                    a = math.radians(-135 + k * 45)
                    d.line((x + r * math.sin(a), y - r * math.cos(a), x + r * 1.3 * math.sin(a), y - r * 1.3 * math.cos(a)),
                           fill=LEGEND, width=3)
    img = grain(img, 5)
    save(img, S["tex"], (pot(W), pot(H)))
    panel_normals(S["tex"])


def panel_normals(name, strength=2.2):
    """Tangent-space normal map of a painted plate (roadmap CP-5): paint brightness read as height (bevels, sunk
    screws, engraved legends), low relief, OpenGL convention (+Y up) as the exterior normal maps."""
    import numpy as np
    h = np.asarray(Image.open(os.path.join(TEX, name + ".png")).convert("L").filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255
    h = np.clip(h, 0.10, 0.62)                          # near-white legends must not stand out as ridges
    gy, gx = np.gradient(h * strength)
    n = np.stack([-gx, gy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    Image.fromarray(((n * 0.5 + 0.5) * 255).astype(np.uint8)).save(os.path.join(TEX, name + "_nrm.png"))

# ---------------------------------------------------------------- tiles
def wall_tile():
    N = 1024; img = Image.new("RGB", (N, N), PANEL); d = ImageDraw.Draw(img)
    for k in range(0, N, N // 4):                         # frames every 0.125 m (tile = 0.5 m)
        d.line((0, k, N, k), fill=(40, 66, 72), width=4); d.line((0, k + 4, N, k + 4), fill=(96, 138, 146), width=2)
    for k in (0, N // 2):
        d.line((k, 0, k, N), fill=(40, 66, 72), width=4); d.line((k + 4, 0, k + 4, N), fill=(96, 138, 146), width=2)
    for k in range(0, N, N // 4):                         # rivet rows along the frames
        for x in range(8, N, 24):
            d.ellipse((x - 3, k + 12 - 3, x + 3, k + 12 + 3), fill=(82, 124, 132), outline=(46, 74, 80))
    for k in (0, N // 2):
        for y in range(8, N, 24):
            d.ellipse((k + 14 - 3, y - 3, k + 14 + 3, y + 3), fill=(82, 124, 132), outline=(46, 74, 80))
    save(grain(img, 6, 1.5), "su57_cpt_wall")

def floor_tile():
    N = 512; img = Image.new("RGB", (N, N), (46, 52, 52)); d = ImageDraw.Draw(img)
    for y in range(0, N, 16):                              # diamond tread
        for x in range((y // 16) % 2 * 8, N, 16):
            d.polygon(((x, y + 4), (x + 4, y), (x + 8, y + 4), (x + 4, y + 8)), fill=(62, 68, 68))
    save(grain(img, 8, 1.0), "su57_cpt_floor")

def hood_tile():
    N = 512; img = Image.new("RGB", (N, N), (30, 32, 34))
    img = grain(img, 9, 0.8)                               # anti-glare crinkle finish
    d = ImageDraw.Draw(img)
    for x in range(0, N, 12): d.line((x, 4, x + 6, 4), fill=(70, 72, 74), width=2)   # stitch line
    save(img, "su57_cpt_hood")

def seat_tile():
    N = 512; img = Image.new("RGB", (N, N), (128, 116, 78)); d = ImageDraw.Draw(img)
    for k in range(0, N, 64):                              # quilting
        d.line((0, k, N, k), fill=(92, 82, 54), width=5); d.line((k, 0, k, N), fill=(92, 82, 54), width=5)
        d.line((0, k + 5, N, k + 5), fill=(150, 138, 96), width=2)
    save(grain(img, 10, 1.6), "su57_cpt_seat")

def strap_tile():
    N = 128; img = Image.new("RGB", (N, N), (70, 72, 52)); d = ImageDraw.Draw(img)
    for k in range(0, N, 6): d.line((k, 0, k, N), fill=(60, 62, 44), width=2)
    d.line((6, 0, 6, N), fill=(150, 150, 120), width=2); d.line((N - 7, 0, N - 7, N), fill=(150, 150, 120), width=2)
    save(img, "su57_cpt_strap")

def eject_tile():   # yellow / black hazard stripes for the ejection handles
    N = 128; img = Image.new("RGB", (N, N), (220, 180, 20)); d = ImageDraw.Draw(img)
    for k in range(-N, 2 * N, 32): d.polygon(((k, 0), (k + 16, 0), (k + 16 + N, N), (k + N, N)), fill=(15, 15, 15))
    save(img, "su57_cpt_eject")

# ---------------------------------------------------------------- gauges, lamps, bezel
def gauge(dial, label):
    N = 512; c = N / 2; R = N * 0.47
    img = Image.new("RGB", (N, N), (12, 12, 12)); d = ImageDraw.Draw(img)
    d.ellipse((c - R, c - R, c + R, c + R), fill=(18, 18, 20), outline=(90, 90, 90), width=6)
    spec = {"ias": (0, 1600, 50, 200, lambda v: f"{v // 100}"),
            "alt": (0, 20, 0.5, 2, lambda v: f"{int(v)}"),
            "aoa": (-10, 70, 1, 10, lambda v: f"{int(v)}"),
            "fuel": (0, 10.3, 0.25, 1, lambda v: f"{int(v)}")}[dial]
    lo, hi, minor, major, fmt = spec
    def ang(v):   # arg = v / span (aoa: v / 80 so that arg 0 = 0 deg) -> degrees clockwise from DIAL_ZERO
        a = (v / 80.0) if dial == "aoa" else (v - lo) / (hi - lo)
        return math.radians(L.DIAL_ZERO + a * L.DIAL_SWEEP)
    f = font(N * 0.085)
    v = lo
    while v <= hi + 1e-6:
        is_major = abs((v / major) - round(v / major)) < 1e-6
        a = ang(v); r0 = R * (0.80 if is_major else 0.88)
        d.line((c + r0 * math.sin(a), c - r0 * math.cos(a), c + R * 0.95 * math.sin(a), c - R * 0.95 * math.cos(a)),
               fill=(235, 235, 235), width=7 if is_major else 3)
        if is_major:
            t = fmt(v); rr = R * 0.64
            w = d.textlength(t, font=f)
            d.text((c + rr * math.sin(a) - w / 2, c - rr * math.cos(a) - f.size * 0.55), t, font=f, fill=(235, 235, 235))
        v = round(v + minor, 6)
    centred(d, (c, c + R * 0.28), label, font(N * 0.07, False), (200, 200, 200))
    save(img, f"su57_cpt_gauge_{dial}", (256, 256))

def lamps():
    cols, rows = L.LAMP_ATLAS; cw, ch = 256, 128
    colour = {"red": (255, 60, 40), "amber": (255, 180, 30), "green": (80, 255, 110)}
    for lit in (False, True):
        img = Image.new("RGB", (cols * cw, rows * ch), (10, 10, 10)); d = ImageDraw.Draw(img)
        for i, arg in enumerate(L.LAMP_ORDER):
            text, col = L.LAMPS[arg]; c = colour[col]
            x0, y0 = (i % cols) * cw, (i // cols) * ch
            bg = tuple(int(k * (0.30 if lit else 0.07)) for k in c)
            d.rectangle((x0 + 4, y0 + 4, x0 + cw - 5, y0 + ch - 5), fill=bg, outline=(60, 60, 60), width=4)
            f = font(36)
            words = text.split(" ")
            lines = [" ".join(words)] if d.textlength(text, font=f) < cw - 30 else [words[0], " ".join(words[1:])]
            fg = c if lit else tuple(int(k * 0.22) for k in c)
            for j, ln in enumerate(lines):
                yy = y0 + ch / 2 - len(lines) * 21 + j * 42
                centred(d, (x0 + cw / 2, yy), ln, f, fg)
        if lit: img = Image.blend(img, img.filter(ImageFilter.GaussianBlur(6)), 0.35)
        save(img, "su57_cpt_lamps_on" if lit else "su57_cpt_lamps_off")

def mfd_bezel():
    """Black display frame (MFD_BEZEL, w x h) with the screen opening and outlined square keys (MFD_KEYS), as in the
    Su-57 photo; key centres match build_cockpit.mfd_keys."""
    (sw, sh), (bw, bh) = L.MFD_SCREEN, L.MFD_BEZEL
    NX = 1024; NY = int(NX * bh / bw); k = NX / bw                 # pixels per metre
    img = Image.new("RGB", (NX, NY), (22, 23, 25)); d = ImageDraw.Draw(img)
    cx, cy = NX / 2, NY / 2
    d.rectangle((cx - sw / 2 * k - 5, cy - sh / 2 * k - 5, cx + sw / 2 * k + 5, cy + sh / 2 * k + 5), fill=(5, 5, 5),
                outline=(70, 72, 74), width=4)
    nx, ny = L.MFD_KEYS; o = L.MFD_KEY_OUT * k; h = 0.0068 * k
    for i in range(nx):
        x = cx - sw / 2 * k + sw * k * (i + 0.5) / nx
        for y in (cy - sh / 2 * k - o, cy + sh / 2 * k + o):
            d.rectangle((x - h, y - h, x + h, y + h), outline=(84, 86, 88), width=3)
    for i in range(ny):
        y = cy - sh / 2 * k + sh * k * (i + 0.5) / ny
        for x in (cx - sw / 2 * k - o, cx + sw / 2 * k + o):
            d.rectangle((x - h, y - h, x + h, y + h), outline=(84, 86, 88), width=3)
    d.rectangle((0, 0, NX - 1, NY - 1), outline=(60, 62, 64), width=6)
    for (x, y) in ((14, 14), (NX - 14, 14), (14, NY - 14), (NX - 14, NY - 14)): screw(d, x, y, 7)
    save(grain(img, 4), "su57_cpt_mfd_bezel", (1024, 1024))

def glow_map(name):
    """Backlighting map for a panel texture: the painted legends (near-white text and lines) glow warm white,
    everything else black (no emission). Russian panels are edge-lit, so only the markings light up."""
    import numpy as np
    a = np.asarray(Image.open(os.path.join(TEX, name + ".png")).convert("RGB"), np.int16)
    lum = a.mean(-1); spread = a.max(-1) - a.min(-1)
    mask = (lum > 185) & (spread < 40)
    out = np.zeros_like(a, np.uint8); out[mask] = (255, 232, 190)
    Image.fromarray(out).save(os.path.join(TEX, name + "_glow.png"))


def main():
    os.makedirs(TEX, exist_ok=True)
    for key in L.SURFACES: paint_surface(key)
    wall_tile(); floor_tile(); hood_tile(); seat_tile(); strap_tile(); eject_tile()
    for g in L.GAUGES: gauge(g[5], g[6])
    lamps(); mfd_bezel()
    for S in L.SURFACES.values(): glow_map(S["tex"])
    print("cockpit textures written to", TEX)

if __name__ == "__main__":
    main()
