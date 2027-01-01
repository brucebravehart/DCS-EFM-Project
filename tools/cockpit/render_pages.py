"""Draws the cockpit display pages offline: loads the Lua page scripts with stubbed DCS globals (as tools/check/pages_test.py),
evaluates the controllers with sample values and paints the elements with Pillow. For previews and for the renders of
render_photo.py; nothing from here ships.

    python tools/cockpit/render_pages.py OUT_DIR [LEFT_PAGE RIGHT_PAGE]      -> mfi.png (both halves), ufcp.png, rcd.png
Text uses our own font pictures, so missing characters show up as gaps like in the game."""
import math, os, re, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from check import pages_test as T
from cockpit import layout as L
from common import paths

DCS = Path(os.environ.get("DCS_INSTALL", "D:/Eagle Dynamics/DCS World")); SS = 2
P = dict(ELEC_DC=1, COCKPIT_LANG_EN=0, HUD_ONE=1, UNITS_IMP=0, DISP_IAS=865, NDL_IAS=865, NDL_IAS_KT=467, NDL_RPM_L=91, NDL_RPM_R=92, NDL_EGT_L=690, NDL_EGT_R=700, MFI_DIM=0, DISP_ALT=7420, FM_MACH=.86, FM_FUEL=7350, FM_HEADING=48, FM_PITCH=4.5, FM_ROLL=-12, FM_AOA=5.2, FM_NZ=1.4, DISP_VVI=18, FM_RPM_L=91, FM_RPM_R=92, FM_EGT_L=742, FM_EGT_R=751,
         FM_FF_L=4120, FM_FF_R=4180, FM_AB_L=0, FM_AB_R=0, FM_ENG_STATE_L=3, FM_ENG_STATE_R=3, APU_PCT=0, FM_FUEL_FWD=1620, FM_FUEL_CENTER=2650, FM_FUEL_AFT=1480, FM_FUEL_WING_L=800, FM_FUEL_WING_R=800, FM_HYD1=1, FM_HYD2=1, FM_OXY_S=600, FCS_MODE=0, GEAR_STATE=0, FM_FLAP=0,
         FM_TRIM_P=.12, FM_TRIM_R=0, FM_TRIM_Y=-.02, LAMP_MASTER_ARM=1, WPN_MODE=0, WPN_SELECTED=5, GUN_ROUNDS=150, FM_BAY_MAIN=0, FM_BAY_SIDE=0, RWR_OFF=0, RWR_COUNT=3, CM_MODE=2, CM_PROG=1, CM_CHAFF=64, CM_FLARE=48, NAV_VALID=1, NAV_NOROUTE=0, NAV_WP=3, NAV_COUNT=7, NAV_BRG=71, NAV_REL=23, DISP_NAV_RANGE=46.2, NAV_RANGE_KM=46.2, NAV_ETE_MIN=3.4,
         INS_OK=1, INS_PCT=100, CLOCK_H=11, CLOCK_M=42, CLOCK_S=17, SW_VIS=0, BCN_VALID=1, BCN_CH=31, BCN_BRG=122, BCN_REL=74, DISP_BCN_RANGE=88.4, BCN_NAME="KRY", CAUT_COUNT=0, AP_MODE=2, ECM_ON=0, BINGO_KG=2500, MAP_RANGE_KM=160, MAP_N_X=-.48, MAP_N_Y=.43, RADIO_CHAN=5, RADIO_FREQ=251.0,
         RDR_POWER=2, RDR_WIDE=0, RDR_MODE=2, RDR_IFF_ACTIVE=1, RDR_RANGE_KM=160, RDR_COUNT=4, RDR_LOCK=1, RDR_L_RANGE=71.3, RDR_L_ALT=8200, RDR_L_SPD=910, RDR_L_VC=520, RDR_L_ASPECT=24, RDR_SHOOT=1, RDR_CUR_X=.22, RDR_CUR_Y=.05, RDR_CUR_RANGE_KM=100, FM_TGT=0,
         SENS_MWS=2, SENS_DL=2, SENS_IRST=2, FM_FUEL_EXT=0)
for n, (t, c) in enumerate([(1, 0), (2, 1), (2, 1), (1, 1), (1, 1), (1, 1), (1, 1), (1, 1), (1, 1), (2, 1), (2, 1), (1, 0)], 1): P[f"WPN_ST{n}_TYPE"] = t; P[f"WPN_ST{n}_COUNT"] = c
for i, (x, y) in enumerate([(-.22, -.30), (-.05, .02), (.16, .30), (.30, .52), (.05, .60)], 1): P.update({f"MAP_WP{i}_X": x, f"MAP_WP{i}_Y": y, f"MAP_WP{i}_VIS": 0 if i == 3 else 1, f"MAP_WP{i}_SP": 1 if i == 3 else 0})
for i, (x, y) in enumerate([(-.40, -.18), (.45, -.35)], 1): P.update({f"MAP_AF{i}_X": x, f"MAP_AF{i}_Y": y, f"MAP_AF{i}_VIS": 1})
for i, (x, y, f, vx, vy, h) in enumerate([(.20, .44, 2, .22, .05, 200), (.27, .47, 2, .34, .10, 205), (-.15, .52, 0, -.20, .18, 150), (-.34, .25, 1, -.52, -.30, 20)], 1): P.update({f"TAC_T{i}_X": x, f"TAC_T{i}_Y": y, f"TAC_T{i}_IFF": f, f"TAC_T{i}_VIS": 1, f"RDR_C{i}_X": vx, f"RDR_C{i}_Y": vy, f"RDR_C{i}_IFF": f, f"RDR_C{i}_VIS": 1, f"RDR_C{i}_LOCK": int(i == 1), f"RDR_C{i}_VV": 1, f"RDR_C{i}_HDG": math.radians(h), f"RDR_C{i}_ALT": 8.2 - i, f"RDR_C{i}_NUM": i})
for i, (x, y, t, sg) in enumerate([(.5, .62, 2, 1), (-.70, .40, 0, 1), (.33, .30, 1, 2)], 1): P.update({f"RWR_T{i}_X": x, f"RWR_T{i}_Y": y, f"RWR_T{i}_TYPE": t, f"RWR_T{i}_SIG": sg, f"RWR_T{i}_VIS": 1})

for i, (x, y, f, h) in enumerate([(-.42, .38, 1, 80), (-.30, -.42, 1, 10), (.42, .12, 2, 230), (.05, .66, 0, 200)], 1): P.update({f"DL_S{i}_X": x, f"DL_S{i}_Y": y, f"DL_S{i}_IFF": f, f"DL_S{i}_DIR": h, f"DL_S{i}_VIS": 1})
for i, a in enumerate((-38, 24), 1): P.update({f"IRST_S{i}_VIS": 1, f"IRST_S{i}_DEG": a})
P.update(MFI_TVC_LX=-.25, MFI_TVC_LY=-.55, MFI_TVC_RX=.10, MFI_TVC_RY=.35, MFI_NZA_L=38, MFI_NZA_R=38, MFI_ABP_L=0, MFI_ABP_R=0, MFI_OXY=10, MFI_ALERT=0, MFI_ALERT_W=0, MFI_THREAT=0, MFI_AUTO=1, MFI_MAP_HALF=80)
for i, d in enumerate((39, 300, 48), 1): P[f"RWR_T{i}_DEG"] = d
for i, (r, h) in enumerate(((71, 8.2), (84, 7.2), (96, 5.2), (52, 4.2)), 1): P[f"MFI_C{i}_KM"] = r
if os.environ.get("PAGES_SET"): P.update({k: float(v) for k, v in (q.split("=") for q in os.environ["PAGES_SET"].split(","))})      # e.g. PAGES_SET="FM_FUEL_EXT=3200"


def glyphs():
    """Character -> alpha tile of our display font (make_display_art.font)."""
    src = (T.SCRIPTS / "MFI" / "font.lua").read_text(encoding="utf-8"); out = {}
    for n in ("en", "ru", "ex"):
        a = Image.open(os.path.join(paths.COCKPIT_TEX, f"su57_font_{n}.dds")).getchannel("A")
        for i, c in enumerate(re.search(rf"\t{n} = {{([^}}]*)}}", src)[1].split(",")): r, k = divmod(i, 7); p = 1024 / 7; out.setdefault(chr(int(c)), a.crop((int(k * p), int(r * p), int(k * p) + 96, int(r * p) + 146)))
    return out


G = glyphs(); MISSING = set()


def material_table():
    s = (T.SCRIPTS / "materials.lua").read_text(encoding="utf-8"); m = {}
    for k, v in re.findall(r'materials\["(\w+)"\]\s*=\s*\{([^}]*)\}', s): m[k] = tuple(int(float(x)) for x in v.split(","))
    for k, v in re.findall(r'fonts\["(\w+)"\]\s*=\s*\{.*?\{([^}]*)\}', s): m[k] = tuple(int(float(x)) for x in v.split(","))
    for k, f, v in re.findall(r'textures\["(\w+)"\]\s*=\s*\{\s*"([^"]+)",\s*materials\["(\w+)"\]', s): m[k] = (Image.open(os.path.join(paths.COCKPIT_TEX, f)).convert("RGBA"), m[v])
    return m


def val(t, *k):
    for i in k: t = t[i]
    return t


def render(page, side, w_m, h_m, px_m, params, rad=1):
    """RGB picture of a page; w_m, h_m = screen size in metres (page origin in the middle). The collimated HUD draws in mrad but
    gives text sizes, line widths and movements in rad: w_m, h_m in mrad, px_m in pixels per mrad and rad=1000."""
    els = T.load(page, side, True); M = material_table(); W, H = round(w_m * px_m * SS), round(h_m * px_m * SS); K = px_m * SS; canvas = Image.new("RGB", (W, H)); node = {}; clip = None
    for e in els:
        par = node.get(e.parent_element) if e.parent_element else (np.eye(3), True)
        if par is None: node[e.name] = None; continue
        A, vis = par; A = A.copy(); pr = [params.get(x, 0) for x in (e.element_params.values() if e.element_params else [])]; txt = None; op = 1; R = np.eye(3)
        if e.init_pos: A = A @ np.array([[1, 0, e.init_pos[1]], [0, 1, e.init_pos[2]], [0, 0, 1]], float)
        for c in (e.controllers.values() if e.controllers else []):
            c = list(c.values()); k = c[0]
            if k == "parameter_in_range": vis = vis and c[2] <= pr[c[1]] <= c[3]
            elif k == "rotate_using_parameter": a = pr[c[1]] * c[2]; R = R @ np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
            elif k == "move_left_right_using_parameter": R = R @ np.array([[1, 0, pr[c[1]] * c[2] * rad], [0, 1, 0], [0, 0, 1.]])
            elif k == "move_up_down_using_parameter": R = R @ np.array([[1, 0, 0], [0, 1, pr[c[1]] * c[2] * rad], [0, 0, 1.]])
            elif k == "text_using_parameter": txt = pr[c[1]]
            elif k == "opacity_using_parameter": op = min(1, max(0, pr[c[1]] * c[2]))
        A = A @ R; node[e.name] = (A, vis)
        if not vis or e._type == "ceSimple": continue
        X = lambda v: [(W / 2 + q[0] * K, H / 2 - q[1] * K) for q in (np.array([[p[1], p[2], 1] for p in v.values()]) @ A.T)]
        if e.isvisible is False: clip = clip or Image.new("L", (W, H), 0); ImageDraw.Draw(clip).polygon(X(e.vertices)[len(e.vertices) > 4:], fill=e.level); continue
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); m = M[e.material]
        if e._type == "ceStringPoly":
            h, gw, cw = (e.stringdefs[n] * K * rad for n in (1, 2, 3)); cw += gw; s = e.value if txt is None else re.sub(r"%([-+0 ]*\d*\.?\d*[fdsg])", lambda q: ("%" + q[1]) % txt, e.formats[1].replace("%%", "\0")).replace("\0", "%")
            if not s: continue
            tw = cw * len(s); (x, y), = X({1: {1: 0, 2: 0}}); al = e.alignment; x -= {"L": 0, "C": tw / 2, "R": tw}[al[0]]; y -= h / 2; mask = Image.new("L", (W, H), 0)
            for i, c in enumerate(s):
                if c == " ": continue
                if c not in G: MISSING.add((e.name, c)); continue
                g = G[c].resize((max(1, round(gw)), max(1, round(h))), Image.LANCZOS); mask.paste(g, (round(x + i * cw), round(y)))
            lay.paste((*m[:3], 255), (0, 0, W, H), mask)
        elif e._type == "ceTexPoly":
            tex, tint = m; q = X(e.vertices); uv = [(t[1] * tex.width, t[2] * tex.height) for t in e.tex_coords.values()]; ix = list(e.indices.values())
            for n in range(0, len(ix), 6):                                         # one quad = 6 indices
                c4 = [ix[n], ix[n + 1], ix[n + 2], ix[n + 5]]; Q = [q[a] for a in c4]; x0, y0 = max(0, math.floor(min(a for a, _ in Q))), max(0, math.floor(min(b for _, b in Q))); x1, y1 = min(W, math.ceil(max(a for a, _ in Q)) + 1), min(H, math.ceil(max(b for _, b in Q)) + 1)
                if x1 <= x0 or y1 <= y0: continue
                C = np.linalg.solve(np.array([[Q[a][0] - x0, Q[a][1] - y0, 1] for a in range(3)]), np.array([uv[c4[a]] for a in range(3)])); t_ = tex.transform((x1 - x0, y1 - y0), Image.AFFINE, (C[0, 0], C[1, 0], C[2, 0], C[0, 1], C[1, 1], C[2, 1]), Image.BICUBIC)
                k_ = Image.new("L", t_.size, 0); ImageDraw.Draw(k_).polygon([(a - x0, b - y0) for a, b in Q], fill=255); lay.paste(t_, (x0, y0), k_)
        elif e.primitivetype == "lines":
            q = X(e.vertices); ix = list(e.indices.values()); ln = max(1, round((e.width or .0004) * K * rad))
            for a, b in zip(ix[::2], ix[1::2]): d.line((q[a], q[b]), fill=tuple(m), width=ln)
        else:
            q = X(e.vertices); ix = list(e.indices.values())
            for a, b, c in zip(ix[::3], ix[1::3], ix[2::3]): d.polygon((q[a], q[b], q[c]), fill=tuple(m))
        if e.h_clip_relation and clip is not None and e.level: lay.putalpha(Image.fromarray(np.uint8(np.asarray(lay.getchannel("A")).astype(float) * (np.asarray(clip) == e.level))))
        if op < 1: lay.putalpha(lay.getchannel("A").point(lambda v: round(v * op)))
        canvas.paste(lay, (0, 0), lay)
    return canvas.resize((W // SS, H // SS), Image.BOX)


def main():
    out = Path(sys.argv[1]); pl, pr = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (6, 1); w, h = L.MFD_SCREEN; K = 4000; full = Image.new("RGB", (round(w * K) * 2, round(h * K)))
    for i, (s, pg) in enumerate((("L", pl), ("R", pr))): full.paste(render("MFI/MFI_pages.lua", s, w, h, K, {**P, f"MFI_{s}_PAGE": pg}), (i * round(w * K), 0))
    full.save(out / f"mfi_{pl}{pr}.png"); u, r = L.UFCP_SCREEN, L.RC_DISPLAY
    if (pl, pr) == (6, 1):
        full.save(out / "mfi.png"); render("UFCP/UFCP_page.lua", None, u["w"], u["h"], 6000, P).save(out / "ufcp.png")
        if (T.SCRIPTS / "RCD" / "RCD_page.lua").exists(): render("RCD/RCD_page.lua", None, r["w"], r["h"], 6000, P).save(out / "rcd.png")
    if MISSING: sys.stdout.reconfigure(encoding="utf-8"); print("characters the DCS font lacks:", sorted(MISSING)[:20])


if __name__ == "__main__":
    main()
