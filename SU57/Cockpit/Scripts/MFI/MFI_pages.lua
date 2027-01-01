-- Su-57 MFI pages (shared by left and right display; SIDE is "L" or "R").
-- Page 0: engines / fuel   Page 1: flight / FCS   Page 2: stores   Page 3: EW (RWR + countermeasures)
-- Page 4: navigation   Page 5: cautions   Page 6: tactical situation   Page 7: radar
-- The real jet has one panoramic screen; our two indicators are its left and right half and meet in the middle without a
-- frame. Arrangement after a night photo of the real display: range rings on the left, attitude ball with small dials and
-- an engine / aircraft block on the right, page keys along the edge.
-- One rule for colour on every page: grey-green = names, white = values, green = in order / on, cyan = navigation and
-- the pilot's own selections, amber = caution, red = warning or hostile. Lines are thin; panels carry the grouping.
-- States are words, never bare numbers. Display font: MFI/font.lua (capitals, Cyrillic, + - . / : % ( ) and a few more).
UNIT = 0.105                                        -- page unit in metres (screen half 0.300 x 0.225 m, layout.MFD_SCREEN)
-- elements_defs.lua: h_clip_relations / DEFAULT_LEVEL for the attitude-ball stencil mask (as the HUD uses them)
dofile(LockOn_Options.common_script_path .. "elements_defs.lua")
dofile(LockOn_Options.script_path .. "display_elements.lua")
dofile(LockOn_Options.script_path .. "MFI/sprites.lua")

local FG = "SU57_GREEN_FONT"
local F, FA, FR, FW, FC, FY, FK = "SU57_MFI_FONT", "SU57_AMBER_FONT", "SU57_RED_FONT", "SU57_WHITE_FONT", "SU57_CYAN_FONT", "SU57_YELLOW_FONT", "SU57_BLACK_FONT"
local M, MW, MY, MC, MD = "SU57_MFI", "SU57_WHITE", "SU57_YELLOW", "SU57_CYAN", "SU57_MFI_DIM"
local S = 0.07
local XE, YE = 1.40, 1.045                          -- usable half width / height
local PAGE = "MFI_" .. SIDE .. "_PAGE"
local p = SIDE .. "_"                               -- element-name prefix (names must be unique)
local BALL = { "SU57_BALL", 0, 0, 1, 1 }

local function param(e, prm, lo, hi) e.element_params = { prm }; e.controllers = { { "parameter_in_range", 0, lo, hi } }; return e end
local function turn(e, prm, gain) e.element_params = { prm }; e.controllers = { { "rotate_using_parameter", 0, -gain } }; return e end   -- positive gain = clockwise (DCS itself turns counter-clockwise)

local root = group(p .. "root", PAGE, -0.1, 7.1)    -- blank when the page param is -1 (no power)
fill_rect(p .. "ground", root, -1.4286, -1.0714, 1.4286, 1.0714, "SU57_BG")      -- true black: it must not glow at night

------------------------------------------------------------------ frame: page keys and flight-data strip
-- Labels over the bezel keys of layout.MFD_PAGE_KEYS (12 keys per half, pitch 0.238); the key between them steps the page.
local COL = (SIDE == "L") and { 1, 2, 3, 4, 6, 7, 8, 9 } or { 2, 3, 4, 5, 7, 8, 9, 10 }
local STEP = (SIDE == "L") and 5 or 6
local function key_x(c) return -1.4286 + 0.2381 * (c + 0.5) end
for i, kd in ipairs({ { 7, "RDR" }, { 6, "TAC" }, { 0, "ENG" }, { 1, "FLT" }, { 2, "STRS" }, { 3, "EW" }, { 4, "NAV" }, { 5, "CAUT" } }) do
	local pg, x, y = kd[1], key_x(COL[i]), -1.000
	panel(p .. "skf" .. pg, root, x - 0.110, y - 0.046, x + 0.110, y + 0.046, "key")
	label(p .. "sk" .. pg, root, x, y, kd[2], "CenterCenter", S * 0.84, F)
	local sel = group(p .. "sks" .. pg, PAGE, pg - 0.1, pg + 0.1, root)          -- lit key over the plain one
	panel(p .. "skb" .. pg, sel, x - 0.110, y - 0.046, x + 0.110, y + 0.046, "keyon")
	label(p .. "skl" .. pg, sel, x, y, kd[2], "CenterCenter", S * 0.84, FW)
end
fill_poly(p .. "sk_step", root, { { key_x(STEP) - 0.020, -0.972 }, { key_x(STEP) + 0.026, -1.000 }, { key_x(STEP) - 0.020, -1.028 } }, M)     -- step key
-- values along the top edge: flight data on the left half, fuel, radio and clock on the right half
local TOP = (SIDE == "L") and { { "V", "V", "%1.0f", "DISP_IAS", 0.09 }, { "H", "Н", "%1.0f", "DISP_ALT", 0.09 }, { "M", "М", "%4.2f", "FM_MACH", 0.09 }, { "HDG", "КУРС", "%03.0f", "FM_HEADING", 0.21 } }
	or { { "FUEL", "ТОПЛ", "%1.0f", "FM_FUEL", 0.23 }, { "CH", "КАН", "%1.0f", "RADIO_CHAN", 0.17 } }
for i, h in ipairs(TOP) do
	local x = -1.36 + (i - 1) * 0.47
	tlabel(p .. "hd_l" .. i, root, x, 0.995, h[1], h[2], "LeftCenter", S * 0.80, F)
	text(p .. "hd_v" .. i, root, x + h[5], 0.995, h[3], h[4], "LeftCenter", S * 1.0, FW)
end
if SIDE == "R" then
	text(p .. "hd_ch", root, -0.215, 0.995, "%02.0f:", "CLOCK_H", "RightCenter", S * 1.0, FW)
	text(p .. "hd_cm", root, -0.110, 0.995, "%02.0f", "CLOCK_M", "RightCenter", S * 1.0, FW)
	tlabel(p .. "hd_au", root, 0.10, 0.995, "AUTO PAGE", "АВТ СТР", "LeftCenter", S * 0.70, F, "MFI_AUTO", 0.5, 1.5)
end
lines(p .. "hd_ln", root, { { -1.40, 0.937 }, { 1.40, 0.937 } }, MD, 0.004)

local CAUT_NAMES = { "FIRE L", "FIRE R", "ENGINE L FAIL", "ENGINE R FAIL", "FCS FAIL / DIRECT", "HYDRAULICS 1",
                     "GENERATOR L", "GENERATOR R", "GEAR JAMMED", "AIR DATA", "LOW FUEL", "BINGO FUEL", "AUTOPILOT OFF",
                     "HYDRAULICS 2", "OXYGEN" }
-- advice of the pilot assistant, in the order of the codes in Systems/assistant.lua
local ADVICE = { { "BREAK LEFT", "МАНЕВР ВЛЕВО" }, { "BREAK RIGHT", "МАНЕВР ВПРАВО" }, { "HOLD COURSE", "ДЕРЖИ КУРС" }, { "DISPENSERS ON", "ВКЛЮЧИ АСО" },
                 { "JAMMER ON", "ВКЛЮЧИ РЭП" }, { "GEAR DOWN", "ВЫПУСТИ ШАССИ" }, { "GEAR UP", "УБЕРИ ШАССИ" }, { "DRAG CHUTE", "ПАРАШЮТ" },
                 { "RETURN TO BASE", "ВОЗВРАТ НА БАЗУ" }, { "WEAPONS EMPTY", "НЕТ ОРУЖИЯ" }, { "MASTER ARM ON", "ВКЛЮЧИ ОРУЖИЕ" },
                 { "LAUNCH", "ПУСК" }, { "CLOSE IN", "СБЛИЖАЙСЯ" } }
-- a caption in the head of a panel
local function box(name, parent, x0, y0, x1, y1, en, ru)
	panel(p .. name .. "_g", parent, x0, y0, x1, y1, en and "panelh" or "panel")
	if en then tlabel(p .. name .. "_t", parent, x0 + 0.04, y1 - 0.048, en, ru, "LeftCenter", S * 0.78, F) end
end
-- name on the left, value on the right of a table row
local function row(name, parent, x0, x1, y, en, ru, fmt, prm, fnt, size)
	tlabel(p .. name .. "_l", parent, x0, y, en, ru, "LeftCenter", S * 0.78, F)
	text(p .. name .. "_v", parent, x1, y, fmt, prm, "RightCenter", size or S * 0.95, fnt or FW)
end
-- a state as a word: list of { from, to, English, Russian, font }
local function words(name, parent, x, y, prm, list, align, size)
	for i, w in ipairs(list) do tlabel(p .. name .. i, parent, x, y, w[3], w[4], align or "RightCenter", S * (size or 0.84), w[5] or FW, prm, w[1], w[2]) end
end
local function state_row(name, parent, x0, x1, y, en, ru, prm, list)
	tlabel(p .. name .. "_l", parent, x0, y, en, ru, "LeftCenter", S * 0.78, F)
	words(name .. "_w", parent, x1, y, prm, list)
end
-- bar of n segments, filled from the left (up = true: from the bottom) as the parameter rises to vmax
local function bar(name, parent, x0, y0, x1, y1, n, prm, vmax, mat, up, from)
	local d = (up and (y1 - y0) or (x1 - x0)) / n
	frame(p .. name .. "_o", parent, x0 - 0.006, y0 - 0.006, x1 + 0.006, y1 + 0.006, MD, 0.003)
	for k = 1, n do
		local a, b = (k - 1) * d + 0.12 * d, k * d - 0.12 * d
		local r = up and fill_rect(p .. name .. k, parent, x0, y0 + a, x1, y0 + b, mat) or fill_rect(p .. name .. k, parent, x0 + a, y0, x0 + b, y1, mat)
		param(r, prm, (from or 0) + ((k - 0.5) / n) * (vmax - (from or 0)), 1e9)
	end
end
-- dial: painted face (make_display_art.py) and a needle; the face runs from vmin at `start` over `sweep` degrees. The needle
-- reads NDL_* where the flight model writes it: every frame, and held at the ends of the scale.
local NEEDLE = { FM_RPM_L = "NDL_RPM_L", FM_RPM_R = "NDL_RPM_R", FM_EGT_L = "NDL_EGT_L", FM_EGT_R = "NDL_EGT_R" }
local function dial(name, parent, face, cx, cy, r, prm, vmin, vmax, sweep, fmt, start, by)
	start = start or -sweep / 2
	local g = offset_group(p .. name, parent, cx, cy)
	sprite(p .. name .. "_c", g, 0, 0, 2.08 * r, 2.08 * r, SPRITES[face])
	local a0 = math.rad(start + sweep * (0 - vmin) / (vmax - vmin))
	local c, s = math.cos(a0), math.sin(a0)
	local v = {}
	for i, q in ipairs({ { -0.022, -0.14 }, { -0.022, 0.55 }, { 0, 0.86 }, { 0.022, 0.55 }, { 0.022, -0.14 } }) do v[i] = { r * (q[1] * c + q[2] * s), r * (q[2] * c - q[1] * s) } end
	turn(fill_poly(p .. name .. "_n", g, v, MW), NEEDLE[prm] or prm, math.rad(sweep) / (vmax - vmin))
	disc(p .. name .. "_hub", g, 0, 0, 0.075 * r, MW)
	if fmt then text(p .. name .. "_v", g, 0, (by or -0.62) * r, fmt, prm, "CenterCenter", 0.29 * r, FW) end
	return g
end
-- thrust-vectoring nozzle seen from behind: the bright ring moves with the nozzle (outer circle = full travel)
local function nozzle(name, parent, x, y, r, sd)
	local g = offset_group(p .. name, parent, x, y)
	circle(p .. name .. "_o", g, 0, 0, r, MD, 0.005, 40)
	lines(p .. name .. "_h", g, { { -r, 0 }, { r, 0 } }, MD, 0.004)
	lines(p .. name .. "_v", g, { { 0, -r }, { 0, r } }, MD, 0.004)
	local mg = moving_group(p .. name .. "_m", g, "HUD_ONE", "MFI_TVC_" .. sd .. "X", "MFI_TVC_" .. sd .. "Y", r * 0.62)
	circle(p .. name .. "_r", mg, 0, 0, r * 0.38, M, 0.010, 28)
	circle(p .. name .. "_i", mg, 0, 0, r * 0.20, M, 0.005, 20)
	param(disc(p .. name .. "_ab", mg, 0, 0, r * 0.18, "SU57_AMBER"), "FM_AB_" .. sd, 0.02, 2)      -- afterburner lit
end
local ENGST = { { -0.5, 0.5, "OFF", "ВЫКЛ", F }, { 0.5, 1.5, "START", "ЗАПУСК", FA }, { 1.5, 2.5, "IGNITION", "РОЗЖИГ", FA },
                { 2.5, 3.5, "RUN", "РАБОТА", FG }, { 3.5, 4.5, "FLAMEOUT", "ОСТАНОВ", FR } }
local OKST = { { -0.5, 0.5, "FAIL", "ОТКАЗ", FR }, { 0.5, 1.5, "OK", "НОРМА", FG } }
local DOORS = { { -0.5, 0.02, "CLOSED", "ЗАКРЫТ", F }, { 0.02, 0.98, "MOVING", "ДВИЖ", FA }, { 0.98, 1.5, "OPEN", "ОТКРЫТ", FG } }

------------------------------------------------------------------ page 0: engines / fuel
local eng = group(p .. "pg_eng", PAGE, -0.1, 0.1, root)
for i, sd in ipairs({ "L", "R" }) do
	local x = -1.055 + (i - 1) * 0.70
	box("eng_b" .. sd, eng, x - 0.335, -0.40, x + 0.335, 0.90, "ENGINE " .. sd, (i == 1) and "ДВИГ ЛЕВ" or "ДВИГ ПРАВ")
	words("est" .. sd, eng, x + 0.300, 0.852, "FM_ENG_STATE_" .. sd, ENGST, nil, 0.78)
	dial("en2" .. sd, eng, "d_n2", x - 0.075, 0.555, 0.225, "FM_RPM_" .. sd, 0, 110, 270, "%1.0f")
	dial("egt" .. sd, eng, "d_egt", x - 0.075, 0.085, 0.225, "FM_EGT_" .. sd, 0, 1200, 270, "%1.0f")
	tlabel(p .. "en2l" .. sd, eng, x + 0.310, 0.725, "N2 %", "ОБ %", "RightCenter", S * 0.74, F)
	tlabel(p .. "egtl" .. sd, eng, x + 0.310, 0.265, "EGT", "Т ГАЗ", "RightCenter", S * 0.74, F)
	bar("eab" .. sd, eng, x + 0.225, -0.10, x + 0.300, 0.18, 10, "FM_AB_" .. sd, 1, "SU57_AMBER", true)      -- afterburner
	frame(p .. "eabf" .. sd, eng, x + 0.218, -0.107, x + 0.307, 0.187, MD, 0.004)
	tlabel(p .. "eabl" .. sd, eng, x + 0.310, -0.155, "AB", "ФОРС", "RightCenter", S * 0.74, F)
	row("eff" .. sd, eng, x - 0.295, x + 0.295, -0.245, "FUEL KG/H", "РАСХ КГ/Ч", "%5.0f", "FM_FF_" .. sd)
	row("enz" .. sd, eng, x - 0.295, x + 0.295, -0.335, "NOZZLE %", "СОПЛО %", "%3.0f", "MFI_NZA_" .. sd)
	local fg = group(p .. "eng_firg" .. sd, "FM_FIRE_" .. sd, 0.5, 1.5, eng)
	panel(p .. "eng_firb" .. sd, fg, x - 0.335, 0.805, x + 0.335, 0.90, "alert")
	label(p .. "eng_fire" .. sd, fg, x, 0.852, "FIRE", "CenterCenter", S * 0.95, FW)
end
-- thrust vectoring
box("tv", eng, -1.39, -0.92, -0.72, -0.44, "THRUST VECTORING", "УПР ВЕКТОРОМ ТЯГИ")
nozzle("tv_l", eng, -1.21, -0.72, 0.135, "L")
nozzle("tv_r", eng, -0.90, -0.72, 0.135, "R")
tlabel(p .. "tv_off", eng, -1.055, -0.895, "OFF", "ВЫКЛ", "CenterCenter", S * 0.8, FA, "FCS_TVC_OFF", 0.5, 1.5)
box("sys", eng, -0.69, -0.92, -0.02, -0.44, "SYSTEMS", "СИСТЕМЫ")
state_row("hy1", eng, -0.65, -0.06, -0.590, "HYDRAULICS 1", "ГИДРО 1", "FM_HYD1", OKST)
state_row("hy2", eng, -0.65, -0.06, -0.675, "HYDRAULICS 2", "ГИДРО 2", "FM_HYD2", OKST)
row("apu", eng, -0.65, -0.06, -0.760, "APU %", "ВСУ %", "%3.0f", "APU_PCT")
row("oxy", eng, -0.65, -0.06, -0.845, "OXYGEN MIN", "КИСЛОРОД МИН", "%2.0f", "MFI_OXY")
-- fuel: tank contents as bars on the plan view
box("fuel", eng, 0.02, -0.92, 1.39, 0.90, "FUEL KG", "ТОПЛИВО КГ")
sprite(p .. "fuel_pl", eng, 0.705, -0.05, 1.215, 1.62, SPRITES.plan)
for i, t in ipairs({ { "FWD", "FM_FUEL_FWD", 0.705, 0.17, 2900 }, { "CTR", "FM_FUEL_CENTER", 0.705, -0.11, 3600 }, { "AFT", "FM_FUEL_AFT", 0.705, -0.39, 1600 },
                     { "WL", "FM_FUEL_WING_L", 0.325, -0.30, 1100 }, { "WR", "FM_FUEL_WING_R", 1.085, -0.30, 1100 } }) do
	panel(p .. "tk_b" .. i, eng, t[3] - 0.155, t[4] - 0.125, t[3] + 0.155, t[4] + 0.125, "field")
	label(p .. "tk_l" .. i, eng, t[3], t[4] + 0.078, t[1], "CenterCenter", S * 0.70, F)
	text(p .. "tk_v" .. i, eng, t[3], t[4] + 0.002, "%1.0f", t[2], "CenterCenter", S * 1.0, FW)
	bar("tk_q" .. i, eng, t[3] - 0.125, t[4] - 0.095, t[3] + 0.125, t[4] - 0.060, 10, t[2], t[5], M)
end
tlabel(p .. "fuel_tl", eng, 0.07, 0.735, "TOTAL", "ВСЕГО", "LeftCenter", S * 0.78, F)
text(p .. "fuel_tot", eng, 0.42, 0.655, "%5.0f", "FM_FUEL", "RightCenter", S * 1.55, FW)
tlabel(p .. "fuel_bl", eng, 1.34, 0.735, "BINGO", "ВОЗВРАТ", "RightCenter", S * 0.78, F)
text(p .. "fuel_bv", eng, 1.34, 0.655, "%4.0f", "BINGO_KG", "RightCenter", S * 1.2, FC)
local xt = group(p .. "fuel_xg", "FM_FUEL_EXT", 0.5, 20000, eng)
tlabel(p .. "fuel_xl", xt, 0.07, -0.780, "DROP TANKS", "ПТБ", "LeftCenter", S * 0.78, F)
text(p .. "fuel_xv", xt, 0.42, -0.860, "%5.0f", "FM_FUEL_EXT", "RightCenter", S * 1.1, FW)
label(p .. "lowfuel", eng, 0.07, 0.545, "LOW FUEL", "LeftCenter", S * 0.85, FA, "LAMP_LOW_FUEL", 0.5, 1.5)
tlabel(p .. "eng51", eng, 0.07, 0.460, "AL-51F1", "АЛ-51Ф1", "LeftCenter", S * 0.78, F, "ENG_AL51", 0.5, 1.5)
label(p .. "xfeed", eng, 1.34, 0.545, "CROSSFEED", "RightCenter", S * 0.78, FC, "ENG_XFEED", 0.5, 1.5)
label(p .. "dump", eng, 1.34, 0.460, "DUMP", "RightCenter", S * 0.78, FA, "FM_DUMPING", 0.5, 1.5)
label(p .. "probe", eng, 1.34, 0.375, "PROBE", "RightCenter", S * 0.78, FC, "FM_PROBE", 0.05, 1.5)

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
ball.controllers = { { "rotate_using_parameter", 0, math.rad(1) }, { "move_up_down_using_parameter", 1, -PG * UNIT } }
ball.h_clip_relation = h_clip_relations.COMPARE; ball.level = CLIP
sprite(p .. "adi_shade", adi, 0, 0, 2 * ADI_R, 2 * ADI_R, SPRITES.shade)
circle(p .. "adi_rim", adi, 0, 0, ADI_R, MD, 0.008, 60)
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
	panel(p .. name .. "_b", flt, x - w / 2, y - 0.060, x + w / 2, y + 0.060, "field")
	text(p .. name .. "_v", flt, x, y, fmt, prm, "CenterCenter", S * 1.1, FW)
	if en then tlabel(p .. name .. "_l", flt, x, y + 0.098, en, ru, "CenterCenter", S * 0.72, F) end
end
window("w_v", -1.235, 0.62, 0.29, nil, nil, "%1.0f", "DISP_IAS")
window("w_h", -0.045, 0.62, 0.32, nil, nil, "%1.0f", "DISP_ALT")
for _, un in ipairs({ { "m", -0.5, 0.5, "KM/H", "КМ/Ч", "ALT M", "Н М" }, { "i", 0.5, 1.5, "KT", "УЗ", "ALT FT", "Н ФТ" } }) do
	tlabel(p .. "w_vu" .. un[1], flt, -1.235, 0.718, un[4], un[5], "CenterCenter", S * 0.72, F, "UNITS_IMP", un[2], un[3])
	tlabel(p .. "w_hu" .. un[1], flt, -0.045, 0.718, un[6], un[7], "CenterCenter", S * 0.72, F, "UNITS_IMP", un[2], un[3])
end
window("w_m", -1.235, 0.39, 0.29, "MACH", "МАХ", "%4.2f", "FM_MACH")
window("w_vy", -0.045, 0.39, 0.32, "VVI", "VY", "%+1.0f", "DISP_VVI")
window("w_a", -1.235, 0.16, 0.29, "AOA", "АЛЬФА", "%3.1f", "FM_AOA")
window("w_g", -0.045, 0.16, 0.32, "LOAD G", "NY", "%3.1f", "FM_NZ")
window("w_hdg", -0.64, -0.125, 0.22, nil, nil, "%03.0f", "FM_HEADING")
-- round instruments below the ball
for _, un in ipairs({ { "", -0.5, 0.5, "d_ias", "NDL_IAS", 1600 }, { "_kt", 0.5, 1.5, "d_kt", "NDL_IAS_KT", 900 } }) do      -- km/h or knots, each with its own scale
	dial("d_ias" .. un[1], group(p .. "d_iasg" .. un[1], "UNITS_IMP", un[2], un[3], flt), un[4], -1.15, -0.25, 0.235, un[5], 0, un[6], 270)
end
dial("d_alt", flt, "d_alt", -0.13, -0.25, 0.235, "DISP_ALT", 0, 1000, 360, nil, 0)          -- one turn per 1000
-- Compass rose turning with the heading; its letters follow the cockpit language.
local function rose(name, parent, size)
	for i, v in ipairs({ { "rose", -0.5, 0.5 }, { "rose_en", 0.5, 1.5 } }) do
		local g = group(name .. "_l" .. i, "COCKPIT_LANG_EN", v[2], v[3], parent)
		turn(sprite(name .. i, g, 0, 0, size, size, SPRITES[v[1]]), "FM_HEADING", -math.rad(1))
	end
end
local cr = offset_group(p .. "crose", flt, -0.64, -0.52)
rose(p .. "crose_c", cr, 0.56)
fill_poly(p .. "crose_i", cr, { { -0.022, 0.312 }, { 0.022, 0.312 }, { 0, 0.272 } }, MY)
turn(lines(p .. "crose_n", cr, { { 0, -0.17 }, { 0, 0.17 }, { -0.03, 0.12 }, { 0, 0.17 }, { 0.03, 0.12 } }, MC, 0.008), "NAV_REL", math.rad(1))
-- FCS and configuration state
box("cfg", flt, -1.39, -0.92, -0.98, -0.52)
tlabel(p .. "fcs_l", flt, -1.35, -0.585, "FCS", "СДУ", "LeftCenter", S * 0.78, F)
words("fcs_m", flt, -1.02, -0.585, "FCS_MODE", { { -0.1, 0.1, "NORMAL", "НОРМ", FG }, { 0.9, 1.1, "OVERRIDE", "ОТКЛ ОГР", FA }, { 1.9, 2.1, "DIRECT", "ПРЯМ", FR } }, nil, 0.72)
label(p .. "fcs_lim", flt, -1.35, -0.675, "LIMITER", "LeftCenter", S * 0.78, FA, "FM_LIMITER", 0.5, 1.5)
label(p .. "fcs_stall", flt, -1.35, -0.765, "STALL", "LeftCenter", S * 0.78, FR, "FM_STALL_WARN", 0.5, 1.5)
label(p .. "hyd", flt, -1.35, -0.855, "HYD FAIL", "LeftCenter", S * 0.78, FR, "WARN_HYD", 0.5, 1.5)
box("cf2", flt, -0.30, -0.92, 0.12, -0.52)
state_row("gear", flt, -0.26, 0.08, -0.585, "GEAR", "ШАССИ", "GEAR_STATE", { { -0.5, 0.5, "UP", "УБР", F }, { 0.5, 1.5, "MOVE", "ДВИЖ", FA }, { 1.5, 2.5, "DOWN", "ВЫП", FG } })
state_row("flap", flt, -0.26, 0.08, -0.675, "FLAP", "ЗАКР", "FM_FLAP", { { -0.1, 0.05, "UP", "УБР", F }, { 0.05, 0.95, "MOVE", "ДВИЖ", FA }, { 0.95, 1.5, "DOWN", "ВЫП", FG } })
row("trp", flt, -0.26, 0.08, -0.765, "PITCH", "ТАНГ", "%+3.1f", "FM_TRIM_P", nil, S * 0.8)
row("trr", flt, -0.26, 0.08, -0.855, "ROLL", "КРЕН", "%+3.1f", "FM_TRIM_R", nil, S * 0.8)
-- right block: engines above, thrust vectoring and aircraft below
box("blk", flt, 0.17, -0.02, 1.39, 0.90, "ENGINES", "ДВИГАТЕЛИ")
for i, sd in ipairs({ "L", "R" }) do
	local x = 0.475 + (i - 1) * 0.61
	dial("d_n2" .. sd, flt, "d_n2", x, 0.505, 0.265, "FM_RPM_" .. sd, 0, 110, 270, "%1.0f")
	tlabel(p .. "d_n2t" .. sd, flt, x, 0.505 - 0.225, "N2 %", "ОБ %", "CenterCenter", S * 0.62, F)
	row("d_t" .. sd, flt, x - 0.25, x + 0.25, 0.165, "EGT", "Т ГАЗ", "%4.0f", "FM_EGT_" .. sd)
	row("d_q" .. sd, flt, x - 0.25, x + 0.25, 0.070, "KG/H", "РАСХ", "%5.0f", "FM_FF_" .. sd)
end
box("blk2", flt, 0.17, -0.92, 1.39, -0.05, "AIRCRAFT", "САМОЛЕТ")
sprite(p .. "ac_front", flt, 0.78, -0.285, 1.10, 0.20625, SPRITES.front)
for i, q in ipairs({ { 0.78, -0.455 }, { 0.62, -0.455 }, { 0.94, -0.455 } }) do       -- one mark per wheel: green down, amber moving
	panel(p .. "gl_o" .. i, flt, q[1] - 0.065, q[2] - 0.030, q[1] + 0.065, q[2] + 0.030, "field")
	param(fill_rect(p .. "gl_d" .. i, flt, q[1] - 0.045, q[2] - 0.012, q[1] + 0.045, q[2] + 0.012, M), "GEAR_STATE", 1.5, 2.5)
	param(fill_rect(p .. "gl_t" .. i, flt, q[1] - 0.045, q[2] - 0.012, q[1] + 0.045, q[2] + 0.012, "SU57_AMBER"), "GEAR_STATE", 0.5, 1.5)
end
nozzle("fz_l", flt, 0.37, -0.715, 0.150, "L")
nozzle("fz_r", flt, 1.19, -0.715, 0.150, "R")
tlabel(p .. "fz_t", flt, 0.78, -0.590, "VECTORING", "УВТ", "CenterCenter", S * 0.78, F)
words("fz_s", flt, 0.78, -0.680, "FCS_TVC_OFF", { { -0.5, 0.5, "ON", "ВКЛ", FG }, { 0.5, 1.5, "OFF", "ВЫКЛ", FA } }, "CenterCenter", 1.0)
row("f_fuel", flt, 0.58, 0.98, -0.840, "FUEL", "ТОПЛ", "%5.0f", "FM_FUEL")

------------------------------------------------------------------ page 2: stores
local sto = group(p .. "pg_sto", PAGE, 1.9, 2.1, root)
sprite(p .. "sto_pl", sto, 0, 0.30, 0.90, 1.20, SPRITES.plan)
box("arm", sto, -1.39, 0.54, -0.62, 0.90, "MASTER ARM", "ГЛАВНЫЙ ВЫКЛ")
panel(p .. "arm_p", sto, -1.34, 0.580, -0.67, 0.765, "alert", "LAMP_MASTER_ARM", 0.5, 1.5)
panel(p .. "arm_q", sto, -1.34, 0.580, -0.67, 0.765, "field", "LAMP_MASTER_ARM", -0.1, 0.5)
words("arm_s", sto, -1.005, 0.672, "LAMP_MASTER_ARM", { { -0.1, 0.5, "SAFE", "БЛОК", FG }, { 0.5, 1.5, "ARMED", "ВКЛЮЧЕНО", FW } }, "CenterCenter", 1.35)
box("wmd", sto, -1.39, 0.14, -0.62, 0.50, "MODE", "РЕЖИМ")
words("md", sto, -1.005, 0.272, "WPN_MODE", { { -0.1, 0.1, "AIR-AIR", "ВОЗДУХ", FC }, { 0.9, 1.1, "AIR-GROUND", "ЗЕМЛЯ", FC }, { 1.9, 2.1, "GUN", "ПУШКА", FC } }, "CenterCenter", 1.35)
box("gun", sto, 0.62, 0.54, 1.39, 0.90, "GUN ROUNDS", "ПУШКА СНАРЯДЫ")
text(p .. "gun_v", sto, 1.005, 0.695, "%1.0f", "GUN_ROUNDS", "CenterCenter", S * 1.5, FW)
bar("gun_b", sto, 0.68, 0.580, 1.33, 0.615, 15, "GUN_ROUNDS", 150, M)
box("bay", sto, 0.62, 0.14, 1.39, 0.50, "WEAPON BAYS", "ОТСЕКИ")
words("bay_man", sto, 1.27, 0.445, "WPN_BAY_MAN", { { 0.5, 1.5, "MAN", "РУЧ", FW } }, "CenterCenter", 0.9)
state_row("bay_m", sto, 0.67, 1.34, 0.355, "FRONT", "ПЕРЕДНИЙ", "FM_BAY_MAIN", DOORS)
state_row("bay_r", sto, 0.67, 1.34, 0.275, "REAR", "ЗАДНИЙ", "FM_BAY_REAR", DOORS)
state_row("bay_s", sto, 0.67, 1.34, 0.195, "SIDE", "БОКОВЫЕ", "FM_BAY_SIDE", DOORS)
-- station boxes, left wing to right wing: wings outside, side bays, main bays in the middle
-- per-station inventory (roadmap W-4): WPN_ST<n>_TYPE 1 R-77, 2 R-73, 5 FAB-500, 6 FAB-250, 7 R-77M, 8 R-74M2,
-- 9 R-37M, 10 Kh-58UShK, 11 drop tank, 12 Kh-31, 13 Kh-35, 14 RBK-500, 4 other
local STORE = { [1] = { "R-77", "Р-77" }, [2] = { "R-73", "Р-73" }, [4] = { "*", "*" }, [5] = { "F500", "Ф500" }, [6] = { "F250", "Ф250" },
                [7] = { "R77M", "Р77М" }, [8] = { "R74M", "Р74М" }, [9] = { "R37M", "Р37М" }, [10] = { "KH58", "Х-58" }, [11] = { "TANK", "ПТБ" },
                [12] = { "KH31", "Х-31" }, [13] = { "KH35", "Х-35" }, [14] = { "RBK", "РБК" } }
for n = 1, 12 do
	local x = -1.265 + (n - 1) * 0.23
	local st = "WPN_ST" .. n .. "_"
	panel(p .. "st_f" .. n, sto, x - 0.108, -0.92, x + 0.108, -0.355, "panelh")
	local on = group(p .. "st_sg" .. n, "WPN_SELECTED", n - 0.1, n + 0.1, sto)
	panel(p .. "st_sp" .. n, on, x - 0.108, -0.450, x + 0.108, -0.355, "keyon")
	frame(p .. "st_s" .. n, on, x - 0.106, -0.918, x + 0.106, -0.357, MC, 0.008)
	label(p .. "st_n" .. n, sto, x, -0.403, tostring(n), "CenterCenter", S * 0.78, FW)
	local ld = group(p .. "st_ld" .. n, st .. "COUNT", 0.5, 99, sto)
	for code, short in pairs(STORE) do
		tlabel(p .. "st_t" .. n .. "_" .. code, ld, x, -0.80, short[1], short[2], "CenterCenter", S * 0.80, FW, st .. "TYPE", code - 0.1, code + 0.1)
	end
	-- missile symbol while the station is loaded
	local function body(tag, lo, hi, w, y0, y1, fins)
		local g = group(p .. "st_k" .. tag .. n, st .. "TYPE", lo, hi, ld)
		fill_poly(p .. "st_b" .. tag .. n, g, { { x - w, y0 }, { x - w, y1 }, { x, y1 + 2.6 * w }, { x + w, y1 }, { x + w, y0 } }, MW)
		for i, f in ipairs(fins) do for s = -1, 1, 2 do fill_poly(p .. "st_f" .. tag .. n .. i .. s, g, { { x + s * w, f[1] }, { x + s * (w + f[3]), f[2] }, { x + s * (w + f[3]), f[2] - f[4] }, { x + s * w, f[2] - f[4] } }, M) end end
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
	text(p .. "st_c" .. n, ld, x, -0.872, "%1.0f", st .. "COUNT", "CenterCenter", S * 0.76, F)
	tlabel(p .. "st_e" .. n, sto, x, -0.62, "EMPTY", "ПУСТО", "CenterCenter", S * 0.62, "SU57_DIM_FONT", st .. "COUNT", -0.5, 0.5)
end

------------------------------------------------------------------ page 3: EW (Systems/rwr.lua, weapon_system.lua)
-- Threat ring centred on the aircraft, nose up. Strong emitters are drawn near the centre. Symbol letters:
-- E early-warning radar, A aircraft, S surface (SAM / AAA), N ship. Amber diamond = lock, blinking red
-- double circle + "M" = missile launch. Every state has its own shape, so it reads without colour (AC-4).
local ew = group(p .. "pg_ew", PAGE, 2.9, 3.1, root)
local CY, ER = -0.02, 0.86                          -- ring centre and radius (page units)
sprite(p .. "ew_ring", ew, 0.0, CY, 2 * ER / 0.97, 2 * ER / 0.97, SPRITES.rings)
sprite(p .. "ew_own", ew, 0.0, CY, 0.18, 0.24, SPRITES.own)
local TYPES = { [0] = "E", [1] = "A", [2] = "S", [3] = "N" }
local DIAMOND = { { 0.0, 0.09 }, { 0.09, 0.0 }, { 0.0, -0.09 }, { -0.09, 0.0 }, { 0.0, 0.09 } }
for i = 1, 8 do
	local t = "RWR_T" .. i .. "_"
	-- rwr.lua positions are in ring units (1 = outer ring)
	local holder = offset_group(p .. "ew_h" .. i, ew, 0.0, CY)
	local g = moving_group(p .. "ew_g" .. i, holder, t .. "VIS", t .. "X", t .. "Y", ER)
	panel(p .. "ew_sb" .. i, g, -0.050, -0.055, 0.050, 0.055, "field")
	for code, letter in pairs(TYPES) do
		tlabel(p .. "ew_s" .. i .. "_" .. code, g, 0.0, 0.0, letter, nil, "CenterCenter", S * 1.2, FY, t .. "TYPE", code - 0.1, code + 0.1)
	end
	param(lines(p .. "ew_lk" .. i, g, DIAMOND, "SU57_AMBER", 0.008), t .. "SIG", 1.5, 2.5)
	for k, r in ipairs({ 0.085, 0.115 }) do param(circle(p .. "ew_ln" .. i .. "_" .. k, g, 0, 0, r, "SU57_RED", 0.009, 24), t .. "LAUNCH", 0.5, 1.5) end
	tlabel(p .. "ew_m" .. i, g, 0.0, -0.17, "M", nil, "CenterCenter", S, FR, t .. "LAUNCH", 0.5, 1.5)
end
-- left: receiver state and the list of emitters (type, bearing from the nose, what it does)
box("ew_w", ew, -1.39, 0.12, -0.90, 0.90, "RWR", "СПО")
words("rwr_s", ew, -0.94, 0.852, "RWR_OFF", { { -0.5, 0.5, "ON", "ВКЛ", FG }, { 0.5, 1.5, "OFF", "ВЫКЛ", FA } }, nil, 0.78)
for i = 1, 6 do
	local t, y = "RWR_T" .. i .. "_", 0.735 - (i - 1) * 0.108
	local g = group(p .. "ew_r" .. i, t .. "VIS", 0.5, 1.5, ew)
	words("ew_rt" .. i, g, -1.35, y, t .. "TYPE", { { -0.1, 0.1, "EWR", "ДРЛО", FW }, { 0.9, 1.1, "AIR", "САМ", FW }, { 1.9, 2.1, "SAM", "ЗРК", FW }, { 2.9, 3.1, "SHIP", "КОР", FW } }, "LeftCenter", 0.84)
	text(p .. "ew_rd" .. i, g, -1.07, y, "%03.0f", t .. "DEG", "RightCenter", S * 0.9, FW)
	words("ew_rs" .. i, g, -0.94, y, t .. "SIG", { { -0.5, 1.5, "SCH", "ОБЗ", F }, { 1.5, 2.5, "LCK", "ЗХВ", FA }, { 2.5, 9, "LCH", "ПСК", FR } }, nil, 0.84)
end
tlabel(p .. "ew_clr", ew, -1.145, 0.46, "NO EMITTERS", "НЕТ ОБЛУЧ", "CenterCenter", S * 0.78, "SU57_DIM_FONT", "RWR_COUNT", -0.5, 0.5)
-- right: countermeasures and defensive sensors
box("ew_c", ew, 0.90, 0.12, 1.39, 0.90, "CMDS", "АСО")
words("cm_m", ew, 1.35, 0.852, "CM_MODE", { { -0.1, 0.1, "OFF", "ВЫКЛ", FA }, { 0.9, 1.1, "MAN", "РУЧН", FW }, { 1.9, 2.1, "AUTO", "АВТ", FG } }, nil, 0.78)
row("cm_p", ew, 0.94, 1.35, 0.725, "PROGRAM", "ПРОГР", "%1.0f", "CM_PROG")
row("cm_c", ew, 0.94, 1.35, 0.590, "CHAFF", "ДО", "%3.0f", "CM_CHAFF", FW, S * 1.25)
bar("cm_cb", ew, 0.94, 0.490, 1.35, 0.520, 12, "CM_CHAFF_PCT", 100, M)
row("cm_f", ew, 0.94, 1.35, 0.370, "FLARES", "ЛТЦ", "%3.0f", "CM_FLARE", FW, S * 1.25)
bar("cm_fb", ew, 0.94, 0.270, 1.35, 0.300, 12, "CM_FLARE_PCT", 100, M)
-- State of a sensor of Systems/sensors.lua (SENS_*): off, on, not available (other DCS version / failed), receive only
local function sensor_state(name, parent, x, y, prm, align, size)
	for code, w in pairs({ [1] = { "OFF", "ВЫКЛ", F }, [2] = { "ON", "ВКЛ", FG }, [3] = { "N/A", "ОТКАЗ", FA }, [4] = { "RCV", "ПРМ", FW } }) do
		tlabel(p .. name .. code, parent, x, y, w[1], w[2], align or "CenterCenter", S * (size or 0.84), w[3], prm, code - 0.5, code + 0.5)
	end
end
-- missile approach warning: red arrowhead on the bearing, nearer the centre = less time to impact
box("ew_mw", ew, 0.90, -0.92, 1.39, -0.44, "DEFENCE", "ОБОРОНА")
tlabel(p .. "ew_ml", ew, 0.94, -0.600, "MSL WARN", "ОБН РАКЕТ", "LeftCenter", S * 0.74, F)
sensor_state("ew_mst", ew, 1.35, -0.600, "SENS_MWS", "RightCenter")
state_row("ew_ec", ew, 0.94, 1.35, -0.715, "JAMMER", "РЭП", "ECM_ON", { { -0.5, 0.5, "OFF", "ВЫКЛ", F }, { 0.5, 1.5, "ON", "ВКЛ", FA } })
tlabel(p .. "ew_eca", ew, 1.35, -0.830, "AUTO", "АВТ", "RightCenter", S * 0.78, FG, "ECM_AUTO", 0.5, 1.5)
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
rose(p .. "nrose_c", nr, 1.70)
fill_poly(p .. "nrose_i", nr, { { -0.035, 0.885 }, { 0.035, 0.885 }, { 0, 0.815 } }, MY)
sprite(p .. "nrose_ac", nr, 0, 0, 0.21, 0.28, SPRITES.own)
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
box("nv", nav, 0.46, 0.12, 1.39, 0.90, "STEERPOINT", "ППМ")
local navv = group(p .. "nav_v", "NAV_VALID", 0.5, 1.5, nav)
row("nv1", navv, 0.50, 1.02, 0.70, "NUMBER", "НОМЕР", "%2.0f", "NAV_WP", FC, S * 1.1)
text(p .. "nv1c", navv, 1.34, 0.70, "/%2.0f", "NAV_COUNT", "RightCenter", S * 0.9, F)
row("nv2", navv, 0.50, 1.34, 0.57, "BEARING", "ПЕЛЕНГ", "%03.0f", "NAV_BRG")
row("nv3", navv, 0.50, 1.34, 0.44, "RANGE", "ДАЛЬНОСТЬ", "%5.1f", "DISP_NAV_RANGE")
row("nv4", navv, 0.50, 1.34, 0.31, "TIME MIN", "ВРЕМЯ МИН", "%5.1f", "NAV_ETE_MIN")
row("nv5", navv, 0.50, 1.34, 0.19, "TURN", "ДОВОРОТ", "%+4.0f", "NAV_REL")
-- radio beacon: callsign, TACAN channel (0 = VOR or RSBN), true bearing, turn, range
box("bn", nav, 0.46, -0.46, 1.39, 0.08, "BEACON", "МАЯК")
label(p .. "bcn_no", nav, 0.92, -0.18, "NO SIGNAL", "CenterCenter", S * 0.9, FA, "BCN_VALID", -0.5, 0.5)
local bc = group(p .. "nav_bc", "BCN_VALID", 0.5, 1.5, nav)
text(p .. "bcn_nm", bc, 0.50, -0.12, "%s", "BCN_NAME", "LeftCenter", S * 1.1, FW)
tlabel(p .. "bcn_cl", bc, 1.10, -0.12, "CH", "КАН", "RightCenter", S * 0.84, F)
text(p .. "bcn_ch", bc, 1.34, -0.12, "%03.0f", "BCN_CH", "RightCenter", S * 0.9, FW)
row("bn2", bc, 0.50, 0.90, -0.25, "BRG", "ПЕЛ", "%03.0f", "BCN_BRG")
row("bn3", bc, 0.98, 1.34, -0.25, "REL", "КУР", "%+4.0f", "BCN_REL")
row("bn4", bc, 0.50, 1.34, -0.37, "RANGE", "ДАЛЬНОСТЬ", "%5.1f", "DISP_BCN_RANGE")
-- clock and stopwatch (LAlt+T: start, stop, reset)
box("ck", nav, 0.46, -0.92, 1.39, -0.50, "CLOCK", "ВРЕМЯ")
text(p .. "clk_h", nav, 0.97, -0.67, "%02.0f:", "CLOCK_H", "RightCenter", S * 1.2, FW)
text(p .. "clk_m", nav, 1.112, -0.67, "%02.0f:", "CLOCK_M", "RightCenter", S * 1.2, FW)
text(p .. "clk_s", nav, 1.20, -0.67, "%02.0f", "CLOCK_S", "RightCenter", S * 1.2, FW)
local sw = group(p .. "nav_sw", "SW_VIS", 0.5, 1.5, nav)
label(p .. "sw_l", sw, 0.50, -0.82, "STOPWATCH", "LeftCenter", S * 0.84, F)
text(p .. "sw_m", sw, 1.268, -0.82, "%02.0f:", "SW_M", "RightCenter", S, FW)
text(p .. "sw_s", sw, 1.34, -0.82, "%02.0f", "SW_S", "RightCenter", S, FW)
label(p .. "ins_r", nav, -1.38, 0.86, "INS READY", "LeftCenter", S * 0.84, FG, "INS_OK", 0.5, 1.5)
label(p .. "sat_1", nav, -1.38, 0.78, "SATELLITE", "LeftCenter", S * 0.84, FG, "NAV_SAT", 0.5, 1.5)
label(p .. "sat_0", nav, -1.38, 0.78, "NO SATELLITE", "LeftCenter", S * 0.84, FA, "NAV_SAT", -0.5, 0.5)

------------------------------------------------------------------ page 5: cautions (Systems/warning_system.lua)
-- One line per condition in warning_system ORDER: amber = caution, red = warning. Acknowledged ones stay listed.
local cau = group(p .. "pg_cau", PAGE, 4.9, 5.1, root)
-- a dark field per condition, lit only while it is active
for i, n in ipairs(CAUT_NAMES) do
	local c, r = (i - 1) % 2, math.floor((i - 1) / 2)
	local x0, y1 = -1.39 + c * 0.925, 0.90 - r * 0.2285
	local x1, y0 = x0 + 0.905, y1 - 0.2085
	panel(p .. "cau_p" .. i, cau, x0, y0, x1, y1, "key")
	panel(p .. "cau_ba" .. i, cau, x0, y0, x1, y1, "caution", "CAUT_" .. i, 0.5, 1.5)
	panel(p .. "cau_bw" .. i, cau, x0, y0, x1, y1, "alert", "CAUT_" .. i, 1.5, 2.5)
	for k, f in ipairs({ "SU57_DIM_FONT", FK, FW }) do label(p .. "cau_n" .. k .. "_" .. i, cau, (x0 + x1) / 2, (y0 + y1) / 2, n, "CenterCenter", S * 0.92, f, "CAUT_" .. i, k - 1.5, k - 0.5) end
end
label(p .. "cau_none", cau, -0.0125, -0.802, "NO CAUTIONS", "CenterCenter", S * 0.9, FG, "CAUT_COUNT", -0.5, 0.5)
box("ap", cau, 0.50, 0.55, 1.39, 0.90, "AUTOPILOT", "АВТОПИЛОТ")
words("cau_ap", cau, 0.945, 0.675, "AP_MODE", { { -0.5, 0.5, "OFF", "ВЫКЛ", F }, { 0.5, 1.5, "ATTITUDE", "СТАБ", FG }, { 1.5, 2.5, "ALTITUDE", "ВЫСОТА", FG },
	{ 2.5, 3.5, "LEVEL", "ГОРИЗОНТ", FG }, { 3.5, 4.5, "ROUTE", "МАРШРУТ", FG }, { 4.5, 5.5, "ILS", "ПОСАДКА", FG } }, "CenterCenter", 1.2)
box("bi", cau, 0.50, 0.17, 1.39, 0.52, "BINGO KG", "ОСТАТОК ВОЗВР КГ")
text(p .. "cau_bv", cau, 0.945, 0.295, "%1.0f", "BINGO_KG", "CenterCenter", S * 1.35, FC)
box("ec", cau, 0.50, -0.21, 1.39, 0.14, "JAMMER", "РЭП")
words("cau_ecm", cau, 0.945, -0.085, "ECM_ON", { { -0.5, 0.5, "OFF", "ВЫКЛ", F }, { 0.5, 1.5, "ON", "ВКЛ", FA } }, "CenterCenter", 1.2)
label(p .. "cau_ecma", cau, 1.35, 0.092, "AUTO", "RightCenter", S * 0.78, FG, "ECM_AUTO", 0.5, 1.5)
box("sd", cau, 0.50, -0.92, 1.39, -0.24, "AIRCRAFT", "САМОЛЕТ")
sprite(p .. "cau_side", cau, 0.945, -0.53, 0.84, 0.2625, SPRITES.side)
state_row("sd_b", cau, 0.55, 1.34, -0.745, "WEAPON BAYS", "ОТСЕКИ", "MFI_BAYS", DOORS)
state_row("sd_g", cau, 0.55, 1.34, -0.845, "GEAR", "ШАССИ", "GEAR_STATE", { { -0.5, 0.5, "UP", "УБР", F }, { 0.5, 1.5, "MOVE", "ДВИЖ", FA }, { 1.5, 2.5, "DOWN", "ВЫП", FG } })

------------------------------------------------------------------ page 6: tactical situation (Systems/map.lua)
-- The fused picture (the S-111 data-link page of the real jet): heading-up, own aircraft in the centre, outer ring
-- = MAP_RANGE_KM. Route (circles, steerpoint bigger), airfields (squares), radar tracks (IFF colours, from
-- Systems/radar.lua), RWR emitters on their bearing (red letters, from Systems/rwr.lua), north mark.
local map = group(p .. "pg_map", PAGE, 5.9, 6.1, root)
local MR, MK = 0.86, 0.86 / 0.72                    -- ring radius here; map.lua positions have the ring at 0.72
local X0, X1, Y0, Y1 = -1.36, 1.36, -0.925, 0.905
fill_rect(p .. "map_g", map, X0, Y0, X1, Y1, "SU57_PLOT")
local mc = offset_group(p .. "map_c", map, 0, -0.02)          -- after the ground: DCS draws a group where it was created
sprite(p .. "map_rings", mc, 0, 0.01, 2.72, 1.83, SPRITES.plot)        -- ring 5 of the plot = MR; the frame cuts the outer rings
local cov = group(p .. "map_cv", "RDR_POWER", 1.5, 2.5, group(p .. "map_cn", "RDR_WIDE", -0.5, 0.5, mc))       -- sector the nose array searches
sprite(p .. "map_sec", cov, 0, MR / 2, 1.75 * MR, MR, SPRITES.sector)
sprite(p .. "map_own", mc, 0, 0, 0.15, 0.20, SPRITES.own)
lines(p .. "map_trk", mc, { { 0, 0.12 }, { 0, 0.72 } }, MD, 0.005)      -- own course
local ns = group(p .. "map_sl", "NAV_VALID", 0.5, 1.5, mc)              -- double line towards the steerpoint
turn(lines(p .. "map_sl1", ns, { { -0.008, 0.12 }, { -0.008, MR } }, MC, 0.004), "NAV_REL", math.rad(1))
turn(lines(p .. "map_sl2", ns, { { 0.008, 0.12 }, { 0.008, MR } }, MC, 0.004), "NAV_REL", math.rad(1))
for i = 1, 16 do                                    -- IRST: bearing without range, a strobe from the centre
	local g = group(p .. "map_ir" .. i, "IRST_S" .. i .. "_VIS", 0.5, 1.5, mc)
	for k = 0, 3 do turn(lines(p .. "map_irl" .. i .. "_" .. k, g, { { 0, 0.20 + 0.17 * k }, { 0, 0.30 + 0.17 * k } }, "SU57_AMBER", 0.006), "IRST_S" .. i .. "_DEG", math.rad(1)) end
	-- identity from a radar or data-link track on the same bearing: green ring = friend, red = hostile
	for k, m in ipairs({ M, "SU57_RED" }) do
		local e = circle(p .. "map_iri" .. i .. "_" .. k, g, 0, MR - 0.06, 0.030, m, 0.010, 16)
		e.element_params = { "IRST_S" .. i .. "_IFF", "IRST_S" .. i .. "_DEG" }
		e.controllers = { { "parameter_in_range", 0, k - 0.5, k + 0.5 }, { "rotate_using_parameter", 1, -math.rad(1) } }
	end
end
for i = 1, 6 do                                     -- L-band: something is there, roughly
	local t = "RDR_LB" .. i .. "_"
	local g = moving_group(p .. "map_lb" .. i, mc, t .. "VIS", t .. "X", t .. "Y", MK)
	circle(p .. "map_lbc" .. i, g, 0, 0, 0.060, "SU57_AMBER", 0.006, 20)
	tlabel(p .. "map_lbt" .. i, g, 0, 0, "L", nil, "CenterCenter", S * 0.72, FA)
end
local mn = moving_group(p .. "map_n", mc, "HUD_ONE", "MAP_N_X", "MAP_N_Y", MK)
tlabel(p .. "map_n_t", mn, 0, 0, "N", "С", "CenterCenter", S * 1.0, FC)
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
-- data blocks in the corners
frame(p .. "map_fr", map, X0, Y0, X1, Y1, MD, 0.006)
panel(p .. "map_hb", map, -0.11, 0.795, 0.11, 0.900, "field")
text(p .. "map_hd", map, 0, 0.848, "%03.0f", "FM_HEADING", "CenterCenter", S * 1.05, FW)
box("map_s", map, -1.36, 0.475, -0.80, 0.905, "SENSORS", "ДАТЧИКИ")
state_row("map_s1", map, -1.32, -0.84, 0.745, "RADAR", "РЛС", "RDR_POWER", { { -0.5, 0.5, "OFF", "ВЫКЛ", F }, { 0.5, 1.5, "STBY", "ГОТ", FA }, { 1.5, 2.5, "ON", "ВКЛ", FG } })
tlabel(p .. "map_src2", map, -1.32, 0.650, "DATA LINK", "ЛПД", "LeftCenter", S * 0.78, F)
tlabel(p .. "map_src3", map, -1.32, 0.555, "INFRARED", "ОЛС", "LeftCenter", S * 0.78, F)
sensor_state("map_dls", map, -0.84, 0.650, "SENS_DL", "RightCenter")
sensor_state("map_irs", map, -0.84, 0.555, "SENS_IRST", "RightCenter")
panel(p .. "map_rb", map, 1.00, 0.795, 1.36, 0.905, "field")
text(p .. "map_r", map, 1.21, 0.848, "%3.0f", "MAP_RANGE_KM", "RightCenter", S * 1.05, FC)
tlabel(p .. "map_ru", map, 1.33, 0.848, "KM", "КМ", "RightCenter", S * 0.78, F)
text(p .. "map_rh", map, 0.045, MR / 2 - 0.02, "%2.0f", "MFI_MAP_HALF", "LeftCenter", S * 0.72, F)      -- distance of the middle ring
local mv = group(p .. "map_nv", "NAV_VALID", 0.5, 1.5, map)
box("map_w", mv, -1.36, -0.925, -0.80, -0.45, "STEERPOINT", "ППМ")
text(p .. "map_wn", mv, -0.84, -0.498, "%2.0f", "NAV_WP", "RightCenter", S * 0.95, FC)
for i, r in ipairs({ { "BEARING", "ПЕЛЕНГ", "%03.0f", "NAV_BRG" }, { "RANGE", "ДАЛЬН", "%5.1f", "DISP_NAV_RANGE" }, { "MINUTES", "МИНУТ", "%4.1f", "NAV_ETE_MIN" } }) do
	row("map_c" .. i, mv, -1.32, -0.84, -0.625 - (i - 1) * 0.108, r[1], r[2], r[3], r[4])
end
box("map_d", map, 0.80, -0.925, 1.36, -0.45, "OWN AIRCRAFT", "СВОЙ САМОЛЕТ")
for i, r in ipairs({ { "TRACKS", "ЦЕЛИ", "%2.0f", "RDR_COUNT" }, { "CHAFF", "ДО", "%3.0f", "CM_CHAFF" }, { "FLARES", "ЛТЦ", "%3.0f", "CM_FLARE" } }) do
	row("map_v" .. i, map, 0.84, 1.32, -0.625 - (i - 1) * 0.108, r[1], r[2], r[3], r[4])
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
fill_rect(p .. "rdr_g", live, -0.92, -0.92, 0.92, 0.90, "SU57_PLOT")
frame(p .. "rdr_out", live, -0.92, -0.92, 0.92, 0.90, MD, 0.006)
frame(p .. "rdr_fr", live, -RX, RY0, RX, RY1, "SU57_GREY", 0.006)
for k = 1, 7 do
	local y = RY0 + (RY1 - RY0) * k / 8
	lines(p .. "rdr_rm" .. k, live, { { -RX, y }, { RX, y } }, MD, 0.0035)
end
for k = -3, 3 do lines(p .. "rdr_vg" .. k, live, { { RX * k / 4, RY0 }, { RX * k / 4, RY1 } }, MD, 0.0035) end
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
		lines(p .. "rdr_ck" .. sx .. k, wideg, { { sx * RX / 2, y }, { sx * RX / 2, y + 0.06 } }, MC, 0.006)
	end
end
-- mode strip above the scope: the active mode is lit
for i, k in ipairs({ { "SEARCH", "ОБЗОР", "RDR_MODE", 0.5, 1.5 }, { "TWS", "СНП", "RDR_MODE", 1.5, 2.5 }, { "GROUND", "ЗЕМЛЯ", "RDR_MODE", 2.5, 3.5 },
                     { "NOSE", "НОС", "RDR_WIDE", -0.5, 0.5 }, { "WIDE", "БОК", "RDR_WIDE", 0.5, 1.5 }, { "L-BAND", "L ДИАП", "RDR_LBAND", 0.5, 1.5 },
                     { "IFF", "ОПОЗН", "RDR_IFF_ACTIVE", 0.5, 1.5 } }) do
	local x0 = -RX + (i - 1) * 0.2304
	local x1 = math.min(x0 + 0.2175, RX)
	panel(p .. "rm_a" .. i, live, x0, 0.705, x1, 0.815, "key")
	panel(p .. "rm_b" .. i, live, x0, 0.705, x1, 0.815, "keyon", k[3], k[4], k[5])
	tlabel(p .. "rm_t" .. i, live, (x0 + x1) / 2, 0.760, k[1], k[2], "CenterCenter", S * 0.68, F)
	tlabel(p .. "rm_u" .. i, live, (x0 + x1) / 2, 0.760, k[1], k[2], "CenterCenter", S * 0.68, FW, k[3], k[4], k[5])
end
tlabel(p .. "rdr_ru", live, -RX, RY1 + 0.125, "CURSOR KM", "КУРСОР КМ", "LeftCenter", S * 0.62, F)
tlabel(p .. "rdr_rv", live, RX, RY1 + 0.125, "SCALE KM", "МАСШТАБ КМ", "RightCenter", S * 0.62, F)
-- left: list of the first six tracks (symbol, range, altitude)
box("rl", live, -1.39, -0.92, -0.95, 0.90, "TRACKS", "ЦЕЛИ")
text(p .. "rm_cnt", live, -0.99, 0.852, "%2.0f", "RDR_COUNT", "RightCenter", S * 0.95, FW)
tlabel(p .. "rl_h1", live, -1.115, 0.755, "KM", "КМ", "RightCenter", S * 0.66, F)
tlabel(p .. "rl_h2", live, -0.985, 0.755, "ALT", "Н", "RightCenter", S * 0.66, F)
for i = 1, 6 do
	local c, y = "RDR_C" .. i .. "_", 0.650 - (i - 1) * 0.125
	local g = group(p .. "rl_g" .. i, c .. "VIS", 0.5, 1.5, live)
	panel(p .. "rl_s" .. i, g, -1.375, y - 0.055, -0.965, y + 0.055, "keyon", c .. "LOCK", 0.5, 1.5)
	iff_symbol(p .. "rl_i" .. i, offset_group(p .. "rl_o" .. i, g, -1.325, y), c .. "IFF")
	text(p .. "rl_r" .. i, g, -1.115, y, "%3.0f", "MFI_C" .. i .. "_KM", "RightCenter", S * 0.95, FW)
	text(p .. "rl_a" .. i, g, -0.985, y, "%2.0f", c .. "ALT", "RightCenter", S * 0.95, FW)
end
-- right: locked target, launch zone
box("rt", live, 0.95, -0.92, 1.39, 0.90, "TARGET", "ЦЕЛЬ")
tlabel(p .. "ld_no", live, 1.17, 0.30, "NO LOCK", "НЕТ ЗАХВ", "CenterCenter", S * 0.84, "SU57_DIM_FONT", "RDR_LOCK", -0.5, 0.5)
local ld = group(p .. "rdr_ld", "RDR_LOCK", 0.5, 1.5, live)
panel(p .. "ld_lkb", ld, 0.97, 0.665, 1.37, 0.785, "keyon")
tlabel(p .. "ld_lk", ld, 1.17, 0.725, "LOCKED", "ЗАХВАТ", "CenterCenter", S * 0.95, FW)
for i, r in ipairs({ { "RANGE KM", "ДАЛЬН КМ", "%5.1f", "RDR_L_RANGE" }, { "ALTITUDE M", "ВЫСОТА М", "%5.0f", "RDR_L_ALT" }, { "SPEED KM/H", "СКОР КМ/Ч", "%4.0f", "RDR_L_SPD" },
                     { "CLOSURE", "СБЛИЖЕНИЕ", "%+5.0f", "RDR_L_VC" }, { "ASPECT", "РАКУРС", "%3.0f", "RDR_L_ASPECT" } }) do
	tlabel(p .. "ld_l" .. i, ld, 0.985, 0.590 - (i - 1) * 0.215, r[1], r[2], "LeftCenter", S * 0.70, F)
	text(p .. "ld_v" .. i, ld, 1.355, 0.500 - (i - 1) * 0.215, r[3], r[4], "RightCenter", S * 1.1, FW)
end
local shoot = group(p .. "ld_sg", "RDR_SHOOT", 0.5, 1.5, ld)
panel(p .. "ld_sf", shoot, 0.97, -0.88, 1.37, -0.66, "alert")
tlabel(p .. "ld_pr", shoot, 1.17, -0.77, "LAUNCH OK", "ПУСК РАЗР", "CenterCenter", S * 0.90, FW)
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
	vv.controllers = { { "parameter_in_range", 0, 0.5, 1.5 }, { "rotate_using_parameter", 1, -1 } }   -- heading: clockwise
	text(p .. "rdr_al" .. i, tw, 0.080, -0.070, "%3.1f", c .. "ALT", "LeftCenter", S * 0.78, FW)
	text(p .. "rdr_nm" .. i, tw, -0.080, 0.075, "%2.0f", c .. "NUM", "RightCenter", S * 0.78, F)
end
-- cursor: two short vertical bars, range at the cursor
local cur = moving_group(p .. "rdr_cur", holder, "HUD_ONE", "RDR_CUR_X", "RDR_CUR_Y")
lines(p .. "rdr_cur_l", cur, { { -0.040, -0.055 }, { -0.040, 0.055 } }, MC, 0.012)
lines(p .. "rdr_cur_r", cur, { { 0.040, -0.055 }, { 0.040, 0.055 } }, MC, 0.012)
text(p .. "rdr_cur_d", live, -RX, RY1 + 0.055, "%3.0f", "RDR_CUR_RANGE_KM", "LeftCenter", S * 0.8, FC)

------------------------------------------------------------------ messages over every page (Systems/mfi_common.lua)
-- Missile / launch / lock first, then the newest unacknowledged caution: the pilot sees it whatever page is up.
-- On the right display the pilot assistant's advice takes this place while it has any; the left one keeps the message.
local alr = (SIDE == "R") and group(p .. "al_r", "MFI_ADVICE", -0.5, 0.5, root) or root
if SIDE == "R" then
	local ad = group(p .. "adv", "MFI_ADVICE", 0.5, 99, root)
	panel(p .. "adv_p", ad, 0.52, 0.945, 1.40, 1.050, "keyon")
	for i, n in ipairs(ADVICE) do tlabel(p .. "adv" .. i, ad, 0.96, 0.997, n[1], n[2], "CenterCenter", S * 0.92, FW, "MFI_ADVICE", i - 0.1, i + 0.1) end
end
local am = group(p .. "al_t", "MFI_THREAT", 0.5, 3.5, alr)
panel(p .. "al_tb", am, 0.52, 0.945, 1.40, 1.050, "alert")
words("al_tw", am, 0.96, 0.997, "MFI_THREAT", { { 0.5, 1.5, "RADAR LOCK", "ОБЛУЧЕНИЕ", FW }, { 1.5, 2.5, "LAUNCH", "ПУСК", FW }, { 2.5, 3.5, "MISSILE", "РАКЕТА", FW } }, "CenterCenter", 1.0)
local ac = group(p .. "al_c", "MFI_ALERT", 0.5, 99, group(p .. "al_c0", "MFI_THREAT", -0.5, 0.5, alr))
panel(p .. "al_ca", ac, 0.52, 0.945, 1.40, 1.050, "caution", "MFI_ALERT_W", 0.5, 1.5)
panel(p .. "al_cw", ac, 0.52, 0.945, 1.40, 1.050, "alert", "MFI_ALERT_W", 1.5, 2.5)
local aca, acw = group(p .. "al_cga", "MFI_ALERT_W", 0.5, 1.5, ac), group(p .. "al_cgw", "MFI_ALERT_W", 1.5, 2.5, ac)
for i, n in ipairs(CAUT_NAMES) do
	if i <= 5 then label(p .. "al_n" .. i, acw, 0.96, 0.997, n, "CenterCenter", S * 0.92, FW, "MFI_ALERT", i - 0.1, i + 0.1)
	else label(p .. "al_n" .. i, aca, 0.96, 0.997, n, "CenterCenter", S * 0.92, FK, "MFI_ALERT", i - 0.1, i + 0.1) end
end

-- Display brightness (Systems/mfi_common.lua): last, over everything
dim_sheet(p .. "dim", root, 1.4286, 1.0714, "MFI_DIM")
