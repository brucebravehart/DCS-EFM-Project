"""Composes the Su-57's module images in the layout of the stock DCS modules (own renders only, no DCS artwork):

    Skins/1/ME/base-menu-window.png    main menu: two jets over a cloud deck
    Skins/1/ME/loading-window.png      loading: the jet breaks out of a strip of sky on black
    Skins/1/ME/BackGround-Su-57.png    the same, module background
    Skins/1/ME/briefing-map-default.png, MainMenulogo.png, Skins/1/icon*.png, ImagesGUI/Su-57.png

    blender --background --python tools/menu_art/render_clouds.py -- SU57/Shapes/Source/menu
    echo {} > cams.json
    blender --background SU57/Shapes/Source/su57_edm_setup.blend --python tools/exterior/render_photo.py -- cams.json tools/menu_art/shots.json SU57/Shapes/Source/menu
    .venv/Scripts/python.exe tools/menu_art/make_menu_art.py
"""
import os, sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import paths

SRC = os.path.join(paths.SHAPES_SRC, "menu"); SKIN = os.path.join(paths.MOD, "Skins", "1"); ME = os.path.join(SKIN, "ME"); W, H = 2560, 2048; STRIP_TOP = 300        # row of the strip sky where the band starts
F = lambda im: np.asarray(im, np.float32) / 255
U = lambda a: Image.fromarray(np.clip(a * 255 + .5, 0, 255).astype(np.uint8))
font = lambda px, name="ariblk.ttf": ImageFont.truetype("C:/Windows/Fonts/" + name, px)
blur = lambda a, s: ndimage.gaussian_filter(a, (s, s, 0) if a.ndim == 3 else s)


def layer(name, width):
    im = Image.open(os.path.join(SRC, f"r_{name}.png")).convert("RGBA"); im = im.crop(im.getbbox()); return im.resize((int(width), int(im.height * width / im.width)), Image.LANCZOS)


def put(bg, im, centre, haze=0.0, tint=(1, 1, 1), soft=0.0, wrap=.35):
    """Lay the jet into the picture: colour of the air in front of it, light of the sky wrapping round its edge."""
    a = F(im); x, y = int(centre[0] - im.width / 2), int(centre[1] - im.height / 2); pad = 40; full = np.zeros((bg.shape[0] + 2 * pad, bg.shape[1] + 2 * pad, 4), np.float32)
    x0, y0 = max(0, x + pad), max(0, y + pad); part = a[y0 - y - pad:, x0 - x - pad:][:full.shape[0] - y0, :full.shape[1] - x0]; part = part.copy(); part[..., :3] *= part[..., 3:]; full[y0:y0 + part.shape[0], x0:x0 + part.shape[1]] = part; full = full[pad:-pad, pad:-pad]
    if soft: full = blur(full, soft)
    al = full[..., 3:]; c = full[..., :3] * tint; air = blur(bg, 60); c = c * (1 - haze) + air * haze * al; edge = al * np.clip(1 - blur(al[..., 0], 7)[..., None], 0, 1) * 2; c = c + air * edge * wrap * .5
    return bg * (1 - al) + c


def finish(a, vig=.35, grain=.012, contrast=1.10, sat=1.08, seed=1):
    """Photo finish: glow of the highlights, contrast, vignette, a little grain."""
    lum = a.mean(-1, keepdims=True); a = a + blur(np.clip(a - .72, 0, 1), 26) * .35; a = lum + (a - lum) * sat; a = (a - .42) * contrast + .42; a = a + np.array((.010, .016, .026)) * np.clip(1 - a * 3, 0, 1)
    h, w = a.shape[:2]; y, x = np.mgrid[:h, :w]; r = np.hypot((x / w - .5) * 1.05, (y / h - .5) * 1.1); a = a * (1 - vig * np.clip((r - .28) / .5, 0, 1) ** 1.6)[..., None]
    return a + ndimage.gaussian_filter(np.random.default_rng(seed).standard_normal((h, w)), .7)[..., None] * grain


def sky(name, size, box=None):
    im = Image.open(os.path.join(SRC, f"sky_{name}.png")).convert("RGB"); im = im.crop(box) if box else im; return F(im.resize(size, Image.LANCZOS))


def flare(a, x, y, r, col=(1, .96, .86), power=1.0):
    """Landing light: hot core, halo and a faint star."""
    yy, xx = np.mgrid[:a.shape[0], :a.shape[1]]; d = np.hypot(xx - x, yy - y); g = np.exp(-(d / r) ** 2) * 1.5 + .30 * np.exp(-d / (r * 2.6)) + .35 * np.exp(-np.abs(yy - y) / (r * .10)) * np.exp(-np.abs(xx - x) / (r * 3)); return a + g[..., None] * np.array(col) * power


def strip(jet_w=.70, flip=False):
    """The stock loading picture's layout: black, a band of sky across the middle, the jet larger than the band."""
    y0, y1 = 840, 1212; s = sky("strip", (W, int(W * 570 / 1920)), (0, 0, 1920, 570)); s = s[STRIP_TOP:STRIP_TOP + y1 - y0]; s = finish(s, 0, .010, 1.12, 1.10)
    a = np.zeros((H, W, 3), np.float32); a[y0:y1] = s; e = np.ones(H, np.float32); im = layer("menu_front", W * jet_w); im = im.transpose(Image.FLIP_LEFT_RIGHT) if flip else im
    bottom = y1 + 46; cy = bottom - im.height / 2; b = put(np.where(a.sum(-1, keepdims=True) > 0, a, 0), im, (W / 2, cy), haze=.03, wrap=.25); lum = b.mean(-1, keepdims=True); b = lum + (b - lum) * 1.06
    for dx, dy, r, p in ((.0175, .735, 9, .9), (.0345, .735, 9, .9)): b = flare(b, W / 2 + dx * im.width, cy - im.height / 2 + dy * im.height, r, power=p)
    b = b + ndimage.gaussian_filter(np.random.default_rng(4).standard_normal((H, W)), .7)[..., None] * .008 * (b.max(-1, keepdims=True) > .02); return b


# ---------------------------------------------------------------- icon and logo
def icon(size, frame=None, grey=False, ss=8):
    """Red tile like the other Russian jets', with the Su-57's own plan form."""
    n = size * ss; m, r = int(n * .055), int(n * .10); im = Image.new("RGBA", (n, n)); sh = Image.new("RGBA", (n, n)); ImageDraw.Draw(sh).rounded_rectangle((m + ss, m + 2 * ss, n - m + ss, n - m + 2 * ss), r, fill=(0, 0, 0, 170)); im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(ss * 1.4)))
    mask = Image.new("L", (n, n)); ImageDraw.Draw(mask).rounded_rectangle((m, m, n - m, n - m), r, fill=255); t = np.linspace(0, 1, n)[:, None, None]; body = (np.array([186, 40, 36.]) * (1 - t) + np.array([98, 14, 16.]) * t) * np.ones((1, n, 1)); im.paste(Image.fromarray(body.astype(np.uint8)).convert("RGBA"), (0, 0), mask)
    band = Image.new("RGBA", (n, n)); d = ImageDraw.Draw(band); d.polygon([(0, n * .70), (n, n * .58), (n, n), (0, n)], fill=(255, 255, 255, 30)); im.paste(Image.alpha_composite(im, band), (0, 0), mask)
    plan = Image.open(os.path.join(SRC, "r_menu_plan.png")).convert("RGBA").getchannel("A"); plan = plan.crop(plan.getbbox()); h = int(n * .60); plan = plan.resize((int(plan.width * h / plan.height), h), Image.LANCZOS); x, y = (n - plan.width) // 2, int(n * .095)
    dark = Image.new("RGBA", (n, n)); dark.paste((60, 0, 0, 190), (x + ss, y + 2 * ss), plan); im.alpha_composite(dark.filter(ImageFilter.GaussianBlur(ss * .9))); im.paste((250, 250, 250, 255), (x, y), plan)
    d = ImageDraw.Draw(im); f = font(int(n * .175)); s = "СУ-57"; b = d.textbbox((0, 0), s, font=f); px, py = (n - b[2] - b[0]) / 2, n * .885 - b[3]; d.text((px + ss * .7, py + ss), s, font=f, fill=(50, 0, 0, 220)); d.text((px, py), s, font=f, fill=(255, 255, 255, 255))
    gl = Image.new("RGBA", (n, n)); ImageDraw.Draw(gl).ellipse((-n * .4, -n * 1.05, n * 1.4, n * .30), fill=(255, 255, 255, 34)); im.paste(Image.alpha_composite(im, gl), (0, 0), mask); d = ImageDraw.Draw(im); d.rounded_rectangle((m, m, n - m, n - m), r, outline=frame or (232, 120, 110, 150), width=int(ss * (3 if frame else 1)))
    out = im.resize((size, size), Image.LANCZOS)
    if grey: a = np.asarray(out).copy(); a[..., :3] = a[..., :3].mean(-1, keepdims=True); out = Image.fromarray(a)
    return out


def logo(first, second, ss=4):
    """Heavy slanted name over the reporting name."""
    w, h = 256 * ss, 128 * ss; im = Image.new("RGBA", (w, h))
    for s, px, top, c0, c1 in ((first, 62, 8, (190, 192, 200), (150, 152, 160)), (second, 34, 72, (240, 222, 120), (206, 184, 70))):
        f = font(px * ss); b = f.getbbox(s); t = Image.new("L", (b[2] + 8, b[3] + 8)); ImageDraw.Draw(t).text((0, 0), s, font=f, fill=255); t = t.crop(t.getbbox()); k = .24
        t = t.transform((int(t.width + k * t.height), t.height), Image.AFFINE, (1, k, -k * t.height, 0, 1, 0), Image.BICUBIC); t = t.resize((min(t.width, int(w * .92)), t.height), Image.LANCZOS); g = np.linspace(0, 1, t.height)[:, None, None]; col = Image.fromarray(np.uint8((np.array(c0) * (1 - g) + np.array(c1) * g) * np.ones((1, t.width, 1)))); x = int(10 * ss); y = int(top * ss)
        sh = Image.new("RGBA", (w, h)); sh.paste((0, 0, 0, 170), (x + ss, y + ss), t); im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(ss * .7))); im.paste(col, (x, y), t)
    return im.resize((256, 128), Image.LANCZOS)


def main():
    os.makedirs(ME, exist_ok=True)
    a = sky("menu", (W, H)); a = put(a, layer("menu_wing", W * .30), (W * .235, H * .235), haze=.16, soft=.8); a = put(a, layer("menu_hero", W * .80), (W * .535, H * .50), haze=.03); U(finish(a)).save(os.path.join(ME, "base-menu-window.png"))
    s = strip(); U(s).save(os.path.join(ME, "loading-window.png")); U(s).save(os.path.join(ME, "BackGround-Su-57.png"))
    q = 1024; a = sky("brief", (q, q)); a = put(a, layer("menu_brief", q * .93), (q * .50, q * .50), haze=.02); U(finish(a, .5)).resize((512, 512), Image.LANCZOS).save(os.path.join(ME, "briefing-map-default.png"))
    logo("Su-57", "FELON").save(os.path.join(ME, "MainMenulogo.png"))
    for n, size, fr in (("icon", 86, None), ("icon_active", 86, (255, 255, 255, 255)), ("icon_select", 86, (110, 205, 250, 255)), ("icon 76x76", 76, None), ("icon-38x38", 38, None)): icon(size, fr).save(os.path.join(SKIN, n + ".png"))
    icon(86, grey=True).save(os.path.join(SKIN, "icon_buy.png"))
    im = layer("menu_hero", 1000); pic = Image.new("RGBA", (1024, 512)); im.thumbnail((1000, 500), Image.LANCZOS); pic.alpha_composite(im, ((1024 - im.width) // 2, (512 - im.height) // 2)); gui = os.path.join(paths.MOD, "ImagesGUI"); os.makedirs(gui, exist_ok=True); pic.save(os.path.join(gui, "Su-57.png"))      # unit picture of the mission editor
    w, h = 1600, 900; a = sky("menu", (w, h), (0, 300, *(lambda s: (s[0], min(s[1], 300 + int(s[0] * h / w))))(Image.open(os.path.join(SRC, "sky_menu.png")).size)))      # encyclopedia
    a = put(a, layer("menu_hero", w * .84), (w * .5, h * .5), haze=.03); U(finish(a)).save(os.path.join(paths.MOD, "Encyclopedia", "Plane", "Su-57.png"))
    print("wrote", SKIN)


if __name__ == "__main__":
    main()
