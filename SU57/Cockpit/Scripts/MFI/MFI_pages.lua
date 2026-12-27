-- Su-57 MFI pages (shared by left and right display; SIDE is "L" or "R").
-- Page 0: engines / fuel   Page 1: flight / FCS   Page 2: stores   Page 3: EW (RWR + countermeasures)
-- Page 4: navigation   Page 5: cautions   Page 6: tactical situation   Page 7: radar
-- The real jet has one panoramic screen; our two indicators are its left and right half and meet in the middle without a
-- frame. Layout and colours follow a night photo of the real display: white range rings in a yellow frame on the left;
-- attitude ball with small dials below it and a framed engine / aircraft block on the right; green lines and labels, lit
-- key labels along the edge. Free additions in the style of the Su-35S: compass rose, station boxes, data columns.
-- The DCS font has capitals only (no small letters, "a", ",", "="): such characters stay blank.
-- The ground is a very dark lit grey-green, not black, and lines carry a faint halo: both measured on the photo.
UNIT = 0.105                                        -- page unit in metres (screen half 0.300 x 0.225 m, layout.MFD_SCREEN)
-- elements_defs.lua: h_clip_relations / DEFAULT_LEVEL for the attitude-ball stencil mask (as the HUD uses them)
dofile(LockOn_Options.common_script_path .. "elements_defs.lua")
dofile(LockOn_Options.script_path .. "display_elements.lua")
dofile(LockOn_Options.script_path .. "MFI/sprites.lua")

local F, FA, FR, FW, FC, FY, FK = "SU57_MFI_FONT", "SU57_AMBER_FONT", "SU57_RED_FONT", "SU57_WHITE_FONT", "SU57_CYAN_FONT", "SU57_YELLOW_FONT", "SU57_BLACK_FONT"
local M, MW, MY, MC, MF = "SU57_MFI", "SU57_WHITE", "SU57_YELLOW", "SU57_CYAN", "SU57_FILL"
local S = 0.07
local XE, YE = 1.40, 1.045                          -- usable half width / height
local PAGE = "MFI_" .. SIDE .. "_PAGE"
local p = SIDE .. "_"                               -- element-name prefix (names must be unique)
local BALL = { "SU57_BALL", 0, 0, 1, 1 }

local function param(e, prm, lo, hi) e.element_params = { prm }; e.controllers = { { "parameter_in_range", 0, lo, hi } }; return e end
local function turn(e, prm, gain) e.element_params = { prm }; e.controllers = { { "rotate_using_parameter", 0, gain } }; return e end   -- positive = clockwise

local root = group(p .. "root", PAGE, -0.1, 7.1)    -- blank when the page param is -1 (no power)
fill_rect(p .. "ground", root, -1.4286, -1.0714, 1.4286, 1.0714, "SU57_SCREEN")

------------------------------------------------------------------ frame: page keys and flight-data strip
-- Labels over the bezel keys of layout.MFD_PAGE_KEYS (12 keys per half, pitch 0.238); the key between them steps the page.
local COL = (SIDE == "L") and { 1, 2, 3, 4, 6, 7, 8, 9 } or { 2, 3, 4, 5, 7, 8, 9, 10 }
local STEP = (SIDE == "L") and 5 or 6
local function key_x(c) return -1.4286 + 0.2381 * (c + 0.5) end
for i, kd in ipairs({ { 7, "RDR" }, { 6, "TAC" }, { 0, "ENG" }, { 1, "FLT" }, { 2, "STRS" }, { 3, "EW" }, { 4, "NAV" }, { 5, "CAUT" } }) do
	local pg, x, y = kd[1], key_x(COL[i]), -1.005
	local sel = group(p .. "sks" .. pg, PAGE, pg - 0.1, pg + 0.1, root)
	frame(p .. "skf" .. pg, root, x - 0.108, y - 0.038, x + 0.108, y + 0.038, "SU57_MFI_DIM", 0.004)
	fill_rect(p .. "skb" .. pg, sel, x - 0.112, y - 0.044, x + 0.112, y + 0.044, "SU57_LIT")
	label(p .. "sk" .. pg, root, x, y, kd[2], "CenterCenter", S * 0.86, F)
	label(p .. "skl" .. pg, sel, x, y, kd[2], "CenterCenter", S * 0.86, FW)
end
label(p .. "sk_step", root, key_x(STEP), -1.005, ">", "CenterCenter", S * 0.8, FW)
-- values along the top edge: flight data on the left half, fuel, clock and radio on the right half
local TOP = (SIDE == "L") and { { "V", "V", "%4.0f", "DISP_IAS" }, { "H", "Н", "%5.0f", "DISP_ALT" }, { "M", "М", "%4.2f", "FM_MACH" } }
	or { { "FUEL", "ТОПЛ", "%5.0f", "FM_FUEL" }, { "CH", "КАН", "%2.0f", "RADIO_CHAN" } }
for i, h in ipairs(TOP) do
	local x = -1.34 + (i - 1) * 0.62
	tlabel(p .. "hd_l" .. i, root, x, 0.975, h[1], h[2], "LeftCenter", S * 0.85, F)
	text(p .. "hd_v" .. i, root, x + ((SIDE == "L") and 0.09 or 0.23), 0.975, h[3], h[4], "LeftCenter", S * 0.95, FW)
end
local cf = group(p .. "caut_g", "CAUT_COUNT", 0.5, 99, root)
fill_rect(p .. "caut_bx", cf, 0.98, 0.94, 1.38, 1.03, "SU57_AMBER")
label(p .. "caut_any", cf, 1.18, 0.985, "CAUT", "CenterCenter", S * 0.85, FK)

-- lit marks at the bezel keys (layout.MFD_KEYS): blocks of uneven length, as on the photo
local WT = { 0.030, 0.085, 0.050, 0.065, 0.030, 0.090, 0.045, 0.030, 0.070, 0.050, 0.085, 0.030 }
for c = 0, 11 do
	local k = (SIDE == "L") and c + 1 or 12 - c
	local x, y, o = key_x(c), 1.071 - 0.1786 * (c + 0.5), (SIDE == "L") and -1 or 1
	fill_rect(p .. "kt" .. c, root, x - WT[k], (k % 6 == 2) and 1.034 or 1.048, x + WT[k], 1.066, (k % 3 == 0) and MW or M)
	if y < 0.90 and k % 4 ~= 1 then fill_rect(p .. "ks" .. c, root, o * 1.424, y - 0.75 * WT[k], o * ((k % 6 == 0) and 1.392 or 1.406), y + 0.75 * WT[k], (k % 3 == 1) and MW or M) end
end

-- a caption in a filled bar with a frame below it
local function box(name, parent, x0, y0, x1, y1, en, ru, mat)
	fill_rect(p .. name .. "_g", parent, x0, y0, x1, y1, "SU57_BLOCK")
	if en then fill_rect(p .. name .. "_h", parent, x0, y1 - 0.085, x1, y1, MF) end
	frame(p .. name .. "_f", parent, x0, y0, x1, y1, mat or M, 0.005)
	if en then
		tlabel(p .. name .. "_t", parent, (x0 + x1) / 2, y1 - 0.043, en, ru, "CenterCenter", S * 0.84, FC)
	end
end
-- name on the left, value on the right of a table row
local function row(name, parent, x0, x1, y, en, ru, fmt, prm, fnt, size)
	tlabel(p .. name .. "_l", parent, x0, y, en, ru, "LeftCenter", S * 0.84, F)
	text(p .. name .. "_v", parent, x1, y, fmt, prm, "RightCenter", size or S * 0.9, fnt or FW)
end
-- dial: painted face (make_display_art.py) and a needle; the face runs from vmin at `start` over `sweep` degrees
local function dial(name, parent, face, cx, cy, r, prm, vmin, vmax, sweep, fmt, start, by)
	start = start or -sweep / 2
	local g = offset_group(p .. name, parent, cx, cy)
	sprite(p .. name .. "_c", g, 0, 0, 2.08 * r, 2.08 * r, SPRITES[face])
	local a0 = math.rad(start + sweep * (0 - vmin) / (vmax - vmin))
	local c, s = math.cos(a0), math.sin(a0)
	local v = {}
	for i, q in ipairs({ { -0.030, -0.16 }, { -0.030, 0.55 }, { 0, 0.84 }, { 0.030, 0.55 }, { 0.030, -0.16 } }) do v[i] = { r * (q[1] * c + q[2] * s), r * (q[2] * c - q[1] * s) } end
	turn(fill_poly(p .. name .. "_n", g, v, MW), prm, math.rad(sweep) / (vmax - vmin))
	disc(p .. name .. "_hub", g, 0, 0, 0.10 * r, MW)
	if fmt then
		by = (by or -0.80) * r                      -- lower edge of the digital window: in the gap of the scale
		fill_rect(p .. name .. "_b", g, -0.35 * r, by, 0.35 * r, by + 0.28 * r, "SU57_BG")
		frame(p .. name .. "_bf", g, -0.35 * r, by, 0.35 * r, by + 0.28 * r, "SU57_MFI_DIM", 0.004)
		text(p .. name .. "_v", g, 0, by + 0.14 * r, fmt, prm, "CenterCenter", 0.24 * r, FW)
	end
	return g
end

------------------------------------------------------------------ page 0: engines / fuel
local eng = group(p .. "pg_eng", PAGE, -0.1, 0.1, root)
for i, sd in ipairs({ "L", "R" }) do
	local x = -1.06 + (i - 1) * 0.68
	box("eng_b" .. sd, eng, x - 0.32, -0.36, x + 0.32, 0.88, "ENGINE " .. sd, "ДВИГАТЕЛЬ " .. (i == 1 and "ЛЕВ" or "ПРАВ"))
	dial("en2" .. sd, eng, "d_n2", x, 0.55, 0.22, "FM_RPM_" .. sd, 0, 110, 270, "%3.0f")
	dial("egt" .. sd, eng, "d_egt", x, 0.09, 0.22, "FM_EGT_" .. sd, 0, 1200, 270, "%4.0f")
	tlabel(p .. "en2l" .. sd, eng, x - 0.30, 0.36, "N2 %", "ОБ %", "LeftCenter", S * 0.74, F)
	tlabel(p .. "egtl" .. sd, eng, x - 0.30, -0.10, "T C", "Т ГАЗ", "LeftCenter", S * 0.74, F)
	row("eff" .. sd, eng, x - 0.29, x + 0.29, -0.21, "FF KG/H", "РАСХ КГ/Ч", "%5.0f", "FM_FF_" .. sd)
	row("eab" .. sd, eng, x - 0.29, x + 0.29, -0.30, "AB", "ФОРС", "%3.1f", "FM_AB_" .. sd, FA)
	local fg = group(p .. "eng_firg" .. sd, "FM_FIRE_" .. sd, 0.5, 1.5, eng)
	fill_rect(p .. "eng_firb" .. sd, fg, x - 0.30, 0.80, x + 0.30, 0.875, "SU57_RED")
	label(p .. "eng_fire" .. sd, fg, x, 0.838, "FIRE", "CenterCenter", S * 0.75, FK)
end
box("sys", eng, -1.38, -0.92, -0.06, -0.41)
row("apu", eng, -1.34, -0.80, -0.50, "APU %", "ВСУ %", "%3.0f", "APU_PCT")        -- Systems/engine_apu.lua
row("stl", eng, -1.34, -0.80, -0.62, "MODE L", "РЕЖИМ ЛЕВ", "%1.0f", "FM_ENG_STATE_L")
row("str", eng, -1.34, -0.80, -0.74, "MODE R", "РЕЖИМ ПРАВ", "%1.0f", "FM_ENG_STATE_R")
row("hy1", eng, -0.70, -0.10, -0.50, "HYD 1", "ГИДРО 1", "%3.1f", "FM_HYD1")
row("hy2", eng, -0.70, -0.10, -0.62, "HYD 2", "ГИДРО 2", "%3.1f", "FM_HYD2")
row("oxy", eng, -0.70, -0.10, -0.74, "O2 %", "О2 %", "%3.0f", "FM_OXY_S")
label(p .. "lowfuel", eng, -1.34, -0.86, "LOW FUEL", "LeftCenter", S * 0.85, FA, "LAMP_LOW_FUEL", 0.5, 1.5)
-- fuel: tank contents on the plan view, drop tanks below
box("fuel", eng, 0.02, -0.92, 1.38, 0.88, "FUEL KG", "ТОПЛИВО КГ")
sprite(p .. "fuel_pl", eng, 0.70, -0.06, 1.215, 1.62, SPRITES.plan)
for i, t in ipairs({ { "FWD", "FM_FUEL_FWD", 0.70, 0.22 }, { "CTR", "FM_FUEL_CENTER", 0.70, -0.08 }, { "AFT", "FM_FUEL_AFT", 0.70, -0.38 },
                     { "WL", "FM_FUEL_WING_L", 0.36, -0.36 }, { "WR", "FM_FUEL_WING_R", 1.04, -0.36 } }) do
	fill_rect(p .. "tk_b" .. i, eng, t[3] - 0.13, t[4] - 0.095, t[3] + 0.13, t[4] + 0.095, "SU57_BG")
	frame(p .. "tk_f" .. i, eng, t[3] - 0.13, t[4] - 0.095, t[3] + 0.13, t[4] + 0.095, M, 0.004)
	label(p .. "tk_l" .. i, eng, t[3], t[4] + 0.048, t[1], "CenterCenter", S * 0.74, F)
	text(p .. "tk_v" .. i, eng, t[3], t[4] - 0.035, "%4.0f", t[2], "CenterCenter", S * 0.95, FW)
end
text(p .. "fuel_tot", eng, 1.34, 0.72, "%5.0f", "FM_FUEL", "RightCenter", S * 1.2, FW)
local xt = group(p .. "fuel_xg", "FM_FUEL_EXT", 0.5, 20000, eng)
tlabel(p .. "fuel_xl", xt, 0.06, -0.84, "DROP TANKS", "ПТБ", "LeftCenter", S * 0.84, F)
text(p .. "fuel_xv", xt, 1.34, -0.84, "%5.0f", "FM_FUEL_EXT", "RightCenter", S * 0.95, FW)
label(p .. "xfeed", eng, 0.06, 0.72, "CROSSFEED", "LeftCenter", S * 0.75, FA, "ENG_XFEED", 0.5, 1.5)
label(p .. "dump", eng, 0.06, 0.62, "DUMP", "LeftCenter", S * 0.75, FA, "FM_DUMPING", 0.5, 1.5)
label(p .. "probe", eng, 0.06, 0.52, "PROBE", "LeftCenter", S * 0.75, FA, "FM_PROBE", 0.05, 1.5)

------------------------------------------------------------------ page 1: flight instruments
-- Attitude ball with airspeed, altimeter and compass below it; right: engine dials and front view of the aircraft with
-- the gear state in one frame, as on the night photo.
local flt = group(p .. "pg_flt", PAGE, 0.9, 1.1, root)
local ADI_X, ADI_Y, ADI_R = -0.64, 0.42, 0.40
local CLIP = DEFAULT_LEVEL + 1
local adi = offset_group(p .. "adi", flt, ADI_X, ADI_Y)
do                                                 -- the ball is clipped to its circle by a stencil mask (as the HUD ladder)
	local mask = CreateElement "ceMeshPoly"
	mask.name = p .. "adi_mask"; mask.parent_element = adi
	mask.primitivetype = "triangles"; mask.material = "SU57_MFI_MASK"
	local v, idx = { { 0, 0 } }, {}
	for k = 0, 60 do
		local a = 2 * math.pi * k / 60
		v[#v + 1] = { ADI_R * UNIT * math.sin(a), ADI_R * UNIT * math.cos(a) }
		if k > 0 then idx[#idx + 1] = 0; idx[#idx + 1] = k; idx[#idx + 1] = k + 1 end
	end
	mask.vertices = v; mask.indices = idx
	mask.h_clip_relation = h_clip_relations.REWRITE_LEVEL; mask.level = CLIP
	mask.isdraw = true; mask.isvisible = false; mask.change_opacity = false
	Add(mask)
end
-- roll turns the ball, pitch slides it: 0.0117 page units per degree (picture: 2048 px = 204.8 deg)
local PG = 0.0117
local ball = sprite(p .. "adi_ball", adi, 0, 0, 102.4 * PG, 204.8 * PG, BALL)
ball.element_params = { "FM_ROLL", "FM_PITCH" }
ball.controllers = { { "rotate_using_parameter", 0, -math.rad(1) }, { "move_up_down_using_parameter", 1, -PG * UNIT } }
ball.h_clip_relation = h_clip_relations.COMPARE; ball.level = CLIP
sprite(p .. "adi_shade", adi, 0, 0, 2 * ADI_R, 2 * ADI_R, SPRITES.shade)
circle(p .. "adi_rim", adi, 0, 0, ADI_R, MW, 0.008, 60)
for _, a in ipairs({ -60, -45, -30, -20, -10, 10, 20, 30, 45, 60 }) do    -- bank scale
	local r1 = ADI_R + ((a % 30 == 0) and 0.055 or 0.035)
	lines(p .. "adi_bk" .. a, adi, { { ADI_R * math.sin(math.rad(a)), ADI_R * math.cos(math.rad(a)) }, { r1 * math.sin(math.rad(a)), r1 * math.cos(math.rad(a)) } }, MW, 0.005)
end
fill_poly(p .. "adi_top", adi, { { -0.026, ADI_R + 0.052 }, { 0.026, ADI_R + 0.052 }, { 0, ADI_R + 0.004 } }, MY)
turn(fill_poly(p .. "adi_ptr", adi, { { 0, ADI_R - 0.006 }, { 0.022, ADI_R - 0.052 }, { -0.022, ADI_R - 0.052 } }, MW), "FM_ROLL", -math.rad(1))
for i, v in ipairs({ { { -0.24, 0.010 }, { -0.09, 0.010 }, { -0.09, -0.010 }, { -0.24, -0.010 } }, { { 0.09, 0.010 }, { 0.24, 0.010 }, { 0.24, -0.010 }, { 0.09, -0.010 } },
                     { { -0.09, 0.010 }, { -0.070, 0.010 }, { -0.070, -0.045 }, { -0.09, -0.045 } }, { { 0.070, 0.010 }, { 0.09, 0.010 }, { 0.09, -0.045 }, { 0.070, -0.045 } },
                     { { -0.012, 0.012 }, { 0.012, 0.012 }, { 0.012, -0.012 }, { -0.012, -0.012 } } }) do fill_poly(p .. "adi_ac" .. i, adi, v, "SU57_AMBER") end     -- fixed aircraft symbol
-- digital windows beside the ball
local function window(name, x, y, w, en, ru, fmt, prm)
	fill_rect(p .. name .. "_b", flt, x - w / 2, y - 0.055, x + w / 2, y + 0.055, "SU57_BG")
	frame(p .. name .. "_f", flt, x - w / 2, y - 0.055, x + w / 2, y + 0.055, M, 0.005)
	text(p .. name .. "_v", flt, x, y, fmt, prm, "CenterCenter", S * 1.0, FW)
	if en then tlabel(p .. name .. "_l", flt, x, y + 0.095, en, ru, "CenterCenter", S * 0.76, F) end
end
window("w_v", -1.235, 0.62, 0.27, nil, nil, "%4.0f", "DISP_IAS")
window("w_h", -0.045, 0.62, 0.30, nil, nil, "%5.0f", "DISP_ALT")
for _, un in ipairs({ { "m", -0.5, 0.5, "KM/H", "КМ/Ч", "ALT M", "Н М" }, { "i", 0.5, 1.5, "KT", "УЗ", "ALT FT", "Н ФТ" } }) do
	tlabel(p .. "w_vu" .. un[1], flt, -1.235, 0.715, un[4], un[5], "CenterCenter", S * 0.76, F, "UNITS_IMP", un[2], un[3])
	tlabel(p .. "w_hu" .. un[1], flt, -0.045, 0.715, un[6], un[7], "CenterCenter", S * 0.76, F, "UNITS_IMP", un[2], un[3])
end
window("w_m", -1.235, 0.40, 0.27, "M", "М", "%4.2f", "FM_MACH")
window("w_vy", -0.045, 0.40, 0.30, "VVI", "VY", "%+4.0f", "DISP_VVI")
window("w_a", -1.235, 0.18, 0.27, "AOA", "АЛЬФА", "%4.1f", "FM_AOA")
window("w_g", -0.045, 0.18, 0.30, "NZ G", "NY", "%4.1f", "FM_NZ")
window("w_hdg", -0.64, -0.155, 0.22, nil, nil, "%03.0f", "FM_HEADING")
-- round instruments below the ball
dial("d_ias", flt, "d_ias", -1.13, -0.27, 0.235, "DISP_IAS", 0, 1600, 270)
dial("d_alt", flt, "d_alt", -0.15, -0.27, 0.235, "DISP_ALT", 0, 1000, 360, nil, 0)          -- one turn per 1000
local cr = offset_group(p .. "crose", flt, -0.64, -0.52)
turn(sprite(p .. "crose_c", cr, 0, 0, 0.56, 0.56, SPRITES.rose), "FM_HEADING", -math.rad(1))
fill_poly(p .. "crose_i", cr, { { -0.022, 0.312 }, { 0.022, 0.312 }, { 0, 0.272 } }, MY)
turn(lines(p .. "crose_n", cr, { { 0, -0.17 }, { 0, 0.17 }, { -0.03, 0.12 }, { 0, 0.17 }, { 0.03, 0.12 } }, MC, 0.008), "NAV_REL", math.rad(1))
-- FCS and configuration state
label(p .. "fcs_l", flt, -1.38, -0.62, "FCS", "LeftCenter", S * 0.84, F)
label(p .. "fcs_n", flt, -1.21, -0.62, "NORM",     "LeftCenter", S * 0.78, FW, "FCS_MODE", -0.1, 0.1)
label(p .. "fcs_o", flt, -1.21, -0.62, "OVERRIDE", "LeftCenter", S * 0.70, FA, "FCS_MODE", 0.9, 1.1)
label(p .. "fcs_d", flt, -1.21, -0.62, "DIRECT",   "LeftCenter", S * 0.78, FR, "FCS_MODE", 1.9, 2.1)
label(p .. "fcs_lim", flt, -1.38, -0.72, "LIMITER", "LeftCenter", S * 0.75, FA, "FM_LIMITER", 0.5, 1.5)
label(p .. "fcs_stall", flt, -1.38, -0.81, "STALL", "LeftCenter", S * 0.75, FR, "FM_STALL_WARN", 0.5, 1.5)
label(p .. "hyd", flt, -1.38, -0.90, "HYD FAIL", "LeftCenter", S * 0.75, FR, "WARN_HYD", 0.5, 1.5)
label(p .. "tvc_off", flt, -0.30, -0.81, "TVC OFF", "LeftCenter", S * 0.75, FA, "FCS_TVC_OFF", 0.5, 1.5)
row("flap", flt, -0.30, 0.10, -0.62, "FLAP", "ЗАКР", "%3.1f", "FM_FLAP")
label(p .. "gear_d", flt, -0.30, -0.72, "GEAR DOWN", "LeftCenter", S * 0.68, F,  "GEAR_STATE", 1.5, 2.5)
label(p .. "gear_t", flt, -0.30, -0.72, "GEAR TRANS", "LeftCenter", S * 0.68, FA, "GEAR_STATE", 0.5, 1.5)
-- right block: engines above, aircraft below
fill_rect(p .. "blk_g", flt, 0.18, -0.92, 1.38, 0.88, "SU57_BLOCK")
frame(p .. "blk", flt, 0.18, -0.92, 1.38, 0.88, M, 0.006)
lines(p .. "blk_m", flt, { { 0.18, -0.06 }, { 1.38, -0.06 } }, M, 0.006)
lines(p .. "blk_t", flt, { { 0.18, 0.76 }, { 1.38, 0.76 } }, M, 0.004)
for i, sd in ipairs({ "L", "R" }) do
	local x = 0.48 + (i - 1) * 0.60
	dial("d_n2" .. sd, flt, "d_n2", x, 0.44, 0.255, "FM_RPM_" .. sd, 0, 110, 270, "%3.0f")
	label(p .. "d_n2t" .. sd, flt, x, 0.82, "N2 " .. sd, "CenterCenter", S * 0.84, FC)
	tlabel(p .. "d_tl" .. sd, flt, x - 0.24, 0.10, "T C", "Т ГАЗ", "LeftCenter", S * 0.76, F)
	text(p .. "d_tv" .. sd, flt, x + 0.24, 0.10, "%4.0f", "FM_EGT_" .. sd, "RightCenter", S * 0.9, FW)
	tlabel(p .. "d_ql" .. sd, flt, x - 0.24, 0.01, "FF", "РАСХ", "LeftCenter", S * 0.76, F)
	text(p .. "d_qv" .. sd, flt, x + 0.24, 0.01, "%5.0f", "FM_FF_" .. sd, "RightCenter", S * 0.9, FW)
end
sprite(p .. "ac_front", flt, 0.78, -0.28, 1.08, 0.2025, SPRITES.front)
lines(p .. "ac_hz", flt, { { 0.24, -0.28 }, { 0.30, -0.28 } }, MW, 0.006)
lines(p .. "ac_hz2", flt, { { 1.26, -0.28 }, { 1.32, -0.28 } }, MW, 0.006)
for i, q in ipairs({ { 0.78, -0.44 }, { 0.66, -0.52 }, { 0.90, -0.52 } }) do       -- gear lights: green down, amber moving
	circle(p .. "gl_o" .. i, flt, q[1], q[2], 0.034, M, 0.006, 20)
	param(disc(p .. "gl_d" .. i, flt, q[1], q[2], 0.030, M), "GEAR_STATE", 1.5, 2.5)
	param(disc(p .. "gl_t" .. i, flt, q[1], q[2], 0.030, "SU57_AMBER"), "GEAR_STATE", 0.5, 1.5)
end
label(p .. "trim_l", flt, 0.24, -0.64, "TRIM", "LeftCenter", S * 0.84, F)
for i, t in ipairs({ { "FM_TRIM_P", "P", "ТАНГ" }, { "FM_TRIM_R", "R", "КРЕН" } }) do
	local x = 0.24 + (i - 1) * 0.60
	tlabel(p .. "trim_n" .. i, flt, x, -0.74, t[2], t[3], "LeftCenter", S * 0.74, F)
	text(p .. "trim_v" .. i, flt, x + 0.50, -0.74, "%+4.2f", t[1], "RightCenter", S * 0.9, FW)
end
row("f_fuel", flt, 0.24, 0.76, -0.85, "FUEL", "ТОПЛ", "%5.0f", "FM_FUEL")
row("f_aoa", flt, 0.84, 1.32, -0.85, "PITCH", "ТАНГ", "%+4.0f", "FM_PITCH")

------------------------------------------------------------------ page 2: stores
local sto = group(p .. "pg_sto", PAGE, 1.9, 2.1, root)
sprite(p .. "sto_pl", sto, 0, 0.30, 0.90, 1.20, SPRITES.plan)
box("arm", sto, -1.38, 0.52, -0.62, 0.88, "MASTER ARM", "ВООРУЖЕНИЕ")
label(p .. "arm_s", sto, -1.0, 0.66, "SAFE", "CenterCenter", S * 1.3, F,  "LAMP_MASTER_ARM", -0.1, 0.5)
label(p .. "arm_a", sto, -1.0, 0.66, "ARM",  "CenterCenter", S * 1.3, FR, "LAMP_MASTER_ARM", 0.5, 1.5)
box("wmd", sto, -1.38, 0.10, -0.62, 0.46, "MODE", "РЕЖИМ")
label(p .. "md_aa", sto, -1.0, 0.24, "AA",  "CenterCenter", S * 1.3, FW, "WPN_MODE", -0.1, 0.1)
label(p .. "md_ag", sto, -1.0, 0.24, "AG",  "CenterCenter", S * 1.3, FW, "WPN_MODE", 0.9, 1.1)
label(p .. "md_gun", sto, -1.0, 0.24, "GUN", "CenterCenter", S * 1.3, FW, "WPN_MODE", 1.9, 2.1)
box("gun", sto, 0.62, 0.52, 1.38, 0.88, "GUN", "ПУШКА")
text(p .. "gun_v", sto, 1.0, 0.66, "%3.0f", "GUN_ROUNDS", "CenterCenter", S * 1.3, FW)
box("bay", sto, 0.62, 0.10, 1.38, 0.46, "BAY DOORS", "СТВОРКИ")
row("bay_m", sto, 0.66, 1.34, 0.30, "MAIN", "ОСН", "%3.1f", "FM_BAY_MAIN")
row("bay_s", sto, 0.66, 1.34, 0.19, "SIDE", "БОК", "%3.1f", "FM_BAY_SIDE")
-- station boxes, left wing to right wing: wings outside, side bays, main bays in the middle
-- per-station inventory (roadmap W-4): WPN_ST<n>_TYPE 1 R-77, 2 R-73, 5 FAB-500, 6 FAB-250, 7 R-77M, 8 R-74M2,
-- 9 R-37M, 10 Kh-58UShK, 11 drop tank, 12 Kh-31, 13 Kh-35, 14 RBK-500, 4 other
local STORE = { [1] = { "R-77", "Р-77" }, [2] = { "R-73", "Р-73" }, [4] = { "*", "*" }, [5] = { "F500", "Ф500" }, [6] = { "F250", "Ф250" },
                [7] = { "R77M", "Р77М" }, [8] = { "R74M", "Р74М" }, [9] = { "R37M", "Р37М" }, [10] = { "KH58", "Х-58" }, [11] = { "TANK", "ПТБ" },
                [12] = { "KH31", "Х-31" }, [13] = { "KH35", "Х-35" }, [14] = { "RBK", "РБК" } }
for n = 1, 12 do
	local x = -1.265 + (n - 1) * 0.23
	local st = "WPN_ST" .. n .. "_"
	frame(p .. "st_f" .. n, sto, x - 0.105, -0.90, x + 0.105, -0.36, M, 0.004)
	fill_rect(p .. "st_h" .. n, sto, x - 0.105, -0.44, x + 0.105, -0.36, MF)
	label(p .. "st_n" .. n, sto, x, -0.40, tostring(n), "CenterCenter", S * 0.7, FC)
	for code, short in pairs(STORE) do
		tlabel(p .. "st_t" .. n .. "_" .. code, sto, x, -0.80, short[1], short[2], "CenterCenter", S * 0.78, F, st .. "TYPE", code - 0.1, code + 0.1)
	end
	-- missile symbol while the station is loaded
	local ld = group(p .. "st_ld" .. n, st .. "COUNT", 0.5, 99, sto)
	local function body(tag, lo, hi, w, y0, y1, fins)
		local g = group(p .. "st_k" .. tag .. n, st .. "TYPE", lo, hi, ld)
		lines(p .. "st_b" .. tag .. n, g, { { x - w, y0 }, { x - w, y1 }, { x, y1 + 2.6 * w }, { x + w, y1 }, { x + w, y0 }, { x - w, y0 } }, MW, 0.005)
		for i, f in ipairs(fins) do for s = -1, 1, 2 do lines(p .. "st_f" .. tag .. n .. i .. s, g, { { x + s * w, f[1] }, { x + s * (w + f[3]), f[2] }, { x + s * (w + f[3]), f[2] - f[4] }, { x + s * w, f[2] - f[4] } }, MW, 0.005) end end
	end
	local AAM = { { -0.60, -0.63, 0.020, 0.030 }, { -0.70, -0.70, 0.026, 0.012 } }
	body("m", 6.5, 7.5, 0.013, -0.73, -0.50, AAM); body("l", 8.5, 9.5, 0.019, -0.74, -0.50, AAM)
	body("h", 7.5, 8.5, 0.010, -0.71, -0.54, { { -0.545, -0.56, 0.018, 0.012 }, { -0.66, -0.685, 0.028, 0.022 } })
	body("k", 9.5, 10.5, 0.019, -0.74, -0.50, { { -0.62, -0.68, 0.034, 0.020 } })
	body("a", 11.5, 13.5, 0.018, -0.74, -0.50, { { -0.62, -0.66, 0.028, 0.020 }, { -0.71, -0.72, 0.024, 0.014 } })
	body("c", 13.5, 14.5, 0.026, -0.70, -0.56, { { -0.66, -0.69, 0.012, 0.030 } })
	body("t", 10.5, 11.5, 0.030, -0.74, -0.54, { { -0.70, -0.72, 0.012, 0.018 } })
	body("r", 0.5, 1.5, 0.013, -0.73, -0.51, { { -0.60, -0.63, 0.020, 0.030 }, { -0.70, -0.70, 0.026, 0.012 } })
	body("s", 1.5, 2.5, 0.010, -0.71, -0.54, { { -0.545, -0.56, 0.018, 0.012 }, { -0.66, -0.685, 0.028, 0.022 } })
	body("b", 3.5, 6.5, 0.026, -0.70, -0.56, { { -0.66, -0.69, 0.012, 0.030 } })
	text(p .. "st_c" .. n, sto, x + 0.090, -0.86, "%1.0f", st .. "COUNT", "RightCenter", S * 0.76, FW)
	frame(p .. "st_s" .. n, group(p .. "st_sg" .. n, "WPN_SELECTED", n - 0.1, n + 0.1, sto), x - 0.112, -0.912, x + 0.112, -0.348, MY, 0.012)
end

------------------------------------------------------------------ page 3: EW (Systems/rwr.lua, weapon_system.lua)
-- Threat ring centred on the aircraft, nose up. Strong emitters are drawn near the centre. Symbol letters:
-- E early-warning radar, A aircraft, S surface (SAM / AAA), N ship. Amber diamond = lock, blinking red
-- double circle + "M" = missile launch. Every state has its own shape, so it reads without colour (AC-4).
local ew = group(p .. "pg_ew", PAGE, 2.9, 3.1, root)
local CY, ER = -0.02, 0.86                          -- ring centre and radius (page units)
sprite(p .. "ew_ring", ew, 0.0, CY, 2 * ER / 0.97, 2 * ER / 0.97, SPRITES.rings)
sprite(p .. "ew_own", ew, 0.0, CY, 0.24, 0.32, SPRITES.plan)
local TYPES = { [0] = "E", [1] = "A", [2] = "S", [3] = "N" }
local DIAMOND = { { 0.0, 0.09 }, { 0.09, 0.0 }, { 0.0, -0.09 }, { -0.09, 0.0 }, { 0.0, 0.09 } }
for i = 1, 8 do
	local t = "RWR_T" .. i .. "_"
	-- rwr.lua positions are in ring units (1 = outer ring)
	local holder = offset_group(p .. "ew_h" .. i, ew, 0.0, CY)
	local g = moving_group(p .. "ew_g" .. i, holder, t .. "VIS", t .. "X", t .. "Y", ER)
	fill_rect(p .. "ew_sb" .. i, g, -0.045, -0.05, 0.045, 0.05, "SU57_SCREEN")
	for code, letter in pairs(TYPES) do
		tlabel(p .. "ew_s" .. i .. "_" .. code, g, 0.0, 0.0, letter, nil, "CenterCenter", S * 1.2, FY, t .. "TYPE", code - 0.1, code + 0.1)
	end
	param(lines(p .. "ew_lk" .. i, g, DIAMOND, "SU57_AMBER", 0.008), t .. "SIG", 1.5, 2.5)
	for k, r in ipairs({ 0.085, 0.115 }) do param(circle(p .. "ew_ln" .. i .. "_" .. k, g, 0, 0, r, "SU57_RED", 0.009, 24), t .. "LAUNCH", 0.5, 1.5) end
	tlabel(p .. "ew_m" .. i, g, 0.0, -0.17, "M", nil, "CenterCenter", S, FR, t .. "LAUNCH", 0.5, 1.5)
end
box("ew_w", ew, -1.38, 0.52, -0.92, 0.88, "RWR", "СПО")
label(p .. "ew_lock", ew, -1.15, 0.70, "LOCKED ON", "CenterCenter", S * 0.9, FA, "RWR_LOCK", 0.5, 1.5)
label(p .. "ew_lnch", ew, -1.15, 0.58, "LAUNCH", "CenterCenter", S * 1.1, FR, "RWR_LAUNCH", 0.5, 1.5)
tlabel(p .. "rwr_on", ew, -1.15, 0.64, "RWR ON", "СПО ВКЛ", "CenterCenter", S * 0.84, F, "RWR_LOCK", -0.5, 0.5)
label(p .. "rwr_off", ew, 0.0, 0.30, "RWR OFF", "CenterCenter", S * 1.2, FA, "RWR_OFF", 0.5, 1.5)
box("ew_c", ew, 0.92, 0.18, 1.38, 0.88, "DISPENSER", "АСО")                    -- countermeasures
label(p .. "cm_off",  ew, 1.15, 0.70, "CM OFF",  "CenterCenter", S * 0.84, F,  "CM_MODE", -0.1, 0.1)
label(p .. "cm_man",  ew, 1.15, 0.70, "CM MAN",  "CenterCenter", S * 0.84, FW, "CM_MODE", 0.9, 1.1)
label(p .. "cm_auto", ew, 1.15, 0.70, "CM AUTO", "CenterCenter", S * 0.84, FA, "CM_MODE", 1.9, 2.1)
row("cm_p", ew, 0.95, 1.35, 0.56, "PROG", "ПРОГР", "%1.0f", "CM_PROG")
row("cm_c", ew, 0.95, 1.35, 0.42, "CHAFF", "ДО", "%3.0f", "CM_CHAFF", FW, S * 1.1)
row("cm_f", ew, 0.95, 1.35, 0.28, "FLARE", "ЛТЦ", "%3.0f", "CM_FLARE", FW, S * 1.1)
label(p .. "ew_ecm", ew, 1.15, -0.80, "ECM ON", "CenterCenter", S * 0.9, FA, "ECM_ON", 0.5, 1.5)
-- State of a sensor of Systems/sensors.lua (SENS_*): off, on, not available (other DCS version / failed), receive only
local function sensor_state(name, parent, x, y, prm, align, size)
	for code, w in pairs({ [1] = { "OFF", "ВЫКЛ", F }, [2] = { "ON", "ВКЛ", FW }, [3] = { "N/A", "ОТКАЗ", FA }, [4] = { "RCV", "ПРМ", FW } }) do
		tlabel(p .. name .. code, parent, x, y, w[1], w[2], align or "CenterCenter", S * (size or 0.84), w[3], prm, code - 0.5, code + 0.5)
	end
end
-- missile approach warning: red arrowhead on the bearing, nearer the centre = less time to impact
local mwb = group(p .. "ew_mb", "SENS_MWS", 0.5, 3.5, ew)
box("ew_mw", mwb, -1.38, -0.92, -0.92, -0.62, "MISSILE WARN", "ОБН РАКЕТ")
sensor_state("ew_mst", mwb, -1.15, -0.80, "SENS_MWS", nil, 1.0)
label(p .. "ew_mwn", ew, 0.0, 0.42, "MISSILE", "CenterCenter", S * 1.4, FR, "MWS_WARN", 0.5, 1.5)
for i = 1, 8 do
	local t = "MWS_S" .. i .. "_"
	local g = moving_group(p .. "ew_mg" .. i, offset_group(p .. "ew_mh" .. i, ew, 0.0, CY), t .. "VIS", t .. "X", t .. "Y", ER)
	turn(fill_poly(p .. "ew_ms" .. i, g, { { -0.055, 0.065 }, { 0.055, 0.065 }, { 0, -0.065 } }, "SU57_RED"), t .. "DEG", math.rad(1))      -- points at us
	param(circle(p .. "ew_mc" .. i, g, 0, 0, 0.105, "SU57_RED", 0.010, 24), "MWS_WARN", 0.5, 1.5)
end

------------------------------------------------------------------ page 4: NAV (Systems/nav.lua)
-- Compass rose turning with the heading, course needle to the steerpoint (cyan) and to the beacon (amber).
local nav = group(p .. "pg_nav", PAGE, 3.9, 4.1, root)
local nr = offset_group(p .. "nrose", nav, -0.56, -0.03)
turn(sprite(p .. "nrose_c", nr, 0, 0, 1.70, 1.70, SPRITES.rose), "FM_HEADING", -math.rad(1))
fill_poly(p .. "nrose_i", nr, { { -0.035, 0.885 }, { 0.035, 0.885 }, { 0, 0.815 } }, MY)
sprite(p .. "nrose_ac", nr, 0, 0, 0.27, 0.36, SPRITES.plan)
local nv0 = group(p .. "nv0", "NAV_VALID", 0.5, 1.5, nr)
turn(lines(p .. "nrose_n1", nv0, { { 0, 0.22 }, { 0, 0.57 }, { -0.045, 0.49 }, { 0, 0.57 }, { 0.045, 0.49 } }, MC, 0.012), "NAV_REL", math.rad(1))
turn(lines(p .. "nrose_n2", nv0, { { 0, -0.22 }, { 0, -0.57 } }, MC, 0.012), "NAV_REL", math.rad(1))
local bc0 = group(p .. "bc0", "BCN_VALID", 0.5, 1.5, nr)
turn(lines(p .. "nrose_b1", bc0, { { -0.02, 0.26 }, { -0.02, 0.50 }, { 0, 0.55 }, { 0.02, 0.50 }, { 0.02, 0.26 } }, "SU57_AMBER", 0.007), "BCN_REL", math.rad(1))
text(p .. "nrose_h", nr, 0, 0.30, "%03.0f", "FM_HEADING", "CenterCenter", S * 1.1, FW)
label(p .. "nav_none", nav, -0.56, -0.40, "NO ROUTE", "CenterCenter", S, FA, "NAV_NOROUTE", 0.5, 1.5)
local insg = group(p .. "nav_ins", "INS_OK", -0.5, 0.5, nav)
label(p .. "ins_l", insg, -0.56, -0.52, "INS ALIGN", "CenterCenter", S, FA)
text(p .. "ins_v", insg, -0.56, -0.62, "%3.0f %%", "INS_PCT", "CenterCenter", S, FA)
box("nv", nav, 0.46, 0.12, 1.38, 0.88, "STEERPOINT", "ППМ")
local navv = group(p .. "nav_v", "NAV_VALID", 0.5, 1.5, nav)
row("nv1", navv, 0.50, 1.02, 0.70, "NUMBER", "НОМЕР", "%2.0f", "NAV_WP", FC, S * 1.1)
text(p .. "nv1c", navv, 1.34, 0.70, "/%2.0f", "NAV_COUNT", "RightCenter", S * 0.9, F)
row("nv2", navv, 0.50, 1.34, 0.57, "BEARING", "ПЕЛЕНГ", "%03.0f", "NAV_BRG")
row("nv3", navv, 0.50, 1.34, 0.44, "RANGE", "ДАЛЬНОСТЬ", "%5.1f", "DISP_NAV_RANGE")
row("nv4", navv, 0.50, 1.34, 0.31, "TIME MIN", "ВРЕМЯ МИН", "%5.1f", "NAV_ETE_MIN")
row("nv5", navv, 0.50, 1.34, 0.19, "TURN", "ДОВОРОТ", "%+4.0f", "NAV_REL")
-- radio beacon: callsign, TACAN channel (0 = VOR or RSBN), true bearing, turn, range
box("bn", nav, 0.46, -0.44, 1.38, 0.06, "BEACON", "МАЯК")
label(p .. "bcn_no", nav, 0.92, -0.18, "NO SIGNAL", "CenterCenter", S * 0.9, FA, "BCN_VALID", -0.5, 0.5)
local bc = group(p .. "nav_bc", "BCN_VALID", 0.5, 1.5, nav)
text(p .. "bcn_nm", bc, 0.50, -0.12, "%s", "BCN_NAME", "LeftCenter", S * 1.1, FW)
tlabel(p .. "bcn_cl", bc, 1.10, -0.12, "CH", "КАН", "RightCenter", S * 0.84, F)
text(p .. "bcn_ch", bc, 1.34, -0.12, "%03.0f", "BCN_CH", "RightCenter", S * 0.9, FW)
row("bn2", bc, 0.50, 0.90, -0.25, "BRG", "ПЕЛ", "%03.0f", "BCN_BRG")
row("bn3", bc, 0.98, 1.34, -0.25, "REL", "КУР", "%+4.0f", "BCN_REL")
row("bn4", bc, 0.50, 1.34, -0.37, "RANGE", "ДАЛЬНОСТЬ", "%5.1f", "DISP_BCN_RANGE")
-- clock and stopwatch (LAlt+T: start, stop, reset)
box("ck", nav, 0.46, -0.92, 1.38, -0.50, "CLOCK", "ВРЕМЯ")
text(p .. "clk_h", nav, 0.97, -0.67, "%02.0f:", "CLOCK_H", "RightCenter", S * 1.2, FW)
text(p .. "clk_m", nav, 1.112, -0.67, "%02.0f:", "CLOCK_M", "RightCenter", S * 1.2, FW)
text(p .. "clk_s", nav, 1.20, -0.67, "%02.0f", "CLOCK_S", "RightCenter", S * 1.2, FW)
local sw = group(p .. "nav_sw", "SW_VIS", 0.5, 1.5, nav)
label(p .. "sw_l", sw, 0.50, -0.82, "STOPWATCH", "LeftCenter", S * 0.84, F)
text(p .. "sw_m", sw, 1.268, -0.82, "%02.0f:", "SW_M", "RightCenter", S, FW)
text(p .. "sw_s", sw, 1.34, -0.82, "%02.0f", "SW_S", "RightCenter", S, FW)
label(p .. "ins_r", nav, -1.38, 0.86, "INS READY", "LeftCenter", S * 0.84, F, "INS_OK", 0.5, 1.5)

------------------------------------------------------------------ page 5: cautions (Systems/warning_system.lua)
-- One line per condition in warning_system ORDER: amber = caution, red = warning. Acknowledged ones stay listed.
local cau = group(p .. "pg_cau", PAGE, 4.9, 5.1, root)
box("cl", cau, -1.38, -0.92, 0.42, 0.88, "FAILURES", "ОТКАЗЫ")
label(p .. "cau_none", cau, 0.94, -0.80, "NO CAUTIONS", "CenterCenter", S * 0.95, F, "CAUT_COUNT", -0.5, 0.5)
local CAUT_NAMES = { "FIRE L", "FIRE R", "ENGINE L FAIL", "ENGINE R FAIL", "FCS FAIL / DIRECT", "HYDRAULICS 1",
                     "GENERATOR L", "GENERATOR R", "GEAR JAMMED", "AIR DATA", "LOW FUEL", "BINGO FUEL", "AUTOPILOT OFF",
                     "HYDRAULICS 2", "OXYGEN" }
for i, n in ipairs(CAUT_NAMES) do
	local y = 0.72 - (i - 1) * 0.112
	if i < #CAUT_NAMES then lines(p .. "cau_ln" .. i, cau, { { -1.35, y - 0.056 }, { 0.39, y - 0.056 } }, "SU57_MFI_DIM", 0.003) end
	param(fill_rect(p .. "cau_ba" .. i, cau, -1.35, y - 0.04, -1.29, y + 0.04, "SU57_AMBER"), "CAUT_" .. i, 0.5, 1.5)
	param(fill_rect(p .. "cau_bw" .. i, cau, -1.35, y - 0.04, -1.29, y + 0.04, "SU57_RED"), "CAUT_" .. i, 1.5, 2.5)
	label(p .. "cau_n" .. i, cau, -1.24, y, n, "LeftCenter", S * 0.95, "SU57_DIM_FONT", "CAUT_" .. i, -0.5, 0.5)
	label(p .. "cau_a" .. i, cau, -1.24, y, n, "LeftCenter", S * 0.95, FA, "CAUT_" .. i, 0.5, 1.5)
	label(p .. "cau_w" .. i, cau, -1.24, y, n, "LeftCenter", S * 0.95, FR, "CAUT_" .. i, 1.5, 2.5)
end
box("ap", cau, 0.50, 0.50, 1.38, 0.88, "AUTOPILOT", "АВТОПИЛОТ")
label(p .. "cau_ap0", cau, 0.94, 0.64, "OFF", "CenterCenter", S, F, "AP_MODE", -0.5, 0.5)
label(p .. "cau_ap1", cau, 0.94, 0.64, "AP ATT", "CenterCenter", S, FW, "AP_MODE", 0.5, 1.5)
label(p .. "cau_ap2", cau, 0.94, 0.64, "AP ALT", "CenterCenter", S, FW, "AP_MODE", 1.5, 2.5)
label(p .. "cau_ap3", cau, 0.94, 0.64, "AP LVL", "CenterCenter", S, FW, "AP_MODE", 2.5, 3.5)
label(p .. "cau_ap4", cau, 0.94, 0.64, "AP RTE", "CenterCenter", S, FW, "AP_MODE", 3.5, 4.5)
label(p .. "cau_ap5", cau, 0.94, 0.64, "AP ILS", "CenterCenter", S, FW, "AP_MODE", 4.5, 5.5)
box("bi", cau, 0.50, 0.14, 1.38, 0.44, "BINGO", "ОСТАТОК ВОЗВР")
text(p .. "cau_bv", cau, 0.94, 0.25, "%4.0f", "BINGO_KG", "CenterCenter", S * 1.2, FW)
box("ec", cau, 0.50, -0.22, 1.38, 0.08, "ECM", "РЭП")
label(p .. "cau_ecm", cau, 0.94, -0.11, "ECM ON", "CenterCenter", S, FA, "ECM_ON", 0.5, 1.5)
label(p .. "cau_ecma", cau, 0.94, -0.18, "ECM AUTO", "CenterCenter", S * 0.7, F, "ECM_AUTO", 0.5, 1.5)
label(p .. "cau_ecm0", cau, 0.94, -0.11, "OFF", "CenterCenter", S, F, "ECM_ON", -0.5, 0.5)
sprite(p .. "cau_side", cau, 0.94, -0.52, 0.86, 0.26875, SPRITES.side)

------------------------------------------------------------------ page 6: tactical situation (Systems/map.lua)
-- The fused picture (the S-111 data-link page of the real jet): heading-up, own aircraft in the centre, outer ring
-- = MAP_RANGE_KM. Route (circles, steerpoint bigger), airfields (squares), radar tracks (IFF colours, from
-- Systems/radar.lua), RWR emitters on their bearing (red letters, from Systems/rwr.lua), north mark.
local map = group(p .. "pg_map", PAGE, 5.9, 6.1, root)
local MR, MK = 0.86, 0.86 / 0.72                    -- ring radius here; map.lua positions have the ring at 0.72
local mc = offset_group(p .. "map_c", map, 0, -0.02)
local X0, X1, Y0, Y1 = -1.36, 1.36, -0.925, 0.905
fill_rect(p .. "map_g", map, X0, Y0, X1, Y1, "SU57_PLOT")
sprite(p .. "map_rings", mc, 0, 0.01, 2.72, 1.83, SPRITES.plot)        -- ring 5 of the plot = MR; the frame cuts the outer rings
sprite(p .. "map_own", mc, 0, 0, 0.18, 0.24, SPRITES.plan)
lines(p .. "map_trk", mc, { { 0, 0.12 }, { 0, 0.72 } }, MY, 0.005)      -- own course
local ns = group(p .. "map_sl", "NAV_VALID", 0.5, 1.5, mc)              -- double line towards the steerpoint
turn(lines(p .. "map_sl1", ns, { { -0.010, 0.12 }, { -0.010, MR } }, MW, 0.006), "NAV_REL", math.rad(1))
turn(lines(p .. "map_sl2", ns, { { 0.010, 0.12 }, { 0.010, MR } }, MW, 0.006), "NAV_REL", math.rad(1))
text(p .. "map_r", map, 1.20, 0.835, "%3.0f", "MAP_RANGE_KM", "RightCenter", S * 1.05, FW)
tlabel(p .. "map_ru", map, 1.33, 0.835, "KM", "КМ", "RightCenter", S * 0.84, F)
fill_rect(p .. "map_hb", map, -0.10, 0.800, 0.10, 0.895, "SU57_PLOT")
text(p .. "map_hd", map, 0, 0.848, "%03.0f", "FM_HEADING", "CenterCenter", S * 1.0, FY)
fill_rect(p .. "map_c0", map, X0, 0.60, -0.74, Y1, "SU57_PLOT")
tlabel(p .. "map_src", map, -1.32, 0.835, "RDR+EW", "РЛС+РЭБ", "LeftCenter", S * 0.84, F)
tlabel(p .. "map_src2", map, -1.32, 0.745, "DATALINK", "ЛПД", "LeftCenter", S * 0.84, F)
tlabel(p .. "map_src3", map, -1.32, 0.655, "IRST", "ОЛС", "LeftCenter", S * 0.84, F)
sensor_state("map_dls", map, -0.77, 0.745, "SENS_DL", "RightCenter")
sensor_state("map_irs", map, -0.77, 0.655, "SENS_IRST", "RightCenter")
for i = 1, 16 do                                    -- IRST: bearing without range, a strobe from the centre
	local g = group(p .. "map_ir" .. i, "IRST_S" .. i .. "_VIS", 0.5, 1.5, mc)
	for k = 0, 3 do turn(lines(p .. "map_irl" .. i .. "_" .. k, g, { { 0, 0.20 + 0.17 * k }, { 0, 0.30 + 0.17 * k } }, "SU57_AMBER", 0.006), "IRST_S" .. i .. "_DEG", math.rad(1)) end
end
local mn = moving_group(p .. "map_n", mc, "HUD_ONE", "MAP_N_X", "MAP_N_Y", MK)
tlabel(p .. "map_n_t", mn, 0, 0, "N", "С", "CenterCenter", S * 1.15, FA)
for i = 1, 12 do
	local w = "MAP_WP" .. i .. "_"
	local g = moving_group(p .. "map_wp" .. i, mc, w .. "VIS", w .. "X", w .. "Y", MK)
	-- moving_group shows at VIS 0.5..1.5; the steerpoint (VIS 2) gets its own group below
	circle(p .. "map_wpc" .. i, g, 0, 0, 0.028, MC, 0.007, 16)
	tlabel(p .. "map_wpn" .. i, g, 0.045, 0.045, tostring(i), nil, "LeftCenter", S * 0.7, FC)
	local gs = moving_group(p .. "map_sp" .. i, mc, w .. "SP", w .. "X", w .. "Y", MK)
	circle(p .. "map_spc" .. i, gs, 0, 0, 0.050, MC, 0.010, 20)
	circle(p .. "map_spd" .. i, gs, 0, 0, 0.022, MC, 0.007, 12)
	tlabel(p .. "map_spn" .. i, gs, 0.065, 0.055, tostring(i), nil, "LeftCenter", S * 0.9, FC)
end
for i = 1, 10 do
	local a = "MAP_AF" .. i .. "_"
	local g = moving_group(p .. "map_af" .. i, mc, a .. "VIS", a .. "X", a .. "Y", MK)
	frame(p .. "map_afs" .. i, g, -0.028, -0.028, 0.028, 0.028, M, 0.006)
	lines(p .. "map_afr" .. i, g, { { -0.045, -0.018 }, { 0.045, 0.018 } }, M, 0.008)
end
-- radar tracks (map.lua TAC_T<i>_*, radar.lua RDR_C<i>_*): hostile red triangle, friendly green arc, unknown amber square
local function iff_symbol(name, parent, prm)
	param(frame(name .. "_u", parent, -0.026, -0.026, 0.026, 0.026, "SU57_AMBER", 0.009), prm, -0.5, 0.5)
	local arc = {}
	for k = 0, 12 do arc[k + 1] = { -0.034 * math.cos(math.pi * k / 12), 0.034 * math.sin(math.pi * k / 12) } end
	arc[14] = arc[1]
	param(lines(name .. "_f", parent, arc, M, 0.009), prm, 0.5, 1.5)
	param(fill_poly(name .. "_h", parent, { { 0, 0.044 }, { 0.036, -0.024 }, { -0.036, -0.024 } }, "SU57_RED"), prm, 1.5, 2.5)
end
for i = 1, 20 do
	local t = "TAC_T" .. i .. "_"
	iff_symbol(p .. "tac_s" .. i, moving_group(p .. "tac_t" .. i, mc, t .. "VIS", t .. "X", t .. "Y", MK), t .. "IFF")
end
-- data-link tracks: the same shapes as outlines, with a line along the reported course
for i = 1, 24 do
	local t = "DL_S" .. i .. "_"
	local g = moving_group(p .. "dl_t" .. i, mc, t .. "VIS", t .. "X", t .. "Y", MK)
	param(frame(p .. "dl_u" .. i, g, -0.024, -0.024, 0.024, 0.024, "SU57_AMBER", 0.006), t .. "IFF", -0.5, 0.5)
	param(circle(p .. "dl_f" .. i, g, 0, 0, 0.030, M, 0.007, 16), t .. "IFF", 0.5, 1.5)
	param(lines(p .. "dl_h" .. i, g, { { 0, 0.040 }, { 0.034, -0.022 }, { -0.034, -0.022 }, { 0, 0.040 } }, "SU57_RED", 0.007), t .. "IFF", 1.5, 2.5)
	turn(lines(p .. "dl_d" .. i, g, { { 0, 0.042 }, { 0, 0.095 } }, MW, 0.005), t .. "DIR", math.rad(1))
end
for i = 1, 8 do                                     -- RWR emitters: rwr.lua X / Y are in ring units
	local t = "RWR_T" .. i .. "_"
	local g = moving_group(p .. "tac_w" .. i, mc, t .. "VIS", t .. "X", t .. "Y", MR)
	for code, letter in pairs(TYPES) do tlabel(p .. "tac_wl" .. i .. "_" .. code, g, 0, 0, letter, nil, "CenterCenter", S, FR, t .. "TYPE", code - 0.1, code + 0.1) end
end
-- data blocks in the lower corners
fill_rect(p .. "map_c1", map, X0, Y0, -0.86, -0.50, "SU57_PLOT")
fill_rect(p .. "map_c2", map, 0.86, Y0, X1, -0.50, "SU57_PLOT")
frame(p .. "map_fr", map, X0, Y0, X1, Y1, MY, 0.010)
local mv = group(p .. "map_nv", "NAV_VALID", 0.5, 1.5, map)
for i, r in ipairs({ { "WPT", "ППМ", "%2.0f", "NAV_WP" }, { "BRG", "ПЕЛ", "%03.0f", "NAV_BRG" }, { "RNG", "ДАЛ", "%5.1f", "DISP_NAV_RANGE" }, { "MIN", "МИН", "%4.1f", "NAV_ETE_MIN" } }) do
	tlabel(p .. "map_cl" .. i, mv, -1.32, -0.56 - (i - 1) * 0.098, r[1], r[2], "LeftCenter", S * 0.84, F)
	text(p .. "map_cv" .. i, mv, -0.89, -0.56 - (i - 1) * 0.098, r[3], r[4], "RightCenter", S * 1.0, FC)
end
for i, r in ipairs({ { "TRACKS", "ЦЕЛИ", "%2.0f", "RDR_COUNT" }, { "R-SCALE", "Д РЛС", "%3.0f", "RDR_RANGE_KM" }, { "CHAFF", "ДО", "%3.0f", "CM_CHAFF" }, { "FLARE", "ЛТЦ", "%3.0f", "CM_FLARE" } }) do
	tlabel(p .. "map_rl" .. i, map, 0.90, -0.56 - (i - 1) * 0.098, r[1], r[2], "LeftCenter", S * 0.84, F)
	text(p .. "map_rv" .. i, map, 1.32, -0.56 - (i - 1) * 0.098, r[3], r[4], "RightCenter", S * 1.0, FW)
end

------------------------------------------------------------------ page 7: radar (Systems/radar.lua)
-- B-scope: azimuth across (+-60 deg nose array, +-120 deg with the cheek arrays), range up. Contacts in IFF
-- colours; in TWS (СНП) with velocity vectors, altitude (km) and track numbers. Locked target: circle and the
-- data block beside the scope. The cursor (two bars) picks the target to lock.
local rdr = group(p .. "pg_rdr", PAGE, 6.9, 7.1, root)
local RX, RY0, RY1 = 0.80, -0.70, 0.50               -- scope area, as in radar.lua
local function rmode(name, en, ru, prm, lo, hi, x, y, al, fnt, sz)
	tlabel(p .. name, rdr, x, y, en, ru, al or "LeftCenter", S * (sz or 0.95), fnt or FW, prm, lo, hi)
end
rmode("rm_off",  "RADAR OFF", "РЛС ВЫКЛ", "RDR_POWER", -0.5, 0.5, 0.0, 0.0, "CenterCenter", FA, 1.3)
rmode("rm_stby", "STANDBY",   "ГОТОВН",   "RDR_POWER", 0.5, 1.5, 0.0, 0.0, "CenterCenter", FA, 1.3)
local live = group(p .. "rdr_live", "RDR_POWER", 1.5, 2.5, rdr)
fill_rect(p .. "rdr_g", live, -0.92, -0.85, 0.92, 0.885, "SU57_PLOT")
frame(p .. "rdr_out", live, -0.92, -0.85, 0.92, 0.885, MY, 0.008)
frame(p .. "rdr_fr", live, -RX, RY0, RX, RY1, MW, 0.006)
for k = 1, 7 do
	local y = RY0 + (RY1 - RY0) * k / 8
	lines(p .. "rdr_rm" .. k, live, { { -RX, y }, { RX, y } }, (k % 2 == 0) and "SU57_GREY" or "SU57_MFI_DIM", 0.004)
end
for k = -3, 3 do lines(p .. "rdr_vg" .. k, live, { { RX * k / 4, RY0 }, { RX * k / 4, RY1 } }, (k % 2 == 0) and "SU57_GREY" or "SU57_MFI_DIM", 0.004) end
text(p .. "rdr_rng", live, RX, RY1 + 0.055, "%3.0f", "RDR_RANGE_KM", "RightCenter", S * 0.9, F)
-- azimuth scale: nose array grid (30 deg) or wide grid (60 deg)
local nose = group(p .. "rdr_gn", "RDR_WIDE", -0.5, 0.5, live)
local wideg = group(p .. "rdr_gw", "RDR_WIDE", 0.5, 1.5, live)
for k = -2, 2 do
	local x = RX * k / 2
	tlabel(p .. "rdr_ln" .. k, nose, x, RY0 - 0.075, tostring(30 * math.abs(k)), nil, "CenterCenter", S * 0.75, F)
	tlabel(p .. "rdr_lw" .. k, wideg, x, RY0 - 0.075, tostring(60 * math.abs(k)), nil, "CenterCenter", S * 0.75, F)
end
-- cheek-array sectors are dashed on the wide grid (beyond +-60 deg)
for _, sx in ipairs({ -1, 1 }) do
	for k = 0, 6 do
		local y = RY0 + (RY1 - RY0) * k / 7
		lines(p .. "rdr_ck" .. sx .. k, wideg, { { sx * RX / 2, y }, { sx * RX / 2, y + 0.06 } }, MY, 0.006)
	end
end
-- mode line (above the scope)
rmode("rm_rws", "SRCH", "ОБЗОР", "RDR_MODE", 0.5, 1.5, -0.88, 0.82)
rmode("rm_tws", "TWS",  "СНП", "RDR_MODE", 1.5, 2.5, -0.88, 0.82)
rmode("rm_gnd", "GND",  "ЗЕМЛЯ", "RDR_MODE", 2.5, 3.5, -0.88, 0.82)
rmode("rm_nose", "NOSE",       "НОС",     "RDR_WIDE", -0.5, 0.5, -0.40, 0.82, nil, F, 0.8)
rmode("rm_wide", "NOSE+CHEEK", "НОС+БОК", "RDR_WIDE", 0.5, 1.5, -0.40, 0.82, nil, F, 0.8)
rmode("rm_l", "L-BAND IFF", "L ГОСОПОЗН", "RDR_IFF_ACTIVE", 0.5, 1.5, 0.88, 0.82, "RightCenter", F, 0.8)
tlabel(p .. "rm_cl", live, -1.37, 0.85, "TRACKS", "ЦЕЛИ", "LeftCenter", S * 0.78, F)
text(p .. "rm_cnt", live, -1.0, 0.76, "%2.0f", "RDR_COUNT", "RightCenter", S * 0.95, FW)
-- locked-target data block: range, altitude, speed, closure, aspect; launch zone
local ld = group(p .. "rdr_ld", "RDR_LOCK", 0.5, 1.5, live)
frame(p .. "ld_lkb", ld, 0.97, 0.795, 1.37, 0.885, "SU57_RED", 0.006)
tlabel(p .. "ld_lk", ld, 1.17, 0.843, "LOCK", "ЗАХВАТ", "CenterCenter", S * 0.85, FR)
for i, r in ipairs({ { "RANGE KM", "Д КМ", "%5.1f", "RDR_L_RANGE" }, { "ALT M", "Н М", "%5.0f", "RDR_L_ALT" }, { "SPEED", "V КМ/Ч", "%4.0f", "RDR_L_SPD" },
                     { "CLOSURE", "V СБЛ", "%+5.0f", "RDR_L_VC" }, { "ASPECT", "РАКУРС", "%3.0f", "RDR_L_ASPECT" } }) do
	tlabel(p .. "ld_l" .. i, ld, 0.97, 0.72 - (i - 1) * 0.21, r[1], r[2], "LeftCenter", S * 0.78, F)
	text(p .. "ld_v" .. i, ld, 1.37, 0.63 - (i - 1) * 0.21, r[3], r[4], "RightCenter", S * 0.95, FW)
end
local shoot = group(p .. "ld_sg", "RDR_SHOOT", 0.5, 1.5, ld)
frame(p .. "ld_sf", shoot, 1.05, -0.58, 1.29, -0.44, "SU57_RED", 0.006)
tlabel(p .. "ld_pr", shoot, 1.17, -0.51, "SHOOT", "ПР", "CenterCenter", S * 1.3, FR)
-- contacts (positions in page units straight from radar.lua)
local holder = offset_group(p .. "rdr_h", live, 0, 0)
for i = 1, 20 do
	local c = "RDR_C" .. i .. "_"
	local g = moving_group(p .. "rdr_c" .. i, holder, c .. "VIS", c .. "X", c .. "Y")
	iff_symbol(p .. "rdr_s" .. i, g, c .. "IFF")
	param(circle(p .. "rdr_lk" .. i, g, 0, 0, 0.068, MW, 0.008, 24), c .. "LOCK", 0.5, 1.5)
	-- TWS extras
	local tw = group(p .. "rdr_tw" .. i, "RDR_MODE", 1.5, 2.5, g)
	local vv = lines(p .. "rdr_vv" .. i, tw, { { 0, 0.045 }, { 0, 0.14 } }, MW, 0.006)
	vv.element_params = { c .. "VV", c .. "HDG" }
	vv.controllers = { { "parameter_in_range", 0, 0.5, 1.5 }, { "rotate_using_parameter", 1, 1 } }   -- clockwise = positive
	text(p .. "rdr_al" .. i, tw, 0.080, -0.070, "%3.1f", c .. "ALT", "LeftCenter", S * 0.78, FW)
	text(p .. "rdr_nm" .. i, tw, -0.080, 0.075, "%2.0f", c .. "NUM", "RightCenter", S * 0.78, F)
end
-- cursor: two short vertical bars, range at the cursor
local cur = moving_group(p .. "rdr_cur", holder, "HUD_ONE", "RDR_CUR_X", "RDR_CUR_Y")
lines(p .. "rdr_cur_l", cur, { { -0.040, -0.055 }, { -0.040, 0.055 } }, MC, 0.012)
lines(p .. "rdr_cur_r", cur, { { 0.040, -0.055 }, { 0.040, 0.055 } }, MC, 0.012)
text(p .. "rdr_cur_d", live, -RX, RY1 + 0.055, "%3.0f", "RDR_CUR_RANGE_KM", "LeftCenter", S * 0.8, FC)
