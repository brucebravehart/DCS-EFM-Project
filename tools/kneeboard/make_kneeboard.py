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
from manual.make_manual import bindings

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
                d.text((430, y), row[1], font=font(27), fill=INK)
                wide = max(76 + d.textlength(row[0], font=font(27, True)) + 12 - 430, 430 + d.textlength(row[1], font=font(27)) - (W - 50))
            else:
                d.text((76, y), row, font=font(27), fill=INK); wide = 76 + d.textlength(row, font=font(27)) - (W - 50)
            assert wide <= 0, f"{title}: too long: {row}"
            y += 38
        y += 22
    assert y < H - 80, f"{title}: too many lines ({y})"
    d.text((56, H - 70), "Su-57 community mod. Figures are estimates from public data, not an official manual.",
           font=font(20), fill=RULE)
    return img


KEYS = {n: k for rows in bindings().values() for k, n in rows}
SHOW = {"Back": "Backspace"}
def K(*names): return " / ".join(SHOW.get(KEYS[n], KEYS[n]) for n in names)      # KeyError: no such command, or it has no default key


CONTENT = [
    ("Cold start and shutdown", [
        ("QUICK WAY", [(K("Autostart (both engines)"), "both engines, everything set"), (K("Engines Stop"), "both engines off")]),
        ("COLD START BY HAND", [
            "1  Battery (АКК) ON. Generators (ГЕН Л, ГЕН П) ON",
            "2  Fuel pumps (НАСОС Л, П) and engine masters (ДВ Л, П) ON",
            "3  APU (ВСУ) ON, wait about 12 s",
            "4  Throttles at idle. Start right (ЗАП П), wait for 66 % rpm",
            "5  Start left (ЗАП Л), wait for 66 % rpm",
            "6  APU OFF"]),
        ("THE SAME BY KEY", [(K("Battery On/Off"), "battery"), (K("Fuel Pumps On/Off (both)"), "fuel pumps"), (K("Engine Masters On/Off (both)"), "engine masters"),
                    (K("APU On/Off"), "APU"), (K("Engine Start Button R"), "start right engine"), (K("Engine Start Button L"), "start left engine")]),
        ("BEFORE TAXI", ["Stand still for 90 s: navigation page shows INS READY",
                         f"Canopy closed ({K('Canopy Open/Close')}), parking brake off ({K('Parking Brake On/Off')})",
                         f"Trim reset ({K('Trim Reset')}), flight control mode NORM", "Steer with the rudder. Brakes (W) + rudder turn tighter"]),
        ("SHUTDOWN", ["Throttles idle, engines stop, generators OFF, battery OFF"]),
    ]),
    ("Take-off, landing and limits", [
        ("TAKE-OFF", ["Hold the brakes, full power. Past 80 % the afterburner lights", "Release the brakes, raise the nose at 270 km/h", "Gear up (G) when climbing. The flaps work by themselves"]),
        ("LANDING", [("Approach", "280 km/h, 13 deg angle of attack"), ("AoA bracket", "marker centred = right speed"), ("ILS bars", "gear down: fly towards the bars"),
                     ("Touchdown", "260 km/h"), (K("Drag Chute - Release / Jettison"), "drag chute below 330 km/h; again = drop it")]),
        ("LIMITS", [("NORM", "+9 / -3 g, angle of attack 26 deg"), ("NORM, gear down", "angle of attack 20 deg"), ("OVERRIDE", "angle of attack 70 deg"),
                    ("DIRECT", "damping only, nothing protects you"), (K("FCS Mode Cycle"), "changes the mode"), ("Sea level", "Mach 1.25 (1400 km/h)"), ("11 km", "Mach 2.13")]),
        ("MASSES", [("Empty", "18 500 kg"), ("Internal fuel", "10 300 kg"), ("Max take-off", "35 000 kg")]),
    ]),
    ("Keys: flying", [
        ("FLIGHT", [("Arrows, Z / X", "pitch, roll, rudder"), ("Num+ / Num-", "throttle"), (K("Landing Gear Up/Down"), "gear"), (K("Airbrake"), "airbrake"), (K("Wheel Brakes"), "wheel brakes"),
                    ("RCtrl + ; . , /", "trim"), (K("Trim Reset"), "trim reset"), (K("Canopy Open/Close"), "canopy"), (K("Eject (hold)"), "eject: hold for 1 s")]),
        ("AUTOPILOT", [(K("Autopilot - Altitude Hold On/Off"), "hold altitude"), (K("Autopilot - Attitude Hold On/Off"), "hold attitude"),
                       (K("Autopilot - Return to Level Flight"), "return to level"), (K("Autopilot - Follow Route On/Off"), "fly the route"),
                       (K("Autopilot - ILS Approach On/Off"), "ILS approach to 60 m, gear down"), (K("Auto-Throttle On/Off (present speed)"), "auto-throttle"),
                       (K("Autopilot - Disengage"), "everything off (or move the stick)")]),
        ("NAVIGATION", [(K("Steerpoint Next", "Steerpoint Previous"), "steerpoint next / previous"), (K("Radio Beacon Next (farther)"), "next radio beacon"),
                        (K("Satellite Navigation On/Off"), "satellite navigation on / off"), (K("Stopwatch Start / Stop / Reset"), "stopwatch")]),
        ("LIGHTS AND FUEL", [(K("Navigation Lights On/Off", "Anti-Collision Lights On/Off"), "navigation / anti-collision"), (K("Gear Light: Off / Taxi / Landing"), "taxi, landing light"),
                             (K("Panel Lighting: Off / Dim / Bright"), "panel lighting"), (K("Refuelling Probe In/Out"), "refuelling probe"), (K("Fuel Dump On/Off"), "fuel dump")]),
    ]),
    ("Keys: weapons and defence", [
        ("WEAPONS", [(K("Master Arm ON", "Master Arm SAFE"), "master arm on / safe"), (K("Weapon Mode AA", "Weapon Mode AG", "Weapon Mode GUN"), "air-air / air-ground / gun"),
                     (K("Weapon Station Step"), "next weapon"), (K("Weapon Release"), "fire"), (K("Gun Trigger"), "gun in any mode"),
                     (K("Weapon Bays Open/Close (all)"), "open the bays by hand"), (K("Selective Jettison (selected store)"), "drop the selected store")]),
        ("DEFENCE", [(K("Countermeasures Program Dispense"), "countermeasures program"), (K("Countermeasures Mode: Off / Manual / Auto"), "OFF / MAN / AUTO"), (K("Dispense Chaff", "Dispense Flare"), "chaff / flare"),
                     (K("ECM On/Off", "ECM Automatic Mode On/Off"), "jammer on / automatic")]),
        ("BOMB TARGET", [(K("Mark Target under the HUD Cross"), "mark what the small HUD cross points at"), (K("Mark Steerpoint as Target"), "mark the steerpoint"), (K("Clear Target Mark"), "clear the mark")]),
        ("S-70 WINGMAN (IN ITS MISSION)", [("\\ then F10", "radio menu: join, scout ahead, hold, return"), ("Map label S70", "sends it to that point"), ("Report contacts", "list, and marks on the F10 map")]),
    ]),
    ("Keys: sensors and displays", [
        ("RADAR", [(K("Radar Off / Standby / On"), "off / standby / on"), (K("Radar Mode: Search / TWS / Ground"), "search / track-while-scan / ground"), ("; . , /", "cursor up / down / left / right"),
                   (K("Radar Range Increase", "Radar Range Decrease"), "range"), (K("Radar Lock / Unlock (target under cursor)"), "lock under cursor / unlock"), (K("Radar Lock Next Target"), "lock next target"),
                   (K("Radar Arrays: Nose / Nose + Cheek"), "nose / nose and side arrays"), (K("Radar L-band Search On/Off"), "L-band search"), (K("IFF Interrogator On/Off"), "friend or foe query")]),
        ("OTHER SENSORS", [(K("IRST On/Off"), "infrared search"), (K("Data Link: Send + Receive / Receive / Off"), "data link: both / receive / off"), (K("Helmet Display On/Off"), "helmet display")]),
        ("DISPLAYS", [("LAlt / RAlt + 1..8", "page on left / right display"), (K("MFI Map Range Step"), "map range"), (K("HUD Declutter"), "HUD declutter")]),
    ]),
    ("HUD", [
        ("ALWAYS", [("Left box", "airspeed, km/h"), ("Right box", "altitude, m"), ("Top scale", "heading; the tick shows the steerpoint"), ("Left column", "Mach, g, angle of attack"),
                    ("Right column", "climb rate, m/s"), ("Circle with wings", "where the jet is going"), ("Pitch lines", "every 5 deg; dashed = below horizon")]),
        ("FIGHTING", [("Square", "locked target"), ("Scale on the right", "range, longest and shortest shot"), ("ПР / SHOOT", "in range: fire"), ("Large circle", "heat seeker; small circle = it sees it"),
                      ("Ring with dot", "gun sight"), ("Cross in a circle", "where a bomb would hit now"), ("Two bars above it", "that point is below the HUD"), ("TR", "seconds to automatic release"),
                      ("Lower right", "weapon, number left, ARM or SAFE")]),
        ("WARNINGS", [("ANGLE", "angle of attack limit"), ("LIMIT", "g or angle limiter working"), ("DIRECT", "flight controls without limits"), ("LOCK", "a radar tracks you"),
                      ("LAUNCH", "radar missile on its way"), ("MISSILE + clock", "missile seen, direction"), ("SAFE GND", "weapons locked on the ground")]),
    ]),
    ("Displays", [
        ("PAGES (LAlt = LEFT, RAlt = RIGHT)", [("1  ENG", "engines and fuel tanks"), ("2  FLT", "horizon, dials, nozzles"), ("3  STRS", "weapons, gun, bays"), ("4  EW", "threats, countermeasures"),
                                     ("5  NAV", "compass, steerpoint, beacon"), ("6  CAUT", "warnings and cautions"), ("7  TAC", "map with all sensors"), ("8  RDR", "radar")]),
        ("CONTACT SYMBOLS", [("Red triangle", "hostile"), ("Green arc", "friendly"), ("Amber square", "unknown"), ("Circle", "locked"), ("Outline only", "from the data link"),
                             ("Dashed line", "infrared: direction, no range"), ("Amber ring, L", "L-band: rough position")]),
        ("GOOD TO KNOW", ["The right display changes page with the phase of flight",
                          "Its top right corner suggests the next action", "Both can be switched off: Options > Special > Su-57",
                          "N/A on a sensor: it was not made for this DCS version"]),
        ("BRIGHTNESS", [(K("Display Brightness Up", "Display Brightness Down"), "displays"), (K("Display Brightness: Day / Night"), "displays: day / night"), (K("HUD Brightness: Low / Medium / Max"), "HUD")]),
    ]),
    ("Air-to-air missiles", [
        ("RADAR-GUIDED: R-77, R-77M, R-37M", [f"1  Radar ON ({K('Radar Off / Standby / On')}), cursor on the target, lock ({K('Radar Lock / Unlock (target under cursor)')})",
                                 f"2  Master arm ON ({K('Master Arm ON')}), air-air ({K('Weapon Mode AA')}), missile ({K('Weapon Station Step')})", f"3  ПР on the HUD: fire ({K('Weapon Release')})",
                                 "4  Hold the lock until the missile is within 15 km of the target"]),
        ("HEAT-SEEKING: R-73, R-74M2", ["No radar needed. Put the target in the large circle,", "wait for the steady tone, fire"]),
        ("LONGEST RANGE, HEAD-ON AT 10 km", [("R-73", "about 28 km"), ("R-74M2", "about 40 km"), ("R-77", "about 65 km"), ("R-77M", "about 155 km"), ("R-37M", "about 285 km")]),
        ("NOTES", ["A target that turns away halves the range, or worse", "Missiles under the wings show on enemy radar", "Longest shots miss often: fire inside two thirds"]),
    ]),
    ("Ground attack", [
        ("BOMBS: FAB-250, FAB-500, RBK-500", [f"1  Air-ground mode ({K('Weapon Mode AG')}), master arm ON ({K('Master Arm ON')})", "2  From 3500 m dive at 45 deg and 900 km/h",
                                        "3  Pipper on the target, wings level, press Space", "4  Hold the dive until the bomb is gone, pull out above 1000 m"]),
        ("AUTOMATIC RELEASE", [f"1  Small HUD cross on the target: {K('Mark Target under the HUD Cross')}. Or the steerpoint: {K('Mark Steerpoint as Target')}",
                               "2  Hold Space, steer the line to the middle", "3  TR counts down, the bomb drops by itself", f"4  {K('Clear Target Mark')} clears the mark"]),
        ("MISSILES", [("Kh-58UShK, Kh-31P", "against radars: turn towards it, fire"), ("Kh-31A, Kh-35", "against ships: radar in ground mode,"), ("", "lock the ship, fire")]),
        ("NOTES", ["The pipper does not allow for wind: aim upwind", "Loadouts named AI pilots only cannot be aimed by you"]),
    ]),
    ("Defence and emergencies", [
        ("MISSILE", ["1  Turn so that it comes from the side", f"2  Countermeasures ({K('Countermeasures Program Dispense')}). In AUTO they leave by themselves", f"3  Jammer against radar missiles ({K('ECM On/Off')})",
                     "4  Dive. Thick air stops a missile sooner"]),
        ("YOU CARRY", [("Chaff / flares", "21 / 21"), ("Gun", "150 rounds, six seconds")]),
        ("EMERGENCIES", [("Engine fire", "throttle idle, pull that fire handle"), ("Engine failed", "start button, with the APU running"), ("Hydraulics 1", "gear only by emergency handle"),
                         (K("Emergency Gear Extension PULL"), "emergency gear extension"), ("Hydraulics 2", "slower controls"), ("Oxygen", "10 minutes: descend"),
                         ("Computer", "DIRECT: fly gently"), ("Generator", "check the switches, land soon")]),
        ("CAUTIONS", [(K("Master Caution Reset"), "acknowledge, stop the tone"), ("CAUT page", "red = warning, amber = caution")]),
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
