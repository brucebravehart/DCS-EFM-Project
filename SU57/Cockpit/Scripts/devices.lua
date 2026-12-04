-- Cockpit device IDs (order = creation order in device_init.lua). 13 devices.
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
