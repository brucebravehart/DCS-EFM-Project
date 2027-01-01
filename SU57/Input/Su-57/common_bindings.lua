-- Su-57 bindings shared by the keyboard and joystick profiles.
-- Numeric commands go straight to the EFM (IDs match SU57_EFM/src/Inputs.h).
-- Device commands go to the cockpit Lua devices (Cockpit/Scripts/command_defs.lua).
--
-- DCS runs a dofile'd input file in its own environment: globals of the calling default.lua are NOT
-- visible here. So this file returns a builder function and everything comes in through its argument:
--   P.folder (the caller's `folder`), P.keys (true = default keyboard combos), P.common (DCS common
--   profile path), P.external_profile, P.tr (the translation function `_`),
--   P.assign (DCS's defaultDeviceAssignmentFor) and P.thrust (MultiEngineDefaultDeviceAssignmentForThrust): the
--   axis each known stick / throttle uses for roll, pitch, rudder and thrust. Joystick profile only.
--   P.mirrors: DCS's iCommandToggleMirrors. P.device: the device's name (joystick profile only).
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
local RDR = _("Radar")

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
	{ combos = k("PageUp", "RAlt"),     pressed = 161, name = _("Throttle Left Up"),    category = ENG },
	{ combos = k("PageDown", "RAlt"),   pressed = 162, name = _("Throttle Left Down"),  category = ENG },
	{ combos = k("PageUp", "RShift"),   pressed = 163, name = _("Throttle Right Up"),   category = ENG },
	{ combos = k("PageDown", "RShift"), pressed = 164, name = _("Throttle Right Down"), category = ENG },
	{ combos = k("Home", "RShift"), down = 309, name = _("Autostart (both engines)"), category = ENG },
	{ combos = k("End", "RShift"),  down = 310, name = _("Engines Stop"),   category = ENG },
	{ down = 311, name = _("Left Engine Start (direct)"),  category = ENG },
	{ down = 312, name = _("Right Engine Start (direct)"), category = ENG },
	{ combos = k("End", "RAlt"), down = 313, name = _("Left Engine Stop"),  category = ENG },
	{ combos = k("End", "RCtrl"), down = 314, name = _("Right Engine Stop"), category = ENG },
	{ down = C.APU, value_down = 1, cockpit_device_id = D.ENGINE_APU, name = _("APU ON"),  category = ENG },
	{ down = C.APU, value_down = 0, cockpit_device_id = D.ENGINE_APU, name = _("APU OFF"), category = ENG },
	{ combos = k("Home", "RAlt"), down = C.EngStartL, up = C.EngStartL, value_down = 1, value_up = 0, cockpit_device_id = D.ENGINE_APU, name = _("Engine Start Button L"), category = ENG },
	{ combos = k("Home", "RCtrl"), down = C.EngStartR, up = C.EngStartR, value_down = 1, value_up = 0, cockpit_device_id = D.ENGINE_APU, name = _("Engine Start Button R"), category = ENG },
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
	{ combos = k("G", "LCtrl"), down = 430, name = _("Landing Gear Up"),   category = SYS },
	{ combos = k("G", "LShift"), down = 431, name = _("Landing Gear Down"), category = SYS },
	{ combos = k("W"),  down = 74, up = 75, name = _("Wheel Brakes"), category = SYS },
	{ combos = k("B"),  down = 73,  name = _("Airbrake"), category = SYS },
	{ combos = k("B", "LShift"), down = 147, name = _("Airbrake ON"),  category = SYS },
	{ combos = k("B", "LCtrl"),  down = 148, name = _("Airbrake OFF"), category = SYS },
	{ combos = k("F"),  down = 72,  name = _("Flaps (landing) toggle"), category = SYS },
	{ combos = k("F", "LShift"), down = 146, name = _("Flaps Down"), category = SYS },
	{ combos = k("F", "LCtrl"), down = 145, name = _("Flaps Up"),   category = SYS },
	{ combos = k("C", "LCtrl"), down = 71, name = _("Canopy Open/Close"), category = SYS },
	{ down = C.Battery, value_down = 1, cockpit_device_id = D.ELECTRIC_SYSTEM, name = _("Battery ON"),  category = SYS },
	{ down = C.Battery, value_down = 0, cockpit_device_id = D.ELECTRIC_SYSTEM, name = _("Battery OFF"), category = SYS },
	{ down = C.GenL, value_down = 1, cockpit_device_id = D.ELECTRIC_SYSTEM, name = _("Generator L ON"),  category = SYS },
	{ down = C.GenL, value_down = 0, cockpit_device_id = D.ELECTRIC_SYSTEM, name = _("Generator L OFF"), category = SYS },
	{ down = C.GenR, value_down = 1, cockpit_device_id = D.ELECTRIC_SYSTEM, name = _("Generator R ON"),  category = SYS },
	{ down = C.GenR, value_down = 0, cockpit_device_id = D.ELECTRIC_SYSTEM, name = _("Generator R OFF"), category = SYS },
	{ down = C.NavLights, value_down = 1, cockpit_device_id = D.LIGHTS, name = _("Navigation Lights ON"),  category = SYS },
	{ down = C.NavLights, value_down = 0, cockpit_device_id = D.LIGHTS, name = _("Navigation Lights OFF"), category = SYS },
	{ down = C.LandTaxi, value_down = 1, cockpit_device_id = D.LIGHTS, name = _("Landing Light ON"), category = SYS },
	{ down = C.LandTaxi, value_down = 0, cockpit_device_id = D.LIGHTS, name = _("Landing/Taxi Light OFF"), category = SYS },
	{ down = C.GearLever, value_down = 1, cockpit_device_id = D.GEAR, name = _("Gear Lever DOWN"), category = SYS },
	{ down = C.GearLever, value_down = 0, cockpit_device_id = D.GEAR, name = _("Gear Lever UP"), category = SYS },
	{ down = C.ParkingBrake, value_down = 1, cockpit_device_id = D.GEAR, name = _("Parking Brake ON"), category = SYS },
	{ down = C.ParkingBrake, value_down = 0, cockpit_device_id = D.GEAR, name = _("Parking Brake OFF"), category = SYS },
	{ down = C.CanopySw, value_down = 1, cockpit_device_id = D.GEAR, name = _("Canopy Switch OPEN"), category = SYS },
	{ down = C.CanopySw, value_down = 0, cockpit_device_id = D.GEAR, name = _("Canopy Switch CLOSE"), category = SYS },
	{ combos = k("G", "LAlt"), down = C.EmergGear, value_down = 1, cockpit_device_id = D.GEAR, name = _("Emergency Gear Extension PULL"), category = SYS },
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
	{ combos = k("R", "LShift"), down = C.FCSReset, up = C.FCSReset, value_down = 1, value_up = 0, cockpit_device_id = D.FCS_PANEL, name = _("FCS Reset"), category = FCS },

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
	{ combos = k("W", "LShift"), down = C.JettisonSel, value_down = 1, cockpit_device_id = D.WEAPON_SYSTEM, name = _("Selective Jettison (selected store)"), category = WPN },
	{ combos = k("B", "LCtrl", "LAlt"), down = C.BayToggle, value_down = 1, cockpit_device_id = D.WEAPON_SYSTEM, name = _("Weapon Bays Open/Close (all)"), category = WPN },
	{ combos = k("B", "RAlt"), down = C.BayMainToggle, value_down = 1, cockpit_device_id = D.WEAPON_SYSTEM, name = _("Main Weapon Bays Open/Close"), category = WPN },
	{ combos = k("B", "LCtrl", "LShift"), down = C.BaySideToggle, value_down = 1, cockpit_device_id = D.WEAPON_SYSTEM, name = _("Side Weapon Bays Open/Close"), category = WPN },
	{ down = C.BayDoors, value_down = 1, cockpit_device_id = D.WEAPON_SYSTEM, name = _("Weapon Bays Switch ALL OPEN"), category = WPN },
	{ down = C.BayDoors, value_down = 0.5, cockpit_device_id = D.WEAPON_SYSTEM, name = _("Weapon Bays Switch MAIN OPEN"), category = WPN },
	{ down = C.BayDoors, value_down = 0, cockpit_device_id = D.WEAPON_SYSTEM, name = _("Weapon Bays Switch AUTO"), category = WPN },
	{ combos = k("Insert"), down = C.ChaffOnce, value_down = 1, cockpit_device_id = D.WEAPON_SYSTEM, name = _("Dispense Chaff"), category = WPN },
	{ combos = k("Delete"), down = C.FlareOnce, value_down = 1, cockpit_device_id = D.WEAPON_SYSTEM, name = _("Dispense Flare"), category = WPN },
	{ down = C.CMMode, value_down = 0,   cockpit_device_id = D.WEAPON_SYSTEM, name = _("Countermeasures OFF"), category = WPN },
	{ down = C.CMMode, value_down = 0.5, cockpit_device_id = D.WEAPON_SYSTEM, name = _("Countermeasures MAN"), category = WPN },
	{ down = C.CMMode, value_down = 1,   cockpit_device_id = D.WEAPON_SYSTEM, name = _("Countermeasures AUTO"), category = WPN },
	{ combos = k("Q"), down = C.CMDispense, up = C.CMDispense, value_down = 1, value_up = 0, cockpit_device_id = D.WEAPON_SYSTEM, name = _("Countermeasures Program Dispense"), category = WPN },

	-- Displays / warnings
	{ combos = k("M", "LShift"), down = C.MFILPage, up = C.MFILPage, value_down = 1, value_up = 0, cockpit_device_id = D.MFI_L, name = _("MFI Left: Next Page"),  category = DSP },
	{ combos = k("M", "RShift"), down = C.MFIRPage, up = C.MFIRPage, value_down = 1, value_up = 0, cockpit_device_id = D.MFI_R, name = _("MFI Right: Next Page"), category = DSP },
	{ combos = k("H", "LShift"), down = C.HUDMode, up = C.HUDMode, value_down = 1, value_up = 0, cockpit_device_id = D.HUD, name = _("HUD Declutter"), category = DSP },
	{ combos = k("Enter", "RCtrl"), down = C.ShowControls, value_down = 1, cockpit_device_id = D.HUD, name = _("Controls Indicator On/Off"), category = DSP },
	{ combos = k("H", "RCtrl"),   down = C.RadioChanUp,     value_down = 1, cockpit_device_id = D.RADIO_CTRL, name = _("Radio Channel Up"),   category = SYS },
	{ combos = k("T", "LAlt"), down = C.Stopwatch, value_down = 1, cockpit_device_id = D.NAV, name = _("Stopwatch Start / Stop / Reset"), category = SYS },
	{ combos = k("H", "RShift"), down = C.RadioChanDown, value_down = 1, cockpit_device_id = D.RADIO_CTRL, name = _("Radio Channel Down"), category = SYS },
	{ down = C.HUDBright, value_down = 1, cockpit_device_id = D.HUD, name = _("HUD Brightness MAX"), category = DSP },
	{ down = C.HUDBright, value_down = 0.6, cockpit_device_id = D.HUD, name = _("HUD Brightness MEDIUM"), category = DSP },
	{ down = C.HUDBright, value_down = 0.3, cockpit_device_id = D.HUD, name = _("HUD Brightness LOW"), category = DSP },
	{ combos = k("N", "RCtrl"), down = C.WarnTest, up = C.WarnTest, value_down = 1, value_up = 0, cockpit_device_id = D.WARNING, name = _("Warning Lamp Test (hold)"), category = DSP },
	{ combos = k("`", "LCtrl"), down = C.NavNext, value_down = 1, cockpit_device_id = D.NAV, name = _("Steerpoint Next"),     category = SYS },
	{ combos = k("`", "LShift"), down = C.NavPrev, value_down = 1, cockpit_device_id = D.NAV, name = _("Steerpoint Previous"), category = SYS },

	-- Flight aids (Systems/flight_aids.lua): autopilot, drag chute, bingo. Default keys as the DCS Su-27 (FC3).
	{ combos = k("A"),         down = C.APAtt,   value_down = 1, cockpit_device_id = D.FLIGHT_AIDS, name = _("Autopilot - Attitude Hold On/Off"), category = FC },
	{ combos = k("H"),         down = C.APAlt,   value_down = 1, cockpit_device_id = D.FLIGHT_AIDS, name = _("Autopilot - Altitude Hold On/Off"), category = FC },
	{ combos = k("Back"),      down = C.APLevel, value_down = 1, cockpit_device_id = D.FLIGHT_AIDS, name = _("Autopilot - Return to Level Flight"), category = FC },
	{ combos = k("0", "LAlt"), down = C.APOff,   value_down = 1, cockpit_device_id = D.FLIGHT_AIDS, name = _("Autopilot - Disengage"), category = FC },
	{ combos = k("A", "RCtrl"), down = C.APRoute, value_down = 1, cockpit_device_id = D.FLIGHT_AIDS, name = _("Autopilot - Follow Route On/Off"), category = FC },
	{ combos = k("A", "RAlt"), down = C.APApproach, value_down = 1, cockpit_device_id = D.FLIGHT_AIDS, name = _("Autopilot - ILS Approach On/Off"), category = FC },
	{ combos = k("T", "RCtrl"), down = C.ATToggle, value_down = 1, cockpit_device_id = D.FLIGHT_AIDS, name = _("Auto-Throttle On/Off (present speed)"), category = FC },
	{ combos = k("T", "RAlt"), down = C.ATUp, value_down = 1, cockpit_device_id = D.FLIGHT_AIDS, name = _("Auto-Throttle Speed +10 km/h"), category = FC },
	{ combos = k("T", "RShift"), down = C.ATDown, value_down = 1, cockpit_device_id = D.FLIGHT_AIDS, name = _("Auto-Throttle Speed -10 km/h"), category = FC },
	{ combos = k("P"),         down = C.DragChute, value_down = 1, cockpit_device_id = D.FLIGHT_AIDS, name = _("Drag Chute - Release / Jettison"), category = SYS },
	{ combos = k("B", "RShift"), down = C.BingoUp,   value_down = 1, cockpit_device_id = D.FLIGHT_AIDS, name = _("Bingo Fuel +500 kg"), category = SYS },
	{ combos = k("B", "RCtrl"), down = C.BingoDown, value_down = 1, cockpit_device_id = D.FLIGHT_AIDS, name = _("Bingo Fuel -500 kg"), category = SYS },
	{ combos = k("E", "LCtrl"), down = C.EjectHold, up = C.EjectHold, value_down = 1, value_up = 0, cockpit_device_id = D.FLIGHT_AIDS, name = _("Eject (hold)"), category = SYS },
	{ combos = k("H", "LAlt"), down = C.HMDToggle, value_down = 1, cockpit_device_id = D.HMD, name = _("Helmet Display On/Off"), category = DSP },
	{ combos = k("=", "RCtrl"), down = C.MapRange, value_down = 1, cockpit_device_id = D.MAP, name = _("MFI Map Range Step"), category = DSP },
	{ combos = k("D", "LCtrl"), down = C.DatalinkMode, value_down = 1, cockpit_device_id = D.SENSORS, name = _("Data Link: Send + Receive / Receive / Off"), category = RDR },
	{ combos = k("O", "LCtrl"), down = C.IRSTToggle, value_down = 1, cockpit_device_id = D.SENSORS, name = _("IRST On/Off"), category = RDR },
	-- N036 radar (Systems/radar.lua)
	{ combos = k("I"),          down = C.RadarPower,  value_down = 1, cockpit_device_id = D.RADAR_CTRL, name = _("Radar Off / Standby / On"), category = RDR },
	{ combos = k("I", "LShift"), down = C.RadarMode,  value_down = 1, cockpit_device_id = D.RADAR_CTRL, name = _("Radar Mode: Search / TWS / Ground"), category = RDR },
	{ combos = k("I", "LCtrl"), down = C.RadarArrays, value_down = 1, cockpit_device_id = D.RADAR_CTRL, name = _("Radar Arrays: Nose / Nose + Cheek"), category = RDR },
	{ combos = k("O", "LShift"), down = C.RadarLband, value_down = 1, cockpit_device_id = D.RADAR_CTRL, name = _("Radar L-band Search On/Off"), category = RDR },
	{ combos = k("O"),          down = C.RadarIFF,    value_down = 1, cockpit_device_id = D.RADAR_CTRL, name = _("IFF Interrogator On/Off"), category = RDR },
	{ combos = k("Enter"),      down = C.RadarLock,   value_down = 1, cockpit_device_id = D.RADAR_CTRL, name = _("Radar Lock / Unlock (target under cursor)"), category = RDR },
	{ combos = k("J"),          down = C.RadarNext,   value_down = 1, cockpit_device_id = D.RADAR_CTRL, name = _("Radar Lock Next Target"), category = RDR },
	{ combos = k("="),          down = C.RadarRangeUp,   value_down = 1, cockpit_device_id = D.RADAR_CTRL, name = _("Radar Range Increase"), category = RDR },
	{ combos = k("-"),          down = C.RadarRangeDown, value_down = 1, cockpit_device_id = D.RADAR_CTRL, name = _("Radar Range Decrease"), category = RDR },
	{ combos = k(";"), down = C.RadarCurUp,    up = C.RadarCurUp,    value_down = 1, value_up = 0, cockpit_device_id = D.RADAR_CTRL, name = _("Radar Cursor Up (far)"), category = RDR },
	{ combos = k("."), down = C.RadarCurDown,  up = C.RadarCurDown,  value_down = 1, value_up = 0, cockpit_device_id = D.RADAR_CTRL, name = _("Radar Cursor Down (near)"), category = RDR },
	{ combos = k(","), down = C.RadarCurLeft,  up = C.RadarCurLeft,  value_down = 1, value_up = 0, cockpit_device_id = D.RADAR_CTRL, name = _("Radar Cursor Left"), category = RDR },
	{ combos = k("/"), down = C.RadarCurRight, up = C.RadarCurRight, value_down = 1, value_up = 0, cockpit_device_id = D.RADAR_CTRL, name = _("Radar Cursor Right"), category = RDR },
	-- One key per cockpit switch: on / off, or the next position (switch_keys in Systems/common.lua)
	{ combos = k("L", "RShift"), down = C.BatteryToggle, value_down = 1, cockpit_device_id = D.ELECTRIC_SYSTEM, name = _("Battery On/Off"), category = SYS },
	{ combos = k("G", "RShift"), down = C.GensToggle, value_down = 1, cockpit_device_id = D.ELECTRIC_SYSTEM, name = _("Generators On/Off (both)"), category = SYS },
	{ combos = k("A", "RShift"), down = C.APUToggle, value_down = 1, cockpit_device_id = D.ENGINE_APU, name = _("APU On/Off"), category = ENG },
	{ combos = k("F", "RShift"), down = C.PumpsToggle, value_down = 1, cockpit_device_id = D.ENGINE_APU, name = _("Fuel Pumps On/Off (both)"), category = ENG },
	{ combos = k("F", "RCtrl"), down = C.MastersToggle, value_down = 1, cockpit_device_id = D.ENGINE_APU, name = _("Engine Masters On/Off (both)"), category = ENG },
	{ combos = k("W", "RShift"), down = C.ParkingToggle, value_down = 1, cockpit_device_id = D.GEAR, name = _("Parking Brake On/Off"), category = SYS },
	{ combos = k("T", "LShift"), down = C.TVCToggle, value_down = 1, cockpit_device_id = D.FCS_PANEL, name = _("Thrust Vectoring On/Off"), category = FCS },
	{ combos = k("L", "RCtrl"), down = C.NavLightsToggle, value_down = 1, cockpit_device_id = D.LIGHTS, name = _("Navigation Lights On/Off"), category = SYS },
	{ combos = k("L", "LCtrl"), down = C.AntiCollToggle, value_down = 1, cockpit_device_id = D.LIGHTS, name = _("Anti-Collision Lights On/Off"), category = SYS },
	{ combos = k("L", "RAlt"), down = C.LandTaxiCycle, value_down = 1, cockpit_device_id = D.LIGHTS, name = _("Gear Light: Off / Taxi / Landing"), category = SYS },
	{ combos = k("L"), down = C.PanelLightsCycle, value_down = 1, cockpit_device_id = D.LIGHTS, name = _("Panel Lighting: Off / Dim / Bright"), category = SYS },
	{ combos = k("L", "LShift"), down = C.FloodLightCycle, value_down = 1, cockpit_device_id = D.LIGHTS, name = _("Flood Light: Off / Dim / Bright"), category = SYS },
	{ combos = k("K", "LShift"), down = C.FormationCycle, value_down = 1, cockpit_device_id = D.LIGHTS, name = _("Formation Lights: Off / Dim / Bright"), category = SYS },
	{ combos = k("A", "LCtrl"), down = C.MasterArmToggle, value_down = 1, cockpit_device_id = D.WEAPON_SYSTEM, name = _("Master Arm On/Off"), category = WPN },
	{ combos = k("Q", "LShift"), down = C.CMModeCycle, value_down = 1, cockpit_device_id = D.WEAPON_SYSTEM, name = _("Countermeasures Mode: Off / Manual / Auto"), category = WPN },
	{ combos = k("R", "RShift"), down = C.RWRPowerToggle, value_down = 1, cockpit_device_id = D.RWR, name = _("RWR Power On/Off"), category = WPN },
	{ combos = k("R", "RAlt"), down = C.RWRVolumeCycle, value_down = 1, cockpit_device_id = D.RWR, name = _("RWR Volume: Off / Medium / Loud"), category = WPN },
	{ combos = k("=", "RShift"), down = C.MFIBrightUp, value_down = 1, cockpit_device_id = D.MFI_L, name = _("Display Brightness Up"), category = DSP },
	{ combos = k("-", "RShift"), down = C.MFIBrightDown, value_down = 1, cockpit_device_id = D.MFI_L, name = _("Display Brightness Down"), category = DSP },
	{ combos = k("M", "RCtrl", "RShift"), down = C.MFIBrightCycle, value_down = 1, cockpit_device_id = D.MFI_L, name = _("Display Brightness: Day / Night"), category = DSP },
	{ down = C.MFIBright, value_down = 1, cockpit_device_id = D.MFI_L, name = _("Display Brightness MAX"), category = DSP },
	{ combos = k("H", "RCtrl", "RShift"), down = C.HUDBrightCycle, value_down = 1, cockpit_device_id = D.HUD, name = _("HUD Brightness: Low / Medium / Max"), category = DSP },
	{ combos = k("E"),         down = C.ECM,     value_down = 1, cockpit_device_id = D.WEAPON_SYSTEM, name = _("ECM On/Off"), category = WPN },
	{ combos = k("E", "LShift"), down = C.ECMAuto, value_down = 1, cockpit_device_id = D.WEAPON_SYSTEM, name = _("ECM Automatic Mode On/Off"), category = WPN },
	{ combos = k("V"), down = C.MarkSight, value_down = 1, cockpit_device_id = D.WEAPON_SYSTEM, name = _("Mark Target under the HUD Cross"), category = WPN },
	{ combos = k("V", "LShift"), down = C.MarkPoint, value_down = 1, cockpit_device_id = D.WEAPON_SYSTEM, name = _("Mark Steerpoint as Target"), category = WPN },
	{ combos = k("V", "LCtrl"), down = C.MarkClear, value_down = 1, cockpit_device_id = D.WEAPON_SYSTEM, name = _("Clear Target Mark"), category = WPN },
	{ combos = k("N", "RShift"), down = C.MasterCaution, up = C.MasterCaution, value_down = 1, value_up = 0, cockpit_device_id = D.WARNING, name = _("Master Caution Reset"), category = DSP },
	-- 0.7.0: probe, fuel system, fire handles, flood light, EW panel, beacons, direct MFI pages
	{ combos = k("R", "LCtrl"), down = C.ProbeToggle, value_down = 1, cockpit_device_id = D.ENGINE_APU, name = _("Refuelling Probe In/Out"), category = SYS },
	{ down = C.Probe, value_down = 1, cockpit_device_id = D.ENGINE_APU, name = _("Refuelling Probe OUT"), category = SYS },
	{ down = C.Probe, value_down = 0, cockpit_device_id = D.ENGINE_APU, name = _("Refuelling Probe IN"), category = SYS },
	{ combos = k("R", "LAlt"), down = C.FuelDumpToggle, value_down = 1, cockpit_device_id = D.ENGINE_APU, name = _("Fuel Dump On/Off"), category = SYS },
	{ down = C.FuelDump, value_down = 1, cockpit_device_id = D.ENGINE_APU, name = _("Fuel Dump ON"), category = SYS },
	{ down = C.FuelDump, value_down = 0, cockpit_device_id = D.ENGINE_APU, name = _("Fuel Dump OFF"), category = SYS },
	{ combos = k("X", "LCtrl"), down = C.CrossfeedToggle, value_down = 1, cockpit_device_id = D.ENGINE_APU, name = _("Fuel Crossfeed On/Off"), category = ENG },
	{ down = C.Crossfeed, value_down = 1, cockpit_device_id = D.ENGINE_APU, name = _("Fuel Crossfeed ON"), category = ENG },
	{ down = C.Crossfeed, value_down = 0, cockpit_device_id = D.ENGINE_APU, name = _("Fuel Crossfeed OFF"), category = ENG },
	{ down = C.FireHandleL, value_down = 1, cockpit_device_id = D.ENGINE_APU, name = _("Fire Handle L PULL"), category = ENG },
	{ down = C.FireHandleL, value_down = 0, cockpit_device_id = D.ENGINE_APU, name = _("Fire Handle L RESET"), category = ENG },
	{ down = C.FireHandleR, value_down = 1, cockpit_device_id = D.ENGINE_APU, name = _("Fire Handle R PULL"), category = ENG },
	{ down = C.FireHandleR, value_down = 0, cockpit_device_id = D.ENGINE_APU, name = _("Fire Handle R RESET"), category = ENG },
	{ down = C.FloodLight, value_down = 1, cockpit_device_id = D.LIGHTS, name = _("Flood Light BRIGHT"), category = SYS },
	{ down = C.FloodLight, value_down = 0.5, cockpit_device_id = D.LIGHTS, name = _("Flood Light DIM"), category = SYS },
	{ down = C.FloodLight, value_down = 0, cockpit_device_id = D.LIGHTS, name = _("Flood Light OFF"), category = SYS },
	{ down = C.RWRPower, value_down = 1, cockpit_device_id = D.RWR, name = _("RWR Power ON"), category = WPN },
	{ down = C.RWRPower, value_down = 0, cockpit_device_id = D.RWR, name = _("RWR Power OFF"), category = WPN },
	{ down = C.RWRVolume, value_down = 1, cockpit_device_id = D.RWR, name = _("RWR Volume LOUD"), category = WPN },
	{ down = C.RWRVolume, value_down = 0.5, cockpit_device_id = D.RWR, name = _("RWR Volume MEDIUM"), category = WPN },
	{ down = C.RWRVolume, value_down = 0, cockpit_device_id = D.RWR, name = _("RWR Volume OFF"), category = WPN },
	{ combos = k("Q", "LCtrl"), down = C.CMProgram, up = C.CMProgram, value_down = 1, value_up = 0, cockpit_device_id = D.WEAPON_SYSTEM, name = _("Countermeasures Program Select"), category = WPN },
	{ combos = k("`", "RCtrl"), down = C.TacanNext, value_down = 1, cockpit_device_id = D.NAV, name = _("Radio Beacon Next (farther)"), category = SYS },
	{ combos = k("`", "RShift"), down = C.TacanPrev, value_down = 1, cockpit_device_id = D.NAV, name = _("Radio Beacon Previous (nearer)"), category = SYS },
	{ combos = k("`", "RAlt"), down = C.GlonassToggle, value_down = 1, cockpit_device_id = D.NAV, name = _("Satellite Navigation On/Off"), category = SYS },
	{ combos = k("1", "LAlt"), down = C.MFILSelect, up = C.MFILSelect, value_down = 0.1, value_up = 0, cockpit_device_id = D.MFI_L, name = _("MFI Left: Engines Page"), category = DSP },
	{ combos = k("2", "LAlt"), down = C.MFILSelect, up = C.MFILSelect, value_down = 0.2, value_up = 0, cockpit_device_id = D.MFI_L, name = _("MFI Left: Flight Page"), category = DSP },
	{ combos = k("3", "LAlt"), down = C.MFILSelect, up = C.MFILSelect, value_down = 0.3, value_up = 0, cockpit_device_id = D.MFI_L, name = _("MFI Left: Stores Page"), category = DSP },
	{ combos = k("4", "LAlt"), down = C.MFILSelect, up = C.MFILSelect, value_down = 0.4, value_up = 0, cockpit_device_id = D.MFI_L, name = _("MFI Left: EW Page"), category = DSP },
	{ combos = k("5", "LAlt"), down = C.MFILSelect, up = C.MFILSelect, value_down = 0.5, value_up = 0, cockpit_device_id = D.MFI_L, name = _("MFI Left: Navigation Page"), category = DSP },
	{ combos = k("6", "LAlt"), down = C.MFILSelect, up = C.MFILSelect, value_down = 0.6, value_up = 0, cockpit_device_id = D.MFI_L, name = _("MFI Left: Cautions Page"), category = DSP },
	{ combos = k("7", "LAlt"), down = C.MFILSelect, up = C.MFILSelect, value_down = 0.7, value_up = 0, cockpit_device_id = D.MFI_L, name = _("MFI Left: Tactical Page"), category = DSP },
	{ combos = k("8", "LAlt"), down = C.MFILSelect, up = C.MFILSelect, value_down = 0.8, value_up = 0, cockpit_device_id = D.MFI_L, name = _("MFI Left: Radar Page"), category = DSP },
	{ combos = k("1", "RAlt"), down = C.MFIRSelect, up = C.MFIRSelect, value_down = 0.1, value_up = 0, cockpit_device_id = D.MFI_R, name = _("MFI Right: Engines Page"), category = DSP },
	{ combos = k("2", "RAlt"), down = C.MFIRSelect, up = C.MFIRSelect, value_down = 0.2, value_up = 0, cockpit_device_id = D.MFI_R, name = _("MFI Right: Flight Page"), category = DSP },
	{ combos = k("3", "RAlt"), down = C.MFIRSelect, up = C.MFIRSelect, value_down = 0.3, value_up = 0, cockpit_device_id = D.MFI_R, name = _("MFI Right: Stores Page"), category = DSP },
	{ combos = k("4", "RAlt"), down = C.MFIRSelect, up = C.MFIRSelect, value_down = 0.4, value_up = 0, cockpit_device_id = D.MFI_R, name = _("MFI Right: EW Page"), category = DSP },
	{ combos = k("5", "RAlt"), down = C.MFIRSelect, up = C.MFIRSelect, value_down = 0.5, value_up = 0, cockpit_device_id = D.MFI_R, name = _("MFI Right: Navigation Page"), category = DSP },
	{ combos = k("6", "RAlt"), down = C.MFIRSelect, up = C.MFIRSelect, value_down = 0.6, value_up = 0, cockpit_device_id = D.MFI_R, name = _("MFI Right: Cautions Page"), category = DSP },
	{ combos = k("7", "RAlt"), down = C.MFIRSelect, up = C.MFIRSelect, value_down = 0.7, value_up = 0, cockpit_device_id = D.MFI_R, name = _("MFI Right: Tactical Page"), category = DSP },
	{ combos = k("8", "RAlt"), down = C.MFIRSelect, up = C.MFIRSelect, value_down = 0.8, value_up = 0, cockpit_device_id = D.MFI_R, name = _("MFI Right: Radar Page"), category = DSP },
}
if P.mirrors then       -- DCS's own mirror switch (iCommandToggleMirrors), not in the common profile
	table.insert(SU57_KEYS, { combos = k("M"), down = P.mirrors, name = _("Toggle Mirrors"), category = DSP })
end

-- Default axes, as DCS's own base_joystick_binding.lua does. Without `combos` an axis shows in the controls menu but
-- nothing is bound to it (up to 0.6.0 the stick did nothing until each axis was assigned by hand).
local function default_axis(what)
	if not P.assign then return nil end
	local found, combos = pcall(P.assign, what)
	return found and combos or nil
end
local thrust, thrust_l, thrust_r
if P.thrust then
	local found, a, b, c = pcall(P.thrust)
	if found then thrust, thrust_l, thrust_r = a, b, c end
end
local A = axis_commands
local SU57_AXES = {
	{ combos = default_axis("pitch"),  action = 2001, name = _("Pitch") },
	{ combos = default_axis("roll"),   action = 2002, name = _("Roll") },
	{ combos = default_axis("rudder"), action = 2003, name = _("Rudder") },
	{ combos = thrust,   action = 2004, name = _("Thrust (both)") },
	{ combos = thrust_l, action = 2005, name = _("Thrust Left") },
	{ combos = thrust_r, action = 2006, name = _("Thrust Right") },
	-- our own ids, read directly by the flight model (toe brakes: on the pedals DCS knows)
	{ combos = default_axis("left_wheel_brake"),  action = A.BrakeLeft,    name = _("Wheel Brake Left") },
	{ combos = default_axis("right_wheel_brake"), action = A.BrakeRight,   name = _("Wheel Brake Right") },
	{ action = A.BrakeBoth,    name = _("Wheel Brakes (both, one axis)") },
	{ action = A.BrakeDiff,    name = _("Wheel Brakes Differential (centre = none)") },
	{ action = A.RudderLeft,   name = _("Rudder Left (half axis)") },
	{ action = A.RudderRight,  name = _("Rudder Right (half axis)") },
	{ action = A.ThrottleSlew, name = _("Throttle Slew (spring-centred axis)") },
	-- axes read by cockpit devices
	{ action = C.RadarCurXAxis,   cockpit_device_id = D.RADAR_CTRL, name = _("Radar Cursor Horizontal") },
	{ action = C.RadarCurYAxis,   cockpit_device_id = D.RADAR_CTRL, name = _("Radar Cursor Vertical") },
	{ action = C.HUDBrightAxis,   cockpit_device_id = D.HUD,        name = _("HUD Brightness (axis)") },
	{ action = C.MFIBrightAxis,   cockpit_device_id = D.MFI_L,      name = _("Display Brightness (axis)") },
	{ action = C.PanelLightsAxis, cockpit_device_id = D.LIGHTS,     name = _("Panel Lighting (axis)") },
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
-- Also drop the stock "Eject (3 times)" (iCommandPlaneEject 83): the Su-57 ejects on a long press of the same key
-- (Systems/flight_aids.lua, "Eject (hold)"), so a stray triple press no longer fires the seat.
local EJECT_CMD = 83
for i = #res.keyCommands, 1, -1 do
	local c = res.keyCommands[i]
	local n = c.name
	if n == stock_name or n == "Show controls indicator" or c.down == EJECT_CMD or c.pressed == EJECT_CMD then
		table.remove(res.keyCommands, i)
	end
end
-- Skip Su-57 entries that the common profile already has (same command and value): the arrow keys,
-- trims, gear etc. would otherwise show up twice and conflict in the controls menu.
local function sig(c)
	return table.concat({ tostring(c.down), tostring(c.up), tostring(c.pressed), tostring(c.value_down),
	                      tostring(c.cockpit_device_id), tostring(c.action) }, "|")
end
local have = {}
for _, c in ipairs(res.keyCommands) do have[sig(c)] = true end
for _, c in ipairs(SU57_KEYS) do if not have[sig(c)] then table.insert(res.keyCommands, c) end end
-- Our axes win over a common-profile entry for the same action, so the default assignment is never lost.
local ours = {}
for _, a in ipairs(SU57_AXES) do ours[a.action] = true end
for i = #res.axisCommands, 1, -1 do
	if ours[res.axisCommands[i].action] then table.remove(res.axisCommands, i) end
end
if not KEYS then for _, a in ipairs(SU57_AXES) do table.insert(res.axisCommands, a) end end
-- Buttons and axes of the devices in stick_layouts.lua; the trigger of any other stick.
if not KEYS then
	local dev = tostring(P.device or ""):gsub("(.*)(%s{.*})", "%1")
	local lay = dofile(P.folder .. "../stick_layouts.lua")[dev]
	local function take(list, key)          -- free the key: nothing else may keep it
		for _, c in ipairs(list) do
			for i = #(c.combos or {}), 1, -1 do
				local cb = c.combos[i]
				if cb.key == key and not (cb.reformers and #cb.reformers > 0) then
					local rest = {}                    -- a copy: DCS's profile may share the table between commands
					for j, o in ipairs(c.combos) do if j ~= i then rest[#rest + 1] = o end end
					c.combos = #rest > 0 and rest or nil
					if not c.combos then break end
				end
			end
		end
	end
	local function give(list, key, name)
		local shown = _(name)
		for _, c in ipairs(list) do
			if c.name == name or c.name == shown then
				local all = { { key = key } }
				for _, o in ipairs(c.combos or {}) do all[#all + 1] = o end
				c.combos = all; return
			end
		end
	end
	if lay then
		for _, part in ipairs({ { res.keyCommands, lay.keys }, { res.axisCommands, lay.axes } }) do
			for key in pairs(part[2]) do take(part[1], key) end
			for key, name in pairs(part[2]) do if name then give(part[1], key, name) end end
		end
	elseif P.assign then
		local found, fire = pcall(P.assign, "fire")
		if found and fire and fire[1] and fire[1].key then take(res.keyCommands, fire[1].key); give(res.keyCommands, fire[1].key, "Weapon Release") end
	end
end
return res
end
