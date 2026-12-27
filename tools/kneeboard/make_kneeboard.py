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
        ("BY KEY", [("RShift+L / RShift+G", "battery / generators"), ("RShift+F / RCtrl+F", "fuel pumps / engine masters"),
                    ("RShift+A", "APU"), ("RCtrl+Home / RAlt+Home", "start right / left engine")]),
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
                    ("RAlt / RShift+PgUp/PgDn", "left / right throttle"), ("RCtrl+; . , /", "trim"),
                    ("LCtrl+T", "trim reset")]),
        ("AIRCRAFT", [("G", "gear"), ("F", "landing flaps"), ("B / LShift+B / LCtrl+B", "airbrake toggle / on / off"),
                      ("W", "wheel brakes"), ("LCtrl+C", "canopy"), ("LCtrl+R / LAlt+R", "refuelling probe / fuel dump"), ("RCtrl+L / LCtrl+L", "navigation / anti-collision lights"),
                      ("RAlt+L / L", "taxi, landing light / panel light"), ("LCtrl+E (hold 1 s)", "eject"),
                      ("RCtrl+H / RShift+H", "radio channel up / down (or KAN knob)")]),
        ("COMBAT AND DISPLAYS", [("Space / LAlt+Space", "gun (Space in GUN mode)"), ("E", "ECM on / off"),
                                 ("LShift+W", "jettison the selected store"), ("LAlt+T", "stopwatch start / stop / reset"),
                                 ("RCtrl+Enter / M", "controls indicator / mirrors"), ("LAlt+H", "helmet display on / off"),
                                 ("LAlt+1..8 / RAlt+1..8", "left / right display page (or its edge keys)"),
                                 ("LCtrl+` / LShift+`", "steerpoint next / previous (or TChK knob)"),
                                 ("Q / LShift+Q", "countermeasures program / mode")]),
    ]),
    ("HUD and warnings", [
        ("HUD", [("Left box", "indicated airspeed, km/h"), ("Right box", "altitude, m"), ("Top", "heading"),
                 ("Left column", "Mach, G, AoA"), ("Right", "vertical speed, m/s"), ("Centre", "waterline, horizon bars"),
                 ("GEAR", "gear down"), ("Ladder", "5 deg pitch rungs, dashed = nose down"),
                 ("Circle with wings", "flight-path marker (X = held at the edge)"),
                 ("Lower right", "weapon, count, ARM / SAFE"), ("Large circle", "R-73 seeker (small circle = lock)"),
                 ("Ring with dot", "gun pipper"), ("Tick under heading", "steer to the steerpoint"),
                 ("Top tape", "heading, numbers in tens of degrees"), ("AP ATT / ALT / LVL", "autopilot mode")]),
        ("HUD WARNINGS", [("ANGLE", "AoA limit reached"), ("LIMIT", "g / AoA limiter active"),
                          ("DIRECT", "FCS in direct mode"), ("LOCK", "radar tracking us"),
                          ("LAUNCH", "radar missile launch (blinks)")]),
        ("EW PAGE (MFI)", ["Threat ring with radar emitters, lock and launch marks",
                           "Chaff / flare counts, countermeasure program MAN / AUTO"]),
    ]),
    ("Flight aids and landing", [
        ("AUTOPILOT", [("A", "attitude hold on / off"), ("H", "altitude hold on / off"),
                       ("Backspace", "level flight, then altitude hold"), ("LAlt+0", "autopilot off"),
                       ("Stick input", "disengages (tone, AP OFF caution)")]),
        ("LANDING", [("AoA bracket", "on speed (13 deg AoA): marker centred"),
                     ("ILS bars", "gear down: fly towards the bars"),
                     ("R + number", "radar altitude, m (below 1500 m)"),
                     ("P", "drag chute; again = jettison"),
                     ("Chute limit", "torn off above 330 km/h")]),
        ("CAUTIONS", [("Master caution", "acknowledge, silence the tone"),
                      ("CAUT page (MFI)", "amber = caution, red = warning"),
                      ("BINGO", "fuel below bingo (OSTAT knob)"),
                      ("ENGINE FIRE", "pull the fire handle (left console, aft)"),
                      ("SAFE GND", "weapons are safe while on the ground")]),
    ]),
    ("N036 radar", [
        ("RADAR KEYS", [("I", "off / standby / on"), ("LShift+I", "mode: search / TWS / ground"),
                        ("LCtrl+I", "arrays: nose 60 / +cheek 120 deg"), ("LShift+O", "L-band IFF on / off"),
                        ("O", "IFF interrogate (8 s)"), ("; , . /", "cursor up / left / down / right"),
                        ("= / -", "range 10 ... 320 km"), ("Enter", "lock under cursor / unlock"),
                        ("J", "lock next target")]),
        ("SYMBOLS", [("Red triangle", "hostile (no IFF reply)"), ("Green arc", "friendly"),
                     ("Amber square", "unknown (IFF off)"), ("Circle", "locked target"),
                     ("HUD square", "locked target (X = off the HUD)"),
                     ("HUD scale", "range, Rmax / no-escape / Rmin"), ("PR / SHOOT", "in range: fire")]),
        ("SHOOTING", ["Lock (Enter), wait for PR, fire: the bays open, the R-77 drops, then lights",
                      "Hold the lock until the missile goes active (about 15 km from the target)"]),
    ]),
    ("Bombs", [
        ("DROPPING FAB-500 / FAB-250", ["1  Weapon mode AG (7), master arm ON (LShift+A)",
                                        "2  Station step (D) picks the next bomb; the HUD shows type and count",
                                        "3  Roll in from about 3500 m, dive 45 deg, about 900 km/h",
                                        "4  Below about 1600 m the pipper rises into the HUD",
                                        "5  Pipper on the target, wings level: press Space",
                                        "6  Hold the dive until the bomb is away (1 s), pull out"]),
        ("HUD SYMBOLS", [("Cross in a circle", "where the bomb lands if released now"),
                         ("Two bars above it", "impact point below the HUD: dive steeper"),
                         ("D / T", "ground distance (km) / fall time (s)")]),
        ("NOTES", ["The pipper allows for the 0.9 s the bay doors need to open",
                   "It does not allow for wind: aim upwind of the target",
                   "Release above 1000 m: room to pull out, clear of the fragments",
                   "LShift+W drops only the selected store, LCtrl+W all wing stores"]),
    ]),
]

# Route card (roadmap KB-2): the last page has a printed frame; the rows are written by Lua from the mission route.
# The kneeboard spans x -1..1 and y -1.5..1.5 (SetScale(FOV), as the Community A-4E-C's route page).
ROUTE_COLS = [("WPT", 70), ("COURSE", 200), ("DIST km", 370), ("ALT m", 540), ("km/h", 700), ("TIME", 840)]
ROUTE_Y0, ROUTE_DY, ROUTE_ROWS = 270, 54, 18


def route_image():
    img = page("Route card", [])
    d = ImageDraw.Draw(img)
    for head, x in ROUTE_COLS:
        d.text((x, 190), head, font=font(26, True), fill=HEAD)
    for k in range(ROUTE_ROWS + 1):
        y = ROUTE_Y0 - 34 + k * ROUTE_DY
        d.line((56, y, W - 56, y), fill=RULE, width=1)
    d.text((56, ROUTE_Y0 + ROUTE_ROWS * ROUTE_DY - 10), "Each line: course (true), distance and time of the leg to that "
           "waypoint.", font=font(22), fill=INK)
    return img


ROUTE_LUA = r'''-- Kneeboard page @PAGE@: route card (generated by tools/kneeboard/make_kneeboard.py; roadmap KB-2).
-- The rows come from the mission route when the kneeboard is built.
dofile(LockOn_Options.common_script_path .. "KNEEBOARD/indicator/definitions.lua")
dofile(LockOn_Options.script_path .. "Systems/nav_math.lua")
SetScale(FOV)
add_picture(LockOn_Options.script_path .. "../KneeboardResources/su57_kb_@PAGE@.dds")

local COLS = { @COLS@ }                        -- left edge of each column, page units
local Y0, DY, ROWS = @Y0@, @DY@, @ROWS@
local n_text = 0
local function put(x, y, value)
	n_text = n_text + 1
	local e = CreateElement "ceStringPoly"
	e.name = "su57_route_" .. n_text
	e.material = "SU57_KB_FONT"
	e.value = value
	e.alignment = "LeftCenter"
	e.init_pos = { x, y, 0 }
	e.stringdefs = { 0.0046, 0.0046 * 0.8, 0, 0 }
	e.use_mipfilter = true
	Add(e)
end

local ok, route = pcall(get_mission_route)
for i, r in ipairs(NAV.route_card((ok and type(route) == "table") and route or {})) do
	if i > ROWS then break end
	for c, v in ipairs(r) do put(COLS[c], Y0 - (i - 1) * DY, v) end
end
if n_text == 0 then put(COLS[1], Y0, "NO ROUTE IN THIS MISSION") end
'''


def route_page(n):
    cols = ", ".join(f"{x / (W / 2) - 1:.3f}" for _, x in ROUTE_COLS)
    text = ROUTE_LUA
    for k, v in (("PAGE", n), ("COLS", cols), ("Y0", f"{1.5 - (ROUTE_Y0 - 7) / (H / 3):.4f}"),
                 ("DY", f"{ROUTE_DY / (H / 3):.4f}"), ("ROWS", ROUTE_ROWS)):
        text = text.replace(f"@{k}@", str(v))
    route_image().save(os.path.join(RES, f"su57_kb_{n}.dds"), pixel_format="DXT1")
    with open(os.path.join(PAGES, f"{n}.lua"), "w", encoding="utf-8") as fh:
        fh.write(text)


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
    route_page(len(CONTENT) + 1); print("page", len(CONTENT) + 1, "Route card")


main()
