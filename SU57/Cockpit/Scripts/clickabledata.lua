-- 69 clickables, connectors PNT_100 .. PNT_185 (needs the Su-57 cockpit model to be clickable).
dofile(LockOn_Options.script_path .. "devices.lua")
dofile(LockOn_Options.script_path .. "command_defs.lua")
dofile(LockOn_Options.script_path .. "sounds.lua")   -- switch sound IDs (sounds_init.lua maps them to sdefs)
_ = _ or function(s) return s end   -- the cockpit Lua state has no translation function

class_type = class_type or { NULL = 0, BTN = 1, TUMB = 2, SNGBTN = 3, LEV = 4, MOVABLE_LEV = 5 }
cursor_mode = cursor_mode or { CUMODE_CLICKABLE = 0, CUMODE_CLICKABLE_AND_CAMERA = 1, CUMODE_CAMERA = 2 }
clickable_mode_initial_status = cursor_mode.CUMODE_CLICKABLE

local function sw2(hint, dev, cmd, arg)       -- two-position toggle switch
	return { class = { class_type.TUMB, class_type.TUMB }, hint = hint, device = dev,
	         action = { cmd, cmd }, arg = { arg, arg }, arg_value = { 1, -1 }, arg_lim = { { 0, 1 }, { 0, 1 } },
	         updatable = true, use_OBB = true, sound = { { SND_TOGGLE, SND_TOGGLE } } }
end
local function sw3(hint, dev, cmd, arg)       -- three-position switch: 0 / 0.5 / 1
	return { class = { class_type.TUMB, class_type.TUMB }, hint = hint, device = dev,
	         action = { cmd, cmd }, arg = { arg, arg }, arg_value = { 0.5, -0.5 }, arg_lim = { { 0, 1 }, { 0, 1 } },
	         updatable = true, use_OBB = true, sound = { { SND_TOGGLE, SND_TOGGLE } } }
end
local function btn(hint, dev, cmd, arg)       -- momentary push button
	return { class = { class_type.BTN }, hint = hint, device = dev, action = { cmd },
	         stop_action = { cmd }, arg = { arg }, arg_value = { 1 }, arg_lim = { { 0, 1 } }, use_release_message = { true },
	         updatable = true, use_OBB = true, sound = { { SND_PUSH }, { SND_RELEASE } } }
end
local function knob(hint, dev, cmd, arg)      -- continuous knob 0..1
	return { class = { class_type.LEV }, hint = hint, device = dev, action = { cmd },
	         arg = { arg }, arg_value = { 0.05 }, arg_lim = { { 0, 1 } }, updatable = true, use_OBB = true,
	         sound = { { SND_KNOB } } }
end

local D, C = devices, device_commands
elements = {}
-- Electric (3)
elements["PNT_100"] = sw2(_("Battery"),               D.ELECTRIC_SYSTEM, C.Battery, 100)
elements["PNT_101"] = sw2(_("Generator L"),           D.ELECTRIC_SYSTEM, C.GenL, 101)
elements["PNT_102"] = sw2(_("Generator R"),           D.ELECTRIC_SYSTEM, C.GenR, 102)
-- Engines / APU (7)
elements["PNT_105"] = sw2(_("APU"),                   D.ENGINE_APU, C.APU, 105)
elements["PNT_106"] = btn(_("Engine start L"),        D.ENGINE_APU, C.EngStartL, 106)
elements["PNT_107"] = btn(_("Engine start R"),        D.ENGINE_APU, C.EngStartR, 107)
elements["PNT_108"] = sw2(_("Fuel pump L"),           D.ENGINE_APU, C.FuelPumpL, 108)
elements["PNT_109"] = sw2(_("Fuel pump R"),           D.ENGINE_APU, C.FuelPumpR, 109)
elements["PNT_110"] = sw2(_("Engine master L"),       D.ENGINE_APU, C.EngMasterL, 110)
elements["PNT_111"] = sw2(_("Engine master R"),       D.ENGINE_APU, C.EngMasterR, 111)
-- FCS (3)
elements["PNT_115"] = sw3(_("FCS mode NORM / OVERRIDE / DIRECT"), D.FCS_PANEL, C.FCSMode, 115)
elements["PNT_116"] = btn(_("FCS reset"),             D.FCS_PANEL, C.FCSReset, 116)
elements["PNT_117"] = sw2(_("TVC enable"),            D.FCS_PANEL, C.TVCEnable, 117)
-- Gear / canopy (4)
elements["PNT_120"] = sw2(_("Landing gear lever"),    D.GEAR, C.GearLever, 120)
elements["PNT_120"].sound = { { SND_LEVER, SND_LEVER } }      -- heavier lever clunk
elements["PNT_121"] = sw2(_("Parking brake"),         D.GEAR, C.ParkingBrake, 121)
elements["PNT_122"] = sw2(_("Canopy open / close"),   D.GEAR, C.CanopySw, 122)
elements["PNT_123"] = sw2(_("Emergency gear extension"), D.GEAR, C.EmergGear, 123)
-- Lights (5)
elements["PNT_125"] = sw2(_("Navigation lights"),     D.LIGHTS, C.NavLights, 125)
elements["PNT_126"] = sw2(_("Anti-collision light"),  D.LIGHTS, C.AntiColl, 126)
elements["PNT_127"] = sw3(_("Landing / taxi light"),  D.LIGHTS, C.LandTaxi, 127)
elements["PNT_128"] = knob(_("Formation lights"),     D.LIGHTS, C.Formation, 128)
elements["PNT_129"] = knob(_("Panel lighting"),       D.LIGHTS, C.PanelLights, 129)
-- Weapons / countermeasures (6)
elements["PNT_135"] = sw2(_("Master arm"),            D.WEAPON_SYSTEM, C.MasterArm, 135)
elements["PNT_136"] = sw3(_("Weapon mode AA / AG / GUN"), D.WEAPON_SYSTEM, C.WeaponMode, 136)
elements["PNT_137"] = btn(_("Station step"),          D.WEAPON_SYSTEM, C.StationStep, 137)
elements["PNT_138"] = btn(_("Emergency jettison"),    D.WEAPON_SYSTEM, C.Jettison, 138)
elements["PNT_139"] = sw3(_("Countermeasures OFF / MAN / AUTO"), D.WEAPON_SYSTEM, C.CMMode, 139)
elements["PNT_140"] = btn(_("Countermeasures dispense"), D.WEAPON_SYSTEM, C.CMDispense, 140)
-- Displays (4)
elements["PNT_145"] = btn(_("MFI left page"),         D.MFI_L, C.MFILPage, 145)
elements["PNT_146"] = btn(_("MFI right page"),        D.MFI_R, C.MFIRPage, 146)
elements["PNT_147"] = knob(_("HUD brightness"),       D.HUD, C.HUDBright, 147)
elements["PNT_148"] = btn(_("HUD declutter"),         D.HUD, C.HUDMode, 148)
-- Radio channel selector, 20 detents of 0.05 (like the A-4E-C preset knob): arg 0 = channel 1, 0.95 = channel 20
elements["PNT_149"] = knob(_("Radio channel"),         D.RADIO_CTRL, C.RadioChanKnob, 149)
elements["PNT_149"].arg_lim = { { 0, 0.95 } }
-- Steerpoint selector (Systems/nav.lua): 0.05 per waypoint, waypoint 1 = departure point
elements["PNT_150"] = knob(_("Steerpoint"),            D.NAV, C.NavKnob, 150)
elements["PNT_150"].arg_lim = { { 0, 0.95 } }
-- Warnings (2)
elements["PNT_160"] = btn(_("Master caution reset"),  D.WARNING, C.MasterCaution, 160)
elements["PNT_161"] = btn(_("Warning lamp test"),     D.WARNING, C.WarnTest, 161)
-- Fuel, fire, probe (5)
elements["PNT_103"] = sw2(_("Fuel dump"), D.ENGINE_APU, C.FuelDump, 103)
elements["PNT_104"] = sw2(_("Fuel crossfeed"), D.ENGINE_APU, C.Crossfeed, 104)
elements["PNT_112"] = sw2(_("Fire handle L - fuel off and extinguisher"), D.ENGINE_APU, C.FireHandleL, 112)
elements["PNT_113"] = sw2(_("Fire handle R - fuel off and extinguisher"), D.ENGINE_APU, C.FireHandleR, 113)
elements["PNT_131"] = sw2(_("Refuelling probe"), D.ENGINE_APU, C.Probe, 131)
-- Flood light (1)
elements["PNT_130"] = knob(_("Flood light"), D.LIGHTS, C.FloodLight, 130)
-- EW panel (4)
elements["PNT_141"] = btn(_("ECM jammer on / off"), D.WEAPON_SYSTEM, C.ECM, 141)
elements["PNT_142"] = sw2(_("RWR power"), D.RWR, C.RWRPower, 142)
elements["PNT_143"] = knob(_("RWR tone volume"), D.RWR, C.RWRVolume, 143)
elements["PNT_144"] = btn(_("Countermeasure program select"), D.WEAPON_SYSTEM, C.CMProgram, 144)
-- Autopilot, drag chute, bingo, stopwatch (7)
elements["PNT_151"] = btn(_("Autopilot attitude hold"), D.FLIGHT_AIDS, C.APAtt, 151)
elements["PNT_152"] = btn(_("Autopilot altitude hold"), D.FLIGHT_AIDS, C.APAlt, 152)
elements["PNT_153"] = btn(_("Autopilot return to level"), D.FLIGHT_AIDS, C.APLevel, 153)
elements["PNT_154"] = btn(_("Autopilot disengage"), D.FLIGHT_AIDS, C.APOff, 154)
elements["PNT_155"] = btn(_("Drag chute release / jettison"), D.FLIGHT_AIDS, C.DragChute, 155)
elements["PNT_156"] = knob(_("Bingo fuel"), D.FLIGHT_AIDS, C.BingoKnob, 156)
elements["PNT_156"].arg_lim = { { 0, 0.9 } }
elements["PNT_157"] = btn(_("Stopwatch start / stop / reset"), D.NAV, C.Stopwatch, 157)
-- MFI direct page keys, value (page + 1) / 10, page order as MFI_pages.lua KEYS (16)
elements["PNT_170"] = btn(_("MFI left: radar page"), D.MFI_L, C.MFILSelect, 170)
elements["PNT_171"] = btn(_("MFI left: tactical page"), D.MFI_L, C.MFILSelect, 171)
elements["PNT_172"] = btn(_("MFI left: engines page"), D.MFI_L, C.MFILSelect, 172)
elements["PNT_173"] = btn(_("MFI left: flight page"), D.MFI_L, C.MFILSelect, 173)
elements["PNT_174"] = btn(_("MFI left: stores page"), D.MFI_L, C.MFILSelect, 174)
elements["PNT_175"] = btn(_("MFI left: EW page"), D.MFI_L, C.MFILSelect, 175)
elements["PNT_176"] = btn(_("MFI left: navigation page"), D.MFI_L, C.MFILSelect, 176)
elements["PNT_177"] = btn(_("MFI left: cautions page"), D.MFI_L, C.MFILSelect, 177)
elements["PNT_178"] = btn(_("MFI right: radar page"), D.MFI_R, C.MFIRSelect, 178)
elements["PNT_179"] = btn(_("MFI right: tactical page"), D.MFI_R, C.MFIRSelect, 179)
elements["PNT_180"] = btn(_("MFI right: engines page"), D.MFI_R, C.MFIRSelect, 180)
elements["PNT_181"] = btn(_("MFI right: flight page"), D.MFI_R, C.MFIRSelect, 181)
elements["PNT_182"] = btn(_("MFI right: stores page"), D.MFI_R, C.MFIRSelect, 182)
elements["PNT_183"] = btn(_("MFI right: EW page"), D.MFI_R, C.MFIRSelect, 183)
elements["PNT_184"] = btn(_("MFI right: navigation page"), D.MFI_R, C.MFIRSelect, 184)
elements["PNT_185"] = btn(_("MFI right: cautions page"), D.MFI_R, C.MFIRSelect, 185)
for i, pg in ipairs({ 7, 6, 0, 1, 2, 3, 4, 5 }) do
	for _, base in ipairs({ 169, 177 }) do
		local el = elements["PNT_" .. (base + i)]
		el.arg_value = { (pg + 1) / 10 }; el.arg_lim = { { 0, 0.8 } }
	end
end
