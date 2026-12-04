-- Su-57 MFI pages (shared by left and right display; SIDE is "L" or "R").
-- Page 0: engines / fuel   Page 1: flight / FCS   Page 2: stores
UNIT = 0.095                                        -- MFI half-height in metres (15" display)
dofile(LockOn_Options.script_path .. "display_elements.lua")

local F, FA, FR = "SU57_MFI_FONT", "SU57_AMBER_FONT", "SU57_RED_FONT"
local M = "SU57_MFI"
local S = 0.07
local PAGE = "MFI_" .. SIDE .. "_PAGE"
local p = SIDE .. "_"                               -- element-name prefix (names must be unique)

local root = group(p .. "root", PAGE, -0.1, 2.1)    -- blank when the page param is -1 (no power)

-- Page titles / soft-key labels along the bottom
label(p .. "sk0", root, -0.6, -0.92, "ENG",  "CenterCenter", S * 0.8, F)
label(p .. "sk1", root,  0.0, -0.92, "FLT",  "CenterCenter", S * 0.8, F)
label(p .. "sk2", root,  0.6, -0.92, "STRS", "CenterCenter", S * 0.8, F)

------------------------------------------------------------------ page 0: engines / fuel
local eng = group(p .. "pg_eng", PAGE, -0.1, 0.1, root)
label(p .. "eng_t", eng, 0.0, 0.88, "ENGINES / FUEL", "CenterCenter", S, F)
label(p .. "eng_hl", eng, -0.35, 0.72, "L", "CenterCenter", S, F)
label(p .. "eng_hr", eng,  0.35, 0.72, "R", "CenterCenter", S, F)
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
text(p .. "apu_v", eng, -0.20, -0.14, "%3.0f", "FM_APU_RPM", "RightCenter", S, F)
-- fuel tanks
label(p .. "fuel_t", eng, -0.85, -0.32, "FUEL kg", "LeftCenter", S * 0.85, F)
text(p .. "fuel_tot", eng, 0.50, -0.32, "%5.0f", "FM_FUEL", "RightCenter", S, F)
local tanks = { { "FWD", "FM_FUEL_FWD" }, { "CTR", "FM_FUEL_CENTER" }, { "AFT", "FM_FUEL_AFT" }, { "WL", "FM_FUEL_WING_L" }, { "WR", "FM_FUEL_WING_R" } }
for i, t in ipairs(tanks) do
	local x = -0.80 + (i - 1) * 0.40
	label(p .. "tk_l" .. i, eng, x, -0.48, t[1], "CenterCenter", S * 0.7, F)
	text(p .. "tk_v" .. i, eng, x, -0.60, "%4.0f", t[2], "CenterCenter", S * 0.8, F)
end
label(p .. "lowfuel", eng, 0.0, -0.76, "LOW FUEL", "CenterCenter", S, FA, "LAMP_LOW_FUEL", 0.5, 1.5)

------------------------------------------------------------------ page 1: flight / FCS
local flt = group(p .. "pg_flt", PAGE, 0.9, 1.1, root)
label(p .. "flt_t", flt, 0.0, 0.88, "FLIGHT / FCS", "CenterCenter", S, F)
local frows = {
	{ "IAS km/h", "FM_IAS", "%4.0f" }, { "TAS km/h", "FM_TAS", "%4.0f" }, { "MACH", "FM_MACH", "%1.2f" },
	{ "ALT m", "FM_ALT", "%5.0f" }, { "VVI m/s", "FM_VVI", "%+4.0f" }, { "AOA deg", "FM_AOA", "%4.1f" },
	{ "BETA deg", "FM_BETA", "%+4.1f" }, { "NZ g", "FM_NZ", "%4.1f" }, { "AOA LIM", "FM_ALPHA_LIM", "%3.0f" },
}
for i, r in ipairs(frows) do
	local y = 0.70 - (i - 1) * 0.13
	label(p .. "flt_l" .. i, flt, -0.85, y, r[1], "LeftCenter", S * 0.85, F)
	text(p .. "flt_v" .. i, flt, 0.10, y, r[3], r[2], "RightCenter", S, F)
end
label(p .. "fcs_l", flt, 0.30, 0.70, "FCS", "LeftCenter", S * 0.85, F)
label(p .. "fcs_n", flt, 0.30, 0.56, "NORM",     "LeftCenter", S, F,  "FCS_MODE", -0.1, 0.1)
label(p .. "fcs_o", flt, 0.30, 0.56, "OVERRIDE", "LeftCenter", S, FA, "FCS_MODE", 0.9, 1.1)
label(p .. "fcs_d", flt, 0.30, 0.56, "DIRECT",   "LeftCenter", S, FR, "FCS_MODE", 1.9, 2.1)
label(p .. "fcs_lim", flt, 0.30, 0.40, "LIMITER", "LeftCenter", S, FA, "FM_LIMITER", 0.5, 1.5)
label(p .. "fcs_stall", flt, 0.30, 0.26, "STALL", "LeftCenter", S, FR, "FM_STALL_WARN", 0.5, 1.5)
label(p .. "hyd", flt, 0.30, 0.12, "HYD FAIL", "LeftCenter", S, FR, "WARN_HYD", 0.5, 1.5)
label(p .. "gear_d", flt, 0.30, -0.10, "GEAR DOWN", "LeftCenter", S, F,  "GEAR_STATE", 1.5, 2.5)
label(p .. "gear_t", flt, 0.30, -0.10, "GEAR TRANS", "LeftCenter", S, FA, "GEAR_STATE", 0.5, 1.5)
label(p .. "flap_l", flt, 0.30, -0.24, "FLAP", "LeftCenter", S * 0.85, F)
text(p .. "flap_v", flt, 0.80, -0.24, "%3.1f", "FM_FLAP", "RightCenter", S, F)

------------------------------------------------------------------ page 2: stores
local sto = group(p .. "pg_sto", PAGE, 1.9, 2.1, root)
label(p .. "sto_t", sto, 0.0, 0.88, "STORES", "CenterCenter", S, F)
label(p .. "arm_s", sto, 0.0, 0.74, "SAFE", "CenterCenter", S, F,  "LAMP_MASTER_ARM", -0.1, 0.5)
label(p .. "arm_a", sto, 0.0, 0.74, "ARM",  "CenterCenter", S, FR, "LAMP_MASTER_ARM", 0.5, 1.5)
label(p .. "md_aa", sto, 0.0, 0.62, "AA",  "CenterCenter", S, F, "WPN_MODE", -0.1, 0.1)
label(p .. "md_ag", sto, 0.0, 0.62, "AG",  "CenterCenter", S, F, "WPN_MODE", 0.9, 1.1)
label(p .. "md_gun", sto, 0.0, 0.62, "GUN", "CenterCenter", S, F, "WPN_MODE", 1.9, 2.1)
-- station layout (top view): wings outside, side bays, main bays in the middle
local POS = { [1] = -0.90, [2] = -0.72, [3] = -0.54, [4] = -0.36, [5] = -0.18, [6] = -0.06,
              [7] = 0.06, [8] = 0.18, [9] = 0.36, [10] = 0.54, [11] = 0.72, [12] = 0.90 }
for n = 1, 12 do
	label(p .. "st_n" .. n, sto, POS[n], 0.30, tostring(n), "CenterCenter", S * 0.7, F)
	text(p .. "st_c" .. n, sto, POS[n], 0.16, "%1.0f", "WPN_ST" .. n .. "_COUNT", "CenterCenter", S * 0.8, F)
	label(p .. "st_s" .. n, sto, POS[n], 0.04, "^", "CenterCenter", S, FA, "WPN_SELECTED", n - 0.1, n + 0.1)
end
label(p .. "bay_m", sto, -0.40, -0.30, "MAIN BAY", "CenterCenter", S * 0.8, F)
text(p .. "bay_mv", sto, -0.40, -0.42, "%3.1f", "FM_BAY_MAIN", "CenterCenter", S * 0.8, F)
label(p .. "bay_s", sto,  0.40, -0.30, "SIDE BAYS", "CenterCenter", S * 0.8, F)
text(p .. "bay_sv", sto,  0.40, -0.42, "%3.1f", "FM_BAY_SIDE", "CenterCenter", S * 0.8, F)
