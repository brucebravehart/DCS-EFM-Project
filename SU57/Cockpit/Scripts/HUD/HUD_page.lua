-- Su-57 HUD: speed, altitude, Mach, G, AoA, vertical speed, heading, horizon line,
-- ANGLE / LIMIT / DIRECT warnings.
SetScale(MILLYRADIANS)                           -- collimator HUD: units are angles, as in Community A-4E-C
UNIT = 130                                       -- +-1 = +-130 mrad (about +-7.5 deg, the combiner size)
dofile(LockOn_Options.script_path .. "display_elements.lua")

local F, M = "SU57_HUD_FONT", "SU57_HUD"
local S = 0.065                                  -- text height

local root = group("hud_root", "HUD_POWER", 0.05, 1.1)
local full = group("hud_full", "HUD_DECLUTTER", -0.1, 0.1, root)   -- hidden when decluttered

-- Speed (left) and altitude (right) boxes
text("hud_ias", root, -0.62, 0.0, "%4.0f", "FM_IAS", "RightCenter", S, F)
lines("hud_ias_box", root, { {-0.82, -0.06}, {-0.56, -0.06}, {-0.56, 0.06}, {-0.82, 0.06}, {-0.82, -0.06} }, M)
text("hud_alt", root, 0.62, 0.0, "%5.0f", "FM_ALT", "LeftCenter", S, F)
lines("hud_alt_box", root, { {0.56, -0.06}, {0.86, -0.06}, {0.86, 0.06}, {0.56, 0.06}, {0.56, -0.06} }, M)

-- Mach, G, AoA (left column), vertical speed (right)
text("hud_mach", full, -0.80, -0.20, "M%1.2f", "FM_MACH", "LeftCenter", S * 0.85, F)
text("hud_g",    full, -0.80, -0.32, "G%3.1f", "FM_NZ",   "LeftCenter", S * 0.85, F)
text("hud_aoa",  full, -0.80, -0.44, "a%3.0f", "FM_AOA",  "LeftCenter", S * 0.85, F)
text("hud_vvi",  full,  0.80, -0.20, "%+4.0f", "FM_VVI",  "RightCenter", S * 0.85, F)

-- Heading (top)
text("hud_hdg", root, 0.0, 0.78, "%03.0f", "FM_HEADING", "CenterCenter", S, F)
lines("hud_hdg_mark", root, { {0.0, 0.70}, {0.0, 0.66} }, M)

-- Aircraft reference (waterline) and horizon line (moves with pitch, rotates with roll)
lines("hud_wl", root, { {-0.10, 0.0}, {-0.04, 0.0}, {-0.02, -0.03}, {0.0, 0.0}, {0.02, -0.03}, {0.04, 0.0}, {0.10, 0.0} }, M)
local hz = lines("hud_horizon", root, { {-0.55, 0.0}, {-0.12, 0.0} }, M)
hz.element_params = { "FM_ROLL", "FM_PITCH" }
hz.controllers = { { "rotate_using_parameter", 0, -math.rad(1) }, { "move_up_down_using_parameter", 1, -math.rad(1) * 1000 } }   -- conformal: 17.45 mrad per degree of pitch
local hz2 = lines("hud_horizon_r", root, { {0.12, 0.0}, {0.55, 0.0} }, M)
hz2.element_params = hz.element_params
hz2.controllers = hz.controllers

-- Gear down indicator
label("hud_gear", full, 0.0, -0.62, "GEAR", "CenterCenter", S * 0.8, F, "GEAR_STATE", 1.5, 2.5)

-- Warnings (HUD_WARN: 1 ANGLE, 2 LIMIT, 3 DIRECT)
label("hud_w_angle",  root, 0.0, 0.30, "ANGLE",  "CenterCenter", S * 1.3, F, "HUD_WARN", 0.5, 1.5)
label("hud_w_limit",  root, 0.0, 0.30, "LIMIT",  "CenterCenter", S * 1.3, F, "HUD_WARN", 1.5, 2.5)
label("hud_w_direct", root, 0.0, 0.30, "DIRECT", "CenterCenter", S * 1.3, F, "HUD_WARN", 2.5, 3.5)
