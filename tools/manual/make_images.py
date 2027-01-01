"""Pictures for the pilot manual, drawn from the mod itself: the display pages and the HUD with sample values (English labels),
and views of the cockpit model.

    python tools/manual/make_images.py             -> tools/manual/img/page_*.png, hud_*.png, mfi_*.png (about 1 min)
    blender --background SU57/Cockpit/Shape/Source/cockpit_su57.blend --python tools/cockpit/render_photo.py -- \\
            tools/manual/cockpit_shots.json tools/manual/cockpit_shots.json FULL_PATH_OF/tools/manual/img overview left right -> img/c_NAME.png
    (a relative output folder would be taken from the root of drive C:)
"""
import json, os, sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from cockpit import layout as L
from common import paths

OUT = os.path.join(paths.ROOT, "tools", "manual", "img")
PAGES = ["engines", "flight", "stores", "ew", "navigation", "cautions", "tactical", "radar"]
HUD = dict(HUD_POWER=1, HUD_ONE=1, HUD_ZERO=0, HUD_WARN=0, HUD_DECLUTTER=0, NAV_VALID=1, HUD_FPM_VIS=1, HUD_FPM_X=0, HUD_FPM_Y=-.12, HUD_FPM_GHOST=0,
           DISP_IAS=865, DISP_ALT=7420, DISP_VVI=0, FM_MACH=.86, FM_NZ=1.0, FM_AOA=3, FM_HEADING=87, HUD_HDG_T=9, HUD_HDG_SHIFT=0, FM_PITCH=0, FM_ROLL=0, AP_MODE=0, AT_ON=0,
           RDR_POWER=2, ECM_ON=0, RWR_LOCK=0, RWR_LAUNCH=0, RDR_LOCK=0, RDR_SHOOT=0, HUD_HDG_T0=7, HUD_HDG_T1=8, HUD_HDG_T2=9, HUD_HDG_T3=10, HUD_HDG_T4=11, HUD_STEER_X=0, HUD_STEER_Y0=0, HUD_LOWALT=0)
HUDS = {"cruise": dict(AP_MODE=2, FM_ROLL=0),
        "missile": dict(RDR_LOCK=1, RDR_SHOOT=1, RDR_L_RANGE=48, RDR_L_VC=520, HUD_TD_VIS=1, HUD_TD_X=.22, HUD_TD_Y=.20, HUD_TD_OFF=0, HUD_WPN_TYPE=7, HUD_WPN_COUNT=4,
                        HUD_WPN_ARM=1, HUD_RS_VIS=1, HUD_RS_SCALE=160, HUD_RS_RMAX=.70, HUD_RS_RNE=.28, HUD_RS_RMIN=.02, HUD_RS_TGT=.30),
        "bomb": dict(HUD_CCIP_VIS=1, HUD_CCIP_X=.05, HUD_CCIP_Y=-.42, HUD_CCIP_OFF=0, DISP_CCIP_RANGE=2.4, HUD_CCIP_S=8, HUD_WPN_TYPE=5, HUD_WPN_COUNT=4, HUD_WPN_ARM=1,
                     DISP_ALT=2350, DISP_IAS=905, DISP_VVI=-165, HUD_FPM_Y=-.10, FM_PITCH=-40),
        "landing": dict(DISP_IAS=280, DISP_ALT=310, DISP_VVI=-4, FM_MACH=.23, FM_AOA=13, HUD_AOAB_VIS=1, HUD_AOAB_X=-.09, HUD_AOAB_Y=-.40, HUD_FPM_Y=-.40, HUD_ILS_VIS=1, HUD_ILS_GS_VIS=1,
                        HUD_ILS_LOC=.05, HUD_ILS_GS=-.04, DISP_ILS_RANGE=5.6, DISP_RALT=290, FM_PITCH=10, HUD_GEAR=1, GEAR_STATE=2, FM_GEAR=1)}


REAL = {"CM_CHAFF": 21, "CM_FLARE": 21, "CM_CHAFF_PCT": 100, "CM_FLARE_PCT": 100, "NAV_SAT": 1, "WPN_ST1_COUNT": 0, "WPN_ST1_TYPE": 0, "WPN_ST12_COUNT": 0, "WPN_ST12_TYPE": 0}
for n in (2, 3, 10, 11): REAL.update({f"WPN_ST{n}_COUNT": 0, f"WPN_ST{n}_TYPE": 0})
for n in (4, 9): REAL.update({f"WPN_ST{n}_COUNT": 1, f"WPN_ST{n}_TYPE": 8})                      # R-74M2 in the side bays
for n in (5, 6, 7, 8): REAL.update({f"WPN_ST{n}_COUNT": 1, f"WPN_ST{n}_TYPE": 7})                # R-77M in the main bays


def one(job):
    from cockpit.render_pages import P, render
    P.update(REAL)
    kind, name = job
    if kind == "page":
        n = PAGES.index(name); w, h = L.MFD_SCREEN
        im = render("MFI/MFI_pages.lua", "R", w, h, 4000, {**P, "COCKPIT_LANG_EN": 1, "MFI_R_PAGE": n})
    elif kind == "mfi":                                       # both halves in one picture, for the screens of the cockpit views
        from PIL import Image
        w, h = L.MFD_SCREEN; a = [render("MFI/MFI_pages.lua", s, w, h, 4000, {**P, "COCKPIT_LANG_EN": 1, f"MFI_{s}_PAGE": n}) for s, n in (("L", 6), ("R", 1))]
        im = Image.new("RGB", (a[0].width * 2, a[0].height)); im.paste(a[0], (0, 0)); im.paste(a[1], (a[0].width, 0))
    elif kind in ("ufcp", "rcd"):
        s = L.UFCP_SCREEN if kind == "ufcp" else L.RC_DISPLAY; im = render(f"{kind.upper()}/{kind.upper()}_page.lua", None, s["w"], s["h"], 6000, {**P, "COCKPIT_LANG_EN": 1})
    else: im = render("HUD/HUD_page.lua", None, 286, 260, 380 / 130, {**P, "COCKPIT_LANG_EN": 1, **HUD, **HUDS[name]}, 1000)
    im.save(os.path.join(OUT, f"{kind}_{name}.png")); return f"{kind}_{name}", im.size


def shots():
    """Cockpit views for tools/cockpit/render_photo.py."""
    scr = {k: os.path.join(OUT, f"{k.lower()}_all.png").replace("\\", "/") for k in ("MFI", "UFCP", "RCD")}
    v = {"overview": ([[0.02, .20, 0], [.74, -.24, 0], 66], [1800, 1100]),
         "left": ([[.10, .22, .10], [.30, -.42, -.36], 62], [1400, 1100]), "right": ([[.10, .22, -.10], [.30, -.42, .36], 62], [1400, 1100])}
    json.dump({k: {"look": l, "size": s, "samples": 48, "screens": scr} for k, (l, s) in v.items()}, open(os.path.join(paths.ROOT, "tools", "manual", "cockpit_shots.json"), "w"), indent=1)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True); shots()
    jobs = [("page", p) for p in PAGES] + [("hud", h) for h in HUDS] + [("mfi", "all"), ("ufcp", "all"), ("rcd", "all")]
    with ProcessPoolExecutor(6) as ex:
        for r in ex.map(one, jobs): print(*r)
