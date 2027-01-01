-- Su-57 HUD: speed, altitude, Mach, G, AoA, vertical speed, heading, horizon line,
-- ANGLE / LIMIT / DIRECT warnings.
-- elements_defs.lua defines MILLYRADIANS (= 2), h_clip_relations etc. Without it MILLYRADIANS is nil, SetScale keeps
-- the default scale and every symbol is drawn ~60x too large, off the combiner (stock F-14 definitions.lua loads it
-- the same way before SetScale).
dofile(LockOn_Options.common_script_path .. "elements_defs.lua")
SetScale(MILLYRADIANS)                           -- collimator HUD: units are angles, as in Community A-4E-C
UNIT = 130                                       -- +-1 = +-130 mrad (about +-7.5 deg, the combiner size)
SIZE_UNIT = UNIT / 1000                          -- font sizes / line widths in radians (see display_elements.lua)
DIM_PARAM = "HUD_POWER"                          -- brightness knob: every symbol takes its opacity from it (0..1)
LINE_W = 0.006                                   -- lines strong enough against a bright sky
COLLIMATED = true                                -- project symbols to infinity (see display_elements.lua)
dofile(LockOn_Options.script_path .. "display_elements.lua")

local F, M = "SU57_HUD_FONT", "SU57_HUD"
local S = 0.05                                   -- text height: 0.05 * 130 mrad = 6.5 mrad (A-4E-C: 5.8)

local root = group("hud_root", "HUD_POWER", 0.05, 1.1)
-- First thing under the root, or the groups below would be drawn before it. Glass mask: an invisible collimated rectangle the size of the combiner as seen from the eye (about +-146 mrad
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
local full = group("hud_full", "HUD_DECLUTTER", -0.1, 0.1, root)   -- hidden when decluttered

-- Speed (left) and altitude (right) boxes
text("hud_ias", root, -0.62, 0.0, "%4.0f", "DISP_IAS", "RightCenter", S, F)
lines("hud_ias_box", root, { {-0.82, -0.06}, {-0.56, -0.06}, {-0.56, 0.06}, {-0.82, 0.06}, {-0.82, -0.06} }, M)
text("hud_alt", root, 0.62, 0.0, "%5.0f", "DISP_ALT", "LeftCenter", S, F)
lines("hud_alt_box", root, { {0.56, -0.06}, {0.86, -0.06}, {0.86, 0.06}, {0.56, 0.06}, {0.56, -0.06} }, M)

-- Mach, G, AoA (left column), vertical speed (right)
text("hud_mach", full, -0.80, -0.20, "M%1.2f", "FM_MACH", "LeftCenter", S * 0.85, F)
text("hud_g",    full, -0.80, -0.32, "G%3.1f", "FM_NZ",   "LeftCenter", S * 0.85, F)
text("hud_aoa",  full, -0.80, -0.44, "a%3.0f", "FM_AOA",  "LeftCenter", S * 0.85, F)
text("hud_vvi",  full,  0.80, -0.20, "%+4.0f", "DISP_VVI",  "RightCenter", S * 0.85, F)

-- Heading (top)
text("hud_hdg", root, 0.0, 0.78, "%03.0f", "FM_HEADING", "CenterCenter", S, F)
lines("hud_hdg_mark", root, { {0.0, 0.665}, {0.0, 0.645} }, M)   -- lubber line under the heading tape


-- Aircraft reference (waterline) and horizon line (moves with pitch, rotates with roll). Controller gains are in
-- base units (radians per degree here), not milliradians: see moving_group in display_elements.lua.
lines("hud_wl", root, { {-0.10, 0.0}, {-0.04, 0.0}, {-0.02, -0.03}, {0.0, 0.0}, {0.02, -0.03}, {0.04, 0.0}, {0.10, 0.0} }, M)
-- rotate_using_parameter turns COUNTER-clockwise for a positive value (read from CockpitBase.dll 2.9.34), and the move
-- controllers then shift along the turned axes: in a right bank the horizon rises on the right.
local ROLL_GAIN, PITCH_GAIN = math.rad(1), -math.rad(1)      -- per degree of FM_ROLL / FM_PITCH
local CONFORMAL = { { "rotate_using_parameter", 0, ROLL_GAIN }, { "move_up_down_using_parameter", 1, PITCH_GAIN } }
local hz = clip(lines("hud_horizon", root, { {-0.55, 0.0}, {-0.12, 0.0} }, M))
bind(hz, { "FM_ROLL", "FM_PITCH" }, CONFORMAL)
local hz2 = clip(lines("hud_horizon_r", root, { {0.12, 0.0}, {0.55, 0.0} }, M))
bind(hz2, { "FM_ROLL", "FM_PITCH" }, CONFORMAL)

-- Gear down indicator
label("hud_gear", full, 0.0, -0.62, "GEAR", "CenterCenter", S * 0.8, F, "GEAR_STATE", 1.5, 2.5)

-- Warnings (HUD_WARN: 1 ANGLE, 2 LIMIT, 3 DIRECT)
label("hud_w_angle",  root, 0.0, 0.30, "ANGLE",  "CenterCenter", S * 1.3, F, "HUD_WARN", 0.5, 1.5)
label("hud_w_limit",  root, 0.0, 0.30, "LIMIT",  "CenterCenter", S * 1.3, F, "HUD_WARN", 1.5, 2.5)
label("hud_w_direct", root, 0.0, 0.30, "DIRECT", "CenterCenter", S * 1.3, F, "HUD_WARN", 2.5, 3.5)

-- Radar warning (Systems/rwr.lua): blinking LAUNCH on a missile launch, LOCK while a radar tracks us
label("hud_rwr_launch", root, 0.0, 0.45, "LAUNCH", "CenterCenter", S * 1.3, F, "RWR_LAUNCH", 0.5, 1.5)
label("hud_rwr_lock",   full, 0.0, 0.56, "LOCKED ON",   "CenterCenter", S * 0.9, F, "RWR_LOCK", 0.5, 1.5)
-- Missile approach warning (Systems/sensors.lua): blinking, with the clock position of the most urgent missile
local mw = group("hud_mws", "MWS_WARN", 0.5, 1.5, root)
label("hud_mws_l", mw, -0.03, 0.18, "MISSILE", "CenterCenter", S * 1.3, F)
text("hud_mws_c", mw, 0.38, 0.18, "%2.0f", "MWS_CLOCK", "CenterCenter", S * 1.3, F)
-- IRST contacts (bearings only): small crosses at their true place, clipped to the glass
for i = 1, 16 do
	local c = "IRST_S" .. i .. "_"
	local g = moving_group("hud_ir_g" .. i, full, c .. "VIS", c .. "HX", c .. "HY")
	clip(lines("hud_ir_a" .. i, g, { { -0.035, 0 }, { 0.035, 0 } }, M))
	clip(lines("hud_ir_b" .. i, g, { { 0, -0.035 }, { 0, 0.035 } }, M))
end

-- Pitch ladder (roadmap HUD-2): rungs every 5 deg, conformal like the horizon line (rotate with roll, 1 deg per
-- degree of pitch), clipped to the glass by the mask above. Rungs more than 15 deg from the current pitch are
-- switched off only to save drawing; they are well outside the glass by then. Climb rungs are solid with ends
-- turned down; dive rungs dashed with ends turned up.
local ladder = CreateElement "ceSimple"
ladder.name = "hud_ladder"; ladder.parent_element = "hud_full"
ladder.element_params = { "FM_ROLL", "FM_PITCH" }; ladder.controllers = CONFORMAL
ladder.collimated = true
Add(ladder)
local DEG = math.rad(1) * 1000 / UNIT                -- HUD units per degree
local function rung_part(name, verts, d)
	local e = clip(lines(name, "hud_ladder", verts, M))
	bind(e, { "FM_PITCH" }, { { "parameter_in_range", 0, d - 15, d + 15 } })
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
bind(gx, { "HUD_FPM_GHOST" }, { { "parameter_in_range", 0, 0.5, 1.5 } })
local gx2 = lines("hud_fpm_ghost2", fpm, { {-0.05, 0.05}, {0.05, -0.05} }, M)
bind(gx2, { "HUD_FPM_GHOST" }, { { "parameter_in_range", 0, 0.5, 1.5 } })

-- R-73 seeker (Systems/weapon_system.lua HUD_IR_*): circle at the seeker line of sight; a second, smaller circle
-- and "LOCK" once the seeker tracks a target.
local ir = moving_group("hud_ir", "hud_root", "HUD_IR_VIS", "HUD_IR_X", "HUD_IR_Y")
circle("hud_ir_c", ir, 0, 0, 0.07, M, nil, 32)
local irl = circle("hud_ir_lock", ir, 0, 0, 0.035, M, nil, 24)
bind(irl, { "HUD_IR_LOCK" }, { { "parameter_in_range", 0, 0.5, 1.5 } })

-- Gun pipper (HUD_GUN_*): ring with a centre dot
local gun = moving_group("hud_gun", "hud_root", "HUD_GUN_VIS", "HUD_GUN_X", "HUD_GUN_Y")
circle("hud_gun_c", gun, 0, 0, 0.09, M, nil, 32)
circle("hud_gun_dot", gun, 0, 0, 0.006, M, nil, 8)

-- CCIP bomb pipper (HUD_CCIP_*, Systems/weapon_system.lua): cross in a circle where the bomb lands if released now.
-- Two bars over it = the impact point is outside the HUD (steepen the dive). Ground distance and fall time at right.
local bp = moving_group("hud_ccip", "hud_root", "HUD_CCIP_VIS", "HUD_CCIP_X", "HUD_CCIP_Y")
circle("hud_ccip_c", bp, 0, 0, 0.05, M, nil, 24)
lines("hud_ccip_h", bp, { { -0.02, 0 }, { 0.02, 0 } }, M)
lines("hud_ccip_v", bp, { { 0, -0.02 }, { 0, 0.02 } }, M)
for k, y in ipairs({ 0.07, 0.09 }) do
	local e = lines("hud_ccip_off" .. k, bp, { { -0.06, y }, { 0.06, y } }, M)
	bind(e, { "HUD_CCIP_OFF" }, { { "parameter_in_range", 0, 0.5, 1.5 } })
end
-- Marked target (HUD_MARK_*, HUD_CCRP_*): small cross to mark with, box over the mark, steering line and seconds to release
local sg = group("hud_sight", "HUD_SIGHT_VIS", 0.5, 1.5, "hud_root")
lines("hud_sight_h", sg, { { -0.03, -0.346 }, { 0.03, -0.346 } }, M)
lines("hud_sight_v", sg, { { 0, -0.376 }, { 0, -0.316 } }, M)
local mk = moving_group("hud_mark", "hud_root", "HUD_MARK_VIS", "HUD_MARK_X", "HUD_MARK_Y")
lines("hud_mark_b", mk, { { 0, 0.045 }, { 0.045, 0 }, { 0, -0.045 }, { -0.045, 0 }, { 0, 0.045 } }, M)
local mo = lines("hud_mark_off", mk, { { -0.05, 0.06 }, { 0.05, 0.06 } }, M)
bind(mo, { "HUD_MARK_OFF" }, { { "parameter_in_range", 0, 0.5, 1.5 } })
local cr = moving_group("hud_ccrp", "hud_root", "HUD_CCRP_VIS", "HUD_CCRP_X", "HUD_CCRP_VIS0")
lines("hud_ccrp_l", cr, { { 0, -0.30 }, { 0, 0.30 } }, M)
local ct = group("hud_ccrp_txt", "HUD_CCRP_VIS", 0.5, 1.5, "hud_full")
text("hud_ccrp_t", ct, 0.60, -0.44, "TR%2.0f", "HUD_CCRP_T", "LeftCenter", S * 0.75, F)
label("hud_ccrp_on", ct, 0.60, -0.50, "AUTO", "LeftCenter", S * 0.75, F, "HUD_CCRP_ON", 0.5, 1.5)
local bt = group("hud_ccip_txt", "HUD_CCIP_VIS", 0.5, 1.5, "hud_full")
text("hud_ccip_km", bt, 0.86, -0.44, "D%4.1f", "DISP_CCIP_RANGE", "RightCenter", S * 0.75, F)
text("hud_ccip_s", bt, 0.60, -0.44, "T%2.0f", "HUD_CCIP_S", "LeftCenter", S * 0.75, F)

-- Weapon block (HUD_WPN_*), lower right: type, count, ARM / SAFE
label("hud_wpn_r77", full, 0.60, -0.56, "R-77", "LeftCenter", S * 0.85, F, "HUD_WPN_TYPE", 0.5, 1.5)
label("hud_wpn_r73", full, 0.60, -0.56, "R-73", "LeftCenter", S * 0.85, F, "HUD_WPN_TYPE", 1.5, 2.5)
label("hud_wpn_gun", full, 0.60, -0.56, "GUN",  "LeftCenter", S * 0.85, F, "HUD_WPN_TYPE", 2.5, 3.5)
label("hud_wpn_ag",  full, 0.60, -0.56, "A-G",  "LeftCenter", S * 0.85, F, "HUD_WPN_TYPE", 3.5, 4.5)
label("hud_wpn_f5",  full, 0.56, -0.56, "FAB-500", "LeftCenter", S * 0.75, F, "HUD_WPN_TYPE", 4.5, 5.5)
label("hud_wpn_f2",  full, 0.56, -0.56, "FAB-250", "LeftCenter", S * 0.75, F, "HUD_WPN_TYPE", 5.5, 6.5)
for code, n in pairs({ [7] = "R-77M", [8] = "R-74M2", [9] = "R-37M", [10] = "KH-58", [12] = "KH-31", [13] = "KH-35", [14] = "RBK-500" }) do
	label("hud_wpn_c" .. code, full, 0.56, -0.56, n, "LeftCenter", S * 0.8, F, "HUD_WPN_TYPE", code - 0.5, code + 0.5)
end
text("hud_wpn_n",    full, 0.86, -0.56, "%1.0f", "HUD_WPN_COUNT", "RightCenter", S * 0.85, F)
label("hud_wpn_arm",  full, 0.60, -0.68, "ARM",  "LeftCenter", S * 0.85, F, "HUD_WPN_ARM", 0.5, 1.5)
label("hud_wpn_safe", full, 0.60, -0.68, "SAFE", "LeftCenter", S * 0.85, F, "HUD_WPN_ARM", -0.5, 0.5)

-- Steering tick under the heading (Systems/nav.lua HUD_STEER_X: 0.02 per degree of turn, held at +-0.6)
local steer = moving_group("hud_steer", "hud_full", "NAV_VALID", "HUD_STEER_X", "HUD_STEER_Y0")
lines("hud_steer_t", steer, { {-0.025, 0.62}, {0, 0.66}, {0.025, 0.62}, {-0.025, 0.62} }, M)

-- Heading tape (Systems/hud.lua HUD_HDG_*, roadmap HUD-5) between the heading readout and the steering tick:
-- ticks every 5 deg, numbers every 10 deg, 0.02 units per degree, clipped to +-0.30 by its own stencil window.
-- The window is a second mask drawn after the glass mask, so inside it the stencil holds TAPE instead of CLIP.
local TAPE = CLIP + 1
local tmask = CreateElement "ceMeshPoly"
tmask.name = "hud_tape_mask"; tmask.parent_element = "hud_full"
tmask.primitivetype = "triangles"; tmask.material = "SU57_HUD_MASK"
tmask.vertices = { {-0.30 * UNIT, 0.665 * UNIT}, {-0.30 * UNIT, 0.745 * UNIT}, {0.30 * UNIT, 0.745 * UNIT}, {0.30 * UNIT, 0.665 * UNIT} }
tmask.indices = { 0, 1, 2, 0, 2, 3 }
tmask.h_clip_relation = h_clip_relations.REWRITE_LEVEL; tmask.level = TAPE
tmask.isdraw = true; tmask.isvisible = false; tmask.change_opacity = false; tmask.collimated = true
Add(tmask)
local function tclip(e) e.h_clip_relation = h_clip_relations.COMPARE; e.level = TAPE; return e end
local tape = moving_group("hud_tape", "hud_full", "HUD_ONE", "HUD_HDG_SHIFT", "HUD_ZERO")
for d = -25, 25, 5 do
	local x = d * 0.02
	tclip(lines("hud_tape_t" .. (d + 25), tape, { {x, 0.67}, {x, (d % 10 == 0) and 0.695 or 0.68} }, M))
end
for k = 0, 4 do
	tclip(text("hud_tape_n" .. k, tape, (k - 2) * 0.2, 0.725, "%02.0f", "HUD_HDG_T" .. k, "CenterCenter", S * 0.7, F))
end

-- Landing AoA bracket (HUD_AOAB_*, roadmap HUD-6): left of the flight-path marker, gear down
local aob = moving_group("hud_aoab", "hud_root", "HUD_AOAB_VIS", "HUD_AOAB_X", "HUD_AOAB_Y")
lines("hud_aoab_l", aob, { {0.02, 0.06}, {0, 0.06}, {0, -0.06}, {0.02, -0.06} }, M)

-- ILS (Systems/nav.lua HUD_ILS_*, roadmap AV-6): localizer bar (vertical) and glideslope bar (horizontal) around
-- the waterline; full deflection 0.3 units = 2.5 deg localizer / 0.7 deg glideslope. Fly towards the bars.
local il = moving_group("hud_ils_loc", "hud_root", "HUD_ILS_VIS", "HUD_ILS_LOC", "HUD_ZERO")
lines("hud_ils_lb", il, { {0, -0.25}, {0, 0.25} }, M)
local ig = moving_group("hud_ils_gs", "hud_root", "HUD_ILS_GS_VIS", "HUD_ZERO", "HUD_ILS_GS")
lines("hud_ils_gb", ig, { {-0.25, 0}, {0.25, 0} }, M)
local ilsg = group("hud_ils_txt", "HUD_ILS_VIS", 0.5, 1.5, full)
label("hud_ils_t", ilsg, -0.80, -0.56, "ILS", "LeftCenter", S * 0.85, F)
text("hud_ils_r", ilsg, -0.80, -0.68, "%4.1f", "DISP_ILS_RANGE", "LeftCenter", S * 0.85, F)

-- Radar altitude (Systems/flight_aids.lua RALT_*, roadmap AV-5) under the barometric altitude, "R" prefix
local ra = group("hud_ralt_g", "RALT_VALID", 0.5, 1.5, root)
text("hud_ralt", ra, 0.62, -0.10, "R%4.0f", "DISP_RALT", "LeftCenter", S * 0.85, F)

-- Autopilot mode (AP_MODE), weapons safe on the ground (W-3), ECM, bingo
label("hud_ap1", root, -0.80, 0.56, "AP ATT", "LeftCenter", S * 0.85, F, "AP_MODE", 0.5, 1.5)
label("hud_ap2", root, -0.80, 0.56, "AP ALT", "LeftCenter", S * 0.85, F, "AP_MODE", 1.5, 2.5)
label("hud_ap3", root, -0.80, 0.56, "AP LVL", "LeftCenter", S * 0.85, F, "AP_MODE", 2.5, 3.5)
label("hud_ap4", root, -0.80, 0.56, "AP RTE", "LeftCenter", S * 0.85, F, "AP_MODE", 3.5, 4.5)
label("hud_ap5", root, -0.80, 0.56, "AP ILS", "LeftCenter", S * 0.85, F, "AP_MODE", 4.5, 5.5)
local at = group("hud_at_g", "AT_ON", 0.5, 1.5, root)
text("hud_at", at, -0.80, 0.48, "AT %4.0f", "AT_SPD", "LeftCenter", S * 0.85, F)
label("hud_wpn_gnd", full, 0.60, -0.80, "SAFE GND", "LeftCenter", S * 0.75, F, "HUD_WPN_GND", 0.5, 1.5)
label("hud_ecm", full, 0.80, -0.32, "ECM", "RightCenter", S * 0.85, F, "ECM_ON", 0.5, 1.5)
label("hud_ecm_a", full, 0.80, -0.38, "ECM AUTO", "RightCenter", S * 0.7, F, "ECM_AUTO", 0.5, 1.5)
-- refuelling probe out, fuel dump on, engine fire (EFM.cpp FM_PROBE, FM_DUMPING, FM_FIRE_*)
label("hud_probe", root, -0.80, 0.18, "PROBE", "LeftCenter", S * 0.85, F, "FM_PROBE", 0.05, 1.5)
label("hud_bay", root, -0.80, 0.10, "BAY OPEN", "LeftCenter", S * 0.85, F, "WPN_BAY_MAN", 0.5, 1.5)      -- opened by hand
label("hud_dump", root, -0.80, 0.26, "DUMP", "LeftCenter", S * 0.85, F, "FM_DUMPING", 0.5, 1.5)
label("hud_fire_l", root, -0.20, 0.37, "FIRE L", "CenterCenter", S, F, "FM_FIRE_L", 0.5, 1.5)
label("hud_fire_r", root, 0.20, 0.37, "FIRE R", "CenterCenter", S, F, "FM_FIRE_R", 0.5, 1.5)
label("hud_bingo", root, 0.0, -0.74, "BINGO", "CenterCenter", S, F, "LAMP_BINGO", 0.5, 1.5)

-- Low altitude (Systems/warning_system.lua HUD_LOWALT, roadmap AV-5): gear up below 50 m radar altitude, or a
-- pull-up warning (less than 6 s to the ground at the present sink rate)
label("hud_lowalt", root, 0.0, -0.18, "ALTITUDE", "CenterCenter", S * 1.3, F, "HUD_LOWALT", 0.5, 1.5)

------------------------------------------------------------------ radar symbology (Systems/radar.lua)
-- Target designator: a square over the locked target; a cross through it when held at the edge of the HUD.
local td = moving_group("hud_td", "hud_root", "HUD_TD_VIS", "HUD_TD_X", "HUD_TD_Y")
lines("hud_td_box", td, { {-0.05, -0.05}, {-0.05, 0.05}, {0.05, 0.05}, {0.05, -0.05}, {-0.05, -0.05} }, M)
local tdx = group("hud_td_off", "HUD_TD_OFF", 0.5, 1.5, td)
lines("hud_td_x1", tdx, { {-0.05, -0.05}, {0.05, 0.05} }, M)
lines("hud_td_x2", tdx, { {-0.05, 0.05}, {0.05, -0.05} }, M)
-- Range scale with the launch zone of the selected missile (right of the ladder, as on Russian fighter HUDs):
-- bar 0 .. HUD_RS_SCALE km, ticks for Rmax, no-escape range and Rmin, a caret with the target range.
local RSX, RSY0, RSH = 0.50, -0.45, 0.55
local rs = group("hud_rs", "HUD_RS_VIS", 0.5, 1.5, root)
lines("hud_rs_bar", rs, { {RSX, RSY0}, {RSX, RSY0 + RSH} }, M)
text("hud_rs_sc", rs, RSX, RSY0 + RSH + 0.05, "%3.0f", "HUD_RS_SCALE", "CenterCenter", S * 0.8, F)
local rsb = offset_group("hud_rs_base", rs, RSX, RSY0)
local function rs_mark(name, param, verts)
	local g = moving_group(name, rsb, "HUD_ONE", "HUD_ZERO", param, RSH)
	lines(name .. "_l", g, verts, M)
	return g
end
rs_mark("hud_rs_max", "HUD_RS_RMAX", { {0, 0}, {0.05, 0} })
rs_mark("hud_rs_ne", "HUD_RS_RNE", { {0, 0}, {0.05, 0}, {0.05, -0.03} })
rs_mark("hud_rs_min", "HUD_RS_RMIN", { {0, 0}, {0.05, 0} })
local caret = rs_mark("hud_rs_tgt", "HUD_RS_TGT", { {0, 0}, {-0.04, 0.025}, {-0.04, -0.025}, {0, 0} })
text("hud_rs_r", caret, -0.06, 0.0, "%4.1f", "RDR_L_RANGE", "RightCenter", S * 0.8, F)
text("hud_rs_vc", rs, RSX, RSY0 - 0.06, "%+5.0f", "RDR_L_VC", "CenterCenter", S * 0.8, F)
-- Launch authorised ("ПР", пуск разрешён): blinking in range, steady inside the no-escape zone
tlabel("hud_pr", root, 0.0, -0.40, "SHOOT", "ПР", "CenterCenter", S * 1.4, F, "RDR_SHOOT", 0.5, 1.5)
-- radar state, left column
tlabel("hud_rdr_on", full, -0.80, 0.44, "RDR", "РЛС", "LeftCenter", S * 0.9, F, "RDR_POWER", 1.5, 2.5)
tlabel("hud_rdr_lk", full, -0.80, 0.34, "LOCK", "ЗАХВ", "LeftCenter", S * 0.9, F, "RDR_LOCK", 0.5, 1.5)

