dofile(LockOn_Options.script_path .. "devices.lua")
dofile(LockOn_Options.common_script_path .. "tools.lua")
dofile(LockOn_Options.script_path .. "materials.lua")

-- Displays need the connectors PNT_HUD_* and PNT_MFI_* in the cockpit model (SU57_REPORT.md, section 8).
-- The stand-in cockpit (see mainpanel_init.lua) does not have them, so they are off until a Su-57
-- cockpit .edm exists. Flight data can be read meanwhile with the DCS info bar (LCtrl+Y).
local ENABLE_DISPLAYS = false

MainPanel = { "ccMainPanel", LockOn_Options.script_path .. "mainpanel_init.lua" }

local S = LockOn_Options.script_path .. "Systems/"
creators = {}
creators[devices.ELECTRIC_SYSTEM] = { "avSimpleElectricSystem", S .. "electric_system.lua" }
creators[devices.ENGINE_APU]      = { "avLuaDevice",            S .. "engine_apu.lua" }
creators[devices.FCS_PANEL]       = { "avLuaDevice",            S .. "fcs_panel.lua" }
creators[devices.GEAR]            = { "avLuaDevice",            S .. "gear_system.lua" }
creators[devices.LIGHTS]          = { "avLuaDevice",            S .. "lights.lua" }
creators[devices.WEAPON_SYSTEM]   = { "avSimpleWeaponSystem",   S .. "weapon_system.lua" }
creators[devices.HUD]             = { "avLuaDevice",            S .. "hud.lua" }
creators[devices.MFI_L]           = { "avLuaDevice",            S .. "mfi_left.lua" }
creators[devices.MFI_R]           = { "avLuaDevice",            S .. "mfi_right.lua" }
creators[devices.WARNING]         = { "avLuaDevice",            S .. "warning_system.lua" }

indicators = {}
if ENABLE_DISPLAYS then
	indicators[#indicators + 1] = { "ccIndicator", LockOn_Options.script_path .. "HUD/HUD_init.lua", nil,
		{ { "PNT_HUD_CENTER", "PNT_HUD_DOWN", "PNT_HUD_RIGHT" }, { sz_l = 0.0, sx_l = 0.0, sy_l = 0.0 } } }
	indicators[#indicators + 1] = { "ccIndicator", LockOn_Options.script_path .. "MFI/MFI_L_init.lua", nil,
		{ { "PNT_MFI_L_CENTER", "PNT_MFI_L_DOWN", "PNT_MFI_L_RIGHT" } } }
	indicators[#indicators + 1] = { "ccIndicator", LockOn_Options.script_path .. "MFI/MFI_R_init.lua", nil,
		{ { "PNT_MFI_R_CENTER", "PNT_MFI_R_DOWN", "PNT_MFI_R_RIGHT" } } }
end

dofile(LockOn_Options.common_script_path .. "KNEEBOARD/declare_kneeboard_device.lua")
