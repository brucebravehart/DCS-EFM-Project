-- Default buttons and axes per device, by the name DCS gives it (without the {id}). The layouts follow what the stock
-- modules do on the same hardware: trigger = fire, second button = gun, stick hat = trim, throttle mini-stick = radar cursor.
-- Values are command names of common_bindings.lua or of DCS's common profile. A key named here is taken away from
-- whatever DCS's common profile puts on it (the stick hat is "look around" there). Unknown devices get pitch, roll,
-- rudder, thrust and the trigger from DCS's own table. Changes made in Options > Controls always win.
local TRIM_HAT = { JOY_BTN_POV1_U = "Trim: Nose Down", JOY_BTN_POV1_D = "Trim: Nose Up",
                   JOY_BTN_POV1_L = "Trim: Left Wing Down", JOY_BTN_POV1_R = "Trim: Right Wing Down" }
local function stick(t) for k, v in pairs(TRIM_HAT) do t[k] = t[k] or v end return t end

local L = {}

L["T.16000M"] = { axes = {}, keys = stick({       -- pitch, roll, twist = rudder come from DCS's table
	JOY_BTN1 = "Weapon Release", JOY_BTN2 = "Weapon Station Step", JOY_BTN3 = "Gun Trigger",
	JOY_BTN4 = "Autopilot - Disengage",
	JOY_BTN5 = "Weapon Mode AA", JOY_BTN6 = "Weapon Mode GUN", JOY_BTN7 = "Weapon Mode AG",
	JOY_BTN8 = "Autopilot - Altitude Hold On/Off", JOY_BTN9 = "Autopilot - Attitude Hold On/Off", JOY_BTN10 = "Master Arm On/Off",
	JOY_BTN11 = "Steerpoint Next", JOY_BTN12 = "Radar Off / Standby / On", JOY_BTN13 = "Data Link: Send + Receive / Receive / Off",
	JOY_BTN14 = "Flaps (landing) toggle", JOY_BTN15 = "IRST On/Off", JOY_BTN16 = "Steerpoint Previous",
}) }

-- The paddles are toe brakes here, because the T.16000M's twist is already the rudder.
L["TWCS Throttle"] = {
	axes = { JOY_X = "Radar Cursor Horizontal", JOY_Y = "Radar Cursor Vertical", JOY_RZ = "Wheel Brakes Differential (centre = none)",
	         JOY_SLIDER1 = "Zoom View", JOY_SLIDER2 = false },
	keys = {
		JOY_BTN1 = "Communication menu", JOY_BTN2 = "Radar Lock Next Target", JOY_BTN3 = "Master Caution Reset",
		JOY_BTN4 = "Radar Range Increase", JOY_BTN5 = "Radar Range Decrease",
		JOY_BTN6 = "Radar Lock / Unlock (target under cursor)", JOY_BTN7 = "Radar Mode: Search / TWS / Ground",
		JOY_BTN8 = "Landing Gear Up/Down", JOY_BTN9 = "Wheel Brakes", JOY_BTN10 = "Airbrake",
		JOY_BTN11 = "Countermeasures Program Dispense", JOY_BTN12 = "Dispense Flare", JOY_BTN13 = "ECM On/Off", JOY_BTN14 = "Dispense Chaff",
	} }

L["T.Flight Hotas X"] = { axes = {}, keys = stick({
	JOY_BTN1 = "Weapon Release", JOY_BTN2 = "Gun Trigger", JOY_BTN3 = "Weapon Station Step", JOY_BTN4 = "Autopilot - Disengage",
	JOY_BTN5 = "Airbrake", JOY_BTN6 = "Flaps (landing) toggle", JOY_BTN7 = "Landing Gear Up/Down", JOY_BTN8 = "Countermeasures Program Dispense",
	JOY_BTN9 = "Radar Lock / Unlock (target under cursor)", JOY_BTN10 = "Radar Lock Next Target", JOY_BTN11 = "Weapon Mode AA", JOY_BTN12 = "Weapon Mode AG",
}) }

L["Joystick - HOTAS Warthog"] = { axes = {}, keys = stick({
	JOY_BTN1 = "Weapon Release", JOY_BTN2 = "Gun Trigger", JOY_BTN3 = "Autopilot - Disengage", JOY_BTN4 = "Wheel Brakes",
	JOY_BTN5 = "Weapon Station Step", JOY_BTN7 = "Radar Lock / Unlock (target under cursor)", JOY_BTN8 = "Radar Range Decrease",
	JOY_BTN9 = "Radar Lock Next Target", JOY_BTN10 = "Radar Range Increase", JOY_BTN11 = "Weapon Mode AA", JOY_BTN12 = "Weapon Mode GUN",
	JOY_BTN13 = "Weapon Mode AG", JOY_BTN14 = "HUD Declutter", JOY_BTN15 = "Countermeasures Program Dispense",
	JOY_BTN16 = "Countermeasures Mode: Off / Manual / Auto", JOY_BTN17 = "Countermeasures Program Select", JOY_BTN18 = "ECM On/Off", JOY_BTN19 = "Helmet Display On/Off",
}) }

L["Throttle - HOTAS Warthog"] = {
	axes = { JOY_X = "Radar Cursor Horizontal", JOY_Y = "Radar Cursor Vertical", JOY_SLIDER1 = "Zoom View" },
	keys = {
		JOY_BTN1 = "Radar Lock / Unlock (target under cursor)", JOY_BTN3 = "Radar Off / Standby / On", JOY_BTN4 = "Radar Mode: Search / TWS / Ground",
		JOY_BTN5 = "IRST On/Off", JOY_BTN6 = "Radar Arrays: Nose / Nose + Cheek", JOY_BTN7 = "Radar Lock Next Target", JOY_BTN8 = "Communication menu",
		JOY_BTN9 = "Airbrake OFF", JOY_BTN10 = "Airbrake ON", JOY_BTN11 = "Dispense Flare", JOY_BTN12 = "Dispense Chaff",
		JOY_BTN13 = "Panel Lighting: Off / Dim / Bright", JOY_BTN14 = "Navigation Lights On/Off", JOY_BTN15 = "Weapon Station Step",
		JOY_BTN18 = "Left Engine Stop", JOY_BTN19 = "Right Engine Stop", JOY_BTN20 = "APU On/Off", JOY_BTN21 = "Landing Gear Up/Down",
		JOY_BTN22 = "Flaps Up", JOY_BTN23 = "Flaps Down", JOY_BTN26 = "Master Caution Reset", JOY_BTN31 = "Engine Start Button L", JOY_BTN32 = "Engine Start Button R",
	} }

return L
