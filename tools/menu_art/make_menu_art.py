"""Builds the Su-57 module images for the DCS main menu from the Blender layers of render_menu_art.py.

    python tools/menu_art/make_menu_art.py          (needs numpy + pillow)

Writes SU57/Skins/1/:
    icon.png, icon_active.png, icon_select.png (86x86), icon 76x76.png, icon-38x38.png   module tile
    ME/base-menu-window.png, ME/loading-window.png (2560x2048), ME/MainMenulogo.png (256x128)
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # tools/
from common import paths

SRC = paths.SHAPES_SRC
SKIN = paths.SKIN
ME = os.path.join(SKIN, "ME")
rng = np.random.default_rng(57)

def font(size, bold=True):
    for name in (("bahnschrift.ttf",) if bold else ()) + ("arialbd.ttf" if bold else "arial.ttf", "segoeuib.ttf"):
        try:
            f = ImageFont.truetype(os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts", name), size)
            if name == "bahnschrift.ttf":
                try: f.set_variation_by_name("Bold Condensed" if bold else "Regular")
                except Exception: pass
            return f
        except OSError:
            continue
    return ImageFont.load_default()

def lerp(a, b, t): return a + (b - a) * t

# ---------------------------------------------------------------- backgrounds
def noise(w, h, scales=((8, 0.5), (24, 0.3), (80, 0.2))):
    """Smooth value noise in [0, 1] (sum of upscaled random grids)."""
    acc = np.zeros((h, w))
    for cells, amp in scales:
        g = rng.random((max(2, h * cells // w), cells))
        acc += amp * np.asarray(Image.fromarray((g * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)) / 255
    acc -= acc.min(); return acc / acc.max()

def sky(w, h, horizon, top, mid, haze, sea_hi, sea_lo, cloud_col, cloud_amt=0.55, sun=None):
    y = np.linspace(0, 1, h)[:, None]
    hz = horizon
    t_sky = np.clip(y / hz, 0, 1) ** 1.6
    img = np.zeros((h, w, 3))
    for c in range(3):
        upper = np.where(t_sky < 0.6, lerp(top[c], mid[c], t_sky / 0.6), lerp(mid[c], haze[c], (t_sky - 0.6) / 0.4))
        t_sea = np.clip((y - hz) / (1 - hz), 0, 1) ** 0.7
        lower = lerp(sea_hi[c], sea_lo[c], t_sea)
        img[:, :, c] = np.where(y < hz, upper, lower) * np.ones((1, w))
    # cloud deck: stretched noise, thicker towards the horizon
    n = noise(w, h)
    n = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((w, h))) / 255
    band = np.exp(-((y - hz * 0.78) / 0.16) ** 2) * cloud_amt + np.exp(-((y - hz * 0.35) / 0.12) ** 2) * cloud_amt * 0.4
    a = np.clip((n - 0.45) * 2.6, 0, 1) * band * (y < hz)
    img = img * (1 - a[..., None]) + np.array(cloud_col)[None, None] * a[..., None]
    # sea glitter / texture
    s = noise(w, h, ((120, 0.6), (400, 0.4)))
    img += ((y > hz) * (s - 0.5) * 0.05)[..., None]
    if sun:
        sx, sy, sr, sc_ = sun
        yy, xx = np.mgrid[0:h, 0:w]
        d = np.hypot((xx - sx * w) / w, (yy - sy * h) / w)
        glow = np.exp(-(d / sr) ** 2)
        img = img + glow[..., None] * np.array(sc_)[None, None]
    # vignette
    yy, xx = np.mgrid[0:h, 0:w]
    r = np.hypot((xx / w - 0.5) * 1.2, (yy / h - 0.5))
    img *= (1 - 0.45 * np.clip(r - 0.25, 0, 1) ** 1.5)[..., None]
    return Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8), "RGB").convert("RGBA")

def place(bg, layer, centre, width, tint=None, shadow=True):
    im = Image.open(os.path.join(SRC, layer)).convert("RGBA")
    im = im.crop(im.getbbox())
    s = width / im.width
    im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    if tint:
        arr = np.asarray(im).astype(float)
        arr[..., :3] = arr[..., :3] * (1 - tint[3]) + np.array(tint[:3]) * 255 * tint[3]
        im = Image.fromarray(arr.astype(np.uint8), "RGBA")
    x, y = int(centre[0] - im.width / 2), int(centre[1] - im.height / 2)
    bg.alpha_composite(im, (x, y))
    return bg

def caption(img, text, sub, xy, size, col=(235, 238, 242)):
    d = ImageDraw.Draw(img)
    f1, f2 = font(size), font(int(size * 0.32), bold=False)
    for o, c in (((4, 4), (0, 0, 0, 120)), ((0, 0), col + (255,))):
        d.text((xy[0] + o[0], xy[1] + o[1]), text, font=f1, fill=c)
    if sub:
        d.text((xy[0] + 6, xy[1] + size * 1.08), sub, font=f2, fill=col + (210,))

# ---------------------------------------------------------------- icon
def icon(border=None, size=86, ss=4):
    S = size * ss
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    m = int(S * 0.05); r = int(S * 0.13)
    # badge body: vertical gradient, Russian-blue to dark slate
    grad = np.linspace(0, 1, S)[:, None, None]
    body = lerp(np.array([62, 96, 140]), np.array([18, 28, 44]), grad) * np.ones((1, S, 1))
    body = Image.fromarray(body.astype(np.uint8), "RGB").convert("RGBA")
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle((m, m, S - m, S - m), r, fill=255)
    # drop shadow
    sh = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((m + 6, m + 10, S - m + 6, S - m + 10), r, fill=(0, 0, 0, 140))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(ss * 2)))
    im.paste(body, (0, 0), mask)
    # plan-view silhouette, nose up
    plan = Image.open(os.path.join(SRC, "menu_plan.png")).convert("RGBA").rotate(-90, expand=True)
    plan = plan.crop(plan.getbbox())
    h = int(S * 0.56); plan = plan.resize((int(plan.width * h / plan.height), h), Image.LANCZOS)
    a = np.asarray(plan)[..., 3]
    sil = Image.new("RGBA", plan.size, (240, 244, 248, 255)); sil.putalpha(Image.fromarray(a))
    glow = Image.new("RGBA", plan.size, (0, 0, 0, 0)); glow.putalpha(Image.fromarray((a * 0.6).astype(np.uint8)))
    px, py = (S - plan.width) // 2, int(S * 0.10)
    tmp = Image.new("RGBA", (S, S), (0, 0, 0, 0)); tmp.alpha_composite(glow, (px + ss * 2, py + ss * 3))
    im.alpha_composite(tmp.filter(ImageFilter.GaussianBlur(ss * 2)))
    im.alpha_composite(sil, (px, py))
    # red star on the plan form centre
    cx, cy, rs = S // 2, py + int(h * 0.60), int(S * 0.045)
    pts = [(cx + rs * (1 if k % 2 == 0 else 0.42) * np.sin(k * np.pi / 5),
            cy - rs * (1 if k % 2 == 0 else 0.42) * np.cos(k * np.pi / 5)) for k in range(10)]
    ImageDraw.Draw(im).polygon(pts, fill=(205, 30, 36, 255))
    # name
    d = ImageDraw.Draw(im)
    f = font(int(S * 0.25))
    tw = d.textlength("SU-57", font=f)
    tx, ty = (S - tw) / 2, S * 0.64
    d.text((tx + ss * 1.5, ty + ss * 2), "SU-57", font=f, fill=(0, 0, 0, 160))
    d.text((tx, ty), "SU-57", font=f, fill=(255, 196, 40, 255))
    # gloss on the upper half
    gl = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(gl).ellipse((-S * 0.3, -S * 0.95, S * 1.3, S * 0.42), fill=(255, 255, 255, 38))
    gm = Image.new("L", (S, S), 0); gm.paste(mask, (0, 0))
    clipped = Image.new("RGBA", (S, S), (0, 0, 0, 0)); clipped.paste(gl, (0, 0), gm)
    im.alpha_composite(clipped)
    # rim / selection border
    ImageDraw.Draw(im).rounded_rectangle((m, m, S - m, S - m), r, outline=border or (10, 14, 22, 255),
                                         width=ss * (3 if border else 1))
    return im.resize((size, size), Image.LANCZOS)

def main():
    os.makedirs(ME, exist_ok=True)
    icon().save(os.path.join(SKIN, "icon.png"))
    icon((250, 250, 250, 255)).save(os.path.join(SKIN, "icon_active.png"))
    icon((110, 200, 255, 255)).save(os.path.join(SKIN, "icon_select.png"))
    icon(size=76).save(os.path.join(SKIN, "icon 76x76.png"))
    icon(size=38, ss=8).save(os.path.join(SKIN, "icon-38x38.png"))

    W, H = 2560, 2048
    bg = sky(W, H, 0.60, top=(0.10, 0.17, 0.30), mid=(0.30, 0.42, 0.58), haze=(0.72, 0.76, 0.80),
             sea_hi=(0.30, 0.36, 0.42), sea_lo=(0.06, 0.10, 0.15), cloud_col=(0.85, 0.87, 0.90))
    place(bg, "menu_hero.png", (W * 0.60, H * 0.43), W * 0.62)
    bg.convert("RGB").save(os.path.join(ME, "base-menu-window.png"))

    bg = sky(W, H, 0.64, top=(0.07, 0.09, 0.18), mid=(0.38, 0.30, 0.36), haze=(0.95, 0.66, 0.42),
             sea_hi=(0.42, 0.30, 0.26), sea_lo=(0.05, 0.06, 0.09), cloud_col=(0.55, 0.42, 0.45),
             cloud_amt=0.45, sun=(0.22, 0.62, 0.16, (0.55, 0.35, 0.12)))
    place(bg, "menu_hero_low.png", (W * 0.56, H * 0.46), W * 0.70, tint=(0.95, 0.60, 0.35, 0.10))
    caption(bg, "Su-57", "External flight model  -  thrust vectoring  -  internal bays", (W * 0.06, H * 0.80), 190)
    bg.convert("RGB").save(os.path.join(ME, "loading-window.png"))

    logo = Image.new("RGBA", (256, 128), (0, 0, 0, 0))
    d = ImageDraw.Draw(logo)
    f = font(78)
    tw = d.textlength("Su-57", font=f)
    for o, c in (((3, 3), (0, 0, 0, 150)), ((0, 0), (240, 242, 246, 255))):
        d.text(((256 - tw) / 2 + o[0], 8 + o[1]), "Su-57", font=f, fill=c)
    f2 = font(17, bold=False)
    t2 = "FIFTH-GENERATION FIGHTER"
    d.text(((256 - d.textlength(t2, font=f2)) / 2, 98), t2, font=f2, fill=(255, 196, 40, 255))
    logo.save(os.path.join(ME, "MainMenulogo.png"))
    # Mission-editor unit picture (SU57.lua Picture): the stock modules ship 1024x512 RGBA PNGs in ImagesGUI
    gui = os.path.join(paths.MOD, "ImagesGUI"); os.makedirs(gui, exist_ok=True)
    pic = Image.new("RGBA", (2048, 1024), (0, 0, 0, 0))
    place(pic, "menu_hero.png", (1024, 512), 1950)
    pic.resize((1024, 512), Image.LANCZOS).save(os.path.join(gui, "Su-57.png"))
    print("wrote", SKIN)

if __name__ == "__main__":
    main()
