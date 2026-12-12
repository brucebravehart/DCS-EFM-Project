"""Procedural PBR texture set for the Su-57 base mesh (same planform atlas as make_mesh.py).
Outputs DDS for DCS + small PNG previews:
  su57_airframe_diff.dds      base colour (sRGB): grey-blue splinter camo, grime, insignia
  su57_airframe_RoughMet.dds  DCS RoughMet: R = ambient occlusion, G = roughness, B = metallic
  su57_airframe_nrm.dds       tangent-space normal map (OpenGL +Y) from panel-line/rivet height map
  su57_nozzle_*.dds           metallic petal nozzle with heat tint
Usage: python tools/exterior/make_textures.py [size]   (default 4096; any working directory)
"""
import os, sys, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # tools/
from common import paths
from exterior.geometry import *

N = int(sys.argv[1]) if len(sys.argv) > 1 else 4096
OUT = paths.LIVERY
PREV = paths.LIVERY_PREVIEW
os.makedirs(OUT, exist_ok=True); os.makedirs(PREV, exist_ok=True)
rng = np.random.default_rng(57)
S = N / 4096.0                                       # line widths scale with resolution

def px(x, z, bottom=False):                          # world (x, z) -> atlas pixel
    u = (X_NOSE - x) / L; v = 0.25 + z / (4 * Z_HALF * 1.02) + (0.5 if bottom else 0)
    return (u * N, v * N)

def fin_px(x, h, side):
    return ((0.02 + (FIN["root_x_le"] - x) * 0.055) * N, ((0.01 if side > 0 else 0.38) + h * 0.045) * N)

def panel_poly(P, side, bottom, eta=(0, 1), xi=(0, 1)):
    return [px(x, side * z, bottom) for x, z in P.outline(eta, xi)]
def boom_poly(side, bottom):
    xs = np.linspace(BOOM_X[0], BOOM_X[1], 40)
    return [px(x, side * f(BOOM_INNER, x), bottom) for x in xs] + [px(x, side * f(BOOM_OUTER, x), bottom) for x in xs[::-1]]
def fuse_poly(bottom):
    xs = np.linspace(X_NOSE, -10.1, 300)
    return [px(x, fuselage_halfwidth(x), bottom) for x in xs] + [px(x, -fuselage_halfwidth(x), bottom) for x in xs[::-1]]

def fin_poly(side):
    return [fin_px(FIN["root_x_le"], 0, side), fin_px(FIN["tip_x_le"], FIN["height"], side),
            fin_px(FIN["tip_x_te"], FIN["height"], side), fin_px(FIN["root_x_te"], 0, side)]

# ---------------- coverage mask + height map (panel lines, hinge gaps, rivets) ----------------
mask = Image.new("L", (N, N), 0); md = ImageDraw.Draw(mask)
H = Image.new("F", (N, N), 0.0); hd = ImageDraw.Draw(H)
w_line, w_gap = max(1, int(3 * S)), max(2, int(6 * S))

def outline(poly, depth, w): hd.line(poly + [poly[0]], fill=depth, width=w)

for bottom in (False, True):
    md.polygon(fuse_poly(bottom), fill=255)
    for side in (1, -1):
        md.polygon(boom_poly(side, bottom), fill=255); outline(boom_poly(side, bottom), -0.6, w_line)
        for P in (WING, LEVCON, STAB):
            poly = panel_poly(P, side, bottom); md.polygon(poly, fill=255); outline(poly, -1.0, w_gap)
        for z0, z1 in ((FLAP_HINGE[0, 0], FLAP_SPLIT_Z), (FLAP_SPLIT_Z, FLAP_HINGE[-1, 0])):       # flaperon / aileron
            outline(panel_poly(WING, side, bottom, (wing_eta(z0), wing_eta(z1)), (wing_xi_hinge, 1.0)), -1.0, w_gap)
        lef = [px(x, side * z, bottom) for z, x in LEF_HINGE]                                     # leading-edge flap
        hd.line(lef, fill=-1.0, width=w_gap)
        for fr in (0.18, 0.48):                                                                   # spars
            outline(panel_poly(WING, side, bottom, (0.03, 0.97), (fr, fr)), -0.5, w_line)
        for ee in np.linspace(0.12, 0.92, 7):                                                     # ribs
            outline(panel_poly(WING, side, bottom, (ee, ee), (0.06, 0.8)), -0.5, w_line)
    # fuselage frames and longerons
    for x in np.arange(8.6, -8.6, -0.95):
        hw = fuselage_halfwidth(x) * 0.97
        hd.line([px(x, -hw, bottom), px(x, hw, bottom)], fill=-0.5, width=w_line)
    for zz in (0.62, 1.40, 2.10):
        xs = [x for x in np.linspace(8.0, -8.4, 60) if fuselage_halfwidth(x) > zz + 0.1]
        for sgn in (1, -1): hd.line([px(x, sgn * zz, bottom) for x in xs], fill=-0.5, width=w_line)

def sawtooth_rect(x0, x1, z0, z1, bottom, teeth=8):
    """Stealth-style serrated panel edges (bay doors, access panels)."""
    pts = []
    for k in range(teeth * 2 + 1):                     # forward edge
        z = z0 + (z1 - z0) * k / (teeth * 2); pts.append(px(x0 - (0.18 if k % 2 else 0), z, bottom))
    for k in range(teeth * 2 + 1):                     # aft edge
        z = z1 - (z1 - z0) * k / (teeth * 2); pts.append(px(x1 + (0.18 if k % 2 else 0), z, bottom))
    outline(pts, -1.0, w_gap)

for x0, x1 in ((1.8, -2.1), (-2.3, -6.2)):           # main tandem bays between the nacelles (bottom)
    for sgn in (1, -1): sawtooth_rect(x0, x1, 0.02 * sgn, 0.60 * sgn, True)
for sgn in (1, -1):
    sawtooth_rect(1.45, -1.55, 2.12 * sgn, 2.62 * sgn, True, 4)  # side-bay doors on the wing-root fairings
    sawtooth_rect(-0.4, -2.1, 1.3 * sgn, 2.0 * sgn, True, 4)   # main gear doors
    sawtooth_rect(2.0, 0.8, 0.6 * sgn, 1.2 * sgn, False, 4)    # top access panels
    sawtooth_rect(-3.0, -4.6, 0.7 * sgn, 1.6 * sgn, False, 5)
sawtooth_rect(7.2, 5.6, -0.35, 0.35, True, 3)                  # nose gear doors
for side in (1, -1):                                           # fins
    poly = fin_poly(side); md.polygon(poly, fill=255); outline(poly, -1.0, w_gap)
    for hh in (0.8, 1.6): hd.line([fin_px(FIN["root_x_le"] + hh / FIN["height"] * (FIN["tip_x_le"] - FIN["root_x_le"]) - 0.1, hh, side),
                                    fin_px(FIN["root_x_te"] + hh / FIN["height"] * (FIN["tip_x_te"] - FIN["root_x_te"]) + 0.1, hh, side)], fill=-0.5, width=w_line)

H = np.asarray(H, dtype=np.float32); M = np.asarray(mask, dtype=np.float32) / 255
# rivet rows along frames (small domes)
riv = np.zeros_like(H); ys, xs = np.nonzero(H < -0.4)
sel = rng.random(len(ys)) < 0.02
riv[np.clip(ys[sel] + int(5 * S), 0, N - 1), xs[sel]] = 1.0
riv = ndimage.gaussian_filter(riv, 1.0 * S) * 6
H = ndimage.gaussian_filter(H, 0.8 * S) + riv * 0.25

# ---------------- base colour: splinter camo ----------------
def splinter(seed_count, angle):
    pts = rng.random((seed_count, 2)) * N
    c, s = np.cos(angle), np.sin(angle)
    R = np.array([[c, -s], [s, c]])
    tree = cKDTree(pts @ R.T)
    step = 2 if N >= 2048 else 1
    g = np.mgrid[0:N:step, 0:N:step].reshape(2, -1).T[:, ::-1].astype(np.float32)
    _, idx = tree.query(g @ R.T, p=1)                   # Manhattan metric -> angular, faceted cells
    lab = idx.reshape(N // step, N // step)
    return np.kron(lab, np.ones((step, step), dtype=lab.dtype))[:N, :N]

PAL_TOP = np.array([[155, 168, 178], [118, 131, 142], [ 78,  90, 102], [196, 204, 210], [ 98, 120, 140]], np.float32)
P_TOP = [0.38, 0.27, 0.15, 0.12, 0.08]
PAL_BOT = np.array([[185, 195, 202], [168, 180, 190], [210, 216, 220]], np.float32)
P_BOT = [0.5, 0.3, 0.2]

lab = splinter(260, np.radians(31))
ctop = PAL_TOP[rng.choice(len(PAL_TOP), lab.max() + 1, p=P_TOP)][lab]
cbot = PAL_BOT[rng.choice(len(PAL_BOT), lab.max() + 1, p=P_BOT)][lab]
vv = (np.arange(N) / N)[:, None, None]
col = np.where(vv < 0.5, ctop, cbot)

# grime: darker along panel lines, aft-streaked noise
noise = ndimage.gaussian_filter(rng.standard_normal((N // 8, N // 8)).astype(np.float32), (0.6, 3.0))
noise = np.array(Image.fromarray(noise).resize((N, N), Image.BICUBIC))
grime = np.clip(-H, 0, 1) * 0.35 + noise * 0.04
col *= (1 - grime)[..., None]

# insignia: red star with white/blue edge on fins and lower wings
def star(cx, cy, r, up=-1):
    pts = []
    for k in range(10):
        a = -np.pi / 2 + k * np.pi / 5; rr = r if k % 2 == 0 else r * 0.40
        pts.append((cx + rr * np.cos(a), cy - up * rr * np.sin(a)))
    return pts
img = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(img)
# (x, y, direction of the star's top point in the image): the atlas v axis grows up the fins, so their stars point down
spots = [(*fin_px(-6.85, 1.2, 1), 1), (*fin_px(-6.85, 1.2, -1), 1)]
for side in (1, -1): spots.append((*px(-4.6, side * 5.4, True), -1))
for cx, cy, up in spots:
    r = 0.022 * N
    d.polygon(star(cx, cy, r * 1.22, up), fill=(40, 70, 150)); d.polygon(star(cx, cy, r * 1.10, up), fill=(235, 235, 235))
    d.polygon(star(cx, cy, r, up), fill=(190, 30, 35))
col = np.asarray(img, np.float32)
col = col * M[..., None] + 128 * (1 - M[..., None])          # neutral grey outside the islands

def fin_inner(a):
    """Copy the fins' outer-face islands to the inner-face ones (geometry.FIN_INNER_DU), which the base mesh uses."""
    a = np.array(a); w, du = int(0.185 * N), int(round(FIN_INNER_DU * N))
    for v0, v1 in ((0.0, 0.112), (0.372, 0.482)):
        y0, y1 = int(v0 * N), int(v1 * N); a[y0:y1, du + int(0.01 * N):du + w + int(0.01 * N)] = a[y0:y1, int(0.01 * N):int(0.01 * N) + w]
    return a
col = fin_inner(col)

# ---------------- RoughMet + AO + normal ----------------
ao = np.clip(1 - ndimage.gaussian_filter(np.clip(-H, 0, 1), 4 * S) * 1.6, 0.35, 1)
rough = np.clip(0.62 + (lab % 3 - 1) * 0.03 + np.clip(-H, 0, 1) * 0.15 + noise * 0.05, 0.3, 0.9)
metal = np.zeros_like(rough)
rm = fin_inner(np.stack([ao, rough, metal], -1))

def normal_from_height(h, strength):
    gy, gx = np.gradient(h * strength)
    n = np.stack([-gx, gy, np.ones_like(h)], -1)              # OpenGL convention (+Y up)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return ((n * 0.5 + 0.5) * 255).astype(np.uint8)
nrm = fin_inner(normal_from_height(H, 6.0 / S))

def save(name, arr, fmt):
    im = Image.fromarray(arr if arr.dtype == np.uint8 else np.clip(arr * 255, 0, 255).astype(np.uint8))
    im.convert("RGBA" if fmt == "DXT5" else "RGB").save(f"{OUT}/{name}.dds", pixel_format=fmt)
    im.convert("RGB").resize((1024, 1024), Image.LANCZOS).save(f"{PREV}/{name}.png")

save("su57_airframe_diff", np.clip(col, 0, 255).astype(np.uint8), "DXT1")
save("su57_airframe_RoughMet", rm.astype(np.float32), "DXT1")
save("su57_airframe_nrm", nrm, "DXT5")

# ---------------- nozzle (512^2): petals, heat tint, metallic ----------------
n = 512; u = np.linspace(0, 1, n)[None, :]; v = np.linspace(0, 1, n)[:, None]
petal = (np.abs(((v * 24) % 1) - 0.5) < 0.03).astype(np.float32)
heat = np.clip(1 - u, 0, 1)                                  # hot at the throat (u small)
base = np.stack([110 + 60 * heat ** 2, 100 + 30 * heat, 95 - 25 * heat], -1) * (1 - 0.35 * petal[..., None])
base = np.broadcast_to(base, (n, n, 3))
save("su57_nozzle_diff", base.astype(np.uint8), "DXT1")
save("su57_nozzle_RoughMet", np.stack(np.broadcast_arrays(1 - 0.4 * petal, 0.35 + 0.25 * heat, np.full((n, n), 0.9)), -1).astype(np.float32), "DXT1")
save("su57_nozzle_nrm", normal_from_height(np.broadcast_to(-petal, (n, n)).astype(np.float32), 4.0), "DXT5")
print("textures written:", OUT)

# ---------------- extra liveries: base colour only ----------------
# Each folder holds just su57_airframe_diff.dds; normal / RoughMet / nozzle come from the default livery, whose
# folder entry.lua mounts as a texture path. Same atlas, panel-line grime and insignia as the default.
def insignia(col, low_vis=False):
    img = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(img)
    for cx, cy, up in spots:
        r = 0.022 * N
        if low_vis:   # grey outline star, as on low-visibility serial jets
            d.polygon(star(cx, cy, r * 1.10, up), fill=(70, 74, 80)); d.polygon(star(cx, cy, r * 0.92, up), fill=(120, 126, 132))
        else:
            d.polygon(star(cx, cy, r * 1.22, up), fill=(40, 70, 150)); d.polygon(star(cx, cy, r * 1.10, up), fill=(235, 235, 235))
            d.polygon(star(cx, cy, r, up), fill=(190, 30, 35))
    return np.asarray(img, np.float32)


def digital(cell, pal, thresholds, seed):
    """Pixel camo: smoothed noise quantised into colour bands, then into square cells of `cell` pixels."""
    r = np.random.default_rng(seed)
    n0 = N // cell
    f = ndimage.gaussian_filter(r.standard_normal((n0, n0)).astype(np.float32), 2.2)
    f = (f - f.mean()) / f.std()
    band = np.digitize(f, thresholds)
    return np.kron(pal[band], np.ones((cell, cell, 1), np.float32))[:N, :N]


def bort_number(col, text, rgb):
    """Side number on both faces of both fins, below the star."""
    from PIL import ImageFont
    try: font = ImageFont.truetype("arialbd.ttf", int(0.026 * N))
    except OSError: font = ImageFont.load_default(int(0.026 * N))
    img = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8))
    w = int(0.05 * N); tile = Image.new("L", (w, w), 0)
    ImageDraw.Draw(tile).text((w / 2, w / 2), text, font=font, fill=255, anchor="mm")
    for side, inner in ((1, 0), (-1, 0), (1, 1), (-1, 1)):
        # atlas: u grows aft, v grows up the fin. Seen from outside, the right fin shows aft to the left, the left fin
        # aft to the right, and the inner faces the other way round, so each needs its own flip.
        t = tile.transpose(Image.ROTATE_180) if (side > 0) != bool(inner) else tile.transpose(Image.FLIP_TOP_BOTTOM)
        x, y = fin_px(-6.05, 0.42, side); x += inner * FIN_INNER_DU * N
        img.paste(Image.new("RGB", (w, w), rgb), (int(x - w / 2), int(y - w / 2)), t)
    return np.asarray(img, np.float32)


def write_livery(folder, title, col, low_vis=False, order=2, countries=("RUS",), bort=None, bort_rgb=(30, 60, 140)):
    col = col * (1 - grime)[..., None]
    col = insignia(col, low_vis)
    col = fin_inner(col * M[..., None] + 128 * (1 - M[..., None]))
    if bort: col = bort_number(col, bort, bort_rgb)
    out = os.path.join(os.path.dirname(OUT), folder)
    os.makedirs(out, exist_ok=True)
    Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)).save(f"{out}/su57_airframe_diff.dds", pixel_format="DXT1")
    Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)).resize((1024, 1024), Image.LANCZOS).save(
        f"{PREV}/{folder}_diff.png")
    with open(f"{out}/description.lua", "w", encoding="utf-8") as fh:
        fh.write("-- Generated by tools/exterior/make_textures.py. Only the base colour is livery-specific; the other\n"
                 "-- maps come from the default livery (mounted as a texture path in entry.lua). The 4th field must be false:\n"
                 "-- true looks the name up on the global texture paths, which finds the default's file of the same name.\n"
                 "livery = {\n"
                 '\t{ "SU57_Airframe", DIFFUSE, "su57_airframe_diff", false },   -- false = this livery folder (stock C-101 style)\n'
                 "}\n"
                 f'name = "{title}"\n' + (("countries = { " + ", ".join(f'"{c}"' for c in countries) + " }\n") if countries else "")
                 + f"order = {order}\n")
    print("livery written:", out)


vv2 = (np.arange(N) / N)[:, None, None] < 0.5          # top half of the atlas = upper surfaces
# 1) digital (pixel) grey-blue, three greys and a blue-grey
dig_top = digital(max(4, N // 512), np.array([[166, 176, 184], [128, 140, 150], [92, 104, 116], [104, 124, 142]],
                                              np.float32), [-0.6, 0.3, 1.0], 11)
write_livery("digital_grey", "Digital grey (pixel camo)", np.where(vv2, dig_top, np.float32([[[188, 196, 202]]])), order=2)
# 2) low-visibility dark grey, as on serial jets: two close dark greys, grey stars
lab2 = splinter(140, np.radians(-24))
dark = np.array([[70, 76, 84], [84, 90, 98], [62, 68, 76]], np.float32)[rng.choice(3, lab2.max() + 1, p=[0.5, 0.3, 0.2])][lab2]
write_livery("dark_grey_lowvis", "Dark grey (low visibility)", np.where(vv2, dark, np.float32([[[118, 124, 130]]])),
             low_vis=True, order=3)
# 3) winter / arctic: white and light grey splinter
lab3 = splinter(200, np.radians(52))
arc = np.array([[226, 230, 232], [196, 202, 206], [160, 168, 174]], np.float32)[rng.choice(3, lab3.max() + 1, p=[0.5, 0.32, 0.18])][lab3]
write_livery("arctic", "Arctic white-grey splinter", np.where(vv2, arc, np.float32([[[214, 218, 220]]])), order=4)
# 4) first prototypes: white and grey-blue splinter in large fields, blue number
lab4 = splinter(90, np.radians(-30))
t50 = np.array([[222, 226, 228], [150, 166, 180], [112, 128, 144]], np.float32)[
    np.random.default_rng(50).choice(3, lab4.max() + 1, p=[0.45, 0.35, 0.20])][lab4]
write_livery("t50_prototype", "T-50 prototype, blue 51", np.where(vv2, t50, np.float32([[[206, 214, 220]]])), order=5, bort="51")
# 5) aggressor: desert browns, for any country
lab5 = splinter(150, np.radians(20))
agg = np.array([[186, 160, 122], [128, 98, 70], [98, 104, 78]], np.float32)[
    np.random.default_rng(64).choice(3, lab5.max() + 1, p=[0.45, 0.35, 0.20])][lab5]
write_livery("aggressor_desert", "Aggressor, desert, red 64", np.where(vv2, agg, np.float32([[[168, 188, 200]]])), low_vis=True,
             order=6, countries=None, bort="64", bort_rgb=(170, 30, 30))
