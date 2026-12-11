-- 36 clickables, connectors PNT_100 .. PNT_161 (needs the Su-57 cockpit model to be clickable).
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
