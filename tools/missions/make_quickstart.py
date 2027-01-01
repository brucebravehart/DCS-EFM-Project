"""Builds the Su-57 Instant Action (QuickStart) missions into SU57/Missions/QuickStart/*.miz.

Every mission is written from scratch here (no template .miz): Caucasus map, Russian player at Krymsk
(airdrome 15). Map facts used below (airdrome ids, Krymsk parking spot 51 and runway 04 line) come from
DCS's own terrain data (Mods/terrains/Caucasus/Beacons.lua) and the ME's parking numbering.

usage: python tools/missions/make_quickstart.py            (needs no extra packages)
"""
import math, os, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # tools/
from common import paths
from missions import system_lessons

ROOT = paths.ROOT
OUT, TRAINING, CAMPAIGN = paths.QUICKSTART, paths.TRAINING, paths.CAMPAIGN
TESTS = os.path.join(ROOT, "docs", "test_missions")          # for docs/TEST_CHECKLIST.md: not part of the mod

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

APU_READY = 0.92                   # FM_APU_RPM (0..1) at which the engines can be cranked (EFM.cpp air_src)

# stock DCS weapons (same stand-ins as SU57/SU57.lua)
R77 = "{B4C01D60-A8A3-4237-BD72-CA7655BC0FE9}"
R73 = "{FBC29BFE-3D24-4C64-B81D-941239D12249}"
FAB500 = "{37DCC01E-9E02-432F-B61D-10C166CA2798}"
AIM120C = "{40EF17B7-F508-45de-8566-6FFECC0C1AB8}"
AIM9M = "{6CEB49FC-DED8-4DED-B053-E1F033FF72D3}"

LOAD_BAYS = {4: R73, 9: R73, 5: R77, 6: R77, 7: R77, 8: R77}     # internal: 4x R-77 + 2x R-73
LOAD_WVR = {4: R73, 9: R73}
LOAD_STRIKE = {4: R73, 9: R73, 5: FAB500, 6: FAB500, 7: FAB500, 8: FAB500}   # internal: 4x FAB-500 + 2x R-73
LOAD_SEAD = {4: "{SU57_R74M2}", 9: "{SU57_R74M2}", **{n: "{SU57_KH58USHK_BAY}" for n in (5, 6, 7, 8)}}    # internal: 4x Kh-58UShK + 2x R-74M2
LOAD_CLEAN = {}

# ---------------------------------------------------------------- builders
class Mission:
    def __init__(self, title, brief, task, start_time=9 * 3600, month=6):
        self.title, self.brief, self.task = title, brief, task
        self.start_time, self.month = start_time, month
        self.blue, self.red = [], []
        self.blue_veh, self.red_veh = [], []
        self.gid = self.uid = 0
        self.failures = {}
        self.steps = []
        self.script = None         # mission script run once at the start (DO SCRIPT)
        self.win = None            # campaign missions: ([groups to destroy], [groups to protect])

    def step(self, text, *conds, show=30, light=None):
        """One message of a lesson (roadmap ME-8). It appears once the previous step was shown and every condition holds:
        ("wait", s) seconds since the previous step, ("param", name, lo, hi) cockpit parameter, ("arg", n, lo, hi)
        cockpit draw argument, ("below", alt_m) player lower than that, ("dead", group id), ("alive", group id). light = argument of a control to highlight."""
        self.steps.append((text, conds or (("wait", 2),), show, light))

    def triggers(self, dict_):
        """mission.trig (the code DCS runs) and mission.trigrules (what the editor shows) for the steps."""
        trig = {k: {} for k in ("actions", "events", "custom", "func", "flag", "conditions", "customStartup", "funcStartup")}
        rules = {}
        ai = {1: "", 2: ""}
        for i, (text, conds, show, light) in enumerate(self.steps, 1):
            key = f"DictKey_ActionText_{100 + i}"; dict_[key] = text
            code, rr = [], []
            def rule(pred, **kw): rr.append({"predicate": pred, "coalitionlist": "red", "zone": "", **kw})
            if i > 1 and not any(c[0] == "wait" for c in conds): conds = (("wait", 2),) + tuple(conds)
            for c in conds:
                if c[0] == "wait" and i == 1: code.append(f"c_time_after({c[1]})"); rule("c_time_after", seconds=c[1])
                elif c[0] == "wait":
                    code.append(f"c_time_since_flag({i - 1}, {c[1]})"); rule("c_time_since_flag", flag=i - 1, seconds=c[1])
                elif c[0] == "param":
                    code.append(f'c_cockpit_param_in_range("{c[1]}", {c[2]}, {c[3]})')
                    rule("c_cockpit_param_in_range", cockpit_param=c[1], _min2=c[2], _max2=c[3])
                elif c[0] == "arg":
                    code.append(f'c_argument_in_range({c[1]}, {c[2]}, {c[3]}, "")')
                    rule("c_argument_in_range", argument=c[1], _min=c[2], _max=c[3], COCKPIT_ADDITIONAL_PLUGIN="")
                elif c[0] in ("dead", "alive"): code.append(f"c_group_{c[0]}({c[1]})"); rule(f"c_group_{c[0]}", group=c[1])
                elif c[0] == "below":
                    uid = next(u["unitId"] for g in self.red for u in g["units"] if u["skill"] == "Player")
                    code.append(f"c_unit_altitude_lower({uid}, {c[1]})"); rule("c_unit_altitude_lower", unit=uid, altitude=c[1])
            act = [f"a_set_flag({i})", f'a_out_text_delay(getValueDictByKey("{key}"), {show}, true, 0)']
            ra = [{"predicate": "a_set_flag", "flag": i, "ai_task": ai},
                  {"predicate": "a_out_text_delay", "text": key, "KeyDict_text": key, "seconds": show, "clearview": True,
                   "readonly": False, "zone": "", "ai_task": ai}]
            if i > 1 and self.steps[i - 2][3]:
                act.append(f"a_cockpit_remove_highlight({i - 1})")
                ra.append({"predicate": "a_cockpit_remove_highlight", "highlight_id": i - 1, "ai_task": ai})
            if light:
                act.append(f'a_cockpit_highlight({i}, "PNT_{light}", 0, "")')
                ra.append({"predicate": "a_cockpit_highlight", "highlight_id": i, "element_name": f"PNT_{light}",
                           "size_of_box": 0, "COCKPIT_ADDITIONAL_PLUGIN": "", "ai_task": ai})
            trig["conditions"][i] = "return(" + " and ".join(code) + " )"
            trig["actions"][i] = "; ".join(act) + f"; mission.trig.func[{i}]=nil;"
            trig["func"][i] = f"if mission.trig.conditions[{i}]() then mission.trig.actions[{i}]() end"
            trig["flag"][i] = True
            rules[i] = {"predicate": "triggerOnce", "comment": f"Step {i}", "eventlist": "", "rules": rr, "actions": ra}
        if self.script:
            i = len(self.steps) + 1; q = self.script.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
            trig["conditions"][i] = "return(c_time_after(1) )"; trig["actions"][i] = f'a_do_script("{q}"); mission.trig.func[{i}]=nil;'
            trig["func"][i] = f"if mission.trig.conditions[{i}]() then mission.trig.actions[{i}]() end"; trig["flag"][i] = True
            rules[i] = {"predicate": "triggerOnce", "comment": "Script", "eventlist": "",
                        "rules": [{"predicate": "c_time_after", "coalitionlist": "red", "zone": "", "seconds": 1}],
                        "actions": [{"predicate": "a_do_script", "text": self.script, "ai_task": ai}]}
        return trig, rules

    def result(self):
        """mission.result and mission.goals. A campaign counts 50 points for flying the mission and 50 more once the task is
        done; 100 moves on to the next stage, 50 repeats this one."""
        res = {"total": 0, **{k: {"conditions": {}, "actions": {}, "func": {}} for k in ("offline", "blue", "red")}}
        if not self.win: return res, {}
        dead, alive = self.win
        sets = [("Start", ["c_time_after(5)"], [{"predicate": "c_time_after", "seconds": 5}]),
                ("Task done", [f"c_group_dead({g})" for g in dead] + [f"c_group_alive({g})" for g in alive],
                 [{"predicate": "c_group_dead", "group": g} for g in dead] + [{"predicate": "c_group_alive", "group": g} for g in alive])]
        goals = {}
        for i, (name, code, rules) in enumerate(sets, 1):
            o = res["offline"]
            o["conditions"][i] = "return(" + " and ".join(code) + " )"; o["actions"][i] = "a_set_mission_result(50)"
            o["func"][i] = f"if mission.result.offline.conditions[{i}]() then mission.result.offline.actions[{i}]() end"
            goals[i] = {"rules": [{"coalitionlist": "red", "zone": "", **r} for r in rules], "side": "OFFLINE", "comment": name,
                        "predicate": "score", "score": 50}
        res["total"] = len(sets)
        return res, goals

    def fail(self, fid, after_min, window_min=1):
        """Player failure (SU57.lua Failures id), 100 % between after_min and after_min + window_min minutes."""
        self.failures[fid] = {"id": fid, "enable": True, "hh": 0, "mm": after_min, "mmint": window_min, "prob": 100}

    def _ids(self):
        self.gid += 1
        return self.gid

    def unit(self, typ, name, x, y, alt, hdg, speed, skill, payload, fuel, livery=None, extra=None):
        self.uid += 1
        u = {"type": typ, "name": name, "unitId": self.uid, "x": x, "y": y, "alt": alt, "alt_type": "BARO",
             "heading": hdg, "psi": -hdg, "speed": speed, "skill": skill, "onboard_num": "%03d" % (50 + self.uid),
             "payload": {"pylons": {k: {"CLSID": c} for k, c in payload.items()}, "fuel": fuel,
                         "flare": 21 if typ == "Su-57" else 96, "chaff": 21 if typ == "Su-57" else 96, "gun": 100}}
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
        return g["groupId"]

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
        return self.group("blue", name, "CAP", units, [p0, p1], freq=251)

    def air(self, side, name, typ, task, x, y, alt, hdg, speed_kmh, payload=None, fuel=5000, skill="High",
            tasks=None, leg_m=80000):
        """One AI aircraft flying a straight leg (tanker, drone, ...)."""
        v = speed_kmh / 3.6
        u = self.unit(typ, name, x, y, alt, hdg, v, skill, payload or {}, fuel,
                      extra={"callsign": {1: 1, 2: 1, 3: 1, "name": name}})
        p0 = self.point(x, y, alt, v, tasks=tasks)
        p1 = self.point(x + leg_m * math.cos(hdg), y + leg_m * math.sin(hdg), alt, v)
        return self.group(side, name, task, [u], [p0, p1], freq=251)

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
        return g["groupId"]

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
        trig, trigrules = self.triggers(dict_)
        result, goals = self.result()
        nobody = {"neutrals": 0, "blue": 0, "red": 0}
        m = {
            "theatre": "Caucasus", "version": 23, "currentKey": 10, "maxDictId": 100 + len(self.steps),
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
            "result": result,
            "trig": trig, "trigrules": trigrules, "triggers": {"zones": {}}, "goals": goals, "failures": self.failures, "forcedOptions": {},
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

    def save(self, fname, centre, out=None):
        out = out or OUT
        os.makedirs(out, exist_ok=True)
        path = os.path.join(out, fname)
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            for name, text in self.files(centre).items():
                info = zipfile.ZipInfo(name, (2024, 6, 15, 0, 0, 0)); info.compress_type = zipfile.ZIP_DEFLATED   # fixed date: same input, same file
                z.writestr(info, text.encode("utf-8"))
        print("wrote", os.path.relpath(path, ROOT))
        if out == TESTS: return
        if out == CAMPAIGN: STAGES.append((self.title, fname)); return
        if out == TRAINING: LESSONS.append((self.title, fname, self.brief.split("\n")[0])); return
        SAVED.append((self.title.replace("Su-57 ", "", 1), fname))

# DCS does not scan Missions/QuickStart for .miz files: the Instant Action menu lists only what
# Missions/QuickStart/quickstart.lua names (same layout as the stock F-14 and Community A-4E-C).
SAVED, LESSONS, STAGES = [], [], []

def write_index():
    lines = ["-- Instant Action menu for the Su-57. Generated by tools/missions/make_quickstart.py.", "planes = {"]
    for name, fname in SAVED:
        lines += ["    {", '        name = _("%s"),' % name, '        file = "%s",' % fname, "    },"]
    lines.append("}")
    path = os.path.join(OUT, "quickstart.lua")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print("wrote", os.path.relpath(path, ROOT))

def write_lessons():
    """Training menu list (MissionEditor/modules/me_training.lua reads <Missions>/Training/lessons.lua)."""
    lines = ["-- Training menu for the Su-57. Generated by tools/missions/make_quickstart.py.", "lessons = {"]
    for name, fname, desc in LESSONS:
        lines += ["    {", f'        ["file"] = "{fname}",', f'        ["name"] = _("{name}"),', f'        ["description"] = _("{desc}"),', "    },"]
    with open(os.path.join(TRAINING, "lessons.lua"), "w", encoding="utf-8", newline="\n") as f: f.write("\n".join(lines + ["}"]) + "\n")
    print("wrote", os.path.relpath(os.path.join(TRAINING, "lessons.lua"), ROOT))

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

    m = Mission("Su-57 Takeoff", "Krymsk runway 04, engines running, internal air-to-air load.\n\n"
                "Line up, full afterburner, rotate at about 280 km/h.", "CAP")
    m.player("runway"); m.save("Su-57 Caucasus Takeoff.miz", kr)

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
    m = Mission("Su-57 Dogfight vs F-15C", "Close combat: one F-15C (AIM-9M, gun) is head-on, "
                "9 km ahead at your altitude. You have two R-73 and the gun. The fight starts when you pass each other.", "CAP")
    m.player("air", payload=LOAD_WVR, fuel=4500, x=-20000, y=215000, alt=5000, hdg=0.0, speed_kmh=800)
    m.bandits("Bandit", 1, -11000, 215000, 5000, math.pi, 800, {1: AIM9M, 3: AIM9M, 9: AIM9M, 11: AIM9M},
              skill="High")
    m.save("Su-57 Caucasus Dogfight vs F-15C.miz", (-15500, 215000))

    # BVR: 1 v 2 F-15C, 60 km, closing
    m = Mission("Su-57 BVR vs 2x F-15C", "Two F-15C (AIM-120C, AIM-9M) are 60 km north, heading your way at "
                "8000 m. You have four R-77 and two R-73 in the bays. Use the radar and the low signature.", "CAP")
    m.player("air", payload=LOAD_BAYS, fuel=6000, x=-20000, y=215000, alt=8000, hdg=0.0, speed_kmh=900)
    m.bandits("Eagle", 2, 40000, 214000, 8000, math.pi, 900,
              {1: AIM120C, 3: AIM9M, 4: AIM120C, 5: AIM120C, 7: AIM120C, 8: AIM120C, 9: AIM9M, 11: AIM120C},
              skill="Excellent")
    m.save("Su-57 Caucasus BVR vs 2x F-15C.miz", (10000, 215000))

    build_scenarios()
    build_wingman()
    build_tests()
    build_lessons()
    build_campaign()
    write_index()
    write_lessons()


# ---------------------------------------------------------------- Instant Action: one flight per system
def build_scenarios():
    """Flights for the Su-57's own systems. The briefing says what to do; the step-by-step versions are the Training lessons."""
    # 1. Autopilot: cruise at 7000 m over the plain, with a route of 4 waypoints for the NAV / MAP pages.
    x0, y0, hdg = -30000.0, 300000.0, math.radians(270)
    route = [Mission.point(x0 + dx, y0 + dy, 7000, 250.0) for dx, dy in
             ((0, -40000), (-30000, -60000), (-50000, -20000), (-20000, 10000))]
    m = Mission("Su-57 Navigation Flight",
                "7000 m, 900 km/h, a 4-waypoint route is loaded. Let the autopilot do the work.\n\n"
                "1. Press H: altitude hold (AP ALT on the HUD). Engaged in a bank of more than 7 degrees, it holds that "
                "bank too (an orbit). Any firm stick input disconnects the autopilot (AP OFF chime and voice).\n"
                "2. Climb at 10 degrees and press A: attitude hold keeps pitch and bank. It engages only within "
                "60 degrees of bank and 45 degrees of pitch.\n"
                "3. Roll into a 60 degree bank and press Backspace: return to level flight.\n"
                "4. LAlt+0: autopilot off.\n"
                "5. Open the tactical page (LAlt+7): your route, the steerpoint (big circle) and airfields. "
                "Change the range with RCtrl+=.\n"
                "6. RCtrl+A flies the route by itself. The navigation page (LAlt+5) shows distance and time.", "CAP")
    m.player("air", payload=LOAD_CLEAN, fuel=6000, x=x0, y=y0, alt=7000, hdg=hdg, speed_kmh=900, route=route)
    m.save("Su-57 Caucasus Navigation Flight.miz", (x0 - 25000, y0 - 25000))

    # 2. ILS approach: 25 km out, 30 degrees off the runway 04 course, 1500 m.
    d = 25000
    off = RWY04_HDG + math.radians(30)
    fx, fy = RWY04_THR[0] - d * math.cos(off), RWY04_THR[1] - d * math.sin(off)
    land = Mission.point(RWY04_MID[0], RWY04_MID[1], KRYMSK_ELEV, 75.0, "Land", "Landing", airdrome=KRYMSK)
    m = Mission("Su-57 Night ILS Landing",
                "22:30, a clear night. Krymsk runway 04 has an ILS. You are 25 km out, 30 degrees left of the final course, "
                "1500 m, 450 km/h.\n\n"
                "1. Gear down (G): the HUD shows the ILS bars and the ILS range. Turn to intercept: fly towards "
                "the vertical bar.\n"
                "2. When the horizontal bar comes down to the centre, start the descent (about 3 degrees, "
                "4 m/s at 280 km/h).\n"
                "3. Keep the AoA bracket centred (13 degrees, on-speed).\n"
                "4. At 50 m radar altitude look outside, flare and land. P: drag chute after touchdown.\n\n"
                "RAlt+A with the gear down flies the approach for you, down to 60 m.", "CAP", start_time=22 * 3600 + 1800)
    m.player("air", payload=LOAD_CLEAN, fuel=2500, x=fx, y=fy, alt=1500, hdg=RWY04_HDG, speed_kmh=450,
             route=[land], props={"PANEL_LIGHTS": True})
    m.save("Su-57 Caucasus Night ILS Landing.miz", RWY04_THR)

    # 3. Failures: left engine flames out after 1-2 min, hydraulic system 1 after 3-4 min. Land at Krymsk.
    x1, y1 = RWY04_THR[0] - 40000 * math.cos(RWY04_HDG), RWY04_THR[1] - 40000 * math.sin(RWY04_HDG)
    m = Mission("Su-57 Emergency Return",
                "40 km south-west of Krymsk, 4000 m, heading for the airfield. Something will fail in "
                "the next few minutes.\n\n"
                "- Engine failure: the red warning, ENGINE voice and the MFI caution page tell you which. The dead "
                "engine windmills (N2 about 15-20 %) and will not start again. "
                "If both engines stop, the windmill keeps the "
                "hydraulics working at reduced rate above about Mach 0.45.\n"
                "- Hydraulic failure: the controls move at half rate; fly gently.\n"
                "- Land on runway 04 on one engine: expect yaw towards the dead engine with power changes; keep the "
                "speed up and the approach long.", "CAP")
    m.player("air", payload=LOAD_CLEAN, fuel=3000, x=x1, y=y1, alt=4000, hdg=RWY04_HDG, speed_kmh=700,
             route=[land])
    m.fail("ENG_L", 1)
    m.fail("HYD", 3)
    m.save("Su-57 Caucasus Emergency Return.miz", RWY04_MID)

    # 4. Short-field landing with the drag chute: 6 km final, heavier, wet-ish wind.
    d = 6000
    fx, fy = RWY04_THR[0] - d * math.cos(RWY04_HDG), RWY04_THR[1] - d * math.sin(RWY04_HDG)
    m = Mission("Su-57 Short Landing",
                "6 km final for Krymsk 04, gear down, 320 km/h.\n\n"
                "Touch down, then press P: the chute opens in about a second and the jet slows hard. Above "
                "about 330 km/h the chute tears off, so do not deploy it in the air. Press P again to jettison "
                "it before you turn off the runway.", "CAP")
    m.player("air", payload=LOAD_CLEAN, fuel=3500, x=fx, y=fy, alt=KRYMSK_ELEV + d * math.tan(math.radians(3)),
             hdg=RWY04_HDG, speed_kmh=320, route=[land])
    m.save("Su-57 Caucasus Short Landing.miz", RWY04_THR)

    # 5. Bombing with the CCIP pipper: unarmed trucks on the plain north of Krymsk (roadmap W-2 / HUD-8).
    tx, ty = 12000.0, 300000.0
    m = Mission("Su-57 Bombing Range",
                "Ten unarmed trucks are parked on the plain 20 km north of you (waypoint 2). You have four "
                "FAB-500 in the main bays.\n\n"
                "- Weapon mode AG (7), master arm ON (LShift+A). The HUD shows FAB-500 and the bomb pipper: a cross in a "
                "circle where the bomb lands if you press the button now.\n"
                "- Stay at 3500 m until the trucks are about 3 km ahead, then dive at 45 deg and about 900 km/h. Two bars "
                "over the pipper mean the impact point is still below the HUD; it rises into view below about 1600 m.\n"
                "- Pipper on a truck, wings level, press Space. The doors open (0.9 s), the bomb drops; then pull out. "
                "Release above 1000 m.", "Ground Attack")
    trucks = [("Ural-375", 40 * (i // 5) - 20, 40 * (i % 5) - 80) for i in range(10)]
    m.ground("blue", "Trucks", trucks, tx, ty)
    m.player("air", payload=LOAD_STRIKE, fuel=5000, x=tx - 20000, y=ty, alt=3500, hdg=0.0, speed_kmh=700,
             route=[m.point(tx, ty, 3500, 195.0), m.point(tx + 20000, ty, 3500, 195.0)])
    m.save("Su-57 Caucasus Bombing Range.miz", (tx - 8000, ty))

    # 6. Air refuelling: IL-78M (drogue) at 6000 m / 500 km/h heading east; player 60 m behind, 10 m low.
    hdg, tx, ty, alt = math.radians(90), -30000.0, 260000.0, 6000.0
    m = Mission("Su-57 Air Refuelling",
                "You are 60 m behind an IL-78M tanker at 6000 m and 500 km/h, low on fuel.\n\n"
                "1. Extend the probe: LCtrl+R. It takes about 4 seconds, and the tanker gives no fuel without it.\n"
                "2. Radio menu (\\), tanker: ask for fuel.\n"
                "3. Close in slowly, 1 or 2 m/s faster than the tanker. RCtrl+T holds your speed, RAlt+T and RShift+T change it.\n"
                "4. Stay in contact until the tanks are full, then drop back and retract the probe.",
                "CAP")
    tanker = {1: {"number": 1, "auto": True, "id": "Tanker", "enabled": True, "params": {}}}
    m.air("red", "Tanker", "IL-78M", "Refueling", tx, ty, alt, hdg, 500, fuel=90000, skill="High", tasks=tanker,
          leg_m=200000)
    m.player("air", payload=LOAD_CLEAN, fuel=2500, x=tx - 60 * math.cos(hdg), y=ty - 60 * math.sin(hdg),
             alt=alt - 10, hdg=hdg, speed_kmh=500)
    m.save("Su-57 Caucasus Air Refuelling.miz", (tx, ty))

    # 7. Against air defences: SA-6 battery 35 km ahead plus an SA-8, player at 6000 m heading at them.
    sx, sy = -20000.0, 255000.0
    m = Mission("Su-57 SEAD vs SA-6",
                "An SA-6 battery and an SA-8 are 35 km ahead, to the north. You have four Kh-58UShK anti-radar missiles in the "
                "bays and two R-74M2.\n\n"
                "1. Open the EW page (LAlt+4): it shows which radars look at you, and from where.\n"
                "2. Air-to-ground mode (7), master arm ON (LShift+A).\n"
                "3. Turn towards the radar and fire with Space, then turn away. The missile finds the radar by itself.\n"
                "4. When they shoot at you, chaff and flares leave by themselves. Turn so that the missile comes from the side.", "SEAD")
    m.ground("blue", "SA-6", [("Kub 1S91 str", 0, 0), ("Kub 2P25 ln", 150, 0), ("Kub 2P25 ln", -150, 0),
                              ("Kub 2P25 ln", 0, 150)], sx, sy)
    m.ground("blue", "SA-8", [("Osa 9A33 ln", 0, 0)], sx + 3000, sy - 4000)
    m.player("air", payload=LOAD_SEAD, fuel=6000, x=sx - 35000, y=sy, alt=6000, hdg=0.0, speed_kmh=850,
             props={"CM_AUTO": True})
    m.save("Su-57 Caucasus SEAD vs SA-6.miz", (sx - 17000, sy))


def build_lessons():
    """Step-by-step lessons for the Training menu: each message waits for the pilot to do the previous step."""
    m = Mission("Lesson 1 - Engine start", "Cold start on the ramp at Krymsk, one switch at a time. The control you need is outlined.", "CAP")
    m.player("cold")
    m.step("Welcome to the Su-57. We start the jet from cold.\n\nLeft console, front panel: battery switch (АКК) ON.", ("wait", 5), show=600, light=100)
    m.step("Good. Now the fuel pumps: left pump (НАСОС Л) ON.", ("arg", 100, 0.5, 1), show=600, light=108)
    m.step("Right pump (НАСОС П) ON.", ("arg", 108, 0.5, 1), show=600, light=109)
    m.step("Engine master switches: left (ДВ Л) ON.", ("arg", 109, 0.5, 1), show=600, light=110)
    m.step("Right master (ДВ П) ON.", ("arg", 110, 0.5, 1), show=600, light=111)
    m.step("Start the auxiliary power unit: APU switch (ВСУ) ON. It gives the air that turns the engines.", ("arg", 111, 0.5, 1), show=600, light=105)
    m.step("The APU is running. Throttle at idle. Press the right engine start button (ЗАП П).", ("param", "FM_APU_RPM", APU_READY, 1000), show=600, light=107)
    m.step("The right engine turns. Watch RPM and temperature on the engine page (left display). It settles near 66 %.", ("param", "FM_RPM_R", 15, 120), show=600)
    m.step("Right engine at idle. Now the left one: (ЗАП Л).", ("param", "FM_RPM_R", 60, 120), show=600, light=106)
    m.step("Both engines are running. Switch the APU off.", ("param", "FM_RPM_L", 60, 120), show=600, light=105)
    m.step("The inertial system aligns for 90 seconds after power-on; the navigation page shows the progress. Do not move "
           "before it says INS READY, or the alignment starts again.", ("arg", 105, -0.1, 0.5), show=600)
    m.step("Navigation is aligned. Close the canopy (LCtrl+C), release the parking brake and taxi to runway 04.\n\nLesson complete.",
           ("param", "INS_OK", 0.5, 1.5), show=60)
    m.save("Su-57 Lesson 01 Engine Start.miz", RWY04_MID, TRAINING)

    d = 15000
    fx, fy = RWY04_THR[0] - d * math.cos(RWY04_HDG), RWY04_THR[1] - d * math.sin(RWY04_HDG)
    land = Mission.point(RWY04_MID[0], RWY04_MID[1], KRYMSK_ELEV, 75.0, "Land", "Landing", airdrome=KRYMSK)
    m = Mission("Lesson 2 - Landing", "A straight-in approach to Krymsk runway 04, with advice on the way down.", "CAP")
    m.player("air", payload=LOAD_CLEAN, fuel=2500, x=fx, y=fy, alt=KRYMSK_ELEV + d * math.tan(math.radians(3)), hdg=RWY04_HDG,
             speed_kmh=450, route=[land])
    m.step("You are 15 km from runway 04, on the glide path, 450 km/h. Throttle back and lower the gear (G).", ("wait", 3), show=120)
    m.step("Gear is down. The HUD now shows the ILS bars and the angle-of-attack bracket. Slow to about 300 km/h.",
           ("param", "FM_GEAR", 0.95, 1.1), show=60)
    m.step("Speed is good. Hold it with the throttle. Put the flight-path marker on the runway threshold and keep it there, "
           "about 3 degrees down.", ("param", "FM_IAS", 150, 330), show=60)
    m.step("Below 170 m. Keep the angle of attack near 13 degrees. Small corrections only.", ("below", 170), show=30)
    m.step("Flare: close the throttle and raise the nose gently.", ("below", 45), show=15)
    m.step("Touchdown. Lower the nose, press P for the drag chute and brake.", ("param", "FM_WOW", 0.5, 1.5), show=30)
    m.step("Taxi speed. Press P again to drop the chute and turn off the runway.\n\nLesson complete.",
           ("param", "FM_WOW", 0.5, 1.5), ("param", "FM_TAS", -5, 60), show=60)
    m.save("Su-57 Lesson 02 Landing.miz", RWY04_THR, TRAINING)

    m = Mission("Lesson 3 - Dogfight basics", "Corner speed, the limiter and a gun or R-73 shot on a slow drone.", "CAP")
    m.player("air", payload=LOAD_WVR, fuel=4500, x=-20000, y=215000, alt=5000, hdg=0.0, speed_kmh=800)
    m.air("blue", "Drone", "MQ-1A Predator", "Reconnaissance", -2000, 215000, 4000, 0.0, 200, fuel=300, skill="Average")
    m.step("First the turn. Roll to 80 degrees of bank and pull the stick fully back. The flight control system limits "
           "the load for you.", ("wait", 4), show=90)
    m.step("That is a hard turn. The jet turns best at about 700 to 900 km/h: slower loses g, faster widens the circle.",
           ("param", "FM_NZ", 5.5, 12), show=20)
    m.step("Now let the speed fall: throttle to idle and keep pulling until you are below 450 km/h.", ("wait", 18), show=90)
    m.step("Feel the buffet. Full afterburner, unload the stick and let the speed come back above 700 km/h.",
           ("param", "FM_IAS", 50, 450), show=90)
    m.step("Energy is back. A drone flies north of your start point at 4000 m. Press 1 for air-to-air mode and master arm "
           "ON (LShift+A).", ("param", "FM_IAS", 700, 1500), show=90, light=135)
    m.step("Armed. Put the drone in the seeker circle and wait for the steady tone, then fire the R-73 with Space. Or use the gun "
           "inside 800 m.\n\nLesson complete.", ("param", "LAMP_MASTER_ARM", 0.5, 1.5), show=120)
    m.save("Su-57 Lesson 03 Dogfight.miz", (-12000, 215000), TRAINING)
    system_lessons.build(sys.modules[__name__])          # lessons 4 to 14, one system each


# ---------------------------------------------------------------- test missions (docs/TEST_CHECKLIST.md)
def build_tests():
    """Prepared missions for the DCS test rounds (roadmap ME-3). They go to docs/test_missions, not into the mod: open them in the mission editor."""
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
    m.save("Su-57 Test Options Preset.miz", kr, TESTS)

    # Round 1b: bay release. A slow drone 15 km ahead, same altitude.
    m = Mission("Su-57 Test - Bay Release",
                "TEST (round 1b / 5). An MQ-1 drone is 15 km ahead at 4000 m, flying away slowly. Radar on (I), MFI "
                "radar page, put the cursor on it (; , . /) and lock (Enter); fire an R-77 from the bays.\n\nCheck: the bay doors open, the missile leaves, the doors close again "
                "(external view F2 shows it best).", "CAP")
    m.air("blue", "Drone", "MQ-1A Predator", "Reconnaissance", -5000, 215000, 4000, 0.0, 200, fuel=300,
          skill="Average")
    m.player("air", payload=LOAD_BAYS, fuel=6000, x=-20000, y=215000, alt=4000, hdg=0.0, speed_kmh=800)
    m.save("Su-57 Test Bay Release.miz", (-12000, 215000), TESTS)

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
    m.save("Su-57 Test AI vs AI.miz", (5000, 215000), TESTS)


def build_wingman():
    """S-70 Okhotnik wingman (roadmap AV-20): the radio-menu orders of Missions/Scripts/s70_wingman.lua."""
    m = Mission("Su-57 S-70 Wingman",
                "An unarmed S-70 Okhotnik flies on your right. It is your scout: it looks ahead while you stay back and silent.\n\n"
                "Orders: radio menu (\\), F10 Other, S-70 Okhotnik.\n"
                "- Join me, Scout 30 / 60 km ahead, Hold here, Return to base\n"
                "- Go to my map marker: put a mark label with the text S70 on the F10 map first\n"
                "- Report contacts: a list with bearing and distance from you, and marks on the F10 map\n\n"
                "Somewhere north of you are a supply column with an SA-8 and one drone. Find them.", "CAP")
    m.player("air", payload=LOAD_BAYS, fuel=8000, x=-45000, y=300000, alt=7000, hdg=0.0, speed_kmh=800)
    m.air("red", "Okhotnik", "S-70", "Reconnaissance", -45300, 300300, 7050, 0.0, 800, fuel=8000, leg_m=60000)
    m.ground("blue", "Column", [("Ural-375", 30 * i, 0) for i in range(5)] + [("Osa 9A33 ln", 60, 250)], 12000, 300000)
    m.air("blue", "Drone", "MQ-1A Predator", "Reconnaissance", 5000, 290000, 4000, math.radians(90), 200, fuel=300, skill="Average")
    with open(os.path.join(paths.MOD, "Missions", "Scripts", "s70_wingman.lua"), encoding="utf-8") as f: m.script = f.read()
    m.step("The S-70 is on your right. Open the radio menu (\\), F10 Other, S-70 Okhotnik, and send it 30 km ahead.", ("wait", 6), show=40)
    m.step("Slow down and let it look. It calls new contacts by itself; Report contacts also marks them on the F10 map.", ("wait", 60), show=40)
    m.save("Su-57 Caucasus S-70 Wingman.miz", (-15000, 300000))


# ---------------------------------------------------------------- campaign (roadmap ME-9)
def build_campaign():
    """Five fighter sorties from Krymsk against a carrier group's air wing over the Black Sea. Stock weapons only, so the
    campaign also works with the custom missiles switched off."""
    kr = RWY04_MID
    amraam = {1: AIM120C, 3: AIM9M, 4: AIM120C, 5: AIM120C, 7: AIM120C, 8: AIM120C, 9: AIM9M, 11: AIM120C}
    south = math.radians(150)                                   # from the sea towards Krymsk
    def home(*pts):
        """Route: the given points, then back to land at Krymsk."""
        return [Mission.point(x, y, alt, 250.0) for x, y, alt in pts] + \
               [Mission.point(kr[0], kr[1], KRYMSK_ELEV, 75.0, "Land", "Landing", airdrome=KRYMSK)]
    def finish(m, dead, alive=(), text="Task done. Return to Krymsk and land."):
        m.win = (list(dead), list(alive))
        m.step(text, *([("dead", g) for g in dead] + [("alive", g) for g in alive]))

    m = Mission("Black Sea Shield 1 - Uninvited Guest",
                "15 June, 06:30. A foreign MQ-1 drone has been circling off the coast north-west of Anapa since midnight and is "
                "recording our radars. It ignored every call.\n\nTASK: take off from Krymsk, find the drone at 4000 m near "
                "waypoint 1 and shoot it down. No escort is reported.\nLOAD: 4 R-77, 2 R-73, gun.", "CAP", start_time=6 * 3600 + 1800)
    m.player("hot", route=home((20000, 235000, 5000)))
    g = m.air("blue", "Drone", "MQ-1A Predator", "Reconnaissance", 25000, 232000, 4000, math.radians(180), 180, fuel=300, skill="Average")
    finish(m, [g]); m.save("Su-57 Campaign 1.miz", kr, CAMPAIGN)

    m = Mission("Black Sea Shield 2 - Answer",
                "16 June, 10:00. After the loss of the drone two F-15C are heading for the coast. Ground radar sees them 90 km out "
                "at 8000 m.\n\nTASK: stop both before they reach the coast. They carry AIM-120: fire first, then turn away and "
                "use your low signature.\nLOAD: 4 R-77, 2 R-73, gun.", "CAP", start_time=10 * 3600)
    m.player("air", fuel=8000, x=-15000, y=280000, alt=6000, hdg=math.radians(290), speed_kmh=850, route=home((20000, 215000, 8000)))
    g = m.bandits("Eagle", 2, 40000, 200000, 8000, math.radians(120), 900, amraam, skill="High")
    finish(m, [g]); m.save("Su-57 Campaign 2.miz", kr, CAMPAIGN)

    m = Mission("Black Sea Shield 3 - Supply Line",
                "17 June, 05:30. Landing craft put a supply column ashore north of Krymsk during the night. A Shilka-type gun and "
                "shoulder-launched missiles guard it.\n\nTASK: destroy the trucks at waypoint 1 with your four FAB-500. The guns "
                "do not count. Stay above 3500 m until the dive and leave fast.\nLOAD: 4 FAB-500, 2 R-73, gun.",
                "Ground Attack", start_time=5 * 3600 + 1800)
    m.player("hot", payload=LOAD_STRIKE, route=home((12000, 300000, 4500)))
    g = m.ground("blue", "Column", [("Ural-375", 25 * (i // 2), 25 * (i % 2)) for i in range(4)], 12000, 300000)
    m.ground("blue", "Guard", [("Vulcan", 700, 0), ("Soldier stinger", 60, 250)], 12000, 300000)
    finish(m, [g]); m.save("Su-57 Campaign 3.miz", kr, CAMPAIGN)

    m = Mission("Black Sea Shield 4 - Lifeline",
                "18 June, 14:00. Our IL-78M tanker supports the patrols over the coast. Two F-15C have broken away from their patrol "
                "and are running straight at it.\n\nTASK: protect the tanker. Destroy both fighters while it still flies.\n"
                "LOAD: 4 R-77, 2 R-73, gun. The tanker gives fuel if you need it.", "CAP", start_time=14 * 3600)
    tanker = {1: {"number": 1, "auto": True, "id": "Tanker", "enabled": True, "params": {}}}
    t = m.air("red", "Tanker", "IL-78M", "Refueling", -25000, 270000, 7000, math.radians(90), 550, fuel=80000, tasks=tanker, leg_m=200000)
    m.player("air", fuel=6000, x=-22000, y=262000, alt=7500, hdg=math.radians(300), speed_kmh=850, route=home((0, 225000, 8000)))
    g = m.bandits("Hunter", 2, 30000, 195000, 9000, math.radians(125), 1000, amraam, skill="High")
    finish(m, [g], [t], "Both fighters are down and the tanker is safe. Return to Krymsk and land.")
    m.save("Su-57 Campaign 4.miz", kr, CAMPAIGN)

    m = Mission("Black Sea Shield 5 - Open Sea",
                "19 June, 20:00. The last push: four F-15C in two pairs come in at dusk, the second pair 40 km behind the first. "
                "A second Su-57 flies with you.\n\nTASK: destroy both pairs. Save missiles for the second one.\n"
                "LOAD: 4 R-77 and 2 R-73 in the bays, 4 more R-77 under the wings (they show on radar until fired).", "CAP", start_time=20 * 3600)
    heavy = dict(LOAD_BAYS); heavy.update({2: R77, 3: R77, 10: R77, 11: R77})
    m.player("air", payload=heavy, fuel=9000, x=-20000, y=275000, alt=8000, hdg=math.radians(290), speed_kmh=900, route=home((25000, 205000, 9000)))
    engage = {1: {"enabled": True, "auto": True, "key": "CAP", "id": "EngageTargets", "number": 1,
                  "params": {"targetTypes": {1: "Air"}, "priority": 0}}}
    w = m.unit("Su-57", "Sokol 2", -23000, 273000, 8000, math.radians(290), 250, "Excellent", heavy, 9000, "default", {"callsign": 102})
    m.group("red", "Sokol 2", "CAP", [w], [Mission.point(-23000, 273000, 8000, 250, tasks=engage), Mission.point(25000, 203000, 8000, 250)])
    a = m.bandits("Eagle", 2, 40000, 190000, 9000, math.radians(125), 950, amraam, skill="High")
    b = m.bandits("Viper", 2, 62000, 157000, 9500, math.radians(125), 950, amraam, skill="Excellent")
    m.step("First pair destroyed. The second pair is coming in behind them.", ("dead", a))
    finish(m, [a, b], (), "Both pairs are down. The sky is ours. Return to Krymsk and land.")
    m.save("Su-57 Campaign 5.miz", kr, CAMPAIGN)

    stages = {i: {"name": title.split(" - ")[1], "missions": {1: {"file": f, "fullpath": f, "description": "", "interval": {1: 0, 2: 100}}}}
              for i, (title, f) in enumerate(STAGES, 1)}
    text = lua({"name": "Su-57 - Black Sea Shield", "startStage": 1, "picture": "", "directory": "", "fullPath": "", "stages": stages,
                "description": "Five days in June. A foreign air wing tests the coast around Krymsk, first with a drone, then with fighters. "
                               "You fly the Su-57 of the duty flight.\n\nFive missions. Each one opens the next when its task is done; "
                               "otherwise it is flown again."})
    with open(os.path.join(CAMPAIGN, "Su-57 Black Sea Shield.cmp"), "w", encoding="utf-8", newline="\n") as f: f.write("campaign = " + text + "\n")


if __name__ == "__main__":
    build()
