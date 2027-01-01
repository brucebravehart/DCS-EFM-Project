"""Afterburner flame of the Su-57: su57_afterburner.dds and su57_afterburner_circle.dds in SU57/Textures, named in
SU57.lua's engines_nozzles (afterburner_effect_texture). Drawn from scratch after photos of the aircraft: a thin, see-through
violet plume, white at the nozzle, with soft brighter bands. Real photos show no separate discs, so those are almost off.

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
WHITE, LAVENDER, VIOLET, MAUVE = (1.0, .93, 1.0), (.80, .70, 1.0), (.52, .42, .98), (.62, .42, .46)      # light added to the picture


STRENGTH, DISC, BAND = 1.0, .11, .52       # overall density, end-on glow, brighter bands


def rgba(col, a):
    """Light colour + strength -> 8-bit texture (square root of both)."""
    return Image.fromarray((np.sqrt(np.clip(np.dstack([col, a]), 0, 1)) * 255 + .5).astype(np.uint8), "RGBA")


def noise(h, w, sy, sx, seed):
    from scipy import ndimage
    a = ndimage.gaussian_filter(np.random.default_rng(seed).standard_normal((h, w)), (sy, sx), mode="wrap"); return a / a.std()


def plume():
    """One smooth, hazy body as wide as the nozzle: densest at the nozzle, a long fading tail, soft edges."""
    w, h = 448, 64; u, v = np.meshgrid((np.arange(w) + .5) / w, np.abs((np.arange(h) + .5) / h * 2 - 1))
    q = v / (.74 + .10 * step(0, .30, u) - .16 * step(.35, 1, u)); body = np.exp(-np.abs(q / .80) ** 3.2); core = np.exp(-(q / .42) ** 2)
    fade = (.16 + .84 * np.exp(-3.4 * u)) * (1 - step(.55, 1.0, u)); streak = 1 + .07 * noise(h, w, 1.4, 60, 3) * step(.05, .5, u)
    a = np.clip(fade * streak * (.70 * body + .30 * core * np.exp(-3 * u)), 0, 1); a *= 1 - step(.86, .99, v); a[:, -4:] = 0
    col = mix(WHITE, LAVENDER, step(.04, .24, u)); col = mix(col, VIOLET, step(.10, .45, u) * .85); col = mix(col, MAUVE, step(.42, .85, u) * .85)
    # The shader adds the bands' strength to the body's and squares the sum. The bands cannot fade by themselves, but this
    # colour also lights them: it takes body + bands down one smooth curve, almost to nothing where the last band ends.
    total = (.07 * np.sqrt(fade) + .069) ** 2; want = .93 * np.exp(-(u / .22) ** 1.35) + .07 * (1 - step(.25, .80, u))
    gain = want / total; col = col * np.clip(gain / gain[:, :1], 0, 1)[..., None]
    return rgba(col, a * STRENGTH)


def disc():
    """Drawn across the jet once per band. Kept to a faint even glow: strong discs stack up into a solid shape from behind."""
    n = 64; y, x = np.mgrid[0:n, 0:n]; r = np.hypot(x - 31.5, y - 31.5) / 32
    return rgba(mix(WHITE, LAVENDER, step(0, .6, r)), (DISC * np.exp(-(r / .52) ** 2.4) * (1 - step(.75, .97, r))) ** 2)


def circle():
    """Side view of one band: a soft brighter patch, no sharp diamond. The bands join into one plume."""
    w, h = 32, 64; x, y = np.meshgrid((np.arange(w) + .5) / w * 2 - 1, np.abs((np.arange(h) + .5) / h * 2 - 1))
    flat = (1 - step(.74, 1, np.abs(x))) * (.80 + .20 * np.exp(-(x / .45) ** 2))                # neighbours overlap (16 bands, 0.045 apart, each 0.05 long: SU57.lua)
    g = flat * np.exp(-(y / .72) ** 4) * (1 - step(.82, .98, y)); k = BAND * g
    return Image.fromarray((np.dstack([k * .06, k * .05, k * .10, k * .66]) * 255 + .5).astype(np.uint8), "RGBA")       # added before the shader squares


SHELLS = 14                                # = AB_SHELLS in build_exterior.py


def mesh_plume():
    """Picture of the model's own flame (additive shells on the nozzle): column = shell from the middle outwards, row = distance
    from the nozzle (bottom row = nozzle). A shell adds the step of a soft radial profile, so that all of them sum to the plume."""
    h, px = 512, 8; t = 1 - (np.arange(h) + .5) / h; P = lambda q: np.exp(-(np.asarray(q) / .70) ** 2.6) * (1 - step(.86, 1.02, np.asarray(q))); cols = []
    fade = (.10 + .90 * np.exp(-(t / .30) ** 1.25)) * (1 - step(.45, 1.0, t)); d = t * 6.4                       # m from the nozzle
    for k in range(SHELLS):
        q = (k + .5) / SHELLS; c = (P(k / SHELLS) - P((k + 1) / SHELLS)) / 2                                     # front and back wall
        band = 1 + (.55 * (1 - q) + .10) * np.cos(2 * np.pi * (d - .30) / .52) * np.exp(-d / 1.9)                 # shock cells: strongest in the core
        w = np.clip(t + .16 * q, 0, 1); col = mix(WHITE, LAVENDER, step(.04, .24, w)); col = mix(col, VIOLET, step(.12, .48, w) * .85); col = mix(col, MAUVE, step(.45, .90, w) * .8)
        lin = np.clip(col * (c * fade * band * .72)[:, None], 0, 1); s = np.where(lin <= .0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - .055); cols += [s] * px
    return Image.fromarray((np.stack(cols, 1) * 255 + .5).astype(np.uint8), "RGB")


def nozzle_glow():
    """Inside of the burning nozzle (additive skin of the model): bottom = nozzle exit, pale violet walls; top = white-hot middle."""
    n = 128; t = 1 - (np.arange(n) + .5) / n; t = np.repeat(t[:, None], 32, 1); a = .16 + .84 * step(0, .62, t)
    a = a * (.93 + .07 * np.cos(np.arange(32) / 32 * 2 * np.pi * 4)); c = mix((.80, .52, .92), (1.0, .93, 1.0), step(.10, .60, t))
    return Image.fromarray(((c * a[..., None]).clip(0, 1) * 255 + .5).astype(np.uint8), "RGB")


if __name__ == "__main__":
    t = Image.new("RGBA", (512, 64)); t.paste(plume(), (0, 0)); t.paste(disc(), (448, 0)); c = circle()
    save_dds(os.path.join(paths.MOD_TEXTURES, "su57_afterburner.dds"), t, "DXT5"); save_dds(os.path.join(paths.MOD_TEXTURES, "su57_afterburner_circle.dds"), c, "DXT5")
    print("flame textures done")
    mesh_plume().save(os.path.join(paths.MOD_TEXTURES, "su57_ab_plume.png"))
    for suf, size in (("", (512, 64)), ("_circle", (32, 64))): save_dds(os.path.join(paths.MOD_TEXTURES, f"su57_no_flame{suf}.dds"), Image.new("RGBA", size), "DXT5")      # switches DCS's own flame off
    nozzle_glow().save(os.path.join(paths.MOD_TEXTURES, "su57_nozzle_glow.png"))
