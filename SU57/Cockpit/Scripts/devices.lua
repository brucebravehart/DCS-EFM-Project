-- Cockpit device IDs (order = creation order in device_init.lua). 15 devices.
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
