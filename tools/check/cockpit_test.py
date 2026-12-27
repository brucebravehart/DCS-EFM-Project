"""Offline cockpit-Lua harness (roadmap T-7): runs the device scripts in SU57/Cockpit/Scripts/Systems against stubs of
the DCS cockpit API and checks what they publish. It proves our own logic, not how DCS itself behaves.

    python tools/check/cockpit_test.py          # exit 0 = pass
"""
import os, sys
from pathlib import Path
from lupa import LuaRuntime

SCRIPTS = Path(__file__).resolve().parents[2] / "SU57" / "Cockpit" / "Scripts"
STUB = r'''
PV, msgs, played, looping, dispatched, calls = {}, {}, {}, {}, {}, {}
ARGS, STATIONS = {}, {}
LockOn_Options = { script_path = SCRIPTS, common_script_path = SCRIPTS, init_conditions = { birth_place = "AIR_HOT" } }
function get_param_handle(n) return { get = function() return PV[n] or 0 end, set = function(_, v) PV[n] = v end } end
local dev = setmetatable({}, { __index = function(_, name) return function(_, ...)
	calls[#calls + 1] = name .. "(" .. table.concat((function(...) local t = {} for i, v in ipairs({ ... }) do t[i] = tostring(v) end return t end)(...), ",") .. ")"
	if name == "get_station_info" then return STATIONS[(...) + 1] or { count = 0, CLSID = "" } end
	if name == "launch_station" or name == "emergency_jettison" then local s = STATIONS[(...) + 1]; if s then s.count = 0 end end
	return 0
end end })
function GetSelf() return dev end
function GetDevice() return dev end
function get_aircraft_type() return "Su-57" end
function make_default_activity() end
function set_aircraft_draw_argument_value() end
function get_aircraft_draw_argument_value(n) return ARGS[n] or 0 end
function get_cockpit_draw_argument_value() return 0 end
function print_message_to_user(t) msgs[#msgs + 1] = t end
function dispatch_action(_, c) dispatched[#dispatched + 1] = c end
function get_plugin_option_value() return nil end
function get_aircraft_property() return nil end
function get_absolute_model_time() return 9 * 3600 + 15 * 60 + 7 end
function create_sound_host() return { create_sound = function(_, n) return {
	play_once = function() played[#played + 1] = n end, play_continue = function() looping[n] = true end,
	stop = function() looping[n] = nil end, is_playing = function() return looping[n] ~= nil end } end } end
OWN = { 0, 0, 0, 0, 0, 0 }
function get_base_data() return { getSelfCoordinates = function() return OWN[1], OWN[2], OWN[3] end,
	getSelfVelocity = function() return OWN[4], OWN[5], OWN[6] end, getPitch = function() return 0 end, getRoll = function() return 0 end } end
function get_mission_route() return { { x = 10000, y = 0 }, { x = 0, y = 30000 }, { x = -5000, y = 5000 } } end
function get_terrain_related_data(k) if k == "Airdromes" then return { { reference_point = { x = 5000, y = -5000 } } } end end
function steps(n) for _ = 1, n do update() end end
function press(c) SetCommand(device_commands[c], 1) end
function release_key(c) SetCommand(device_commands[c], 0) end
'''
FAB500, R77, R73 = ("{37DCC01E-9E02-432F-B61D-10C166CA2798}", "{B4C01D60-A8A3-4237-BD72-CA7655BC0FE9}",
                    "{FBC29BFE-3D24-4C64-B81D-941239D12249}")
fails = 0


def check(name, got, want, tol=None):
    global fails
    ok = got == want if tol is None else (got is not None and abs(got - want) <= tol)
    fails += not ok
    print(f"{'ok  ' if ok else 'FAIL'}  {name}: {got}" + ("" if ok else f" (want {want})"))


class Dev:
    """One device script in its own Lua state."""
    def __init__(self, script, setup=""):
        self.lua = LuaRuntime()
        self.lua.execute(f"SCRIPTS = [[{SCRIPTS.as_posix()}/]]\n" + STUB)
        self("dofile(SCRIPTS .. 'command_defs.lua'); dofile(SCRIPTS .. 'devices.lua')")
        self(setup)
        self(f"dofile(SCRIPTS .. 'Systems/{script}')")
        self("if post_initialize then post_initialize() end")

    def __call__(self, code): self.lua.execute(code)
    def p(self, name): return self.lua.globals().PV[name]
    def list(self, name): return list(self.lua.globals()[name].values())


def test_warning():
    d = Dev("warning_system.lua", "PV.ELEC_DC = 1; PV.ELEC_AC = 1; PV.FM_FAIL_ENG_L = 1; PV.FM_FUEL = 5000; PV.FM_RPM_L = 80;"
            "PV.FM_RPM_R = 80; PV.ELEC_GEN_L = 1; PV.ELEC_GEN_R = 1")
    d("steps(20)")
    check("left engine failure: one pilot message", len(d.list("msgs")), 1)


def test_eject():
    d = Dev("flight_aids.lua", "PV.ELEC_DC = 1"); d("press('EjectHold'); steps(60)")
    check("eject key held: eject command three times", d.list("dispatched"), [83, 83, 83])
    d = Dev("flight_aids.lua", "PV.ELEC_DC = 1"); d("press('EjectHold'); steps(5); release_key('EjectHold'); steps(60)")
    check("eject key tapped: nothing", d.list("dispatched"), [])


def test_hmd():
    d = Dev("hmd.lua", "PV.ELEC_AC = 1")
    d("SetCommand(2142, 0); SetCommand(2143, 0); steps(2)"); check("HMD hidden over the HUD", d.p("HMD_VIS"), 0)
    d("SetCommand(2142, 0.5); steps(2)"); check("HMD shown to the side", d.p("HMD_VIS"), 1)


def test_radar():
    d = Dev("radar.lua", """PV.ELEC_AC = 1; PV.ELEC_DC = 1; PV.FM_ALT = 6000; PV.FM_TAS = 900; PV.FM_MACH = 0.85; PV.HUD_WPN_TYPE = 1
        local function c(i, r, az, vx, vz, fr) local p = "RADAR_CONTACT_0" .. i .. "_"
            PV[p .. "RANGE"], PV[p .. "AZIMUTH"], PV[p .. "ELEVATION"], PV[p .. "VX"], PV[p .. "VZ"], PV[p .. "FRIENDLY"] = r, az, 0, vx, vz, fr end
        c(1, 30000, 0.1, -250, 0, 0); c(2, 50000, -1.5, 0, 200, 1)
        function tick() PV.RADAR_CONTACT_01_RANGE = PV.RADAR_CONTACT_01_RANGE - 20; PV.RADAR_CONTACT_02_RANGE = PV.RADAR_CONTACT_02_RANGE + 5; update() end""")
    d("for _ = 1, 5 do tick() end")
    check("nose array sees one contact", d.p("RDR_COUNT"), 1); check("hostile IFF", d.p("RDR_C1_IFF"), 2)
    d("press('RadarArrays'); tick()")
    check("cheek arrays add the contact at 86 deg", d.p("RDR_COUNT"), 2); check("friendly IFF", d.p("RDR_C2_IFF"), 1)
    d("press('RadarNext'); tick(); tick()")
    check("lock command pair", d.list("dispatched"), [509, 510])
    d("PV.RADAR_STT_RANGE = PV.RADAR_CONTACT_01_RANGE; PV.RADAR_STT_AZIMUTH = 0.1; PV.RADAR_STT_ELEVATION = 0.02; tick(); tick()")
    check("locked", d.p("RDR_LOCK"), 1); check("R-77 in range at 30 km head-on", d.p("RDR_IN_ZONE") > 0, True)
    check("HUD box at the target azimuth", d.p("HUD_TD_X"), 0.75, 0.03)


def test_mission_route():
    d = Dev("map.lua", "PV.ELEC_AC = 1; PV.NAV_WP = 2"); d("steps(2)"); check("map shows waypoint 2 as steerpoint", d.p("MAP_WP2_SP"), 1)
    d = Dev("nav.lua", "PV.ELEC_DC = 1; LockOn_Options.init_conditions.birth_place = 'GROUND_COLD'")
    d("steps(450)"); check("INS half aligned after 45 s: no steering", (d.p("INS_PCT"), d.p("NAV_VALID")), (50, 0))
    d("steps(460)"); check("INS aligned after 90 s", (d.p("INS_OK"), d.p("NAV_VALID")), (1, 1))
    d = Dev("nav.lua", "PV.ELEC_DC = 1; OWN = { 0, 3000, 0, 200, 0, 0 }; local old = get_terrain_related_data; "
            "BCN = os.tmpname(); local f = io.open(BCN, 'w'); f:write([[beacons = {"
            " { type = BEACON_TYPE_TACAN, callsign = 'AAA', channel = 31, position = { 0, 10, 50000 } },"
            " { type = BEACON_TYPE_RSBN, callsign = 'BBB', position = { 20000, 10, 0 } },"
            " { type = BEACON_TYPE_TACAN, callsign = 'FAR', channel = 5, position = { 390000, 10, 0 } } }]]); f:close(); "
            "function get_terrain_related_data(k) if k == 'beacons' then return BCN end return old(k) end")
    d("steps(2)"); check("nearest beacon picked", (d.p("BCN_NAME"), d.p("BCN_RANGE_KM")), ("BBB", 20))
    d("press('TacanNext'); steps(1)"); check("next beacon: TACAN 31, east", (d.p("BCN_NAME"), d.p("BCN_CH"), d.p("BCN_BRG")), ("AAA", 31, 90))
    d("press('TacanNext'); steps(1)"); check("beyond line of sight left out, wraps", d.p("BCN_NAME"), "BBB")
    d("press('TacanPrev'); steps(1)"); check("previous wraps back", d.p("BCN_NAME"), "AAA")
    d = Dev("nav.lua", "PV.ELEC_DC = 1"); d("steps(1)")
    check("clock 09:15:07", (d.p("CLOCK_H"), d.p("CLOCK_M"), d.p("CLOCK_S")), (9, 15, 7))
    d("press('Stopwatch'); steps(650)"); check("stopwatch 65 s", (d.p("SW_VIS"), d.p("SW_M"), d.p("SW_S")), (1, 1, 5))
    d("press('Stopwatch'); steps(50)"); check("stopwatch stopped", (d.p("SW_M"), d.p("SW_S")), (1, 5))
    d("press('Stopwatch'); steps(1)"); check("stopwatch reset and hidden", (d.p("SW_VIS"), d.p("SW_M"), d.p("SW_S")), (0, 0, 0))


LOAD = "\n".join([f"for _, n in ipairs({{5, 6, 7, 8}}) do STATIONS[n] = {{ count = 1, CLSID = '{FAB500}' }} end",
                  f"STATIONS[4] = {{ count = 1, CLSID = '{R73}' }}; STATIONS[2] = {{ count = 1, CLSID = '{R77}' }}",
                  "PV.ELEC_DC = 1; PV.FM_AGL = 1500; PV.FM_PITCH = -44; OWN = { 0, 1500, 0, 177, -177, 0 }"])


def launched(d): return [c for c in d.list("calls") if c.startswith(("launch_station", "emergency_jettison"))]


def test_weapons():
    d = Dev("weapon_system.lua", LOAD)
    d("steps(3)"); check("no pipper in AA mode", d.p("HUD_CCIP_VIS"), 0)
    check("stores page codes", [d.p(f"WPN_ST{n}_TYPE") for n in (1, 2, 4, 5)], [0, 1, 2, 5])
    d("SetCommand(device_commands.WeaponMode, 0.5); steps(3)"); check("AG picks the first bomb", d.p("WPN_SELECTED"), 5)
    check("no pipper with master arm safe", d.p("HUD_CCIP_VIS"), 0)
    d("press('WeaponRelease'); steps(30)"); check("safe: nothing leaves", launched(d), [])
    d("press('MasterArm'); steps(3)")
    check("pipper shown, HUD type FAB-500", (d.p("HUD_CCIP_VIS"), d.p("HUD_WPN_TYPE"), d.p("HUD_WPN_COUNT")), (1, 5, 4))
    check("pipper inside the HUD in a 45 deg dive at 1500 m", (d.p("HUD_CCIP_OFF"), -0.78 < d.p("HUD_CCIP_Y") < 0), (0, True))
    check("ground distance, km", d.p("HUD_CCIP_KM"), 1.25, 0.15)
    d("press('WeaponRelease'); steps(5)"); check("bay opens first", (d.p("WPN_BAY_MAIN_CMD"), launched(d)), (1, []))
    d("PV.FM_BAY_MAIN = 1; steps(1)"); check("bomb leaves station 5 with the doors open", launched(d), ["launch_station(4)"])
    check("release thump", d.p("SND_RELEASE"), 1)
    d("steps(45)"); check("doors close after 2 s", d.p("WPN_BAY_MAIN_CMD"), 0)
    d("OWN = { 0, 3000, 0, 200, 0, 0 }; PV.FM_PITCH = 0; PV.FM_AGL = 3000; PV.FM_BAY_MAIN = 0; steps(3)")
    check("level flight: pipper held at the HUD edge", (d.p("HUD_CCIP_OFF"), round(d.p("HUD_CCIP_Y"), 2)), (1, -0.78))
    d("PV.FM_WOW = 1; press('JettisonSel'); PV.FM_BAY_MAIN = 1; steps(3)"); check("no jettison on the ground", len(launched(d)), 1)
    d("PV.FM_WOW = 0; release_key('MasterArm'); press('JettisonSel'); steps(2)")
    check("selective jettison, arm safe: only station 6", launched(d)[1:], ["emergency_jettison(5)"])


def test_auto_release():
    d = Dev("weapon_system.lua", LOAD)
    d("""SetCommand(device_commands.WeaponMode, 0.5); press('MasterArm'); PV.FM_PITCH = 0; PV.FM_AGL = 3000; OWN = { 0, 3000, 0, 200, 0, 0 }
         PV.NAV_VALID = 1; PV.NAV_BRG = 0; PV.NAV_RANGE_KM = 12
         function fly(n) for _ = 1, n do OWN[1] = OWN[1] + 10; PV.FM_BAY_MAIN = math.max(0, math.min(1, (PV.FM_BAY_MAIN or 0) + ((PV.WPN_BAY_MAIN_CMD or 0) > 0.5 and 0.056 or -0.056))); update() end end
         function fly_to_drop() for i = 1, 2000 do fly(1); for _, c in ipairs(calls) do if c:find('launch_station') then return end end end end""")
    d("fly(2)"); check("cross to mark with, no mark", (d.p("HUD_SIGHT_VIS"), d.p("HUD_MARK_VIS")), (1, 0))
    d("press('MarkPoint'); fly(2)"); check("steerpoint marked", (d.p("HUD_MARK_VIS"), d.p("HUD_CCRP_VIS"), d.p("HUD_CCIP_VIS")), (1, 1, 0))
    d("press('WeaponRelease'); fly(20)"); check("button held: waits, doors shut", (launched(d), d.p("WPN_BAY_MAIN_CMD"), d.p("HUD_CCRP_ON")), ([], 0, 1))
    d("fly_to_drop(); X = OWN[1]; dofile(SCRIPTS .. 'Systems/ballistics.lua'); IX = BALL.impact(BALL.BOMBS.FAB500, X, 3000, 0, 200, 0, 0, function() return 0 end)")
    check("one bomb, and it lands on the mark", launched(d), ["launch_station(4)"]); check("miss distance", d.lua.globals().IX, 12020, 6)     # marked from x = 20 m
    d("fly(45)"); check("doors close again", d.p("WPN_BAY_MAIN_CMD"), 0); check("only one bomb per press", len(launched(d)), 1)
    d("press('MarkClear'); fly(3)"); check("mark cleared: pipper back", (d.p("HUD_MARK_VIS"), d.p("HUD_CCIP_VIS")), (0, 1))
    d("PV.FM_PITCH = -20; press('MarkSight'); fly(1)"); check("mark under the cross", abs(d.p("HUD_MARK_X")) + abs(d.p("HUD_MARK_Y") + 0.346), 0, 0.02)
    d("OWN[3] = 5000; press('WeaponRelease'); fly(1500)"); check("mark far off the track: nothing dropped", len(launched(d)), 1)
    d = Dev("weapon_system.lua", "PV.ELEC_DC = 1; STATIONS[3] = { count = 1, CLSID = '{4D13E282-DF46-4B23-864A-A9423DFDE504}' }; STATIONS[2] = { count = 1, CLSID = '{KAB_500S_LOADOUT}' }")
    d("SetCommand(device_commands.WeaponMode, 0.5); press('MasterArm'); steps(2); press('WeaponRelease'); steps(2)")
    check("Kh-31A without a lock stays; KAB is not selectable", (launched(d), d.p("WPN_SELECTED"), d.p("HUD_WPN_TYPE")), ([], 3, 12))
    d("PV.RDR_LOCK = 1; PV.RDR_MODE = 3; press('WeaponRelease'); steps(2)"); check("Kh-31A with a ship locked", launched(d), ["launch_station(2)"])
    d = Dev("weapon_system.lua", "PV.ELEC_DC = 1"); d("press('ECMAuto'); steps(3)"); check("automatic jammer: silent", (d.p("ECM_AUTO"), d.p("ECM_ON")), (1, 0))
    d("PV.RWR_LOCK = 1; steps(2)"); check("locked: jams", d.p("ECM_ON"), 1)
    d("PV.RWR_LOCK = 0; steps(100)"); check("5 s later still on", d.p("ECM_ON"), 1); d("steps(110)"); check("then silent again", d.p("ECM_ON"), 0)


def test_systems():
    d = Dev("engine_apu.lua", "PV.ELEC_DC = 1"); d("steps(1)")
    check("hot start: both engines fed", (d.p("ENG_FUEL_CUT_L"), d.p("ENG_FUEL_CUT_R")), (0, 0))
    d("release_key('FuelPumpL'); steps(1)"); check("left pump off: left engine starves", d.p("ENG_FUEL_CUT_L"), 1)
    d("press('Crossfeed'); steps(1)"); check("crossfeed feeds it again", d.p("ENG_FUEL_CUT_L"), 0)
    d("press('ProbeToggle'); release_key('ProbeToggle'); steps(1)"); check("probe key out", d.p("PROBE_CMD"), 1)
    d("press('ProbeToggle'); steps(1)"); check("probe key in", d.p("PROBE_CMD"), 0)
    d("press('FireHandleR'); steps(1)"); check("fire handle", (d.p("FIRE_HANDLE_L"), d.p("FIRE_HANDLE_R")), (0, 1))
    d("press('FuelDump'); steps(1); PV.ELEC_DC = 0; steps(1)"); check("dump needs power", d.p("FUEL_DUMP_CMD"), 0)
    d = Dev("gear_system.lua"); d("press('EmergGear')"); check("emergency gear command", d.p("GEAR_EMERG_CMD"), 1)
    d = Dev("flight_aids.lua", "PV.ELEC_DC = 1"); d("SetCommand(device_commands.BingoKnob, 0.3); steps(1)")
    check("bingo knob", d.p("BINGO_KG"), 3000)
    ok = "PV.ELEC_DC = 1; PV.FM_HYD1 = 1; PV.FM_HYD2 = 1; PV.FM_OXY_S = 600; PV.FM_FUEL = 5000; "
    d = Dev("warning_system.lua", ok + "PV.FM_FIRE_R = 1"); d("steps(20)")
    check("engine fire: warning on the caution page and lamp", (d.p("CAUT_2"), d.p("LAMP_FIRE_R"), d.p("CAUT_COUNT")), (2, 1, 1))
    d = Dev("warning_system.lua", ok + "PV.FM_FAIL_HYD2 = 1; PV.FM_OXY_S = 300"); d("steps(20)")
    check("hydraulics 2 and oxygen cautions", (d.p("CAUT_6"), d.p("CAUT_14"), d.p("CAUT_15")), (0, 1, 1))
    d = Dev("rwr.lua", "PV.ELEC_AC = 1; PV.RWR_CONTACT_01_POWER = 0.5; PV.RWR_CONTACT_01_SIGNAL = 2"); d("update()")
    check("RWR contact", (d.p("RWR_COUNT"), d.p("RWR_LOCK")), (1, 1))
    d("release_key('RWRPower'); update()"); check("RWR switched off", (d.p("RWR_COUNT"), d.p("RWR_OFF")), (0, 1))
    d = Dev("mfi_common.lua", "SIDE = 'L'; PV.ELEC_AC = 1"); d("SetCommand(device_commands.MFILSelect, 0.8); SetCommand(device_commands.MFILSelect, 0); update()")
    check("direct page key: radar", d.p("MFI_L_PAGE"), 7)
    d = Dev("hud.lua", "PV.ELEC_AC = 1; PV.FM_IAS = 1000; PV.FM_ALT = 1000; function get_plugin_option_value(_, n) return n == 'units' and 2 or nil end")
    d("update()"); check("imperial units", (round(d.p("DISP_IAS")), round(d.p("DISP_ALT"))), (540, 3281))
    d = Dev("weapon_system.lua", "PV.ELEC_DC = 1"); d("SetCommand(84, 1); steps(40); SetCommand(85, 1); steps(5)")
    check("2 s of gun fire", d.p("GUN_ROUNDS"), 100)
    d("CockpitEvent('WeaponRearmComplete'); steps(1)"); check("rearmed", d.p("GUN_ROUNDS"), 150)


def test_inputs():
    """Loads the input profiles as DCS does (default.lua in an environment with DCS's helper functions)."""
    inp = SCRIPTS.parents[1] / "Input" / "Su-57"
    for dev_name in ("joystick", "keyboard"):
        lua = LuaRuntime(); g = lua.globals()
        lua.execute("""_ = function(s) return s end; iCommandToggleMirrors = 1625
            external_profile = function() return { keyCommands = {}, axisCommands = { { action = 2001 } } } end
            defaultDeviceAssignmentFor = function(w) return ({ roll = { { key = "JOY_X" } }, pitch = { { key = "JOY_Y" } }, rudder = { { key = "JOY_RZ" } } })[w] end
            MultiEngineDefaultDeviceAssignmentForThrust = function() return { { key = "JOY_Z" } } end""")
        g.folder = (inp / dev_name).as_posix() + "/"
        res = lua.execute(f"local env = setmetatable({{}}, {{ __index = _G }}); return assert(loadfile([[{(inp / dev_name / 'default.lua').as_posix()}]], 't', env))()")
        axes = {a.action: (a.combos and a.combos[1].key) for a in res.axisCommands.values()}
        if dev_name == "joystick":
            check("pitch, roll, rudder, thrust bound by default", [axes.get(n) for n in (2001, 2002, 2003, 2004)], ["JOY_Y", "JOY_X", "JOY_RZ", "JOY_Z"])
            src = (SCRIPTS.parents[2] / "SU57_EFM" / "src" / "Inputs.h").read_text(encoding="utf-8")
            check("every custom axis id is known to the flight model", [a.action for a in res.axisCommands.values() if a.action > 3000 and not a.cockpit_device_id and str(a.action) not in src], [])
        else:
            check("keyboard profile adds no axes", len([a for a in axes if a > 2000]), 0)
            used, dup = {}, []
            for c in res.keyCommands.values():
                if c.combos:
                    k = (c.combos[1].key, tuple(sorted(c.combos[1].reformers.values())) if c.combos[1].reformers else ())
                    if k in used: dup.append((k, used[k], c.name))
                    used[k] = c.name
            check("no two commands on one key", dup, [])


DCS_INPUT = os.path.join(os.environ.get("DCS_DIR", "D:/Eagle Dynamics/DCS World"), "")


def load_inputs(kind, device):
    """The finished profile of one device on top of DCS's own common profile."""
    inp = SCRIPTS.parents[1] / "Input" / "Su-57"; lua = LuaRuntime(encoding="latin-1"); g = lua.globals(); g.folder = (inp / kind).as_posix() + "/"; g.deviceName = device; g.DCS = DCS_INPUT
    lua.execute("""_ = function(s) return s end; setmetatable(_G, { __index = function(_, k) if type(k) == "string" and k:match("^iCommand") then return k end end })
        function join(a, b) for _, v in ipairs(b) do a[#a + 1] = v end return a end
        function external_profile(f) return dofile(DCS .. f) end; function ignore_features() end; function defaultFFB() end
        function defaultDeviceAssignmentFor(w) return ({ roll = { { key = "JOY_X" } }, pitch = { { key = "JOY_Y" } }, fire = { { key = "JOY_BTN1" } } })[w] end
        function MultiEngineDefaultDeviceAssignmentForThrust() return { { key = "JOY_Z" } } end""")
    return lua.execute(f"return dofile([[{(inp / kind / 'default.lua').as_posix()}]])")


def doubles(commands):
    used, dup = {}, []
    for c in commands.values():
        for cb in (c.combos.values() if c.combos else ()):
            k = "+".join(sorted((cb.reformers or {}).values()) if cb.reformers else []) + " " + str(cb.key)
            if k in used and used[k] != c.name: dup.append((k, used[k], c.name))
            used[k] = c.name
    return dup, used


def test_inputs_with_dcs():
    if not os.path.isdir(DCS_INPUT + "Config/Input"): print("note  no DCS here: key conflicts with its common profile not checked"); return
    kb = load_inputs("keyboard", "Keyboard").keyCommands; check("DCS's common profile is in", any(c.name == "F2 Aircraft view" for c in kb.values()), True)
    check("keyboard: no key also used by DCS's common profile", doubles(kb)[0], [])
    lay = LuaRuntime().execute((SCRIPTS.parents[1] / "Input" / "Su-57" / "stick_layouts.lua").read_text(encoding="utf-8"))
    for dev, l in lay.items():
        res = load_inputs("joystick", dev + " {A8B840B0-520E-11ec-8001-444553540000}"); d1, keys = doubles(res.keyCommands); d2, axes = doubles(res.axisCommands)
        miss = [(k, n) for part, got in ((l["keys"], keys), (l.axes, axes)) for k, n in part.items() if n and got.get(" " + k) != n]
        check(f"{dev}: every default is on its control, none twice", (miss, d1, d2), ([], [], []))
    keys = doubles(load_inputs("joystick", "Some Stick {1}").keyCommands)[1]; check("unknown stick: trigger releases weapons", keys.get(" JOY_BTN1"), "Weapon Release")


def test_switch_keys():
    d = Dev("lights.lua", "PV.ELEC_DC = 1"); k = "SetCommand(device_commands.%s, 1); SetCommand(device_commands.%s, 0); update()"
    d(k % (("PanelLightsCycle",) * 2)); a = d.p("PANEL_LIGHTS"); d(k % (("PanelLightsCycle",) * 2)); b = d.p("PANEL_LIGHTS"); d(k % (("PanelLightsCycle",) * 2)); check("panel light key: dim, bright, off", (a, b, d.p("PANEL_LIGHTS")), (0.5, 1, 0))
    d = Dev("engine_apu.lua", "LockOn_Options.init_conditions = { birth_place = 'GROUND_COLD' }"); d("post_initialize(); " + k % (("PumpsToggle",) * 2)); check("one key, both fuel pumps", (d.p("ENG_PUMP_L"), d.p("ENG_PUMP_R")), (1, 1))
    d("SetCommand(device_commands.FuelPumpL, 0); " + k % (("PumpsToggle",) * 2)); check("pumps follow the left switch", (d.p("ENG_PUMP_L"), d.p("ENG_PUMP_R")), (1, 1))
    d = Dev("radar.lua", "PV.ELEC_AC = 1"); d("SetCommand(device_commands.RadarCurYAxis, -1); SetCommand(device_commands.RadarCurXAxis, 0.05); steps(10)")
    check("mini-stick forward moves the cursor away, dead zone holds", (d.p("RDR_CUR_Y") > 0.3, d.p("RDR_CUR_X")), (True, 0))


def test_mech_sounds():
    d = Dev("mech_sounds.lua", "PV.FM_GEAR = 1"); gear = "Aircrafts/SU57/su57_mech_gear"
    d("steps(30)"); check("silent when nothing moves", (d.list("played"), list(d.lua.globals().looping)), ([], []))
    d("for k = 1, 10 do PV.FM_GEAR = 1 - k / 10; update() end"); check("gear loop while moving", d.lua.globals().looping[gear], True)
    d("steps(6)"); check("loop stops, one thump", (d.lua.globals().looping[gear], d.list("played")), (None, ["Aircrafts/SU57/su57_mech_thump"]))
    d("PV.SND_RELEASE = 1; update(); steps(3)"); check("store release thump once", d.list("played")[1:], ["Aircrafts/SU57/su57_mech_release"])
    L = d.lua.globals().looping; wind, roll, buf = ("Aircrafts/SU57/su57_" + n for n in ("air_wind", "gear_roll", "air_buffet"))
    check("slow and smooth: no airflow sounds", (L[wind], L[roll], L[buf]), (None, None, None))
    d("PV.FM_IAS = 900; PV.FM_BUFFET = 0.6; steps(20)"); check("fast with buffet: wind and buffet", (L[wind], L[roll], L[buf]), (True, None, True))
    d("PV.FM_IAS = 200; PV.FM_TAS = 200; PV.FM_WOW = 1; steps(60)"); check("ground roll: wheels only", (L[wind], L[roll], L[buf]), (None, True, None))


def test_sensors():
    on = "PV.ELEC_AC = 1; PV.MAP_RANGE_KM = 40; PV.NAT_MWS_STATE = 1; PV.NAT_DL_STATE = 1; PV.NAT_IRST_STATE = 1;"
    snd = "Aircrafts/SU57/su57_mws"
    d = Dev("sensors.lua", on); d("steps(3)")
    check("sensors on at start", [d.p("NAT_MWS"), d.p("NAT_DL"), d.p("NAT_IRST")], [1, 2, 1])
    check("quiet without a missile", (d.p("MWS_CLOSE"), d.lua.globals().looping[snd]), (0, None))
    d("PV.MWS_T1_VIS = 1; PV.MWS_T1_REL = math.rad(90); PV.MWS_T1_TGO = 20; steps(1)")
    check("missile from the right: 3 o'clock, right side", (d.p("MWS_CLOCK"), d.p("MWS_S1_X") > 0.5), (3, True))
    check("20 s away: alarm, no flares yet", (d.lua.globals().looping[snd], d.p("MWS_CLOSE")), (True, 0))
    d("PV.MWS_T1_REL = math.rad(-2); PV.MWS_T1_TGO = 8; steps(1)")
    check("8 s away from ahead: 12 o'clock, dispense", (d.p("MWS_CLOCK"), d.p("MWS_CLOSE")), (12, 1))
    d("PV.MWS_T1_VIS = 0; steps(1)"); check("missile gone: silent", (d.lua.globals().looping[snd], d.p("MWS_CLOSE")), (None, 0))
    d("PV.RWR_OFF = 1; steps(1)"); check("warning suite switched off", (d.p("NAT_MWS"), d.p("SENS_MWS")), (0, 1))
    d("PV.DL_T1_VIS = 1; PV.DL_T1_N = 20000; PV.DL_T1_E = 0; PV.DL_T1_IFF = 1; PV.DL_T1_HDG = math.pi / 2; PV.FM_HEADING = 0; steps(1)")
    check("link track 20 km north at half scale", d.p("DL_S1_Y"), 0.36, 0.01); check("flying east", d.p("DL_S1_DIR"), 90, 0.1)
    d("PV.RDR_C1_VIS = 1; PV.RDR_C1_R = 20500; PV.RDR_C1_AZ = 0.02; steps(1)"); check("own radar sees it too: drawn once", d.p("DL_S1_VIS"), 0)
    d("press('DatalinkMode'); steps(1)"); check("data link receive only", (d.p("NAT_DL"), d.p("SENS_DL")), (1, 4))
    d("PV.IRST_T1_VIS = 1; PV.IRST_T1_AZ = 0.065; PV.IRST_T1_EL = -0.013; steps(1)")
    check("IRST contact on the HUD", d.p("IRST_S1_HX"), 0.5, 1e-6); check("IRST strobe", d.p("IRST_S1_DEG"), 3.724, 0.01)
    d("PV.NAT_IRST_STATE = 2; steps(100)"); check("other DCS version: N/A, one message", (d.p("SENS_IRST"), len(d.list("msgs"))), (3, 1))
    d("PV.ELEC_AC = 0; steps(1)"); check("no power: all off", [d.p("NAT_MWS"), d.p("NAT_DL"), d.p("NAT_IRST")], [0, 0, 0])
    d = Dev("sensors.lua", "SU57_FEATURES = {};" + on); d("steps(3)")
    check("switched off in features.lua", [d.p("NAT_MWS"), d.p("NAT_DL"), d.p("NAT_IRST"), d.p("SENS_DL")], [0, 0, 0, 0])
    d = Dev("weapon_system.lua", "PV.ELEC_DC = 1; PV.ELEC_AC = 1"); d("steps(5)")


for t in (test_sensors, test_warning, test_eject, test_hmd, test_radar, test_mission_route, test_weapons, test_auto_release, test_systems, test_inputs, test_inputs_with_dcs, test_switch_keys, test_mech_sounds):
    print(f"-- {t.__name__[5:]}"); t()
print("cockpit test:", "PASS" if not fails else f"{fails} FAILED")
sys.exit(bool(fails))
