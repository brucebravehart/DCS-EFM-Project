-- Su-57 bindings shared by the keyboard and joystick profiles.
-- Numeric commands go straight to the EFM (IDs match SU57_EFM/src/Inputs.h).
-- Device commands go to the cockpit Lua devices (Cockpit/Scripts/command_defs.lua).
--
-- DCS runs a dofile'd input file in its own environment: globals of the calling default.lua are NOT
-- visible here. So this file returns a builder function and everything comes in through its argument:
--   P.folder (the caller's `folder`), P.keys (true = default keyboard combos), P.common (DCS common
--   profile path), P.external_profile, P.tr (the translation function `_`).
return function(P)
local KEYS = P.keys
local _ = P.tr or _ or function(s) return s end
local cockpit = P.folder .. "../../../Cockpit/Scripts/"
dofile(cockpit .. "devices.lua")
dofile(cockpit .. "command_defs.lua")

local function k(key, ...) if not KEYS or not key then return nil end
	local mods = { ... }; if #mods > 0 then return { { key = key, reformers = mods } } end
	return { { key = key } }
end
local D, C = devices, device_commands
local FC, SYS, ENG, WPN, FCS, DSP = _("Flight Control"), _("Systems"), _("Engines"), _("Weapons"), _("FCS"), _("Displays")

local SU57_KEYS = {
	-- Flight controls (EFM)
	{ combos = k("Down"),  down = 195, up = 196, name = _("Aircraft Pitch Up"),    category = FC },   -- DCS convention: Down arrow = pull
	{ combos = k("Up"),    down = 193, up = 194, name = _("Aircraft Pitch Down"),  category = FC },   -- Up arrow = push (nose down)
	{ combos = k("Left"),  down = 197, up = 198, name = _("Aircraft Bank Left"),   category = FC },
	{ combos = k("Right"), down = 199, up = 200, name = _("Aircraft Bank Right"),  category = FC },
	{ combos = k("Z"),     down = 201, up = 202, name = _("Aircraft Rudder Left"), category = FC },
	{ combos = k("X"),     down = 203, up = 204, name = _("Aircraft Rudder Right"), category = FC },
	{ combos = k(";", "RCtrl"), pressed = 95, name = _("Trim: Nose Up"),     category = FC },
	{ combos = k(".", "RCtrl"), pressed = 96, name = _("Trim: Nose Down"),   category = FC },
	{ combos = k(",", "RCtrl"), pressed = 93, name = _("Trim: Left Wing Down"),  category = FC },
	{ combos = k("/", "RCtrl"), pressed = 94, name = _("Trim: Right Wing Down"), category = FC },
	{ combos = k("Z", "RCtrl"), pressed = 98, name = _("Trim: Rudder Left"),  category = FC },
	{ combos = k("X", "RCtrl"), pressed = 99, name = _("Trim: Rudder Right"), category = FC },
	{ combos = k("T", "LCtrl"), down = 97, name = _("Trim Reset"), category = FC },

	-- Throttle / engines (EFM)
	{ combos = k("Num+"), pressed = 1032, name = _("Throttle Up"),   category = ENG },
	{ combos = k("Num-"), pressed = 1033, name = _("Throttle Down"), category = ENG },
	{ combos = k("PageUp", "RShift"),   pressed = 161, name = _("Throttle Left Up"),    category = ENG },
	{ combos = k("PageDown", "RShift"), pressed = 162, name = _("Throttle Left Down"),  category = ENG },
	{ combos = k("PageUp", "RCtrl"),    pressed = 163, name = _("Throttle Right Up"),   category = ENG },
	{ combos = k("PageDown", "RCtrl"),  pressed = 164, name = _("Throttle Right Down"), category = ENG },
	{ combos = k("Home", "RShift"), down = 309, name = _("Autostart (both engines)"), category = ENG },
	{ combos = k("End", "RShift"),  down = 310, name = _("Engines Stop"),   category = ENG },
	{ down = 311, name = _("Left Engine Start (direct)"),  category = ENG },
	{ down = 312, name = _("Right Engine Start (direct)"), category = ENG },
	{ down = 313, name = _("Left Engine Stop"),  category = ENG },
	{ down = 314, name = _("Right Engine Stop"), category = ENG },
	{ down = C.APU, value_down = 1, cockpit_device_id = D.ENGINE_APU, name = _("APU ON"),  category = ENG },
	{ down = C.APU, value_down = 0, cockpit_device_id = D.ENGINE_APU, name = _("APU OFF"), category = ENG },
	{ down = C.EngStartL, up = C.EngStartL, value_down = 1, value_up = 0, cockpit_device_id = D.ENGINE_APU, name = _("Engine Start Button L"), category = ENG },
	{ down = C.EngStartR, up = C.EngStartR, value_down = 1, value_up = 0, cockpit_device_id = D.ENGINE_APU, name = _("Engine Start Button R"), category = ENG },
	{ down = C.EngMasterL, value_down = 1, cockpit_device_id = D.ENGINE_APU, name = _("Engine Master L ON"),  category = ENG },
	{ down = C.EngMasterL, value_down = 0, cockpit_device_id = D.ENGINE_APU, name = _("Engine Master L OFF"), category = ENG },
	{ down = C.EngMasterR, value_down = 1, cockpit_device_id = D.ENGINE_APU, name = _("Engine Master R ON"),  category = ENG },
	{ down = C.EngMasterR, value_down = 0, cockpit_device_id = D.ENGINE_APU, name = _("Engine Master R OFF"), category = ENG },
	{ down = C.FuelPumpL, value_down = 1, cockpit_device_id = D.ENGINE_APU, name = _("Fuel Pump L ON"), category = ENG },
	{ down = C.FuelPumpL, value_down = 0, cockpit_device_id = D.ENGINE_APU, name = _("Fuel Pump L OFF"), category = ENG },
	{ down = C.FuelPumpR, value_down = 1, cockpit_device_id = D.ENGINE_APU, name = _("Fuel Pump R ON"), category = ENG },
	{ down = C.FuelPumpR, value_down = 0, cockpit_device_id = D.ENGINE_APU, name = _("Fuel Pump R OFF"), category = ENG },

	-- Systems (EFM)
	{ combos = k("G"),  down = 68,  name = _("Landing Gear Up/Down"), category = SYS },
	{ down = 430, name = _("Landing Gear Up"),   category = SYS },
	{ down = 431, name = _("Landing Gear Down"), category = SYS },
	{ combos = k("W"),  down = 74, up = 75, name = _("Wheel Brakes"), category = SYS },
	{ combos = k("B"),  down = 73,  name = _("Airbrake"), category = SYS },
	{ combos = k("B", "LShift"), down = 147, name = _("Airbrake ON"),  category = SYS },
	{ combos = k("B", "LCtrl"),  down = 148, name = _("Airbrake OFF"), category = SYS },
	{ combos = k("F"),  down = 72,  name = _("Flaps (landing) toggle"), category = SYS },
	{ down = 146, name = _("Flaps Down"), category = SYS },
	{ down = 145, name = _("Flaps Up"),   category = SYS },
	{ combos = k("C", "LCtrl"), down = 71, name = _("Canopy Open/Close"), category = SYS },
	{ down = C.Battery, value_down = 1, cockpit_device_id = D.ELECTRIC_SYSTEM, name = _("Battery ON"),  category = SYS },
	{ down = C.Battery, value_down = 0, cockpit_device_id = D.ELECTRIC_SYSTEM, name = _("Battery OFF"), category = SYS },
	{ down = C.GenL, value_down = 1, cockpit_device_id = D.ELECTRIC_SYSTEM, name = _("Generator L ON"),  category = SYS },
	{ down = C.GenL, value_down = 0, cockpit_device_id = D.ELECTRIC_SYSTEM, name = _("Generator L OFF"), category = SYS },
	{ down = C.GenR, value_down = 1, cockpit_device_id = D.ELECTRIC_SYSTEM, name = _("Generator R ON"),  category = SYS },
	{ down = C.GenR, value_down = 0, cockpit_device_id = D.ELECTRIC_SYSTEM, name = _("Generator R OFF"), category = SYS },
	{ combos = k("L", "RShift"), down = C.NavLights, value_down = 1, cockpit_device_id = D.LIGHTS, name = _("Navigation Lights ON"),  category = SYS },
	{ down = C.NavLights, value_down = 0, cockpit_device_id = D.LIGHTS, name = _("Navigation Lights OFF"), category = SYS },
	{ combos = k("L", "LAlt"), down = C.LandTaxi, value_down = 1, cockpit_device_id = D.LIGHTS, name = _("Landing Light ON"), category = SYS },
	{ down = C.LandTaxi, value_down = 0, cockpit_device_id = D.LIGHTS, name = _("Landing/Taxi Light OFF"), category = SYS },
	{ down = C.GearLever, value_down = 1, cockpit_device_id = D.GEAR, name = _("Gear Lever DOWN"), category = SYS },
	{ down = C.GearLever, value_down = 0, cockpit_device_id = D.GEAR, name = _("Gear Lever UP"), category = SYS },
	{ down = C.ParkingBrake, value_down = 1, cockpit_device_id = D.GEAR, name = _("Parking Brake ON"), category = SYS },
	{ down = C.ParkingBrake, value_down = 0, cockpit_device_id = D.GEAR, name = _("Parking Brake OFF"), category = SYS },
	{ down = C.CanopySw, value_down = 1, cockpit_device_id = D.GEAR, name = _("Canopy Switch OPEN"), category = SYS },
	{ down = C.CanopySw, value_down = 0, cockpit_device_id = D.GEAR, name = _("Canopy Switch CLOSE"), category = SYS },
	{ down = C.EmergGear, value_down = 1, cockpit_device_id = D.GEAR, name = _("Emergency Gear Extension PULL"), category = SYS },
	{ down = C.EmergGear, value_down = 0, cockpit_device_id = D.GEAR, name = _("Emergency Gear Extension RESET"), category = SYS },
	{ down = C.AntiColl, value_down = 1, cockpit_device_id = D.LIGHTS, name = _("Anti-Collision Lights ON"), category = SYS },
	{ down = C.AntiColl, value_down = 0, cockpit_device_id = D.LIGHTS, name = _("Anti-Collision Lights OFF"), category = SYS },
	{ down = C.Formation, value_down = 1, cockpit_device_id = D.LIGHTS, name = _("Formation Lights BRIGHT"), category = SYS },
	{ down = C.Formation, value_down = 0.5, cockpit_device_id = D.LIGHTS, name = _("Formation Lights DIM"), category = SYS },
	{ down = C.Formation, value_down = 0, cockpit_device_id = D.LIGHTS, name = _("Formation Lights OFF"), category = SYS },
	{ down = C.PanelLights, value_down = 1, cockpit_device_id = D.LIGHTS, name = _("Panel Lighting BRIGHT"), category = SYS },
	{ down = C.PanelLights, value_down = 0.5, cockpit_device_id = D.LIGHTS, name = _("Panel Lighting DIM"), category = SYS },
	{ down = C.PanelLights, value_down = 0, cockpit_device_id = D.LIGHTS, name = _("Panel Lighting OFF"), category = SYS },

	-- FCS
	{ down = C.FCSMode, value_down = 0,   cockpit_device_id = D.FCS_PANEL, name = _("FCS Mode NORM"),     category = FCS },
	{ down = C.FCSMode, value_down = 0.5, cockpit_device_id = D.FCS_PANEL, name = _("FCS Mode OVERRIDE"), category = FCS },
	{ down = C.FCSMode, value_down = 1,   cockpit_device_id = D.FCS_PANEL, name = _("FCS Mode DIRECT"),   category = FCS },
	{ combos = k("M", "LAlt"), down = C.FCSModeCycle, value_down = 1, cockpit_device_id = D.FCS_PANEL, name = _("FCS Mode Cycle"), category = FCS },
	{ combos = k("A", "LAlt"), down = C.OverridePaddle, up = C.OverridePaddle, value_down = 1, value_up = 0,
	  cockpit_device_id = D.FCS_PANEL, name = _("AoA Limiter Override Paddle (hold)"), category = FCS },
	{ down = C.TVCEnable, value_down = 1, cockpit_device_id = D.FCS_PANEL, name = _("Thrust Vectoring ON"), category = FCS },
	{ down = C.TVCEnable, value_down = 0, cockpit_device_id = D.FCS_PANEL, name = _("Thrust Vectoring OFF"), category = FCS },
	{ down = C.FCSReset, up = C.FCSReset, value_down = 1, value_up = 0, cockpit_device_id = D.FCS_PANEL, name = _("FCS Reset"), category = FCS },

	-- Weapons / countermeasures
	{ combos = k("Space"), down = C.WeaponRelease, up = C.WeaponRelease, value_down = 1, value_up = 0,
	  cockpit_device_id = D.WEAPON_SYSTEM, name = _("Weapon Release"), category = WPN },
	{ combos = k("Space", "LAlt"), down = 84, up = 85, name = _("Gun Trigger"), category = WPN },
	{ combos = k("A", "LShift"), down = C.MasterArm, value_down = 1, cockpit_device_id = D.WEAPON_SYSTEM, name = _("Master Arm ON"),  category = WPN },
	{ combos = k("S", "LShift"), down = C.MasterArm, value_down = 0, cockpit_device_id = D.WEAPON_SYSTEM, name = _("Master Arm SAFE"), category = WPN },
	{ combos = k("1"), down = C.WeaponMode, value_down = 0,   cockpit_device_id = D.WEAPON_SYSTEM, name = _("Weapon Mode AA"),  category = WPN },
	{ combos = k("7"), down = C.WeaponMode, value_down = 0.5, cockpit_device_id = D.WEAPON_SYSTEM, name = _("Weapon Mode AG"),  category = WPN },
	{ combos = k("C"), down = C.WeaponMode, value_down = 1,   cockpit_device_id = D.WEAPON_SYSTEM, name = _("Weapon Mode GUN"), category = WPN },
	{ combos = k("D"), down = C.StationStep, up = C.StationStep, value_down = 1, value_up = 0, cockpit_device_id = D.WEAPON_SYSTEM, name = _("Weapon Station Step"), category = WPN },
	{ combos = k("W", "LCtrl"), down = C.Jettison, up = C.Jettison, value_down = 1, value_up = 0, cockpit_device_id = D.WEAPON_SYSTEM, name = _("Emergency Jettison (wing stores)"), category = WPN },
	{ combos = k("Insert"), down = C.ChaffOnce, value_down = 1, cockpit_device_id = D.WEAPON_SYSTEM, name = _("Dispense Chaff"), category = WPN },
	{ combos = k("Delete"), down = C.FlareOnce, value_down = 1, cockpit_device_id = D.WEAPON_SYSTEM, name = _("Dispense Flare"), category = WPN },
	{ down = C.CMMode, value_down = 0,   cockpit_device_id = D.WEAPON_SYSTEM, name = _("Countermeasures OFF"), category = WPN },
	{ down = C.CMMode, value_down = 0.5, cockpit_device_id = D.WEAPON_SYSTEM, name = _("Countermeasures MAN"), category = WPN },
	{ down = C.CMMode, value_down = 1,   cockpit_device_id = D.WEAPON_SYSTEM, name = _("Countermeasures AUTO"), category = WPN },
	{ down = C.CMDispense, up = C.CMDispense, value_down = 1, value_up = 0, cockpit_device_id = D.WEAPON_SYSTEM, name = _("Countermeasures Program Dispense"), category = WPN },

	-- Displays / warnings
	{ down = C.MFILPage, up = C.MFILPage, value_down = 1, value_up = 0, cockpit_device_id = D.MFI_L, name = _("MFI Left: Next Page"),  category = DSP },
	{ down = C.MFIRPage, up = C.MFIRPage, value_down = 1, value_up = 0, cockpit_device_id = D.MFI_R, name = _("MFI Right: Next Page"), category = DSP },
	{ combos = k("H", "LShift"), down = C.HUDMode, up = C.HUDMode, value_down = 1, value_up = 0, cockpit_device_id = D.HUD, name = _("HUD Declutter"), category = DSP },
	{ combos = k("Enter", "RCtrl"), down = C.ShowControls, value_down = 1, cockpit_device_id = D.HUD, name = _("Controls Indicator On/Off"), category = DSP },
	{ combos = k("H", "RCtrl"),   down = C.RadioChanUp,     value_down = 1, cockpit_device_id = D.RADIO_CTRL, name = _("Radio Channel Up"),   category = SYS },
	{ combos = k("H", "RShift"), down = C.RadioChanDown, value_down = 1, cockpit_device_id = D.RADIO_CTRL, name = _("Radio Channel Down"), category = SYS },
	{ down = C.HUDBright, value_down = 1, cockpit_device_id = D.HUD, name = _("HUD Brightness MAX"), category = DSP },
	{ down = C.HUDBright, value_down = 0.6, cockpit_device_id = D.HUD, name = _("HUD Brightness MEDIUM"), category = DSP },
	{ down = C.HUDBright, value_down = 0.3, cockpit_device_id = D.HUD, name = _("HUD Brightness LOW"), category = DSP },
	{ down = C.WarnTest, up = C.WarnTest, value_down = 1, value_up = 0, cockpit_device_id = D.WARNING, name = _("Warning Lamp Test (hold)"), category = DSP },
	{ down = C.NavNext, value_down = 1, cockpit_device_id = D.NAV, name = _("Steerpoint Next"),     category = SYS },
	{ down = C.NavPrev, value_down = 1, cockpit_device_id = D.NAV, name = _("Steerpoint Previous"), category = SYS },
	{ down = C.MasterCaution, up = C.MasterCaution, value_down = 1, value_up = 0, cockpit_device_id = D.WARNING, name = _("Master Caution Reset"), category = DSP },
}

local SU57_AXES = {
	{ action = 2001, name = _("Pitch") },
	{ action = 2002, name = _("Roll") },
	{ action = 2003, name = _("Rudder") },
	{ action = 2004, name = _("Thrust (both)") },
	{ action = 2005, name = _("Thrust Left") },
	{ action = 2006, name = _("Thrust Right") },
	{ action = 2112, name = _("Wheel Brake Left") },    -- (verify) IDs from Inputs.h
	{ action = 2113, name = _("Wheel Brake Right") },
}

-- DCS's common profile (views F1-F12, comms, game controls) plus the Su-57 bindings.
local ok, res = false, nil
if P.common and P.external_profile then ok, res = pcall(P.external_profile, P.common) end
if not ok or type(res) ~= "table" then res = { keyCommands = {}, axisCommands = {} } end
res.keyCommands  = res.keyCommands or {}
res.axisCommands = res.axisCommands or {}
-- Drop DCS's own "Show controls indicator" (RCtrl+Enter, General): the Su-57 has its own indicator on the same
-- key ("Controls Indicator On/Off", Displays) and the two conflicted in the controls menu (test 1a-6).
local stock_name = P.tr and P.tr("Show controls indicator") or "Show controls indicator"
for i = #res.keyCommands, 1, -1 do
	local n = res.keyCommands[i].name
	if n == stock_name or n == "Show controls indicator" then table.remove(res.keyCommands, i) end
end
-- Skip Su-57 entries that the common profile already has (same command and value): the arrow keys,
-- trims, gear etc. would otherwise show up twice and conflict in the controls menu.
local function sig(c)
	return table.concat({ tostring(c.down), tostring(c.up), tostring(c.pressed), tostring(c.value_down),
	                      tostring(c.cockpit_device_id), tostring(c.action) }, "|")
end
local have = {}
for _, c in ipairs(res.keyCommands) do have[sig(c)] = true end
for _, c in ipairs(res.axisCommands) do have[sig(c)] = true end
for _, c in ipairs(SU57_KEYS) do if not have[sig(c)] then table.insert(res.keyCommands, c) end end
for _, a in ipairs(SU57_AXES) do if not have[sig(a)] then table.insert(res.axisCommands, a) end end
return res
end
