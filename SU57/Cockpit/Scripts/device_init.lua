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
-- Radar warning receiver (DCS simple RWR, as in the Community A-4E-C); threats shown on the MFI EW page
creators[devices.RWR]             = { "avSimpleRWR",            S .. "rwr.lua" }
-- Radio presets from the mission editor (SU57.lua panelRadio), channel keys, tunes the R-862 (UHF_RADIO)
creators[devices.RADIO_CTRL]      = { "avLuaDevice",            S .. "radio_ctrl.lua" }
creators[devices.NAV]             = { "avLuaDevice",            S .. "nav.lua" }
creators[devices.FLIGHT_AIDS]     = { "avLuaDevice",            S .. "flight_aids.lua" }
creators[devices.HMD]             = { "avLuaDevice",            S .. "hmd.lua" }
creators[devices.MAP]             = { "avLuaDevice",            S .. "map.lua" }
-- N036 radar: DCS's simple radar does detection and the missile-guiding track (as the Su-35S community mod's
-- custom-radar option); our Lua device runs the modes and displays
creators[devices.RADAR]           = { "avSimpleRadar",          S .. "radar_n036.lua", { devices.ELECTRIC_SYSTEM } }
creators[devices.RADAR_CTRL]      = { "avLuaDevice",            S .. "radar.lua" }
creators[devices.MECH_SOUNDS]     = { "avLuaDevice",            S .. "mech_sounds.lua" }
-- Missile warning, data link, IRST (SU57_EFM.dll runs the DCS sensors; each has a switch in SU57/features.lua)
pcall(dofile, LockOn_Options.script_path .. "../../features.lua")
creators[devices.SENSORS]         = { "avLuaDevice",            S .. "sensors.lua" }
if SU57_FEATURES and SU57_FEATURES.missile_warning then
	creators[devices.MWS]         = { "avMLWS",                 S .. "mws_sensor.lua" }
end
creators[devices.ASSISTANT]       = { "avLuaDevice",            S .. "assistant.lua" }
-- Developer probe devices (dev_flags.lua, roadmap AV-11): one per class, each logs its methods to dcs.log
for id, cls in pairs(SU57_DUMP_NAMES or {}) do
	creators[id] = { cls, S .. "dump_device.lua" }
end

indicators = {}
if ENABLE_DISPLAYS then
	indicators[#indicators + 1] = { "ccIndicator", LockOn_Options.script_path .. "HUD/HUD_init.lua", nil,
		{ { "PNT_HUD_CENTER", "PNT_HUD_DOWN", "PNT_HUD_RIGHT" }, { sz_l = 0.0, sx_l = 0.0, sy_l = 0.0 } } }
	indicators[#indicators + 1] = { "ccIndicator", LockOn_Options.script_path .. "MFI/MFI_L_init.lua", nil,
		{ { "PNT_MFI_L_CENTER", "PNT_MFI_L_DOWN", "PNT_MFI_L_RIGHT" } } }
	indicators[#indicators + 1] = { "ccIndicator", LockOn_Options.script_path .. "MFI/MFI_R_init.lua", nil,
		{ { "PNT_MFI_R_CENTER", "PNT_MFI_R_DOWN", "PNT_MFI_R_RIGHT" } } }
	-- Up-front control panel display under the HUD: radio channel / frequency, fuel
	indicators[#indicators + 1] = { "ccIndicator", LockOn_Options.script_path .. "UFCP/UFCP_init.lua", nil,
		{ { "PNT_UFCP_CENTER", "PNT_UFCP_DOWN", "PNT_UFCP_RIGHT" } } }
	-- Portrait display on the right console: systems check page
	indicators[#indicators + 1] = { "ccIndicator", LockOn_Options.script_path .. "RCD/RCD_init.lua", nil,
		{ { "PNT_RCD_CENTER", "PNT_RCD_DOWN", "PNT_RCD_RIGHT" } } }
end
-- Helmet-mounted display (HMD/HMD_init.lua): an indicator of type HELMET, drawn in front of the eyes, no connectors
-- (as the Su-35S community mod's HMD). Its symbology hides while the pilot looks through the HUD (Systems/hmd.lua).
indicators[#indicators + 1] = { "ccIndicator", LockOn_Options.script_path .. "HMD/HMD_init.lua", nil, nil }
-- Controls indicator (RCtrl+Enter), screen space, no connectors: as in the Community A-4E-C device_init.lua
indicators[#indicators + 1] = { "ccControlsIndicatorBase", LockOn_Options.script_path .. "ControlsIndicator/ControlsIndicator.lua", nil }

dofile(LockOn_Options.common_script_path .. "KNEEBOARD/declare_kneeboard_device.lua")
