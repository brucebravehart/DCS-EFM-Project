"""Offline check of the S-70 wingman (roadmap AV-20): declaration, model files, AI flight figures, and its orders script run
against a small stand-in for DCS's mission scripting functions.

    python tools/check/s70_test.py          # exit 0 = pass
"""
import math, os, re, sys, zipfile
from pathlib import Path
from lupa import LuaRuntime
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from drone import s70_shape as S

MOD = Path(__file__).resolve().parents[2] / "SU57"; fails = 0; DCS = Path(os.environ.get("DCS_DIR", "D:/Eagle Dynamics/DCS World"))
STUB = re.search(r"STUB = r'''(.*?)'''", (Path(__file__).parent / "weapons_test.py").read_text(encoding="utf-8"), re.S)[1]        # DCS's declaration functions
def check(n, ok, info=""):
    global fails; fails += not ok; print(f"{'ok  ' if ok else 'FAIL'}  {n}{'  ' + str(info) if info != '' else ''}")
read = lambda p: p.read_text(encoding="utf-8")

# ---- declaration
rt = LuaRuntime(); rt.execute(STUB); rt.execute(read(MOD / "S70.lua")); d = rt.globals().CRAFT[1]
check("declared, unarmed, no crew", d.Name == "S-70" and not len(d.Pylons) and not len(d.crew_members) and d.Guns is None)
stock = DCS / "CoreMods/aircraft/ChinaAssetPack/Entries/Aircrafts/WingLoong.lua"
if stock.exists():
    r2 = LuaRuntime(); r2.execute(STUB.replace("function aircraft_task", "function verbose_to_dmg_properties(t) return t end function mount_vfs_model_path() end mount_vfs_texture_path = mount_vfs_model_path\nfunction aircraft_task")); r2.globals().current_mod_path = ""
    r2.execute(stock.read_text(encoding="utf-8", errors="replace")); w = r2.globals().CRAFT[1]; optional = {"date_of_introduction", "laserEquipment", "TACAN_AA", "ViewSettings"}
    miss = [k for k in w if d[k] is None and k not in optional] + ["SFM_Data." + k for a in ("aerodynamics", "engine") for k in w.SFM_Data[a] if d.SFM_Data[a][k] is None and k != "type"]
    check("every field of the stock Wing Loong is there", not miss, miss or "")
else: print("note  no DCS found: comparison with the stock drone skipped")
G = {"Nose": d.nose_gear_pos, "Right": d.main_gear_pos}
check("gear positions match the model", all(abs(G[n][1] - S.GEAR[n][2][0]) < .01 and abs(G[n][2] - S.GROUND) < .01 and abs(G[n][3] - S.GEAR[n][2][2]) < .01 for n in G))
check("wing area matches the model", abs(d.wing_area / S.area() - 1) < .02, f"{S.area():.0f} m2")
for f in ("Shapes/su57_s70.edm", "Shapes/su57_s70_lod1.edm", "Shapes/su57_s70_lod2.edm", "Shapes/su57_s70-collision.edm", "Shapes/su57_s70.lods", "Textures/su57_s70_diff.dds", "Textures/su57_s70_nrm.dds", "Textures/su57_s70_RoughMet.dds", "ImagesGUI/S-70.png"):
    check(f, (MOD / f).exists() and (MOD / f).stat().st_size > 200)
cells = {"NOSE_CENTER": 0, "FUSELAGE_BOTTOM": 82, "TAIL": 55, "WING_L_IN": 35, "WING_R_IN": 36, "WING_L_OUT": 23, "WING_R_OUT": 24, "WHEEL_F": 83, "WHEEL_L": 84, "WHEEL_R": 85}
names = set(re.findall(r'"([A-Z_]+)": \(\(', read(MOD.parent / "tools/drone/build_s70.py"))); check("damage cells match the collision model", names == set(cells) and set(cells.values()) == set(d.Damage.keys()))

# ---- does the AI aircraft fly? (same drag and thrust formulas as ai_sfm_test.py)
A = [list(r.values()) for r in d.SFM_Data.aerodynamics.table_data.values()]; E = [list(r.values()) for r in d.SFM_Data.engine.table_data.values()]
def tab(t, m, c):
    for a, b in zip(t, t[1:]):
        if m <= b[0]: return a[c] + (b[c] - a[c]) * (m - a[0]) / (b[0] - a[0])
    return t[-1][c]
def spare(m, h, n=1, mass=17000):
    T = 288.15 - .0065 * min(h, 11000); p = 101325 * (T / 288.15) ** 5.2559; q = .7 * p * m * m; cy = n * mass * 9.81 / (q * d.wing_area)
    return -1e9 if cy > tab(A, m, 7) else tab(E, m, 1) - d.SFM_Data.engine.dpdh_m * h / 1000 - q * d.wing_area * (tab(A, m, 1) + tab(A, m, 3) * cy ** 2 + tab(A, m, 4) * cy ** 4)
for h, lo, hi in ((0, .75, .95), (7000, .80, .97)):
    top = max(m / 100 for m in range(30, 100) if spare(m / 100, h) > 0); check(f"top speed at {h} m", lo <= top <= hi, f"Mach {top:.2f}")
check("holds 2 g at 230 m/s, 7000 m", spare(230 / 312, 7000, 2) > 0); v = math.sqrt(2 * 17000 * 9.81 / (1.225 * d.wing_area * .75)); check("lifts off below the declared speed", v < d.V_take_off * 1.0, f"{v:.0f} m/s")

# ---- the orders
SIM = r'''
OUT, TASKS, OPTS, CMDS, MARKS, MENU, FN = {}, {}, {}, {}, {}, {}, {}
AI = { Option = { Air = { id = { ROE = 0, REACTION_ON_THREAT = 1, RADAR_USING = 3 }, val = { ROE = { WEAPON_HOLD = 4 }, REACTION_ON_THREAT = { EVADE_FIRE = 2 }, RADAR_USING = { NEVER = 0, FOR_CONTINUOUS_SEARCH = 3 } } } } }
Group = { Category = { AIRPLANE = 0 } }; Object = { Category = { UNIT = 1 }, getCategory = function(o) return o.cat end }
Unit = { Category = { AIRPLANE = 0, HELICOPTER = 1, GROUND_UNIT = 2 } }; Airbase = { Category = { AIRDROME = 0, HELIPAD = 1 } }
coalition = { side = { NEUTRAL = 0, RED = 1, BLUE = 2 } }; GROUPS, PLAYERS, BASES, PANELS, SEEN = {}, { {}, {} }, {}, {}, {}
function unit(id, ty, side, x, y, z, player, ucat)
	local u = { cat = 1, live = true }
	function u:isExist() return self.live end function u:getLife() return 10 end function u:getTypeName() return ty end function u:getID() return id end
	function u:getPoint() return { x = x, y = y, z = z } end function u:getPosition() return { x = { x = 0, y = 0, z = 1 } } end function u:getCoalition() return side end
	function u:getPlayerName() return player end function u:getDesc() return { category = ucat or 0 } end function u:getGroup() return self.g end
	local g = { u = u }; u.g = g
	function g:isExist() return u.live end function g:getUnit() return u end function g:getUnits() return { u } end function g:getID() return id + 100 end
	local c = {}; function g:getController() return c end
	function c:setTask(t) TASKS[#TASKS + 1] = t end function c:setOption(k, v) OPTS[k] = v end function c:setCommand(t) CMDS[#CMDS + 1] = t end function c:getDetectedTargets() return SEEN end
	return u
end
function coalition.getGroups(s) local t = {} for _, u in ipairs(GROUPS) do if u:getCoalition() == s then t[#t + 1] = u.g end end return t end
function coalition.getPlayers(s) return PLAYERS[s] end function coalition.getAirbases() return BASES end
world = { getMarkPanels = function() return PANELS end }
trigger = { action = { outTextForGroup = function(g, t) OUT[#OUT + 1] = t end, markToGroup = function(id, t) MARKS[id] = t end, removeMark = function(id) MARKS[id] = nil end } }
missionCommands = { addSubMenuForGroup = function(g, n) MENU[#MENU + 1] = n return n end, addCommandForGroup = function(g, n, p, f, a) FN[n] = function() f(a) end end }
timer = { getTime = function() return 0 end, scheduleFunction = function(f, a, t) WATCH = f end }
math.atan2 = math.atan2 or function(y, x) return math.atan(y, x) end
me = unit(1, "Su-57", 1, 0, 7000, 0, "Pilot"); s70 = unit(2, "S-70", 1, -300, 7000, 300); GROUPS = { me, s70 }; PLAYERS[1] = { me }
truck = unit(3, "Ural-375", 2, 10000, 0, 0, nil, 2); jet = unit(4, "F-15C", 2, 0, 8040, 20000); friend = unit(5, "Tor", 1, 0, 0, 0, nil, 2)
SEEN = { { object = truck, type = true }, { object = jet, type = false }, { object = friend, type = true }, { object = truck, type = true } }
'''
z = zipfile.ZipFile(MOD / "Missions/QuickStart/Su-57 Caucasus S-70 Wingman.miz"); m = LuaRuntime(); m.execute(z.read("mission").decode("utf-8")); tr = m.globals().mission.trig
L = LuaRuntime(); L.execute(SIM); g = L.globals(); L.execute("GOT = nil; function a_do_script(s) GOT = s end mission = { trig = { func = {} } }"); L.execute(tr.actions[len(tr.actions)])
src = read(MOD / "Missions/Scripts/s70_wingman.lua"); check("mission carries the script unchanged", g.GOT == src); L.execute(g.GOT)
used = set(re.findall(r'\b(?:missionCommands|M|trigger\.action|coalition|timer|world)\.(\w+)\(', src)); print("      DCS functions used:", ", ".join(sorted(used)))
out = lambda: g.OUT[len(g.OUT)]; task = lambda: g.TASKS[len(g.TASKS)]
t2 = g.WATCH(None, 100); check("menu appears for the pilot", "S-70 Okhotnik" in g.MENU.values() and t2 == 115)
check("calls new contacts once, enemies only", "Ural-375  000 deg  10 km  ground" in out() and "unknown  090 deg  20 km  8000 m" in out() and "Tor" not in out(), repr(out())); n = len(g.OUT); g.WATCH(None, 115); check("does not repeat them", len(g.OUT) == n)
g.FN["Join me"](); check("join", task().id == "Follow" and task().params.groupId == 101); check("weapons held, link on", g.OPTS[0] == 4 and g.CMDS[1].id == "EPLRS")
g.FN["Scout 30 km ahead"](); p = task().params; check("scout ahead along the nose (east here)", task().id == "Orbit" and abs(p.point.x) < 1 and abs(p.point.y - 30000) < 1)
g.FN["Hold here"](); check("hold", abs(task().params.point.x + 300) < 1 and task().params.altitude == 7000)
k = len(g.TASKS); g.FN['Go to my map marker "S70"'](); check("no marker: says so, keeps flying", len(g.TASKS) == k and "no marker" in out())
L.execute('PANELS = { { idx = 1, text = "S70", coalition = 2, pos = { x = 9, y = 0, z = 9 } }, { idx = 2, text = " s-70 ", coalition = 1, pos = { x = 5000, y = 0, z = 6000 } }, { idx = 3, text = "tank", pos = { x = 1, y = 0, z = 1 } } }')
g.FN['Go to my map marker "S70"'](); check("goes to the own side's marker", task().params.point.x == 5000 and task().params.point.y == 6000)
g.FN["Report contacts"](); g.FN["Report contacts"](); check("report and map marks, old marks removed", out().startswith("S-70: 2 contacts") and len(list(g.MARKS.keys())) == 2)
g.FN["Radar off"](); check("radar off", g.OPTS[3] == 0); g.FN["Radar on"](); check("radar on", g.OPTS[3] == 3)
g.FN["Return to base"](); check("no airfield: says so", "no friendly airfield" in out())
L.execute('BASES = { { getDesc = function() return { category = 0 } end, getPoint = function() return { x = 1, y = 20, z = 2 } end, getID = function() return 15 end, getName = function() return "Krymsk" end } }')
g.FN["Return to base"](); q = task().params.route.points; check("lands at the nearest airfield", q[2].type == "Land" and q[2].airdromeId == 15)
L.execute("s70.live = false"); g.FN["Join me"](); check("lost aircraft: says so", "no contact" in out()); g.WATCH(None, 200)
print("s70 test:", "FAIL" if fails else "PASS"); sys.exit(bool(fails))
