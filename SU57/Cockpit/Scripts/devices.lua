-- Cockpit device IDs (order = creation order in device_init.lua). 22 devices.
-- New devices go at the end so existing IDs (clickabledata, input profiles) stay the same.
local count = 0
local function counter() count = count + 1; return count end

devices = {}
devices["ELECTRIC_SYSTEM"] = counter()  -- 1
devices["ENGINE_APU"]      = counter()  -- 2
devices["FCS_PANEL"]       = counter()  -- 3
devices["GEAR"]            = counter()  -- 4
devices["LIGHTS"]          = counter()  -- 5
devices["WEAPON_SYSTEM"]   = counter()  -- 6
devices["HUD"]             = counter()  -- 7
devices["MFI_L"]           = counter()  -- 8
devices["MFI_R"]           = counter()  -- 9
devices["WARNING"]         = counter()  -- 10
devices["INTERCOM"]        = counter()  -- 11
devices["UHF_RADIO"]       = counter()  -- 12
devices["NVG"]             = counter()  -- 13
devices["RWR"]             = counter()  -- 14
devices["RADIO_CTRL"]      = counter()  -- 15
devices["NAV"]             = counter()  -- 16 waypoint navigation (Systems/nav.lua)
devices["FLIGHT_AIDS"]     = counter()  -- 17 autopilot, drag chute, radar altitude, bingo (Systems/flight_aids.lua)
devices["HMD"]             = counter()  -- 18 helmet-mounted display logic (Systems/hmd.lua)
devices["MAP"]             = counter()  -- 19 MFI situation map (Systems/map.lua)
devices["RADAR"]           = counter()  -- 20 N036 radar, DCS detection and track (Systems/radar_n036.lua)
devices["RADAR_CTRL"]      = counter()  -- 21 N036 modes, arrays, lock, IFF, launch zones (Systems/radar.lua)
devices["MECH_SOUNDS"]     = counter()  -- 22 gear, bay door, canopy, airbrake and release sounds (Systems/mech_sounds.lua)
devices["SENSORS"]         = counter()  -- 23 missile warning, data link, IRST: switches and displays (Systems/sensors.lua)
devices["MWS"]             = counter()  -- 24 missile approach warning, DCS optical detector (Systems/mws_sensor.lua)
devices["ASSISTANT"]       = counter()  -- 25 pilot assistant: the next action on the right display (Systems/assistant.lua)

-- Developer probe devices (roadmap AV-11), only with SU57_DEV_DUMP in dev_flags.lua. Last, so normal IDs never move.
if LockOn_Options and LockOn_Options.script_path and SU57_DEV_DUMP == nil then
	pcall(dofile, LockOn_Options.script_path .. "dev_flags.lua")
end
SU57_DUMP_NAMES = {}
if SU57_DEV_DUMP and SU57_DEV_DUMP_CLASSES then
	for _, cls in ipairs(SU57_DEV_DUMP_CLASSES) do
		local id = counter()
		devices["DUMP_" .. cls] = id
		SU57_DUMP_NAMES[id] = cls
	end
end
