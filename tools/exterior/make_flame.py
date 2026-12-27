"""Afterburner flame of the Su-57: su57_afterburner.dds and su57_afterburner_circle.dds in SU57/Textures, named in
SU57.lua's engines_nozzles (afterburner_effect_texture). Drawn from scratch after photos of the aircraft: a thin, see-through
violet plume with bright shock diamonds near the nozzle, instead of DCS's solid orange default.

Layout DCS expects (512 x 64, DXT5 with all mip levels): left 448 px = the plume from the side, nozzle at the left; right
64 x 64 = the plume seen end-on. The circle file (32 x 64) is one shock diamond from the side. The shader adds the squared
colour to the picture, so everything here is stored as a square root.
Usage: python tools/exterior/make_flame.py   (preview: flame_sim.py)"""
import os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths
from make_textures import save_dds

mix = lambda a, b, t: np.asarray(a, float) * (1 - t[..., None]) + np.asarray(b, float) * t[..., None]
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
HOT, PINK, VIOLET, BLUE = (1.0, .74, .66), (1.0, .46, .56), (.66, .36, .98), (.36, .34, 1.0)      # light added to the picture


def rgba(col, a):
    """Light colour + strength -> 8-bit texture (square root of both)."""
    return Image.fromarray((np.sqrt(np.clip(np.dstack([col, a]), 0, 1)) * 255 + .5).astype(np.uint8), "RGBA")


def noise(h, w, sy, sx, seed):
    from scipy import ndimage
    a = ndimage.gaussian_filter(np.random.default_rng(seed).standard_normal((h, w)), (sy, sx), mode="wrap"); return a / a.std()


def plume():
    w, h = 448, 64; u, v = np.meshgrid((np.arange(w) + .5) / w, np.abs((np.arange(h) + .5) / h * 2 - 1))
    half = .60 + .16 * np.sin(np.pi * np.clip(u * 1.5, 0, 1)) - .30 * step(.45, 1, u)             # swells behind the nozzle, then thins out
    q = v / half; body = np.exp(-(q / .72) ** 4); core = np.exp(-(q / .36) ** 2); edge = np.exp(-((q - .74) / .16) ** 2)
    fade = (1 - step(.38, 1.0, u)) * np.exp(-.9 * u); streak = 1 + .10 * noise(h, w, 1.6, 40, 3)
    a = fade * streak * (.62 * body + .34 * core * np.exp(-2.6 * u) + .22 * edge) * step(0, .012, u + .006)
    a *= 1 - step(.90, 1, v); a[:, -4:] = 0
    col = mix(PINK, VIOLET, step(.02, .34, u)); col = mix(col, BLUE, step(.35, .95, u) * .75); col = mix(col, HOT, core * np.exp(-9 * u) * .8)
    return rgba(col, a)


def disc():
    n = 64; y, x = np.mgrid[0:n, 0:n]; r = np.hypot(x - 31.5, y - 31.5) / 32
    a = (.30 * np.exp(-(r / .60) ** 4) + .34 * np.exp(-((r - .62) / .10) ** 2) + .20 * np.exp(-(r / .25) ** 2)) * (1 - step(.82, .97, r))
    return rgba(mix(HOT, PINK, step(.1, .7, r)) * .9, a)


def circle():
    """One diamond: two cones base to base, hottest at the disc between them."""
    w, h = 32, 64; x, y = np.meshgrid((np.arange(w) + .5) / w * 2 - 1, np.abs((np.arange(h) + .5) / h * 2 - 1))
    d = (np.abs(x) ** 1.6 + (y / .78) ** 1.6) ** (1 / 1.6); a = .15 * (1 - step(.05, 1.0, d)) + .07 * np.exp(-(x / .20) ** 2) * (1 - step(.30, .62, y)); a *= (1 - step(.8, 1, np.abs(x))) * (1 - step(.75, .95, y))
    return rgba(mix(HOT, PINK, step(.15, .85, d)) * step(0, .05, a)[..., None], a)          # the shader adds the colour even where a = 0




if __name__ == "__main__":
    t = Image.new("RGBA", (512, 64)); t.paste(plume(), (0, 0)); t.paste(disc(), (448, 0)); c = circle()
    save_dds(os.path.join(paths.MOD_TEXTURES, "su57_afterburner.dds"), t, "DXT5"); save_dds(os.path.join(paths.MOD_TEXTURES, "su57_afterburner_circle.dds"), c, "DXT5")
    print("flame textures done")
