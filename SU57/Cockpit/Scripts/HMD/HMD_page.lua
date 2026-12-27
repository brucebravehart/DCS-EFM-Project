-- Su-57 helmet-mounted display (roadmap AV-15): a compact ring of flight and weapon data around the edge of the
-- view, plus an aiming cross at the helmet boresight. Shown while Systems/hmd.lua sets HMD_VIS.
-- Scale: SetScale(FOV), as the Su-35S community mod's HMD (its symbols span about +-2.6 FOV units). UNIT = 2 puts
-- our +-1 layout inside that. Font sizes stay in base units (SIZE_UNIT, see display_elements.lua); 0.05 x 0.24 =
-- 0.012, the Su-35 HMD's text height. (verify) the size in DCS and tune UNIT / SIZE_UNIT here if needed.
dofile(LockOn_Options.common_script_path .. "elements_defs.lua")
SetScale(FOV)
UNIT = 2.0
SIZE_UNIT = 0.24
COLLIMATED = false
dofile(LockOn_Options.script_path .. "display_elements.lua")

local F, M = "SU57_HUD_FONT", "SU57_HUD"
local S = 0.05

local root = group("hmd_root", "HMD_VIS", 0.5, 1.5)
-- aiming cross at the helmet boresight
lines("hmd_cross_h", root, { {-0.06, 0}, {-0.02, 0} }, M); lines("hmd_cross_h2", root, { {0.02, 0}, {0.06, 0} }, M)
lines("hmd_cross_v", root, { {0, -0.06}, {0, -0.02} }, M); lines("hmd_cross_v2", root, { {0, 0.02}, {0, 0.06} }, M)
-- flight data
text("hmd_ias",  root, -0.55, 0.05, "%4.0f", "DISP_IAS", "RightCenter", S, F)
text("hmd_alt",  root,  0.55, 0.05, "%5.0f", "DISP_ALT", "LeftCenter", S, F)
text("hmd_hdg",  root,  0.0,  0.55, "%03.0f", "FM_HEADING", "CenterCenter", S, F)
text("hmd_g",    root, -0.55, -0.10, "G%3.1f", "FM_NZ", "RightCenter", S * 0.85, F)
text("hmd_aoa",  root, -0.55, -0.22, "a%3.0f", "FM_AOA", "RightCenter", S * 0.85, F)
text("hmd_m",    root,  0.55, -0.10, "M%1.2f", "FM_MACH", "LeftCenter", S * 0.85, F)
-- weapon and threat cues
label("hmd_r77", root, 0.0, -0.45, "R-77", "CenterCenter", S * 0.85, F, "HUD_WPN_TYPE", 0.5, 1.5)
label("hmd_r73", root, 0.0, -0.45, "R-73", "CenterCenter", S * 0.85, F, "HUD_WPN_TYPE", 1.5, 2.5)
label("hmd_gun", root, 0.0, -0.45, "GUN",  "CenterCenter", S * 0.85, F, "HUD_WPN_TYPE", 2.5, 3.5)
for code, n in pairs({ [7] = "R-77M", [8] = "R-74M2", [9] = "R-37M", [10] = "KH-58", [12] = "KH-31", [13] = "KH-35", [14] = "RBK-500" }) do
	label("hmd_wpn_c" .. code, root, 0.0, -0.45, n, "CenterCenter", S * 0.85, F, "HUD_WPN_TYPE", code - 0.5, code + 0.5)
end
label("hmd_arm", root, 0.0, -0.55, "ARM",  "CenterCenter", S * 0.75, F, "HUD_WPN_ARM", 0.5, 1.5)
label("hmd_irlock", root, 0.0, 0.18, "IR LOCK", "CenterCenter", S, F, "HUD_IR_LOCK", 0.5, 1.5)
label("hmd_launch", root, 0.0, 0.35, "LAUNCH", "CenterCenter", S * 1.2, F, "RWR_LAUNCH", 0.5, 1.5)
local mw = group("hmd_mws", "MWS_WARN", 0.5, 1.5, root)
label("hmd_mws_l", mw, -0.03, 0.10, "MISSILE", "CenterCenter", S * 1.2, F)
text("hmd_mws_c", mw, 0.34, 0.10, "%2.0f", "MWS_CLOCK", "CenterCenter", S * 1.2, F)
-- warnings and modes
label("hmd_w_angle",  root, 0.0, -0.30, "ANGLE",  "CenterCenter", S, F, "HUD_WARN", 0.5, 1.5)
label("hmd_w_limit",  root, 0.0, -0.30, "LIMIT",  "CenterCenter", S, F, "HUD_WARN", 1.5, 2.5)
label("hmd_lowalt",   root, 0.0,  0.28, "ALTITUDE", "CenterCenter", S, F, "HUD_LOWALT", 0.5, 1.5)
label("hmd_bingo",    root, 0.55, -0.34, "BINGO", "LeftCenter", S * 0.85, F, "LAMP_BINGO", 0.5, 1.5)
label("hmd_ap1", root, -0.55, 0.30, "AP ATT", "RightCenter", S * 0.8, F, "AP_MODE", 0.5, 1.5)
label("hmd_ap2", root, -0.55, 0.30, "AP ALT", "RightCenter", S * 0.8, F, "AP_MODE", 1.5, 2.5)
label("hmd_ap3", root, -0.55, 0.30, "AP LVL", "RightCenter", S * 0.8, F, "AP_MODE", 2.5, 3.5)
label("hmd_ap4", root, -0.55, 0.30, "AP RTE", "RightCenter", S * 0.8, F, "AP_MODE", 3.5, 4.5)
label("hmd_ap5", root, -0.55, 0.30, "AP ILS", "RightCenter", S * 0.8, F, "AP_MODE", 4.5, 5.5)

-- radar lock and launch-authorised cue (Systems/radar.lua)
tlabel("hmd_rdr_lk", root, 0.55, 0.30, "LOCK", "ЗАХВ", "LeftCenter", S * 0.8, F, "RDR_LOCK", 0.5, 1.5)
local hlk = group("hmd_rdr_g", "RDR_LOCK", 0.5, 1.5, root)
text("hmd_rdr_r", hlk, 0.55, 0.20, "%4.1f", "RDR_L_RANGE", "LeftCenter", S * 0.8, F)
tlabel("hmd_pr", root, 0.0, -0.66, "SHOOT", "ПР", "CenterCenter", S * 1.2, F, "RDR_SHOOT", 0.5, 1.5)
