"""Kneeboard pages for the Su-57 (DCS kneeboard, RShift+K; [ / ] flip pages).
Writes SU57/Cockpit/KneeboardResources/su57_kb_<n>.dds and SU57/Cockpit/Scripts/KNEEBOARD/pages/<n>.lua, the same
layout as the Community A-4E-C (pages are Lua files that add_picture() one image each).
Numbers come from the mod itself: SU57.lua, docs/DESIGN_REPORT.md, Input/Su-57/common_bindings.lua,
Systems/engine_apu.lua. Usage: python tools/kneeboard/make_kneeboard.py
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import paths

W, H = 1024, 1536
RES = os.path.join(paths.MOD, "Cockpit", "KneeboardResources")
PAGES = os.path.join(paths.MOD, "Cockpit", "Scripts", "KNEEBOARD", "pages")
PAPER, INK, HEAD, RULE = (238, 234, 222), (24, 26, 30), (120, 28, 30), (150, 146, 136)


def font(sz, bold=False):
    for f in (("arialbd.ttf" if bold else "arial.ttf"), "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(f, sz)
        except OSError:
            pass
    return ImageFont.load_default()


def page(title, blocks):
    img = Image.new("RGB", (W, H), PAPER); d = ImageDraw.Draw(img)
    d.rectangle((24, 24, W - 24, H - 24), outline=RULE, width=3)
    d.text((56, 50), "Su-57", font=font(30, True), fill=HEAD)
    d.text((56, 92), title, font=font(46, True), fill=INK)
    d.line((56, 156, W - 56, 156), fill=HEAD, width=4)
    y = 182
    for head, rows in blocks:
        d.text((56, y), head, font=font(32, True), fill=HEAD); y += 48
        for row in rows:
            if isinstance(row, tuple):
                d.text((76, y), row[0], font=font(27, True), fill=INK)
                d.text((470, y), row[1], font=font(27), fill=INK)
            else:
                d.text((76, y), row, font=font(27), fill=INK)
            y += 38
        y += 22
    d.text((56, H - 70), "Su-57 EFM mod. Figures are estimates from public data, not an official manual.",
           font=font(20), fill=RULE)
    return img


CONTENT = [
    ("Cold start and shutdown", [
        ("COLD START", [
            "1  Battery (АКК) ON, generators (ГЕН Л / ГЕН П) ON",
            "2  APU (ВСУ) ON, wait about 12 s until APU RPM > 95 %",
            "3  Fuel pumps L / R ON, engine masters L / R ON",
            "4  Engine start button: core lights at 22 % N2",
            "5  Idle settles at 66 % N2; repeat for the other engine",
            "6  APU OFF, displays and HUD ON, check FCS NORM",
        ]),
        ("AUTOSTART / STOP", [("RShift+Home", "both engines, full sequence"), ("RShift+End", "both engines stop")]),
        ("BEFORE TAXI", ["Canopy closed (LCtrl+C), flaps as required (F)", "Trim reset (LCtrl+T)",
                         "Nose-wheel steering: rudder, 45 deg slow / 8 deg above 25 m/s",
                         "Differential braking: brakes (W) + rudder"]),
        ("SHUTDOWN", ["Throttles idle, engines stop (RShift+End)", "Lights OFF, generators OFF, battery OFF"]),
    ]),
    ("Limits and speeds", [
        ("FLIGHT CONTROL SYSTEM", [("NORM", "+9 / -3 g, AoA 26 deg clean"), ("", "AoA 20 deg gear down"),
                                   ("OVERRIDE", "AoA up to 70 deg, TVC active"), ("DIRECT", "damping only, no limits"),
                                   ("FCS mode", "LAlt+M cycles")]),
        ("SPEEDS", [("Max, sea level", "M 1.25 (1400 km/h)"), ("Max, 11 km", "M 2.13"), ("Mach limit", "M 2.25"),
                    ("Landing flaps", "auto below 432 km/h"), ("Rotate", "about 270 km/h"), ("Approach", "about 280 km/h"),
                    ("Touchdown", "about 260 km/h")]),
        ("MASSES", [("Empty", "18 500 kg"), ("Internal fuel", "10 300 kg"), ("Max take-off", "35 000 kg")]),
        ("ENGINES (AL-41F1)", [("Idle", "66 % N2"), ("Afterburner", "throttle past 80 %, lights after 0.7 s"),
                               ("Thrust vectoring", "3-D, +-15 deg")]),
    ]),
    ("Key bindings (default keyboard)", [
        ("FLIGHT", [("Arrows", "pitch / roll"), ("Z / X", "rudder"), ("Num+ / Num-", "throttle"),
                    ("RShift/RCtrl+PgUp/PgDn", "left / right throttle"), ("RCtrl+; . , /", "trim"),
                    ("LCtrl+T", "trim reset")]),
        ("AIRCRAFT", [("G", "gear"), ("F", "landing flaps"), ("B / LShift+B / LCtrl+B", "airbrake toggle / on / off"),
                      ("W", "wheel brakes"), ("LCtrl+C", "canopy"), ("RShift+L", "navigation lights"),
                      ("LAlt+L", "landing / taxi light"),
                      ("RCtrl+H / RShift+H", "radio channel up / down (or KAN knob)")]),
        ("COMBAT AND DISPLAYS", [("LAlt+Space", "gun"), ("RCtrl+Enter", "controls indicator"),
                                 ("MFI page key", "ENG, FLT, STRS, EW, NAV"),
                                 ("TChK knob", "steerpoint (up-front panel, left)")]),
    ]),
    ("HUD and warnings", [
        ("HUD", [("Left box", "indicated airspeed, km/h"), ("Right box", "altitude, m"), ("Top", "heading"),
                 ("Left column", "Mach, G, AoA"), ("Right", "vertical speed, m/s"), ("Centre", "waterline, horizon bars"),
                 ("GEAR", "gear down"), ("Ladder", "5 deg pitch rungs, dashed = nose down"),
                 ("Circle with wings", "flight-path marker (X = held at the edge)"),
                 ("Lower right", "weapon, count, ARM / SAFE"), ("Large circle", "R-73 seeker (small circle = lock)"),
                 ("Ring with dot", "gun pipper"), ("Tick under heading", "steer to the steerpoint")]),
        ("HUD WARNINGS", [("ANGLE", "AoA limit reached"), ("LIMIT", "g / AoA limiter active"),
                          ("DIRECT", "FCS in direct mode"), ("LOCK", "radar tracking us"),
                          ("LAUNCH", "radar missile launch (blinks)")]),
        ("EW PAGE (MFI)", ["Threat ring with radar emitters, lock and launch marks",
                           "Chaff / flare counts, countermeasure program MAN / AUTO"]),
    ]),
]


def main():
    os.makedirs(RES, exist_ok=True); os.makedirs(PAGES, exist_ok=True)
    for i, (title, blocks) in enumerate(CONTENT, 1):
        name = f"su57_kb_{i}"
        page(title, blocks).save(os.path.join(RES, name + ".dds"), pixel_format="DXT1")
        with open(os.path.join(PAGES, f"{i}.lua"), "w", encoding="utf-8") as fh:
            fh.write(f"-- Kneeboard page {i}: {title} (generated by tools/kneeboard/make_kneeboard.py)\n"
                     'dofile(LockOn_Options.common_script_path .. "KNEEBOARD/indicator/definitions.lua")\n'
                     "SetScale(FOV)\n"
                     f'add_picture(LockOn_Options.script_path .. "../KneeboardResources/{name}.dds")\n')
        print("page", i, title)


main()
