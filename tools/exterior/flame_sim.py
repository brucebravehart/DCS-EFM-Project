"""Preview of an afterburner texture pair the way DCS's afterburner.fx draws it, over a render of the jet:
26 crossed planes along the jet (plume texture + the side view of the shock diamonds) and one flat disc across the jet per
diamond (the right 64 px of the plume texture). The discs are what a viewer behind the jet mostly sees.
Brightness settings (CB, VB) and night exposure were set by eye against DCS screenshots of the F/A-18C at night; the day
exposure is an estimate.
Usage: flame_sim.py out.png scene name.dds [day|night] [count p0 p1 scale length engines]
scene = path without extension of a render_photo.py shot made with "depth": true (scene.png + scene_depth.npz)."""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage

CB, VB = 5.0, 3.0
NOZZLES = ((-8.75, 0.0, -1.44), (-8.75, 0.0, 1.44)); DIAMETER = .90
EXPOSURE = {"night": 1.0, "day": .35}


def samp(T, u, v, border):
    h, w = T.shape[:2]; c = [v * h - .5, u * w - .5]
    return np.stack([ndimage.map_coordinates(T[..., k], c, order=1, mode="constant" if border else "grid-wrap") for k in range(4)], -1)


def load(path):
    return [np.asarray(Image.open(p).convert("RGBA"), float) / 255 for p in (path, path.replace(".dds", "_circle.dds"))]


def light(tex, circ, cam, n=8, p0=.08, p1=.55, scale=.85, length=8.5, engines=2, seed=1):
    """Emitted light (H, W, 3) of both engines, hidden where the jet is in front."""
    depth, R, t, f = cam["depth"], cam["R"], cam["t"], float(cam["f"]); H, W = depth.shape; o = -R.T @ t; n = int(n)
    y, x = np.mgrid[0:H, 0:W]; d = np.stack([(x + .5 - W / 2) / f, (y + .5 - H / 2) / f, np.ones((H, W))], -1) @ R; out = np.zeros((H, W, 3))
    disc = tex[:, int(tex.shape[1] * .875):]; rng = np.random.default_rng(seed)
    for nz in NOZZLES[2 - int(engines):]:
        q = o - np.array(nz)
        for i in range(26):
            th = np.pi * (i + .5) / 26; s, c = np.sin(th), np.cos(th); nrm = np.array([0, c, -s]); den = d @ nrm
            k = -(q @ nrm) / np.where(np.abs(den) < 1e-9, 1e-9, den); P = q + k[..., None] * d
            U = .13 - P[..., 0] / length; r = (P[..., 1] * s + P[..., 2] * c) / DIAMETER; m = (k > 0) & (k < depth) & (U > 0) & (U < .9 * 1.03) & (np.abs(r) < .55)
            jit = .72 + .2 * rng.random()
            if not m.any(): continue
            u = U[m] / 1.03; v = .5 - r[m] / 1.1; z = abs(nrm @ R[2]) ** .3 * (.4 + .6 / 26); ut = u * .98 * jit
            b = samp(tex, ut, v, False); mask = b[:, 3] * .4; b[:, 3] = mask * z * .45
            for j in range(n):
                tj = p0 + p1 * j / n; b += samp(circ, 20 * (u - tj), v * (.85 + 2 * tj) - (tj - .075), True) * .04 * CB
            b[:, 3] += .5 * .35 * np.clip(ut - np.sin(v * np.pi) ** 5, 0, 1) * mask ** 1.5
            out[m] += (b[:, :3] * b[:, 3:]) ** 2 * VB ** 2
        for j in range(n):
            tj = p0 + p1 * j / n; X = (.13 - .012 - 1.13 * tj) * length; k = (X - q[0]) / np.where(np.abs(d[..., 0]) < 1e-9, 1e-9, d[..., 0]); P = q + k[..., None] * d
            hs = scale * (1 - .5 * tj) * DIAMETER; a, b_ = P[..., 1] / hs + .5, P[..., 2] / hs + .5; m = (k > 0) & (k < depth) & (a > 0) & (a < 1) & (b_ > 0) & (b_ < 1)
            if not m.any(): continue
            view = np.array([X, 0, 0]) - q; z = (1 - tj) * abs(view[0]) / np.linalg.norm(view) * .72 * CB; e = samp(disc, a[m], b_[m], True); out[m] += e[:, :3] * e[:, 3:] * .4 * z * z
    return out


def compose(scene, L, when):
    im = np.asarray(Image.open(scene + ".png").convert("RGBA"), float) / 255; a = im[..., 3:]
    g = np.linspace(0, 1, im.shape[0])[:, None, None]; sky = np.array([.17, .33, .60]) * (1 - g) + np.array([.42, .58, .76]) * g
    bg = im[..., :3] ** 2.2 * a + sky * (1 - a) * (when == "day"); E = L * EXPOSURE[when]
    E = E + .10 * np.stack([ndimage.gaussian_filter(E[..., k], 9) for k in range(3)], -1)                 # camera bloom
    c = bg + E; t = np.where(c > .6, .6 + .4 * (1 - np.exp(-(c - .6) / .4)), c); return Image.fromarray((t.clip(0, 1) ** (1 / 2.2) * 255).astype(np.uint8))


if __name__ == "__main__":
    out, scene, name = sys.argv[1:4]; when = sys.argv[4] if len(sys.argv) > 4 else "night"; k = [float(v) for v in sys.argv[5:]]
    L = light(*load(name), np.load(scene + "_depth.npz"), *k); print(name[-28:], "peak", L.max().round(2)); compose(scene, L, when).save(out)
