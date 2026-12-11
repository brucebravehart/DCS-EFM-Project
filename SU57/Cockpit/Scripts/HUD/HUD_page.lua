-- Su-57 HUD: speed, altitude, Mach, G, AoA, vertical speed, heading, horizon line,
-- ANGLE / LIMIT / DIRECT warnings.
-- elements_defs.lua defines MILLYRADIANS (= 2), h_clip_relations etc. Without it MILLYRADIANS is nil, SetScale keeps
-- the default scale and every symbol is drawn ~60x too large, off the combiner (stock F-14 definitions.lua loads it
-- the same way before SetScale).
dofile(LockOn_Options.common_script_path .. "elements_defs.lua")
SetScale(MILLYRADIANS)                           -- collimator HUD: units are angles, as in Community A-4E-C
UNIT = 130                                       -- +-1 = +-130 mrad (about +-7.5 deg, the combiner size)
SIZE_UNIT = UNIT / 1000                          -- font sizes / line widths in radians (see display_elements.lua)
COLLIMATED = true                                -- project symbols to infinity (see display_elements.lua)
dofile(LockOn_Options.script_path .. "display_elements.lua")

local F, M = "SU57_HUD_FONT", "SU57_HUD"
local S = 0.05                                   -- text height: 0.05 * 130 mrad = 6.5 mrad (A-4E-C: 5.8)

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

-- Glass mask: an invisible collimated rectangle the size of the combiner as seen from the eye (about +-146 mrad
-- wide, +130 / -112 mrad tall, measured on a DCS screenshot) writes stencil level CLIP. Elements set to COMPARE
-- with that level are only drawn inside it, so the ladder slides smoothly off the glass edge instead of rungs
-- popping in and out (the stock F/A-18C HUD and the Community A-4E-C clip their ladders the same way).
local CLIP = DEFAULT_LEVEL + 1
local mask = CreateElement "ceMeshPoly"
mask.name = "hud_glass_mask"; mask.parent_element = "hud_root"
mask.primitivetype = "triangles"; mask.material = "SU57_HUD_MASK"
mask.vertices = { {-1.12 * UNIT, -0.86 * UNIT}, {-1.12 * UNIT, 1.0 * UNIT}, {1.12 * UNIT, 1.0 * UNIT}, {1.12 * UNIT, -0.86 * UNIT} }
mask.indices = { 0, 1, 2, 0, 2, 3 }
mask.h_clip_relation = h_clip_relations.REWRITE_LEVEL; mask.level = CLIP
mask.isdraw = true; mask.isvisible = false; mask.change_opacity = false; mask.collimated = true
Add(mask)
local function clip(e) e.h_clip_relation = h_clip_relations.COMPARE; e.level = CLIP; return e end

-- Aircraft reference (waterline) and horizon line (moves with pitch, rotates with roll). Controller gains are in
-- base units (radians per degree here), not milliradians: see moving_group in display_elements.lua.
lines("hud_wl", root, { {-0.10, 0.0}, {-0.04, 0.0}, {-0.02, -0.03}, {0.0, 0.0}, {0.02, -0.03}, {0.04, 0.0}, {0.10, 0.0} }, M)
local ROLL_GAIN, PITCH_GAIN = -math.rad(1), -math.rad(1)     -- per degree of FM_ROLL / FM_PITCH
local CONFORMAL = { { "rotate_using_parameter", 0, ROLL_GAIN }, { "move_up_down_using_parameter", 1, PITCH_GAIN } }
local hz = clip(lines("hud_horizon", root, { {-0.55, 0.0}, {-0.12, 0.0} }, M))
hz.element_params = { "FM_ROLL", "FM_PITCH" }; hz.controllers = CONFORMAL
local hz2 = clip(lines("hud_horizon_r", root, { {0.12, 0.0}, {0.55, 0.0} }, M))
hz2.element_params = hz.element_params; hz2.controllers = CONFORMAL

-- Gear down indicator
label("hud_gear", full, 0.0, -0.62, "GEAR", "CenterCenter", S * 0.8, F, "GEAR_STATE", 1.5, 2.5)

-- Warnings (HUD_WARN: 1 ANGLE, 2 LIMIT, 3 DIRECT)
label("hud_w_angle",  root, 0.0, 0.30, "ANGLE",  "CenterCenter", S * 1.3, F, "HUD_WARN", 0.5, 1.5)
label("hud_w_limit",  root, 0.0, 0.30, "LIMIT",  "CenterCenter", S * 1.3, F, "HUD_WARN", 1.5, 2.5)
label("hud_w_direct", root, 0.0, 0.30, "DIRECT", "CenterCenter", S * 1.3, F, "HUD_WARN", 2.5, 3.5)

-- Radar warning (Systems/rwr.lua): blinking LAUNCH on a missile launch, LOCK while a radar tracks us
label("hud_rwr_launch", root, 0.0, 0.45, "LAUNCH", "CenterCenter", S * 1.3, F, "RWR_LAUNCH", 0.5, 1.5)
label("hud_rwr_lock",   full, 0.0, 0.56, "LOCK",   "CenterCenter", S * 0.9, F, "RWR_LOCK", 0.5, 1.5)

-- Pitch ladder (roadmap HUD-2): rungs every 5 deg, conformal like the horizon line (rotate with roll, 1 deg per
-- degree of pitch), clipped to the glass by the mask above. Rungs more than 15 deg from the current pitch are
-- switched off only to save drawing; they are well outside the glass by then. Climb rungs are solid with ends
-- turned down; dive rungs dashed with ends turned up.
local ladder = CreateElement "ceSimple"
ladder.name = "hud_ladder"; ladder.parent_element = "hud_full"
ladder.element_params = hz.element_params; ladder.controllers = CONFORMAL
ladder.collimated = true
Add(ladder)
local DEG = math.rad(1) * 1000 / UNIT                -- HUD units per degree
local function rung_part(name, verts, d)
	local e = clip(lines(name, "hud_ladder", verts, M))
	e.element_params = { "FM_PITCH" }; e.controllers = { { "parameter_in_range", 0, d - 15, d + 15 } }
end
for d = -85, 85, 5 do
	if d ~= 0 then
		local y, t = d * DEG, (d > 0) and -0.03 or 0.03
		if d > 0 then
			rung_part("hud_rung" .. d, { {-0.40, y + t}, {-0.40, y}, {-0.14, y} }, d)
			rung_part("hud_rung_r" .. d, { {0.14, y}, {0.40, y}, {0.40, y + t} }, d)
		else
			rung_part("hud_rung" .. d, { {-0.40, y + t}, {-0.40, y}, {-0.33, y} }, d)
			for i, xs in ipairs({ {-0.29, -0.21}, {-0.18, -0.14}, {0.14, 0.18}, {0.21, 0.29} }) do
				rung_part("hud_rung" .. d .. "_" .. i, { {xs[1], y}, {xs[2], y} }, d)
			end
			rung_part("hud_rung_r" .. d, { {0.33, y}, {0.40, y}, {0.40, y + t} }, d)
		end
		clip(label("hud_rung_n" .. d, "hud_ladder", -0.44, y, tostring(math.abs(d)), "RightCenter", S * 0.7, F,
		           "FM_PITCH", d - 15, d + 15))
	end
end

-- Flight-path marker (Systems/hud.lua HUD_FPM_*): circle with wings and fin; a cross over it while it is held
-- at the combiner edge (ghost).
local fpm = moving_group("hud_fpm", "hud_root", "HUD_FPM_VIS", "HUD_FPM_X", "HUD_FPM_Y")
circle("hud_fpm_c", fpm, 0, 0, 0.035, M, nil, 20)
lines("hud_fpm_wl", fpm, { {-0.10, 0}, {-0.035, 0} }, M)
lines("hud_fpm_wr", fpm, { {0.035, 0}, {0.10, 0} }, M)
lines("hud_fpm_fin", fpm, { {0, 0.035}, {0, 0.075} }, M)
local gx = lines("hud_fpm_ghost", fpm, { {-0.05, -0.05}, {0.05, 0.05} }, M)
gx.element_params = { "HUD_FPM_GHOST" }; gx.controllers = { { "parameter_in_range", 0, 0.5, 1.5 } }
local gx2 = lines("hud_fpm_ghost2", fpm, { {-0.05, 0.05}, {0.05, -0.05} }, M)
gx2.element_params = gx.element_params; gx2.controllers = gx.controllers

-- R-73 seeker (Systems/weapon_system.lua HUD_IR_*): circle at the seeker line of sight; a second, smaller circle
-- and "LOCK" once the seeker tracks a target.
local ir = moving_group("hud_ir", "hud_root", "HUD_IR_VIS", "HUD_IR_X", "HUD_IR_Y")
circle("hud_ir_c", ir, 0, 0, 0.07, M, nil, 32)
local irl = circle("hud_ir_lock", ir, 0, 0, 0.035, M, nil, 24)
irl.element_params = { "HUD_IR_LOCK" }; irl.controllers = { { "parameter_in_range", 0, 0.5, 1.5 } }

-- Gun pipper (HUD_GUN_*): ring with a centre dot
local gun = moving_group("hud_gun", "hud_root", "HUD_GUN_VIS", "HUD_GUN_X", "HUD_GUN_Y")
circle("hud_gun_c", gun, 0, 0, 0.09, M, nil, 32)
circle("hud_gun_dot", gun, 0, 0, 0.006, M, nil, 8)

-- Weapon block (HUD_WPN_*), lower right: type, count, ARM / SAFE
label("hud_wpn_r77", full, 0.60, -0.56, "R-77", "LeftCenter", S * 0.85, F, "HUD_WPN_TYPE", 0.5, 1.5)
label("hud_wpn_r73", full, 0.60, -0.56, "R-73", "LeftCenter", S * 0.85, F, "HUD_WPN_TYPE", 1.5, 2.5)
label("hud_wpn_gun", full, 0.60, -0.56, "GUN",  "LeftCenter", S * 0.85, F, "HUD_WPN_TYPE", 2.5, 3.5)
label("hud_wpn_ag",  full, 0.60, -0.56, "A-G",  "LeftCenter", S * 0.85, F, "HUD_WPN_TYPE", 3.5, 4.5)
text("hud_wpn_n",    full, 0.86, -0.56, "%1.0f", "HUD_WPN_COUNT", "RightCenter", S * 0.85, F)
label("hud_wpn_arm",  full, 0.60, -0.68, "ARM",  "LeftCenter", S * 0.85, F, "HUD_WPN_ARM", 0.5, 1.5)
label("hud_wpn_safe", full, 0.60, -0.68, "SAFE", "LeftCenter", S * 0.85, F, "HUD_WPN_ARM", -0.5, 0.5)

-- Steering tick under the heading (Systems/nav.lua HUD_STEER_X: 0.02 per degree of turn, held at +-0.6)
local steer = moving_group("hud_steer", "hud_full", "NAV_VALID", "HUD_STEER_X", "HUD_STEER_Y0")
lines("hud_steer_t", steer, { {-0.025, 0.62}, {0, 0.66}, {0.025, 0.62}, {-0.025, 0.62} }, M)
