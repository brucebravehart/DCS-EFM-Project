dofile(LockOn_Options.script_path .. "devices.lua")
dofile(LockOn_Options.common_script_path .. "tools.lua")
dofile(LockOn_Options.script_path .. "materials.lua")

-- Displays are drawn on the connectors PNT_HUD_* and PNT_MFI_* of the cockpit model (tools/cockpit/build_cockpit.py).
local ENABLE_DISPLAYS = true   -- Cockpit_Su-57.edm has PNT_HUD_* / PNT_MFI_L_* / PNT_MFI_R_*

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
-- Radio and helmet (structure as in the Community A-4E-C, without its EFM data-bus hooks)
local R = LockOn_Options.script_path
creators[devices.INTERCOM]        = { "avIntercom",           R .. "Radio/intercom.lua",  { devices.UHF_RADIO } }
creators[devices.UHF_RADIO]       = { "avUHF_ARC_164",        R .. "Radio/uhf_radio.lua", { devices.INTERCOM, devices.ELECTRIC_SYSTEM } }
creators[devices.NVG]             = { "avNightVisionGoggles", R .. "HELMET/NVG.lua",      {} }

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
