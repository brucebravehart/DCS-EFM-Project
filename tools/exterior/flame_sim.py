"""Preview of an afterburner texture pair the way DCS's afterburner.fx draws it: 26 crossed planes along the jet, each with
the plume texture and the shock diamonds, added up; side view, day and night.
Usage: python tools/exterior/flame_sim.py out.png name.dds [count p0 p1 scale] ... (the _circle.dds beside each is used)"""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage


def samp(T, u, v, border):
    h, w = T.shape[:2]; X, Y = u * w - .5, v * h - .5
    return np.stack([ndimage.map_coordinates(T[..., k], [Y, X], order=1, mode="constant" if border else "wrap") for k in range(4)], -1)


def light(tex, circ, n=11, p0=.2, p1=.8, bright=5.0, W=480, H=110):
    """Emitted light (H, W, 3), nozzle left; y covers +-0.7 of the plume box."""
    out = np.zeros((H, W, 3)); y, x = np.meshgrid(np.linspace(-.7, .7, H), (np.arange(W) + .5) / W, indexing="ij"); rng = np.random.default_rng(1)
    for i in range(26):
        th = np.pi * (i + .5) / 26; s, c = np.sin(th), np.cos(th); half = .55 * abs(s)                    # projected half height of the plane
        if half < .02: continue
        v = .5 + y / (2 * half); inside = np.abs(y) < half; z = abs(s) ** .3 * (.4 + .6 / 26)
        b = samp(tex, x * .9 * .98 * (.72 + .2 * rng.random()), np.clip(v, 0, 1), False); mask = b[..., 3] * .4; b[..., 3] = mask * z * .45
        for j in range(n):
            t = p0 + p1 * j / n; b += samp(circ, 20 * (x * .9 - t), v * (.85 + 2 * t) - (t - .075), True) * .04 * bright
        b[..., 3] += .5 * .25 * np.clip(x - .5, 0, 1) * mask ** 1.5
        out += b[..., :3] ** 2 * b[..., 3:] ** 2 * inside[..., None]
    return out


def picture(L, night):
    bg = np.array([.004, .005, .008] if night else [.13, .22, .40]); c = bg + L * (2.2 if night else .55); return Image.fromarray(((c / (1 + c * .35)).clip(0, 1) ** (1 / 2.2) * 255).astype(np.uint8))


if __name__ == "__main__":
    rows, a = [], sys.argv[2:]
    while a:
        f = a.pop(0); k = []
        while a and not a[0].endswith(".dds"): k.append(float(a.pop(0)))
        rows.append((f, k))
    o = Image.new("RGB", (970, 116 * len(rows)))
    for i, (f, k) in enumerate(rows):
        T = [np.asarray(Image.open(p).convert("RGBA"), float) / 255 for p in (f, f.replace(".dds", "_circle.dds"))]; L = light(*T, **({"n": int(k[0]), "p0": k[1], "p1": k[2]} if k else {})); print(f[-28:], "peak", L.max().round(2))
        for j in (0, 1): o.paste(picture(L, j), (j * 490, i * 116))
    o.save(sys.argv[1])
