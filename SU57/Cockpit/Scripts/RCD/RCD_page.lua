-- Portrait display on the right console, on connectors PNT_RCD_* (tools/cockpit/build_cockpit.py). Read-only summary page:
-- systems check table as on the night photo (green rules, white names, green values). Screen 0.112 x 0.158 m
-- (layout.RC_DISPLAY): with UNIT = 0.05 m the page spans x -1.12..1.12, y -1.58..1.58. All values come from the EFM and
-- the devices that feed the MFIs.
UNIT = 0.050
dofile(LockOn_Options.script_path .. "display_elements.lua")

local F, FW, FC, FK, M, MW = "SU57_UFCP_FONT", "SU57_WHITE_FONT", "SU57_CYAN_FONT", "SU57_BLACK_FONT", "SU57_RCD_LN", "SU57_WHITE"
local S = 0.155
local root = group("rcd_root", "ELEC_DC", 0.5, 1.5)

fill_rect("rcd_bg", root, -1.115, -1.575, 1.115, 1.575, "SU57_RCD_BG")
tlabel("rcd_t", root, 0, 1.425, "SYSTEMS CHECK", "КОНТРОЛЬ СИСТЕМ", "CenterCenter", S * 0.92, FW)
lines("rcd_l0", root, { { -1.08, 1.32 }, { 1.08, 1.32 } }, M, 0.016)
lines("rcd_lv", root, { { 0, 1.32 }, { 0, -1.02 } }, M, 0.012)
local rows = {
	{ { "N2 L", "ОБ ЛЕВ", "%3.0f", "FM_RPM_L" }, { "N2 R", "ОБ ПРАВ", "%3.0f", "FM_RPM_R" } },
	{ { "T L", "Т ЛЕВ", "%4.0f", "FM_EGT_L" }, { "T R", "Т ПРАВ", "%4.0f", "FM_EGT_R" } },
	{ { "HYD 1", "ГИДРО 1", "%3.1f", "FM_HYD1" }, { "HYD 2", "ГИДРО 2", "%3.1f", "FM_HYD2" } },
	{ { "O2 MIN", "О2 МИН", "%3.0f", "MFI_OXY" }, { "APU %", "ВСУ %", "%3.0f", "APU_PCT" } },
	{ { "FUEL", "ТОПЛ", "%5.0f", "FM_FUEL" }, { "BINGO", "ВОЗВР", "%4.0f", "BINGO_KG" } },
	{ { "CHAFF", "ДО", "%3.0f", "CM_CHAFF" }, { "FLARE", "ЛТЦ", "%3.0f", "CM_FLARE" } },
}
for i, r in ipairs(rows) do
	local y = 1.32 - i * 0.39
	lines("rcd_r" .. i, root, { { -1.08, y }, { 1.08, y } }, M, (i == #rows) and 0.016 or 0.010)
	for k, c in ipairs(r) do
		local x0 = (k == 1) and -1.04 or 0.05
		tlabel("rcd_n" .. i .. k, root, x0, y + 0.29, c[1], c[2], "LeftCenter", S * 0.74, FW)
		text("rcd_v" .. i .. k, root, x0 + 0.95, y + 0.125, c[3], c[4], "RightCenter", S * 1.40, FW)
	end
end
for i, k in ipairs({ { "ENG", "ДВИГ" }, { "FUEL", "ТОПЛ" }, { "SYS", "СИСТ" }, { "NAV", "НАВ" }, { "DEF", "БКО" } }) do
	local x = -0.88 + (i - 1) * 0.44
	fill_rect("rcd_kb" .. i, root, x - 0.20, -1.54, x + 0.20, -1.32, (i == 3) and "SU57_LIT" or "SU57_FILL")
	frame("rcd_kf" .. i, root, x - 0.20, -1.54, x + 0.20, -1.32, MW, 0.010)
	tlabel("rcd_kt" .. i, root, x, -1.43, k[1], k[2], "CenterCenter", S * 0.70, FW)
end
tlabel("rcd_cl", root, -1.04, -1.17, "TIME", "ВРЕМЯ", "LeftCenter", S * 0.74, FW)
text("rcd_ch", root, 0.585, -1.17, "%02.0f:", "CLOCK_H", "RightCenter", S * 1.05, FW)
text("rcd_cm", root, 0.85, -1.17, "%02.0f:", "CLOCK_M", "RightCenter", S * 1.05, FW)
text("rcd_cs", root, 1.02, -1.17, "%02.0f", "CLOCK_S", "RightCenter", S * 1.05, FW)

-- Display brightness (Systems/mfi_common.lua): last, over everything
dim_sheet("rcd_dim", root, 1.13, 1.60, "MFI_DIM")
