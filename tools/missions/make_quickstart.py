"""Builds the Su-57 Instant Action (QuickStart) missions into SU57/Missions/QuickStart/*.miz.

Every mission is written from scratch here (no template .miz): Caucasus map, Russian player at Krymsk
(airdrome 15). Map facts used below (airdrome ids, Krymsk parking spot 51 and runway 04 line) come from
DCS's own terrain data (Mods/terrains/Caucasus/Beacons.lua) and the ME's parking numbering.

usage: python tools/missions/make_quickstart.py            (needs no extra packages)
"""
import math, os, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # tools/
from common import paths

ROOT = paths.ROOT
OUT = paths.QUICKSTART

# ---------------------------------------------------------------- Lua serializer
def lua(v, ind=""):
    if isinstance(v, bool): return "true" if v else "false"
    if isinstance(v, (int, float)): return repr(float(v)) if isinstance(v, float) else str(v)
    if isinstance(v, str): return '"' + v.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\\n") + '"'
    if isinstance(v, list): v = {i + 1: x for i, x in enumerate(v)}
    if isinstance(v, dict):
        if not v: return "{}"
        keys = sorted(v, key=lambda k: (isinstance(k, str), k))
        body = "".join(f'{ind}\t[{k if isinstance(k, int) else lua(k)}] = {lua(v[k], ind + chr(9))},\n' for k in keys)
        return "\n" + ind + "{\n" + body + ind + "}"
    raise TypeError(type(v))

# ---------------------------------------------------------------- map facts (Caucasus)
KRYMSK = 15
KRYMSK_ELEV = 20.0
RWY04_HDG = math.radians(39.52)                       # Beacons.lua: airfield15 localizer direction
RWY04_MID = (-6606.7, 294363.2)                       # midpoint of the two Krymsk localizers
RWY04_THR = (RWY04_MID[0] - 1300 * math.cos(RWY04_HDG), RWY04_MID[1] - 1300 * math.sin(RWY04_HDG))
PARK = dict(parking=2, parking_id="51", x=-6170.17, y=295289.59, heading=-2.4047)   # fighter stand

COUNTRIES_BLUE = [21, 23, 11, 25, 8, 80, 28, 26, 13, 30, 5, 16, 6, 31, 32, 15, 20, 12, 40, 41, 44, 9, 46, 10, 3, 4, 1, 2]
COUNTRIES_RED = [18, 24, 27, 81, 0, 43, 19, 47]
COUNTRIES_NEUTRAL = [91, 70, 83, 65, 86, 64, 63, 76, 84, 90, 29, 62, 78, 87, 61, 33, 60, 17, 34, 35, 69, 36, 59, 37,
                     71, 79, 58, 57, 56, 55, 92, 88, 38, 73, 39, 89, 54, 77, 72, 42, 85, 75, 45, 53, 22, 52, 66, 51,
                     74, 82, 7, 68, 50, 49, 48, 67]
RUSSIA, USA = 0, 2

# stock DCS weapons (same stand-ins as SU57/SU57.lua)
R77 = "{B4C01D60-A8A3-4237-BD72-CA7655BC0FE9}"
R73 = "{FBC29BFE-3D24-4C64-B81D-941239D12249}"
AIM120C = "{40EF17B7-F508-45de-8566-6FFECC0C1AB8}"
AIM9M = "{6CEB49FC-DED8-4DED-B053-E1F033FF72D3}"

LOAD_BAYS = {4: R73, 9: R73, 5: R77, 6: R77, 7: R77, 8: R77}     # internal: 4x R-77 + 2x R-73
LOAD_WVR = {4: R73, 9: R73}
LOAD_CLEAN = {}

# ---------------------------------------------------------------- builders
class Mission:
    def __init__(self, title, brief, task, start_time=9 * 3600, month=6):
        self.title, self.brief, self.task = title, brief, task
        self.start_time, self.month = start_time, month
        self.blue, self.red = [], []
        self.blue_veh, self.red_veh = [], []
        self.gid = self.uid = 0

    def _ids(self):
        self.gid += 1
        return self.gid

    def unit(self, typ, name, x, y, alt, hdg, speed, skill, payload, fuel, livery=None, extra=None):
        self.uid += 1
        u = {"type": typ, "name": name, "unitId": self.uid, "x": x, "y": y, "alt": alt, "alt_type": "BARO",
             "heading": hdg, "psi": -hdg, "speed": speed, "skill": skill, "onboard_num": "%03d" % (50 + self.uid),
             "payload": {"pylons": {k: {"CLSID": c} for k, c in payload.items()}, "fuel": fuel,
                         "flare": 96, "chaff": 96, "gun": 100}}
        if livery: u["livery_id"] = livery
        u.update(extra or {})
        return u

    @staticmethod
    def point(x, y, alt, speed, typ="Turning Point", action="Turning Point", airdrome=None, tasks=None):
        p = {"x": x, "y": y, "alt": alt, "alt_type": "BARO", "speed": speed, "type": typ, "action": action,
             "ETA": 0, "ETA_locked": False, "speed_locked": True, "formation_template": "",
             "task": {"id": "ComboTask", "params": {"tasks": tasks or {}}}}
        if airdrome is not None: p["airdromeId"] = airdrome
        return p

    def group(self, side, name, task, units, points, freq=124):
        g = {"groupId": self._ids(), "name": name, "task": task, "x": units[0]["x"], "y": units[0]["y"],
             "units": units, "route": {"points": points}, "communication": True, "frequency": freq,
             "modulation": 0, "start_time": 0, "uncontrolled": False, "uncontrollable": False, "hidden": False,
             "tasks": {}, "radioSet": False}
        g["route"]["points"][0]["ETA_locked"] = True
        (self.red if side == "red" else self.blue).append(g)

    def player(self, start, payload=LOAD_BAYS, fuel=7000, x=None, y=None, alt=None, hdg=0.0, speed_kmh=0.0,
               route=None, props=None, radio=None, skill="Player"):
        """start: 'cold' | 'hot' | 'runway' | 'air'."""
        if start in ("cold", "hot"):
            x, y, hdg, alt, v = PARK["x"], PARK["y"], PARK["heading"], KRYMSK_ELEV, 0.0
            extra = {"parking": PARK["parking"], "parking_id": PARK["parking_id"]}
            typ, act = ("TakeOffParking", "From Parking Area") if start == "cold" else \
                       ("TakeOffParkingHot", "From Parking Area Hot")
            p0 = self.point(x, y, alt, 0.0, typ, act, airdrome=KRYMSK)
        elif start == "runway":
            x, y, hdg, alt, v = RWY04_THR[0], RWY04_THR[1], RWY04_HDG, KRYMSK_ELEV, 0.0
            extra = {}
            p0 = self.point(x, y, alt, 0.0, "TakeOff", "From Runway", airdrome=KRYMSK)
        else:
            v, extra = speed_kmh / 3.6, {}
            p0 = self.point(x, y, alt, v)
        if props: extra = dict(extra, AddPropAircraft=props)                       # SU57.lua AddPropAircraft ids
        if radio: extra = dict(extra, Radio={1: {"channels": radio, "modulations": {k: 0 for k in radio}}})
        u = self.unit("Su-57", "Su-57 Player" if skill == "Player" else "Su-57 AI", x, y, alt, hdg, v, skill,
                      payload, fuel, "default", dict(extra, callsign=101))
        pts = [p0] + (route or [self.point(x + 40000 * math.cos(hdg), y + 40000 * math.sin(hdg),
                                           max(alt or 0, 3000), 250.0)])
        self.group("red", "Su-57", self.task, [u], pts)

    def bandits(self, name, n, x, y, alt, hdg, speed_kmh, payload, skill="High"):
        v = speed_kmh / 3.6
        units = []
        for i in range(n):
            # line abreast, 1.5 km apart, to the right of the leader
            dx, dy = -1500 * i * math.sin(hdg), 1500 * i * math.cos(hdg)
            units.append(self.unit("F-15C", f"{name}-{i + 1}", x + dx, y + dy, alt, hdg, v, skill, payload, 6103,
                                   extra={"callsign": {1: 1, 2: 1, 3: i + 1, "name": "Enfield1%d" % (i + 1)}}))
        engage = {1: {"enabled": True, "auto": True, "key": "CAP", "id": "EngageTargets", "number": 1,
                      "params": {"targetTypes": {1: "Air"}, "priority": 0}}}
        p0 = self.point(x, y, alt, v, tasks=engage)
        p1 = self.point(x + 60000 * math.cos(hdg), y + 60000 * math.sin(hdg), alt, v)
        self.group("blue", name, "CAP", units, [p0, p1], freq=251)

    def air(self, side, name, typ, task, x, y, alt, hdg, speed_kmh, payload=None, fuel=5000, skill="High",
            tasks=None, leg_m=80000):
        """One AI aircraft flying a straight leg (tanker, drone, ...)."""
        v = speed_kmh / 3.6
        u = self.unit(typ, name, x, y, alt, hdg, v, skill, payload or {}, fuel,
                      extra={"callsign": {1: 1, 2: 1, 3: 1, "name": name}})
        p0 = self.point(x, y, alt, v, tasks=tasks)
        p1 = self.point(x + leg_m * math.cos(hdg), y + leg_m * math.sin(hdg), alt, v)
        self.group(side, name, task, [u], [p0, p1], freq=251)

    def ground(self, side, name, units, x, y, hdg=0.0):
        """Static-ish ground group: units = [(type, dx, dy)], all 'Excellent', weapons free."""
        us = []
        for typ, dx, dy in units:
            self.uid += 1
            us.append({"type": typ, "name": f"{name}-{len(us) + 1}", "unitId": self.uid, "x": x + dx, "y": y + dy,
                       "heading": hdg, "skill": "Excellent", "playerCanDrive": False, "transportable": {"randomTransportable": False}})
        g = {"groupId": self._ids(), "name": name, "task": "Ground Nothing", "x": x, "y": y, "units": us,
             "visible": False, "hidden": False, "start_time": 0, "tasks": {}, "uncontrollable": False,
             "route": {"points": [{"x": x, "y": y, "alt": 0, "alt_type": "BARO", "type": "Turning Point",
                                   "action": "Off Road", "speed": 0, "ETA": 0, "ETA_locked": True,
                                   "speed_locked": True, "formation_template": "",
                                   "task": {"id": "ComboTask", "params": {"tasks": {}}}}]}}
        (self.red_veh if side == "red" else self.blue_veh).append(g)

    # ------------------------------------------------------------ files
    def files(self, centre):
        dict_ = {"DictKey_descriptionText_1": self.brief, "DictKey_descriptionRedTask_2": self.brief,
                 "DictKey_descriptionBlueTask_3": "", "DictKey_descriptionNeutralsTask_4": "",
                 "DictKey_sortie_5": self.title}
        def side(name, cid, cname, groups, bull, veh=()):
            c = {"id": cid, "name": cname}
            if groups: c["plane"] = {"group": groups}
            if veh: c["vehicle"] = {"group": list(veh)}
            return {"name": name, "bullseye": {"x": bull[0], "y": bull[1]}, "nav_points": {}, "country": [c]}
        nobody = {"neutrals": 0, "blue": 0, "red": 0}
        m = {
            "theatre": "Caucasus", "version": 23, "currentKey": 10, "maxDictId": 5,
            "date": {"Year": 2024, "Month": self.month, "Day": 15}, "start_time": self.start_time,
            "sortie": "DictKey_sortie_5", "descriptionText": "DictKey_descriptionText_1",
            "descriptionRedTask": "DictKey_descriptionRedTask_2", "descriptionBlueTask": "DictKey_descriptionBlueTask_3",
            "descriptionNeutralsTask": "DictKey_descriptionNeutralsTask_4",
            "coalitions": {"blue": COUNTRIES_BLUE, "red": COUNTRIES_RED, "neutrals": COUNTRIES_NEUTRAL},
            "coalition": {"red": side("red", RUSSIA, "Russia", self.red, RWY04_MID, self.red_veh),
                          "blue": side("blue", USA, "USA", self.blue, (-25000, 215000), self.blue_veh),
                          "neutrals": {"name": "neutrals", "bullseye": {"x": 0, "y": 0}, "nav_points": {},
                                       "country": {}}},
            "map": {"centerX": centre[0], "centerY": centre[1], "zoom": 100000},
            "weather": {
                "atmosphere_type": 0, "type_weather": 0, "name": "Summer, clean sky", "modifiedTime": False,
                "qnh": 760, "season": {"temperature": 20}, "cyclones": {}, "groundTurbulence": 0,
                "enable_fog": False, "fog": {"thickness": 0, "visibility": 0},
                "enable_dust": False, "dust_density": 0, "halo": {"preset": "auto"},
                "visibility": {"distance": 80000},
                "clouds": {"thickness": 200, "density": 0, "base": 3000, "iprecptns": 0},
                "wind": {"atGround": {"speed": 2, "dir": 220}, "at2000": {"speed": 6, "dir": 230},
                         "at8000": {"speed": 12, "dir": 240}}},
            "groundControl": {"isPilotControlVehicles": False,
                              "passwords": {k: {} for k in ("artillery_commander", "instructor", "observer",
                                                            "forward_observer")},
                              "roles": {k: dict(nobody) for k in ("artillery_commander", "instructor", "observer",
                                                                  "forward_observer")}},
            "result": {"total": 0, **{k: {"conditions": {}, "actions": {}, "func": {}}
                                      for k in ("offline", "blue", "red")}},
            "trig": {k: {} for k in ("actions", "events", "custom", "func", "flag", "conditions",
                                     "customStartup", "funcStartup")},
            "trigrules": {}, "triggers": {"zones": {}}, "goals": {}, "failures": {}, "forcedOptions": {},
            "requiredModules": {}, "pictureFileNameR": {}, "pictureFileNameB": {}, "pictureFileNameN": {},
            "pictureFileNameServer": {},
        }
        wh_air = {KRYMSK: {
            "coalition": "RED", "unlimitedMunitions": True, "unlimitedFuel": True, "unlimitedAircrafts": True,
            "allowHotStart": False, "dynamicSpawn": False, "dynamicCargo": False, "size": 100, "speed": 16.666666,
            "periodicity": 30, "OperatingLevel_Air": 10, "OperatingLevel_Fuel": 10, "OperatingLevel_Eqp": 10,
            "suppliers": {}, "aircrafts": {}, "weapons": {},
            **{f: {"InitFuel": 100} for f in ("jet_fuel", "gasoline", "diesel", "methanol_mixture")}}}
        options = {"difficulty": {
            "RBDAI": True, "autoTrimmer": False, "avionicsLanguage": "native", "birds": 0,
            "cockpitStatusBarAllowed": False, "cockpitVisualRM": False, "controlsIndicator": True,
            "easyCommunication": True, "easyFlight": False, "externalViews": True, "fuel": False, "gWarmUp": False,
            "geffect": "realistic", "hideStick": False, "iconsTheme": "nato", "immortal": False, "labels": 0,
            "map": True, "miniHUD": False, "optionsView": "optview_all", "padlock": True, "permitCrash": True,
            "radio": False, "reports": True, "setGlobal": True, "spectatorExternalViews": True, "spottingDot": 0,
            "tips": True, "units": "metric", "unrestrictedSATNAV": False, "userMarks": True, "userSnapView": True,
            "wakeTurbulence": False, "weapons": False}}
        return {
            "mission": "mission = " + lua(m) + "\n",
            "options": "options = " + lua(options) + "\n",
            "warehouses": "warehouses = " + lua({"airports": wh_air, "warehouses": {}}) + "\n",
            "theatre": "Caucasus",
            "l10n/DEFAULT/dictionary": "dictionary = " + lua(dict_) + "\n",
            "l10n/DEFAULT/mapResource": "mapResource = {}\n",
        }

    def save(self, fname, centre):
        os.makedirs(OUT, exist_ok=True)
        path = os.path.join(OUT, fname)
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            for name, text in self.files(centre).items():
                z.writestr(name, text.encode("utf-8"))
        print("wrote", os.path.relpath(path, ROOT))
        SAVED.append((self.title.replace("Su-57 ", "", 1), fname))

# DCS does not scan Missions/QuickStart for .miz files: the Instant Action menu lists only what
# Missions/QuickStart/quickstart.lua names (same layout as the stock F-14 and Community A-4E-C).
SAVED = []

def write_index():
    lines = ["-- Instant Action menu for the Su-57. Generated by tools/missions/make_quickstart.py.", "planes = {"]
    for name, fname in SAVED:
        lines += ["    {", '        name = _("%s"),' % name, '        file = "%s",' % fname, "    },"]
    lines.append("}")
    path = os.path.join(OUT, "quickstart.lua")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print("wrote", os.path.relpath(path, ROOT))

# ---------------------------------------------------------------- the missions
def build():
    kr = RWY04_MID
    m = Mission("Su-57 Cold Start", "Krymsk, summer morning. The jet is cold and dark on the ramp.\n\n"
                "Start the engines (APU, then right and left engine), let the systems come up, taxi to runway 04 "
                "and take off. Free flight afterwards.", "CAP")
    m.player("cold"); m.save("Su-57 Caucasus Cold Start.miz", kr)

    m = Mission("Su-57 Ready on the Ramp", "Krymsk. Engines running on the ramp, ready to taxi.\n\n"
                "Taxi to runway 04, take off and fly as you like.", "CAP")
    m.player("hot"); m.save("Su-57 Caucasus Ready on the Ramp.miz", kr)

    m = Mission("Su-57 Runway Takeoff", "Krymsk runway 04, engines running, internal air-to-air load.\n\n"
                "Line up, full afterburner, rotate at about 280 km/h.", "CAP")
    m.player("runway"); m.save("Su-57 Caucasus Runway Takeoff.miz", kr)

    m = Mission("Su-57 Free Flight", "Clean Su-57 at 6000 m over the Kuban plain, half fuel, nobody else "
                "in the sky. Try the post-stall manoeuvres and the thrust vectoring.", "CAP")
    m.player("air", payload=LOAD_CLEAN, fuel=5200, x=-20000, y=300000, alt=6000, hdg=math.radians(300),
             speed_kmh=800)
    m.save("Su-57 Caucasus Free Flight.miz", (-20000, 300000))

    # 15 km final for Krymsk runway 04, on the 3 degree glide path
    d = 15000
    fx, fy = RWY04_THR[0] - d * math.cos(RWY04_HDG), RWY04_THR[1] - d * math.sin(RWY04_HDG)
    m = Mission("Su-57 Landing", "15 km final for Krymsk runway 04, gear up, 400 km/h.\n\n"
                "Gear down, slow to about 300 km/h, follow the glide path (about 3 degrees) and land. "
                "Wind is light from the south-west.", "CAP")
    land = Mission.point(RWY04_MID[0], RWY04_MID[1], KRYMSK_ELEV, 75.0, "Land", "Landing", airdrome=KRYMSK)
    m.player("air", payload=LOAD_CLEAN, fuel=2500, x=fx, y=fy, alt=KRYMSK_ELEV + d * math.tan(math.radians(3)),
             hdg=RWY04_HDG, speed_kmh=400, route=[land])
    m.save("Su-57 Caucasus Landing.miz", RWY04_THR)

    # BFM: neutral head-on merge over the sea west of Anapa, 9 km apart, guns and two R-73 each side
    m = Mission("Su-57 BFM vs F-15C", "Basic fighter manoeuvres: one F-15C (AIM-9M, gun) is head-on, "
                "9 km ahead at your altitude. You have two R-73 and the gun. Fight's on at the merge.", "CAP")
    m.player("air", payload=LOAD_WVR, fuel=4500, x=-20000, y=215000, alt=5000, hdg=0.0, speed_kmh=800)
    m.bandits("Bandit", 1, -11000, 215000, 5000, math.pi, 800, {1: AIM9M, 3: AIM9M, 9: AIM9M, 11: AIM9M},
              skill="High")
    m.save("Su-57 Caucasus BFM vs F-15C.miz", (-15500, 215000))

    # BVR: 1 v 2 F-15C, 60 km, closing
    m = Mission("Su-57 BVR vs 2x F-15C", "Two F-15C (AIM-120C, AIM-9M) are 60 km north, heading your way at "
                "8000 m. You have four R-77 and two R-73 in the bays. Use the radar and the low signature.", "CAP")
    m.player("air", payload=LOAD_BAYS, fuel=6000, x=-20000, y=215000, alt=8000, hdg=0.0, speed_kmh=900)
    m.bandits("Eagle", 2, 40000, 214000, 8000, math.pi, 900,
              {1: AIM120C, 3: AIM9M, 4: AIM120C, 5: AIM120C, 7: AIM120C, 8: AIM120C, 9: AIM9M, 11: AIM120C},
              skill="Excellent")
    m.save("Su-57 Caucasus BVR vs 2x F-15C.miz", (10000, 215000))

    build_tests()
    write_index()


# ---------------------------------------------------------------- test missions (docs/TEST_CHECKLIST.md)
def build_tests():
    """Prepared missions for the DCS test rounds (roadmap ME-3). Listed in Instant Action with a 'Test -' prefix."""
    kr = RWY04_MID
    # Round 1a: every mission-editor option on a non-default value, at dusk (panel lighting), engines running.
    m = Mission("Su-57 Test - Options Preset",
                "TEST (round 1a). Engines running on the ramp at dusk. The mission sets every Su-57 option to a "
                "non-default value:\n- countermeasures program AUTO\n- panel lighting ON\n- radio channel 5, "
                "which the mission sets to 255.500 MHz\n\nCheck: the up-front display shows KAN 05 255.500, the "
                "panel legends glow, the MFI EW page shows the AUTO program.", "CAP", start_time=21 * 3600 + 1800)
    radio = {i: f for i, f in enumerate([124.0, 251.0, 252.0, 253.0, 255.5, 256.0, 257.0, 258.0, 259.0, 260.0,
                                         261.0, 262.0, 263.0, 264.0, 265.0, 266.0, 267.0, 268.0, 269.0, 270.0], 1)}
    m.player("hot", props={"CM_AUTO": True, "PANEL_LIGHTS": True, "RADIO_CHANNEL": 5}, radio=radio)
    m.save("Su-57 Test Options Preset.miz", kr)

    # Round 1b: tanker. IL-78M (drogue) at 6000 m / 500 km/h heading east; player 60 m behind, 10 m low.
    hdg, tx, ty, alt = math.radians(90), -30000.0, 260000.0, 6000.0
    m = Mission("Su-57 Test - Tanker",
                "TEST (round 1b). You are 60 m behind an IL-78M tanker at 6000 m, 500 km/h, probe side. "
                "Use the radio menu (\\) to ask the tanker for fuel, extend the probe if the tanker asks, and "
                "move into contact.\n\nCheck: the tanker accepts contact and FUEL on the up-front display rises.",
                "CAP")
    tanker = {1: {"number": 1, "auto": True, "id": "Tanker", "enabled": True, "params": {}}}
    m.air("red", "Tanker", "IL-78M", "Refueling", tx, ty, alt, hdg, 500, fuel=90000, skill="High", tasks=tanker,
          leg_m=200000)
    m.player("air", payload=LOAD_CLEAN, fuel=2500, x=tx - 60 * math.cos(hdg), y=ty - 60 * math.sin(hdg),
             alt=alt - 10, hdg=hdg, speed_kmh=500)
    m.save("Su-57 Test Tanker.miz", (tx, ty))

    # Round 1b: SAM lane. SA-6 battery 35 km ahead plus an SA-8, player at 6000 m heading at them.
    sx, sy = -20000.0, 255000.0
    m = Mission("Su-57 Test - SAM Lane",
                "TEST (round 1b). An SA-6 battery and an SA-8 are 35 km ahead (north). Fly towards them.\n\n"
                "Check: the RWR on the MFI EW page shows the threats on the correct side (turn left: they should "
                "move right); when they launch, countermeasures dispense in AUTO.", "CAP")
    m.ground("blue", "SA-6", [("Kub 1S91 str", 0, 0), ("Kub 2P25 ln", 150, 0), ("Kub 2P25 ln", -150, 0),
                              ("Kub 2P25 ln", 0, 150)], sx, sy)
    m.ground("blue", "SA-8", [("Osa 9A33 ln", 0, 0)], sx + 3000, sy - 4000)
    m.player("air", payload=LOAD_BAYS, fuel=6000, x=sx - 35000, y=sy, alt=6000, hdg=0.0, speed_kmh=850,
             props={"CM_AUTO": True})
    m.save("Su-57 Test SAM Lane.miz", (sx - 17000, sy))

    # Round 1b: bay release. A slow drone 15 km ahead, same altitude.
    m = Mission("Su-57 Test - Bay Release",
                "TEST (round 1b). An MQ-1 drone is 15 km ahead at 4000 m, flying away slowly. Lock it and fire an "
                "R-77 from the bays.\n\nCheck: the bay doors open, the missile leaves, the doors close again "
                "(external view F2 shows it best).", "CAP")
    m.air("blue", "Drone", "MQ-1A Predator", "Reconnaissance", -5000, 215000, 4000, 0.0, 200, fuel=300,
          skill="Average")
    m.player("air", payload=LOAD_BAYS, fuel=6000, x=-20000, y=215000, alt=4000, hdg=0.0, speed_kmh=800)
    m.save("Su-57 Test Bay Release.miz", (-12000, 215000))

    # Round 1b: AI Su-57 against an AI F-15C, the player watches from a hot jet on the ramp (F2 / F6 views).
    m = Mission("Su-57 Test - AI vs AI",
                "TEST (round 1b). An AI Su-57 fights an AI F-15C over the sea west of Anapa. You sit on the "
                "Krymsk ramp: press F2 / F6 to watch (F10 map to find them).\n\nCheck: the AI Su-57 detects "
                "and engages, opens its bays to fire, and dcs.log has no Su-57 errors.", "CAP")
    engage = {1: {"enabled": True, "auto": True, "key": "CAP", "id": "EngageTargets", "number": 1,
                  "params": {"targetTypes": {1: "Air"}, "priority": 0}}}
    ai = m.unit("Su-57", "Su-57 AI", -20000, 215000, 7000, 0.0, 250, "High", LOAD_BAYS, 6000, "default",
                {"callsign": 102})
    m.group("red", "Su-57 AI", "CAP", [ai], [Mission.point(-20000, 215000, 7000, 250, tasks=engage),
                                             Mission.point(40000, 215000, 7000, 250)])
    m.bandits("Eagle", 1, 30000, 215000, 7000, math.pi, 900, {1: AIM120C, 3: AIM9M, 9: AIM9M, 11: AIM120C})
    m.player("hot")
    m.save("Su-57 Test AI vs AI.miz", (5000, 215000))

if __name__ == "__main__":
    build()
