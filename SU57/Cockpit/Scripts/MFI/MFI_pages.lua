-- Su-57 MFI pages (shared by left and right display; SIDE is "L" or "R").
-- Page 0: engines / fuel   Page 1: flight / FCS   Page 2: stores   Page 3: EW (RWR + countermeasures)
-- Page 4: navigation   Page 5: cautions   Page 6: tactical situation   Page 7: radar
-- Look: the Su-57's two 15" MFIs are reported as practically the same as the Su-35S's MFI-35 (Fighterbomber
-- cockpit photos, Wikipedia). We follow that style: black screen, page keys on the bezel edges labelled on the
-- screen (the selected page boxed), a flight-data strip along the top, red / green / amber for hostile /
-- friendly / unknown and cautions, Russian labels (English selectable in Options > Special).
-- A photo of the Su-57 cockpit (supplied by the user, 2026-12-12) shows both large MFIs in green monochrome: the
-- left with a ring-and-spoke plot (our tactical page), the right with round instruments: a large attitude ball,
-- small dials below it, round dials to the right and a side view of the aircraft (our flight page).
UNIT = 0.105                                        -- page half-height in metres (screen 0.225 m tall, layout.MFD_SCREEN)
-- elements_defs.lua: h_clip_relations / DEFAULT_LEVEL for the attitude-ball stencil mask (as the HUD uses them)
dofile(LockOn_Options.common_script_path .. "elements_defs.lua")
dofile(LockOn_Options.script_path .. "display_elements.lua")

local F, FA, FR = "SU57_MFI_FONT", "SU57_AMBER_FONT", "SU57_RED_FONT"
local M = "SU57_MFI"
local S = 0.07
local PAGE = "MFI_" .. SIDE .. "_PAGE"
local p = SIDE .. "_"                               -- element-name prefix (names must be unique)

-- black screen (drawn even without power: an unlit LCD)
fill_rect(p .. "bg", nil, -1.14, -1.0, 1.14, 1.0, "SU57_BG")

local root = group(p .. "root", PAGE, -0.1, 7.1)    -- blank when the page param is -1 (no power)

-- Page keys on the bezel: labels along the top and bottom edges, the selected page boxed.
-- { page, label, x, y }: x over the bezel keys of layout.MFD_PAGE_KEYS (pitch 0.317); the middle bottom key steps the
-- page. The up-front panel hides the inner top keys, so the two top labels sit on the outer half of each display.
local KEYS = { { 7, "RDR", (SIDE == "L") and -0.635 or 0.317, 0.93 }, { 6, "TAC", (SIDE == "L") and -0.317 or 0.635, 0.93 },
               { 0, "ENG", -0.952, -0.93 }, { 1, "FLT", -0.635, -0.93 }, { 2, "STRS", -0.317, -0.93 },
               { 3, "EW", 0.317, -0.93 }, { 4, "NAV", 0.635, -0.93 }, { 5, "CAUT", 0.952, -0.93 } }
for _, kd in ipairs(KEYS) do
	local pg, x, y = kd[1], kd[3], kd[4]
	label(p .. "sk" .. pg, root, x, y, kd[2], "CenterCenter", S * 0.75, F)
	local box = lines(p .. "skb" .. pg, root, { { x - 0.15, y - 0.05 }, { x - 0.15, y + 0.05 }, { x + 0.15, y + 0.05 },
	                                           { x + 0.15, y - 0.05 }, { x - 0.15, y - 0.05 } }, M, 0.004)
	box.element_params = { PAGE }
	box.controllers = { { "parameter_in_range", 0, pg - 0.1, pg + 0.1 } }
	-- key stub on the bezel edge
	lines(p .. "skt" .. pg, root, { { x, y + (y > 0 and 0.05 or -0.05) }, { x, y + (y > 0 and 0.07 or -0.07) } }, M, 0.004)
end
-- flight-data strip under the top keys: speed, altitude, Mach, fuel; caution flag on every page
text(p .. "hd_v", root, -0.92, 0.81, "V%4.0f", "DISP_IAS", "LeftCenter", S * 0.75, F)
text(p .. "hd_h", root, -0.48, 0.81, "H%5.0f", "DISP_ALT", "LeftCenter", S * 0.75, F)
text(p .. "hd_m", root, -0.02, 0.81, "M%4.2f", "FM_MACH", "LeftCenter", S * 0.75, F)
text(p .. "hd_f", root, 0.34, 0.81, "T%5.0f", "FM_FUEL", "LeftCenter", S * 0.75, F)
label(p .. "caut_any", root, 0.92, 0.81, "CAUT", "RightCenter", S * 0.75, FA, "CAUT_COUNT", 0.5, 99)
lines(p .. "hd_line", root, { { -0.95, 0.76 }, { 0.95, 0.76 } }, M, 0.003)

------------------------------------------------------------------ page 0: engines / fuel
local eng = group(p .. "pg_eng", PAGE, -0.1, 0.1, root)
label(p .. "eng_hl", eng, -0.26, 0.70, "L", "CenterCenter", S, F)
label(p .. "eng_hr", eng,  0.44, 0.70, "R", "CenterCenter", S, F)
local rows = { { "N2 %",  "FM_RPM", "%3.0f" }, { "EGT C", "FM_EGT", "%4.0f" }, { "FF kg/h", "FM_FF", "%5.0f" }, { "AB", "FM_AB", "%3.1f" } }
for i, r in ipairs(rows) do
	local y = 0.58 - (i - 1) * 0.14
	label(p .. "eng_l" .. i, eng, -0.85, y, r[1], "LeftCenter", S * 0.85, F)
	text(p .. "eng_vl" .. i, eng, -0.20, y, r[3], r[2] .. "_L", "RightCenter", S, F)
	text(p .. "eng_vr" .. i, eng,  0.50, y, r[3], r[2] .. "_R", "RightCenter", S, F)
end
label(p .. "eng_st", eng, -0.85, 0.0, "STATE", "LeftCenter", S * 0.85, F)
text(p .. "eng_sl", eng, -0.20, 0.0, "%1.0f", "FM_ENG_STATE_L", "RightCenter", S, F)
text(p .. "eng_sr", eng,  0.50, 0.0, "%1.0f", "FM_ENG_STATE_R", "RightCenter", S, F)
label(p .. "apu_l", eng, -0.85, -0.14, "APU %", "LeftCenter", S * 0.85, F)
text(p .. "apu_v", eng, -0.20, -0.14, "%3.0f", "APU_PCT", "RightCenter", S, F)   -- Systems/engine_apu.lua
-- fuel tanks
label(p .. "fuel_t", eng, -0.85, -0.32, "FUEL kg", "LeftCenter", S * 0.85, F)
text(p .. "fuel_tot", eng, 0.50, -0.32, "%5.0f", "FM_FUEL", "RightCenter", S, F)
local tanks = { { "FWD", "FM_FUEL_FWD" }, { "CTR", "FM_FUEL_CENTER" }, { "AFT", "FM_FUEL_AFT" }, { "WL", "FM_FUEL_WING_L" }, { "WR", "FM_FUEL_WING_R" } }
for i, t in ipairs(tanks) do
	local x = -0.80 + (i - 1) * 0.40
	label(p .. "tk_l" .. i, eng, x, -0.48, t[1], "CenterCenter", S * 0.7, F)
	text(p .. "tk_v" .. i, eng, x, -0.60, "%4.0f", t[2], "CenterCenter", S * 0.8, F)
end
-- fuel system state: crossfeed, dump, probe; hydraulic systems; emergency oxygen; extinguisher bottles
label(p .. "xfeed", eng, 0.62, 0.0, "CROSSFEED", "LeftCenter", S * 0.6, FA, "ENG_XFEED", 0.5, 1.5)
label(p .. "dump", eng, 0.62, -0.14, "DUMP", "LeftCenter", S * 0.75, FA, "FM_DUMPING", 0.5, 1.5)
label(p .. "probe", eng, 0.62, -0.32, "PROBE", "LeftCenter", S * 0.75, FA, "FM_PROBE", 0.05, 1.5)
for i, side in ipairs({ "L", "R" }) do
	label(p .. "eng_fire" .. side, eng, 0.62, 0.70 - (i - 1) * 0.09, "FIRE " .. side, "LeftCenter", S * 0.6, FR, "FM_FIRE_" .. side, 0.5, 1.5)
end
label(p .. "hy_l", eng, 0.62, 0.44, "HYD", "LeftCenter", S * 0.6, F)
text(p .. "hy_1", eng, 0.62, 0.35, "1:%3.1f", "FM_HYD1", "LeftCenter", S * 0.6, F)
text(p .. "hy_2", eng, 0.62, 0.27, "2:%3.1f", "FM_HYD2", "LeftCenter", S * 0.6, F)
text(p .. "oxy_v", eng, 0.62, 0.16, "O2 %3.0f", "FM_OXY_S", "LeftCenter", S * 0.6, F)
label(p .. "lowfuel", eng, 0.0, -0.76, "LOW FUEL", "CenterCenter", S, FA, "LAMP_LOW_FUEL", 0.5, 1.5)

-- (The radio channel line that sat above the soft keys overlapped their labels; the up-front display shows it.)

------------------------------------------------------------------ page 1: flight instruments
-- Round instruments, as on the right MFI in the Su-57 cockpit photo: attitude ball (left), engine N2 and g dials
-- under it, airspeed and altimeter dials (right), side view of the jet pitching with the aircraft, FCS state.
local flt = group(p .. "pg_flt", PAGE, 0.9, 1.1, root)

-- dial: circle, ticks every sweep/10, needle turning clockwise from vmin (DCS rotation: positive = clockwise,
-- the same sign convention the HUD horizon uses)
local function dial(name, cx, cy, r, param, vmin, vmax, sweep, fmt, title, start)
	start = start or -sweep / 2          -- angle of vmin, deg clockwise from the top
	local g = offset_group(p .. name, flt, cx, cy)
	circle(p .. name .. "_c", g, 0, 0, r, M, 0.004, 40)
	for k = 0, 10 do
		local a = math.rad(start + sweep * k / 10)
		local r0 = (k % 5 == 0) and r * 0.78 or r * 0.88
		lines(p .. name .. "_t" .. k, g, { { r0 * math.sin(a), r0 * math.cos(a) }, { r * math.sin(a), r * math.cos(a) } }, M, 0.004)
	end
	local a0 = math.rad(start + sweep * (0 - vmin) / (vmax - vmin))
	local nd = lines(p .. name .. "_n", g, { { 0, 0 }, { 0.85 * r * math.sin(a0), 0.85 * r * math.cos(a0) } }, M, 0.007)
	nd.element_params = { param }
	nd.controllers = { { "rotate_using_parameter", 0, math.rad(sweep) / (vmax - vmin) } }
	if fmt then text(p .. name .. "_v", g, 0, -r - 0.06, fmt, param, "CenterCenter", S * 0.7, F) end
	if title then label(p .. name .. "_l", g, 0, r * 0.45, title, "CenterCenter", S * 0.55, F) end
	return g
end

-- attitude ball, clipped to its circle by a stencil mask (as the HUD clips its ladder to the glass)
local ADI_X, ADI_Y, ADI_R = -0.45, 0.32, 0.30
local CLIP = DEFAULT_LEVEL + 1
local adi = offset_group(p .. "adi", flt, ADI_X, ADI_Y)
do
	local mask = CreateElement "ceMeshPoly"
	mask.name = p .. "adi_mask"; mask.parent_element = adi
	mask.primitivetype = "triangles"; mask.material = "SU57_MFI_MASK"
	local v, idx = { { 0, 0 } }, {}
	for k = 0, 36 do
		local a = 2 * math.pi * k / 36
		v[#v + 1] = { ADI_R * UNIT * math.sin(a), ADI_R * UNIT * math.cos(a) }
		if k > 0 then idx[#idx + 1] = 0; idx[#idx + 1] = k; idx[#idx + 1] = k + 1 end
	end
	mask.vertices = v; mask.indices = idx
	mask.h_clip_relation = h_clip_relations.REWRITE_LEVEL; mask.level = CLIP
	mask.isdraw = true; mask.isvisible = false; mask.change_opacity = false
	Add(mask)
end
local function adi_clip(e) e.h_clip_relation = h_clip_relations.COMPARE; e.level = CLIP; return e end
-- roll turns the ball, pitch slides it: 0.01 page units per degree (the ball shows +-30 deg)
local ADI_CTRL = { { "rotate_using_parameter", 0, -math.rad(1) }, { "move_up_down_using_parameter", 1, -0.01 * UNIT } }
local function adi_elem(e) e.element_params = { "FM_ROLL", "FM_PITCH" }; e.controllers = ADI_CTRL; return adi_clip(e) end
adi_elem(fill_rect(p .. "adi_gnd", adi, -3.0, -3.0, 3.0, 0.0, "SU57_MFI_DIM"))
adi_elem(lines(p .. "adi_hz", adi, { { -3.0, 0 }, { 3.0, 0 } }, M, 0.006))
for d = -60, 60, 10 do
	if d ~= 0 then
		local w = (d % 30 == 0) and 0.12 or 0.07
		adi_elem(lines(p .. "adi_r" .. d, adi, { { -w, d * 0.01 }, { w, d * 0.01 } }, M, 0.004))
	end
end
circle(p .. "adi_rim", adi, 0, 0, ADI_R, M, 0.006, 48)
-- fixed aircraft symbol and roll pointer
lines(p .. "adi_ac", adi, { { -0.16, 0 }, { -0.06, 0 }, { -0.03, -0.03 }, { 0, 0 }, { 0.03, -0.03 }, { 0.06, 0 }, { 0.16, 0 } }, M, 0.008)
lines(p .. "adi_top", adi, { { -0.025, ADI_R + 0.04 }, { 0, ADI_R }, { 0.025, ADI_R + 0.04 } }, M, 0.005)
text(p .. "adi_hdg", flt, ADI_X, ADI_Y - ADI_R - 0.07, "%03.0f", "FM_HEADING", "CenterCenter", S * 0.8, F)

-- small dials under the ball: engine N2 left / right, normal g
dial("d_n2l", -0.80, -0.30, 0.12, "FM_RPM_L", 0, 110, 270, "%3.0f", "N2 L")
dial("d_n2r", -0.45, -0.30, 0.12, "FM_RPM_R", 0, 110, 270, "%3.0f", "N2 R")
dial("d_nz",  -0.10, -0.30, 0.12, "FM_NZ", -3, 9, 270, "%4.1f", "NZ g")
-- airspeed (km/h) and altimeter (one turn per 1000 m, digital value below)
dial("d_ias", 0.30, 0.46, 0.20, "DISP_IAS", 0, 1600, 300, "%4.0f")
dial("d_alt", 0.73, 0.46, 0.20, "DISP_ALT", 0, 1000, 360, "%5.0f", nil, 0)   -- zero at the top
label(p .. "d_ias_m", flt, 0.30, 0.55, "IAS km/h", "CenterCenter", S * 0.55, F, "UNITS_IMP", -0.5, 0.5)
label(p .. "d_ias_i", flt, 0.30, 0.55, "IAS kt", "CenterCenter", S * 0.55, F, "UNITS_IMP", 0.5, 1.5)
label(p .. "d_alt_m", flt, 0.73, 0.55, "ALT m", "CenterCenter", S * 0.55, F, "UNITS_IMP", -0.5, 0.5)
label(p .. "d_alt_i", flt, 0.73, 0.55, "ALT ft", "CenterCenter", S * 0.55, F, "UNITS_IMP", 0.5, 1.5)
text(p .. "d_m", flt, 0.30, 0.12, "M%4.2f", "FM_MACH", "CenterCenter", S * 0.7, F)
text(p .. "d_vy", flt, 0.73, 0.12, "%+4.0f", "DISP_VVI", "CenterCenter", S * 0.7, F)

-- side view of the jet on a horizon line, pitching with the aircraft; AoA below
local sv = offset_group(p .. "sv", flt, 0.52, -0.18)
lines(p .. "sv_hz", sv, { { -0.36, 0 }, { 0.36, 0 } }, M, 0.003)
local jet = lines(p .. "sv_jet", sv, { { 0.26, 0 }, { 0.14, 0.03 }, { 0.04, 0.04 }, { -0.12, 0.04 }, { -0.20, 0.12 },
	{ -0.25, 0.12 }, { -0.23, 0.03 }, { -0.26, 0.01 }, { -0.26, -0.02 }, { 0.10, -0.02 }, { 0.26, 0 } }, M, 0.005)
jet.element_params = { "FM_PITCH" }
jet.controllers = { { "rotate_using_parameter", 0, -math.rad(1) } }       -- nose up = anticlockwise
text(p .. "sv_aoa", flt, 0.30, -0.36, "a%4.1f", "FM_AOA", "LeftCenter", S * 0.7, F)
text(p .. "sv_th", flt, 0.62, -0.36, "%+4.0f", "FM_PITCH", "LeftCenter", S * 0.7, F)

-- FCS and configuration state, two columns along the bottom
label(p .. "fcs_l", flt, -0.92, -0.56, "FCS", "LeftCenter", S * 0.7, F)
label(p .. "fcs_n", flt, -0.70, -0.56, "NORM",     "LeftCenter", S * 0.75, F,  "FCS_MODE", -0.1, 0.1)
label(p .. "fcs_o", flt, -0.70, -0.56, "OVERRIDE", "LeftCenter", S * 0.75, FA, "FCS_MODE", 0.9, 1.1)
label(p .. "fcs_d", flt, -0.70, -0.56, "DIRECT",   "LeftCenter", S * 0.75, FR, "FCS_MODE", 1.9, 2.1)
label(p .. "fcs_lim", flt, -0.92, -0.67, "LIMITER", "LeftCenter", S * 0.75, FA, "FM_LIMITER", 0.5, 1.5)
label(p .. "fcs_stall", flt, -0.50, -0.67, "STALL", "LeftCenter", S * 0.75, FR, "FM_STALL_WARN", 0.5, 1.5)
label(p .. "hyd", flt, -0.92, -0.78, "HYD FAIL", "LeftCenter", S * 0.75, FR, "WARN_HYD", 0.5, 1.5)
label(p .. "tvc_off", flt, -0.50, -0.78, "TVC OFF", "LeftCenter", S * 0.75, FA, "FCS_TVC_OFF", 0.5, 1.5)
label(p .. "gear_d", flt, 0.10, -0.56, "GEAR DOWN", "LeftCenter", S * 0.75, F,  "GEAR_STATE", 1.5, 2.5)
label(p .. "gear_t", flt, 0.10, -0.56, "GEAR TRANS", "LeftCenter", S * 0.75, FA, "GEAR_STATE", 0.5, 1.5)
label(p .. "flap_l", flt, 0.10, -0.67, "FLAP", "LeftCenter", S * 0.7, F)
text(p .. "flap_v", flt, 0.45, -0.67, "%3.1f", "FM_FLAP", "RightCenter", S * 0.75, F)
label(p .. "trim_l", flt, 0.10, -0.78, "TRIM", "LeftCenter", S * 0.7, F)
for i, t in ipairs({ "FM_TRIM_P", "FM_TRIM_R", "FM_TRIM_Y" }) do
	text(p .. "trim_v" .. i, flt, 0.48 + (i - 1) * 0.22, -0.78, "%+4.2f", t, "RightCenter", S * 0.7, F)
end

------------------------------------------------------------------ page 2: stores
local sto = group(p .. "pg_sto", PAGE, 1.9, 2.1, root)
label(p .. "arm_s", sto, 0.0, 0.66, "SAFE", "CenterCenter", S, F,  "LAMP_MASTER_ARM", -0.1, 0.5)
label(p .. "arm_a", sto, 0.0, 0.66, "ARM",  "CenterCenter", S, FR, "LAMP_MASTER_ARM", 0.5, 1.5)
label(p .. "md_aa", sto, 0.0, 0.54, "AA",  "CenterCenter", S, F, "WPN_MODE", -0.1, 0.1)
label(p .. "md_ag", sto, 0.0, 0.54, "AG",  "CenterCenter", S, F, "WPN_MODE", 0.9, 1.1)
label(p .. "md_gun", sto, 0.0, 0.54, "GUN", "CenterCenter", S, F, "WPN_MODE", 1.9, 2.1)
-- station layout (top view): wings outside, side bays, main bays in the middle
local POS = {}
for n = 1, 12 do POS[n] = -0.88 + (n - 1) * 0.16 end
-- per-station inventory (roadmap W-4): WPN_ST<n>_TYPE 1 R-77, 2 R-73, 5 FAB-500, 6 FAB-250, 4 other
local STORE = { [1] = "77", [2] = "73", [4] = "?", [5] = "500", [6] = "250" }
for n = 1, 12 do
	label(p .. "st_n" .. n, sto, POS[n], 0.30, tostring(n), "CenterCenter", S * 0.7, F)
	text(p .. "st_c" .. n, sto, POS[n], 0.16, "%1.0f", "WPN_ST" .. n .. "_COUNT", "CenterCenter", S * 0.8, F)
	for code, short in pairs(STORE) do
		tlabel(p .. "st_t" .. n .. "_" .. code, sto, POS[n], 0.40, short, nil, "CenterCenter", S * 0.6, F,
		       "WPN_ST" .. n .. "_TYPE", code - 0.1, code + 0.1)
	end
	label(p .. "st_s" .. n, sto, POS[n], 0.04, "^", "CenterCenter", S, FA, "WPN_SELECTED", n - 0.1, n + 0.1)
end
label(p .. "gun_l", sto, -0.14, -0.14, "GUN", "LeftCenter", S * 0.8, F)
text(p .. "gun_v", sto, 0.30, -0.14, "%3.0f", "GUN_ROUNDS", "RightCenter", S * 0.8, F)
label(p .. "bay_m", sto, -0.40, -0.30, "MAIN BAY", "CenterCenter", S * 0.8, F)
text(p .. "bay_mv", sto, -0.40, -0.42, "%3.1f", "FM_BAY_MAIN", "CenterCenter", S * 0.8, F)
label(p .. "bay_s", sto,  0.40, -0.30, "SIDE BAYS", "CenterCenter", S * 0.8, F)
text(p .. "bay_sv", sto,  0.40, -0.42, "%3.1f", "FM_BAY_SIDE", "CenterCenter", S * 0.8, F)

------------------------------------------------------------------ page 3: EW (Systems/rwr.lua, weapon_system.lua)
-- Threat ring centred on the aircraft, nose up. Strong emitters are drawn near the centre. Symbol letters:
-- E early-warning radar, A aircraft, S surface (SAM / AAA), N ship. Amber diamond = lock, blinking red
-- double circle + "M" = missile launch. Every state has its own shape, so it reads without colour (AC-4).
local ew = group(p .. "pg_ew", PAGE, 2.9, 3.1, root)
local CY = 0.0                                      -- ring centre (page units)
circle(p .. "ew_ring_o", ew, 0.0, CY, 0.70, M, 0.004)
circle(p .. "ew_ring_i", ew, 0.0, CY, 0.35, M, 0.003, 32)
for k = 0, 11 do                                    -- 30 deg ticks
	local a = math.rad(k * 30)
	local r0 = (k % 3 == 0) and 0.62 or 0.66
	lines(p .. "ew_tick" .. k, ew, { { r0 * math.sin(a), CY + r0 * math.cos(a) },
	                                 { 0.70 * math.sin(a), CY + 0.70 * math.cos(a) } }, M, 0.004)
end
lines(p .. "ew_own", ew, { { 0.0, CY + 0.06 }, { 0.0, CY - 0.05 } }, M, 0.006)            -- own aircraft
lines(p .. "ew_own_w", ew, { { -0.05, CY + 0.01 }, { 0.05, CY + 0.01 } }, M, 0.006)
lines(p .. "ew_own_t", ew, { { -0.025, CY - 0.04 }, { 0.025, CY - 0.04 } }, M, 0.005)

local TYPES = { [0] = "E", [1] = "A", [2] = "S", [3] = "N" }
local DIAMOND = { { 0.0, 0.08 }, { 0.08, 0.0 }, { 0.0, -0.08 }, { -0.08, 0.0 }, { 0.0, 0.08 } }
for i = 1, 8 do
	local t = "RWR_T" .. i .. "_"
	-- rwr.lua positions are in ring units (1 = outer ring); here the ring has radius 0.70 and centre CY
	local holder = offset_group(p .. "ew_h" .. i, ew, 0.0, CY)
	local g = moving_group(p .. "ew_g" .. i, holder, t .. "VIS", t .. "X", t .. "Y", 0.70)
	for code, letter in pairs(TYPES) do
		label(p .. "ew_s" .. i .. "_" .. code, g, 0.0, 0.0, letter, "CenterCenter", S * 0.9, F, t .. "TYPE", code - 0.1, code + 0.1)
	end
	local lk = lines(p .. "ew_lk" .. i, g, DIAMOND, "SU57_AMBER", 0.005)
	lk.element_params = { t .. "SIG" }
	lk.controllers = { { "parameter_in_range", 0, 1.5, 2.5 } }
	for k, r in ipairs({ 0.075, 0.10 }) do
		local ln = circle(p .. "ew_ln" .. i .. "_" .. k, g, 0, 0, r, "SU57_RED", 0.006, 20)
		ln.element_params = { t .. "LAUNCH" }
		ln.controllers = { { "parameter_in_range", 0, 0.5, 1.5 } }
	end
	label(p .. "ew_m" .. i, g, 0.0, -0.15, "M", "CenterCenter", S * 0.8, FR, t .. "LAUNCH", 0.5, 1.5)
end
label(p .. "ew_lock", ew, -0.85, 0.68, "LOCKED ON",   "LeftCenter", S, FA, "RWR_LOCK", 0.5, 1.5)
label(p .. "ew_lnch", ew,  0.85, 0.68, "LAUNCH", "RightCenter", S, FR, "RWR_LAUNCH", 0.5, 1.5)
-- countermeasures: mode and remaining chaff / flares
label(p .. "cm_off",  ew, -0.85, -0.74, "CM OFF",  "LeftCenter", S * 0.85, F,  "CM_MODE", -0.1, 0.1)
label(p .. "cm_man",  ew, -0.85, -0.74, "CM MAN",  "LeftCenter", S * 0.85, F,  "CM_MODE", 0.9, 1.1)
label(p .. "cm_auto", ew, -0.85, -0.74, "CM AUTO", "LeftCenter", S * 0.85, FA, "CM_MODE", 1.9, 2.1)
text(p .. "cm_prog", ew, -0.28, -0.74, "P%1.0f", "CM_PROG", "LeftCenter", S * 0.85, F)
label(p .. "rwr_off", ew, 0.0, 0.40, "RWR OFF", "CenterCenter", S, FA, "RWR_OFF", 0.5, 1.5)
label(p .. "cm_ch_l", ew, 0.20, -0.74, "CH", "LeftCenter", S * 0.85, F)
text(p .. "cm_ch_v",  ew, 0.50, -0.74, "%3.0f", "CM_CHAFF", "RightCenter", S * 0.85, F)
label(p .. "cm_fl_l", ew, 0.58, -0.74, "FL", "LeftCenter", S * 0.85, F)
text(p .. "cm_fl_v",  ew, 0.88, -0.74, "%3.0f", "CM_FLARE", "RightCenter", S * 0.85, F)

------------------------------------------------------------------ page 4: NAV (Systems/nav.lua)
local nav = group(p .. "pg_nav", PAGE, 3.9, 4.1, root)
label(p .. "nav_none", nav, 0.0, 0.40, "NO ROUTE", "CenterCenter", S, FA, "NAV_NOROUTE", 0.5, 1.5)
local insg = group(p .. "nav_ins", "INS_OK", -0.5, 0.5, nav)
label(p .. "ins_l", insg, -0.30, 0.24, "INS ALIGN", "CenterCenter", S, FA)
text(p .. "ins_v", insg, 0.40, 0.24, "%3.0f %%", "INS_PCT", "CenterCenter", S, FA)
local nrows = {
	{ "STEERPOINT", "NAV_WP", "%2.0f" }, { "OF", "NAV_COUNT", "%2.0f" }, { "BEARING", "NAV_BRG", "%03.0f" },
	{ "RANGE", "DISP_NAV_RANGE", "%5.1f" }, { "TIME min", "NAV_ETE_MIN", "%5.1f" }, { "TURN deg", "NAV_REL", "%+4.0f" },
}
local navv = group(p .. "nav_v", "NAV_VALID", 0.5, 1.5, nav)
for i, r in ipairs(nrows) do
	local y = 0.66 - (i - 1) * 0.12
	label(p .. "nav_l" .. i, navv, -0.80, y, r[1], "LeftCenter", S * 0.85, F)
	text(p .. "nav_v" .. i, navv, 0.70, y, r[3], r[2], "RightCenter", S, F)
end
-- clock and stopwatch (LAlt+T: start, stop, reset)
label(p .. "clk_l", nav, -0.80, -0.20, "CLOCK", "LeftCenter", S * 0.85, F)
text(p .. "clk_h", nav, 0.40, -0.20, "%02.0f:", "CLOCK_H", "RightCenter", S, F)
text(p .. "clk_m", nav, 0.55, -0.20, "%02.0f:", "CLOCK_M", "RightCenter", S, F)
text(p .. "clk_s", nav, 0.70, -0.20, "%02.0f", "CLOCK_S", "RightCenter", S, F)
local sw = group(p .. "nav_sw", "SW_VIS", 0.5, 1.5, nav)
label(p .. "sw_l", sw, -0.80, -0.32, "STOPWATCH", "LeftCenter", S * 0.85, F)
text(p .. "sw_m", sw, 0.55, -0.32, "%02.0f:", "SW_M", "RightCenter", S, F)
text(p .. "sw_s", sw, 0.70, -0.32, "%02.0f", "SW_S", "RightCenter", S, F)
label(p .. "nav_h", nav, 0.0, -0.72, "STEER: TCHK KNOB / BINDINGS", "CenterCenter", S * 0.6, F)
label(p .. "ins_r", nav, -0.80, -0.08, "INS READY", "LeftCenter", S * 0.7, F, "INS_OK", 0.5, 1.5)
-- radio beacon: callsign, TACAN channel (0 = VOR or RSBN), true bearing, turn, range
label(p .. "bcn_l", nav, -0.80, -0.44, "BEACON", "LeftCenter", S * 0.85, F)
label(p .. "bcn_no", nav, 0.70, -0.44, "NO SIGNAL", "RightCenter", S * 0.8, FA, "BCN_VALID", -0.5, 0.5)
local bc = group(p .. "nav_bc", "BCN_VALID", 0.5, 1.5, nav)
text(p .. "bcn_nm", bc, -0.10, -0.44, "%s", "BCN_NAME", "LeftCenter", S, F)
text(p .. "bcn_ch", bc, 0.70, -0.44, "CH %03.0f", "BCN_CH", "RightCenter", S * 0.8, F)
text(p .. "bcn_br", bc, -0.80, -0.57, "%03.0f", "BCN_BRG", "LeftCenter", S, F)
text(p .. "bcn_rl", bc, -0.10, -0.57, "%+4.0f", "BCN_REL", "LeftCenter", S, F)
text(p .. "bcn_rg", bc, 0.70, -0.57, "%5.1f", "DISP_BCN_RANGE", "RightCenter", S, F)

------------------------------------------------------------------ page 5: cautions (Systems/warning_system.lua)
-- One line per condition in warning_system ORDER: amber = caution, red = warning. Acknowledged ones stay listed.
local cau = group(p .. "pg_cau", PAGE, 4.9, 5.1, root)
label(p .. "cau_none", cau, 0.0, 0.40, "NO CAUTIONS", "CenterCenter", S, F, "CAUT_COUNT", -0.5, 0.5)
local CAUT_NAMES = { "FIRE L", "FIRE R", "ENGINE L FAIL", "ENGINE R FAIL", "FCS FAIL / DIRECT", "HYDRAULICS 1",
                     "GENERATOR L", "GENERATOR R", "GEAR JAMMED", "AIR DATA", "LOW FUEL", "BINGO FUEL", "AUTOPILOT OFF",
                     "HYDRAULICS 2", "OXYGEN" }
for i, n in ipairs(CAUT_NAMES) do
	local y = 0.70 - (i - 1) * 0.10
	label(p .. "cau_a" .. i, cau, -0.80, y, n, "LeftCenter", S * 0.85, FA, "CAUT_" .. i, 0.5, 1.5)
	label(p .. "cau_w" .. i, cau, -0.80, y, n, "LeftCenter", S * 0.85, FR, "CAUT_" .. i, 1.5, 2.5)
end
-- flight aids state
label(p .. "cau_ap1", cau, 0.85, 0.70, "AP ATT", "RightCenter", S * 0.8, F, "AP_MODE", 0.5, 1.5)
label(p .. "cau_ap2", cau, 0.85, 0.70, "AP ALT", "RightCenter", S * 0.8, F, "AP_MODE", 1.5, 2.5)
label(p .. "cau_ap3", cau, 0.85, 0.70, "AP LVL", "RightCenter", S * 0.8, F, "AP_MODE", 2.5, 3.5)
label(p .. "cau_ecm", cau, 0.85, 0.58, "ECM ON", "RightCenter", S * 0.8, F, "ECM_ON", 0.5, 1.5)
label(p .. "cau_bl", cau, 0.40, 0.46, "BINGO", "LeftCenter", S * 0.8, F)
text(p .. "cau_bv", cau, 0.85, 0.46, "%4.0f", "BINGO_KG", "RightCenter", S * 0.8, F)

------------------------------------------------------------------ page 6: tactical situation (Systems/map.lua)
-- The fused picture (the S-111 data-link page of the real jet): heading-up, own aircraft in the centre, outer ring
-- 0.72 = MAP_RANGE_KM. Route (circles, steerpoint bigger), airfields (squares), radar tracks (IFF colours, from
-- Systems/radar.lua), RWR emitters on their bearing (red letters, from Systems/rwr.lua), north mark.
local map = group(p .. "pg_map", PAGE, 5.9, 6.1, root)
text(p .. "map_r", map, 0.92, 0.68, "%3.0f", "MAP_RANGE_KM", "RightCenter", S * 0.85, F)
tlabel(p .. "map_src", map, -0.92, 0.68, "RDR+EW+NAV", "РЛС+РЭБ+НАВ", "LeftCenter", S * 0.6, F)
-- ring-and-spoke plot (as the left MFI in the Su-57 cockpit photo): four range rings, spokes every 30 deg
for k = 1, 4 do circle(p .. "map_ring" .. k, map, 0, 0, 0.72 * k / 4, M, (k == 4) and 0.005 or 0.003, 48) end
for k = 0, 11 do
	local a = math.rad(k * 30)
	lines(p .. "map_spk" .. k, map, { { 0.07 * math.sin(a), 0.07 * math.cos(a) }, { 0.72 * math.sin(a), 0.72 * math.cos(a) } }, M, 0.002)
end
lines(p .. "map_own", map, { {0, 0.06}, {0, -0.05} }, M)
lines(p .. "map_own_w", map, { {-0.05, 0.01}, {0.05, 0.01} }, M)
lines(p .. "map_own_t", map, { {-0.025, -0.045}, {0.025, -0.045} }, M)
local mn = moving_group(p .. "map_n", map, "HUD_ONE", "MAP_N_X", "MAP_N_Y")
tlabel(p .. "map_n_t", mn, 0, 0, "N", "С", "CenterCenter", S * 0.9, F)
for i = 1, 12 do
	local g = moving_group(p .. "map_wp" .. i, map, "MAP_WP" .. i .. "_VIS", "MAP_WP" .. i .. "_X", "MAP_WP" .. i .. "_Y")
	-- moving_group shows at VIS 0.5..1.5; the steerpoint (VIS 2) gets its own group below
	circle(p .. "map_wpc" .. i, g, 0, 0, 0.025, M, nil, 12)
	label(p .. "map_wpn" .. i, g, 0.04, 0.04, tostring(i), "LeftCenter", S * 0.6, F)
	local gs = moving_group(p .. "map_sp" .. i, map, "MAP_WP" .. i .. "_SP", "MAP_WP" .. i .. "_X", "MAP_WP" .. i .. "_Y")
	circle(p .. "map_spc" .. i, gs, 0, 0, 0.045, M, nil, 16)
	label(p .. "map_spn" .. i, gs, 0.06, 0.05, tostring(i), "LeftCenter", S * 0.7, FA)
end
for i = 1, 10 do
	local g = moving_group(p .. "map_af" .. i, map, "MAP_AF" .. i .. "_VIS", "MAP_AF" .. i .. "_X", "MAP_AF" .. i .. "_Y")
	lines(p .. "map_afs" .. i, g, { {-0.025, -0.025}, {-0.025, 0.025}, {0.025, 0.025}, {0.025, -0.025}, {-0.025, -0.025} }, M)
end

-- radar tracks on the tactical page (map.lua TAC_T<i>_*): hostile red, friendly green, unknown amber
local TRI = { { 0, 0.035 }, { 0.03, -0.02 }, { -0.03, -0.02 }, { 0, 0.035 } }
local SQ = { { -0.025, -0.025 }, { -0.025, 0.025 }, { 0.025, 0.025 }, { 0.025, -0.025 }, { -0.025, -0.025 } }
local function iff_symbol(name, parent, param, size)
	local sz = size or 1
	local function scaled(v) local o = {} for i, q in ipairs(v) do o[i] = { q[1] * sz, q[2] * sz } end return o end
	local u = lines(name .. "_u", parent, scaled(SQ), "SU57_AMBER", 0.005)
	u.element_params = { param }; u.controllers = { { "parameter_in_range", 0, -0.5, 0.5 } }
	local f = lines(name .. "_f", parent, scaled({ { -0.03, 0 }, { 0, 0.03 }, { 0.03, 0 } }), "SU57_GREEN", 0.005)
	f.element_params = { param }; f.controllers = { { "parameter_in_range", 0, 0.5, 1.5 } }
	local h = lines(name .. "_h", parent, scaled(TRI), "SU57_RED", 0.005)
	h.element_params = { param }; h.controllers = { { "parameter_in_range", 0, 1.5, 2.5 } }
end
for i = 1, 20 do
	local g = moving_group(p .. "tac_t" .. i, map, "TAC_T" .. i .. "_VIS", "TAC_T" .. i .. "_X", "TAC_T" .. i .. "_Y")
	iff_symbol(p .. "tac_s" .. i, g, "TAC_T" .. i .. "_IFF")
end
-- RWR emitters: letter on the bearing, at the outer ring (rwr.lua X / Y are in ring units)
for i = 1, 8 do
	local t = "RWR_T" .. i .. "_"
	local g = moving_group(p .. "tac_w" .. i, map, t .. "VIS", t .. "X", t .. "Y", 0.72)
	for code, letter in pairs({ [0] = "E", [1] = "A", [2] = "S", [3] = "N" }) do
		tlabel(p .. "tac_wl" .. i .. "_" .. code, g, 0, 0, letter, nil, "CenterCenter", S * 0.8, FR, t .. "TYPE", code - 0.1, code + 0.1)
	end
end

------------------------------------------------------------------ page 7: radar (Systems/radar.lua)
-- B-scope: azimuth across (+-60 deg nose array, +-120 deg with the cheek arrays), range up. Contacts in IFF
-- colours; in TWS (СНП) with velocity vectors, altitude (km) and track numbers. Locked target: circle and the
-- data block above the scope. The cursor (two bars) picks the target to lock.
local rdr = group(p .. "pg_rdr", PAGE, 6.9, 7.1, root)
local RX, RY0, RY1 = 0.80, -0.70, 0.50
local function rmode(name, en, ru, param, lo, hi, x, y, al, fnt)
	tlabel(p .. name, rdr, x, y, en, ru, al or "LeftCenter", S * 0.75, fnt or F, param, lo, hi)
end
rmode("rm_off",  "RADAR OFF", "РЛС ВЫКЛ", "RDR_POWER", -0.5, 0.5, 0.0, 0.0, "CenterCenter", FA)
rmode("rm_stby", "STANDBY",   "ГОТОВН",   "RDR_POWER", 0.5, 1.5, 0.0, 0.0, "CenterCenter", FA)
local live = group(p .. "rdr_live", "RDR_POWER", 1.5, 2.5, rdr)
-- scope frame and range marks
lines(p .. "rdr_fr", live, { { -RX, RY0 }, { -RX, RY1 }, { RX, RY1 }, { RX, RY0 }, { -RX, RY0 } }, M, 0.004)
for k = 1, 3 do
	local y = RY0 + (RY1 - RY0) * k / 4
	lines(p .. "rdr_rm" .. k, live, { { -RX, y }, { -RX + 0.05, y } }, M, 0.004)
	lines(p .. "rdr_rmr" .. k, live, { { RX - 0.05, y }, { RX, y } }, M, 0.004)
end
text(p .. "rdr_rng", live, -RX - 0.02, RY1, "%3.0f", "RDR_RANGE_KM", "RightCenter", S * 0.7, F)
-- azimuth ticks: nose array grid (30 deg) or wide grid (60 deg)
local nose = group(p .. "rdr_gn", "RDR_WIDE", -0.5, 0.5, live)
local wideg = group(p .. "rdr_gw", "RDR_WIDE", 0.5, 1.5, live)
for k = -2, 2 do
	local x = RX * k / 2
	lines(p .. "rdr_tn" .. k, nose, { { x, RY0 }, { x, RY0 + 0.04 } }, M, 0.004)
	lines(p .. "rdr_tkw" .. k, wideg, { { x, RY0 }, { x, RY0 + 0.04 } }, M, 0.004)
	if k ~= 0 then
		tlabel(p .. "rdr_ln" .. k, nose, x, RY0 - 0.06, tostring(30 * k), nil, "CenterCenter", S * 0.6, F)
		tlabel(p .. "rdr_lw" .. k, wideg, x, RY0 - 0.06, tostring(60 * k), nil, "CenterCenter", S * 0.6, F)
	end
end
-- cheek-array sectors are dashed on the wide grid (beyond +-60 deg)
for _, sx in ipairs({ -1, 1 }) do
	for k = 0, 6 do
		local y = RY0 + (RY1 - RY0) * k / 7
		lines(p .. "rdr_ck" .. sx .. k, wideg, { { sx * RX / 2, y }, { sx * RX / 2, y + 0.06 } }, M, 0.003)
	end
end
-- mode line (above the scope)
rmode("rm_rws", "SRCH", "ОБЗ", "RDR_MODE", 0.5, 1.5, -0.92, 0.68)
rmode("rm_tws", "TWS",  "СНП", "RDR_MODE", 1.5, 2.5, -0.92, 0.68)
rmode("rm_gnd", "GND",  "ЗМЛ", "RDR_MODE", 2.5, 3.5, -0.92, 0.68)
rmode("rm_nose", "NOSE",       "НОС",     "RDR_WIDE", -0.5, 0.5, -0.66, 0.68)
rmode("rm_wide", "NOSE+CHEEK", "НОС+БОК", "RDR_WIDE", 0.5, 1.5, -0.66, 0.68)
rmode("rm_l", "L IFF", "L ГО", "RDR_IFF_ACTIVE", 0.5, 1.5, -0.20, 0.68)
text(p .. "rm_cnt", live, 0.10, 0.68, "%2.0f", "RDR_COUNT", "LeftCenter", S * 0.75, F)
-- locked-target data block: range, altitude, speed, closure, aspect; launch zone
local ld = group(p .. "rdr_ld", "RDR_LOCK", 0.5, 1.5, live)
text(p .. "ld_r", ld, -0.92, 0.58, "D%5.1f", "RDR_L_RANGE", "LeftCenter", S * 0.7, F)
text(p .. "ld_h", ld, -0.50, 0.58, "H%5.0f", "RDR_L_ALT", "LeftCenter", S * 0.7, F)
text(p .. "ld_v", ld, -0.10, 0.58, "V%4.0f", "RDR_L_SPD", "LeftCenter", S * 0.7, F)
text(p .. "ld_c", ld, 0.28, 0.58, "Vc%+5.0f", "RDR_L_VC", "LeftCenter", S * 0.7, F)
text(p .. "ld_a", ld, 0.72, 0.58, "A%3.0f", "RDR_L_ASPECT", "LeftCenter", S * 0.7, F)
tlabel(p .. "ld_pr", ld, 0.92, 0.68, "SHOOT", "ПР", "RightCenter", S * 0.8, FR, "RDR_SHOOT", 0.5, 1.5)
tlabel(p .. "ld_lk", ld, 0.55, 0.68, "LOCK", "ЗАХВ", "LeftCenter", S * 0.75, F)
-- contacts (positions in page units straight from radar.lua)
local holder = offset_group(p .. "rdr_h", live, 0, 0)
for i = 1, 20 do
	local c = "RDR_C" .. i .. "_"
	local g = moving_group(p .. "rdr_c" .. i, holder, c .. "VIS", c .. "X", c .. "Y")
	iff_symbol(p .. "rdr_s" .. i, g, c .. "IFF")
	local lk = circle(p .. "rdr_lk" .. i, g, 0, 0, 0.055, M, 0.005, 16)
	lk.element_params = { c .. "LOCK" }; lk.controllers = { { "parameter_in_range", 0, 0.5, 1.5 } }
	-- TWS extras
	local tw = group(p .. "rdr_tw" .. i, "RDR_MODE", 1.5, 2.5, g)
	local vv = lines(p .. "rdr_vv" .. i, tw, { { 0, 0.03 }, { 0, 0.11 } }, M, 0.004)
	vv.element_params = { c .. "VV", c .. "HDG" }
	vv.controllers = { { "parameter_in_range", 0, 0.5, 1.5 }, { "rotate_using_parameter", 1, 1 } }   -- clockwise = positive
	text(p .. "rdr_al" .. i, tw, 0.045, -0.045, "%3.1f", c .. "ALT", "LeftCenter", S * 0.55, F)
	text(p .. "rdr_nm" .. i, tw, -0.045, -0.045, "%2.0f", c .. "NUM", "RightCenter", S * 0.55, F)
end
-- cursor: two short vertical bars, range at the cursor
local cur = moving_group(p .. "rdr_cur", holder, "HUD_ONE", "RDR_CUR_X", "RDR_CUR_Y")
lines(p .. "rdr_cur_l", cur, { { -0.035, -0.045 }, { -0.035, 0.045 } }, M, 0.006)
lines(p .. "rdr_cur_r", cur, { { 0.035, -0.045 }, { 0.035, 0.045 } }, M, 0.006)
text(p .. "rdr_cur_d", live, RX + 0.02, RY0 + 0.05, "%3.0f", "RDR_CUR_RANGE_KM", "LeftCenter", S * 0.6, F)
