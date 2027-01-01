-- Up-front control panel (ПУИ) display under the HUD, on connectors PNT_UFCP_* (tools/cockpit/build_cockpit.py).
-- Screen 0.152 x 0.086 m (layout.UFCP_SCREEN): with UNIT = 0.040 m the page spans x -1.9..1.9, y -1.07..1.07.
-- Look from the night photo of the real cockpit: grey page, key labels in small boxes down both sides, a white-ruled table
-- with white names and green values in the middle, page name in a green field at the bottom.
-- Live values: RADIO_CHAN / RADIO_FREQ (Systems/radio_ctrl.lua), FM_FUEL (EFM), NAV_* and the clock (Systems/nav.lua).
UNIT = 0.040
dofile(LockOn_Options.script_path .. "display_elements.lua")

local F, FW, FK, M, MW = "SU57_UFCP_FONT", "SU57_WHITE_FONT", "SU57_BLACK_FONT", "SU57_MFI", "SU57_WHITE"
local S = 0.19                                       -- text height 0.19 * 40 mm = 7.6 mm
local root = group("ufcp_root", "ELEC_DC", 0.5, 1.5)  -- dark without DC power

fill_rect("ufcp_bg", root, -1.87, -1.04, 1.87, 1.04, "SU57_UFCP_BG")
for i, k in ipairs({ { "NAV", "НАВ" }, { "COM", "СВЗ" }, { "WPT", "ППМ" }, { "INS", "ИНС" }, { "BCN", "МАЯК" }, { "AP", "САУ" } }) do
	local y = 0.86 - (i - 1) * 0.345
	for s = -1, 1, 2 do
		local x = s * 1.625
		local n = "ufcp_k" .. i .. (s < 0 and "l" or "r")
		local on = (s < 0 and i == 2) or (s > 0 and i == 1)
		fill_rect(n .. "b", root, x - 0.215, y - 0.13, x + 0.215, y + 0.13, on and "SU57_LIT" or "SU57_FILL")
		frame(n .. "f", root, x - 0.215, y - 0.13, x + 0.215, y + 0.13, MW, 0.012)
		local t = (s < 0) and k or ({ { "RDR", "РЛС" }, { "EW", "РЭБ" }, { "IFF", "ГО" }, { "DL", "ОПС" }, { "FUEL", "ТОПЛ" }, { "TEST", "КОНТ" } })[i]
		tlabel(n .. "t", root, x, y, t[1], t[2], "CenterCenter", S * 0.70, FW)
	end
end
frame("ufcp_tab", root, -1.34, -0.62, 1.34, 0.98, MW, 0.014)
for i, y in ipairs({ 0.58, 0.18, -0.22 }) do lines("ufcp_tl" .. i, root, { { -1.34, y }, { 1.34, y } }, MW, 0.010) end
lines("ufcp_tv", root, { { 0.12, 0.58 }, { 0.12, -0.62 } }, MW, 0.010)

local function cell(name, x, y, en, ru) tlabel(name, root, x, y, en, ru, "LeftCenter", S * 0.62, FW) end
cell("ufcp_kan", -1.28, 0.78, "CH", "КАН")
text("ufcp_chan", root, 0.04, 0.78, "%02.0f", "RADIO_CHAN", "RightCenter", S * 1.15, F)
text("ufcp_freq", root, 1.28, 0.78, "%7.3f", "RADIO_FREQ", "RightCenter", S * 1.02, F)
cell("ufcp_wl", -1.28, 0.38, "WPT", "ППМ")
text("ufcp_wp", root, 0.04, 0.38, "%02.0f", "NAV_WP", "RightCenter", S * 1.15, F)
cell("ufcp_rl", 0.20, 0.38, "KM", "Д КМ")
text("ufcp_rng", root, 1.28, 0.38, "%5.1f", "NAV_RANGE_KM", "RightCenter", S * 0.95, F)
cell("ufcp_bl", -1.28, -0.02, "BRG", "ПЕЛ")
text("ufcp_brg", root, 0.04, -0.02, "%03.0f", "NAV_BRG", "RightCenter", S * 1.15, F)
cell("ufcp_fuel_l", 0.20, -0.02, "FUEL", "ТОПЛ")
text("ufcp_fuel", root, 1.28, -0.02, "%5.0f", "FM_FUEL", "RightCenter", S * 0.95, F)
-- clock; the stopwatch appears beside it while in use
cell("ufcp_clk_l", -1.28, -0.42, "TIME", "ВР")
text("ufcp_clk_h", root, -0.155, -0.42, "%02.0f:", "CLOCK_H", "RightCenter", S * 0.95, F)
text("ufcp_clk_m", root, 0.04, -0.42, "%02.0f", "CLOCK_M", "RightCenter", S * 0.95, F)
local sw = group("ufcp_sw", "SW_VIS", 0.5, 1.5, root)
text("ufcp_sw_m", sw, 1.09, -0.42, "%02.0f:", "SW_M", "RightCenter", S * 0.95, F)
text("ufcp_sw_s", sw, 1.28, -0.42, "%02.0f", "SW_S", "RightCenter", S * 0.95, F)
tlabel("ufcp_rad", root, 0.20, -0.42, "R-862 AM", "Р-862 АМ", "LeftCenter", S * 0.62, FW, "SW_VIS", -0.5, 0.5)
-- page field at the bottom
fill_rect("ufcp_pgb", root, -0.52, -0.98, 0.52, -0.70, "SU57_LIT")
tlabel("ufcp_pg", root, 0, -0.84, "NAV/COM", "НАВ/СВЯЗЬ", "CenterCenter", S * 0.80, FW)
frame("ufcp_pgf", root, -1.34, -0.98, 1.34, -0.70, MW, 0.010)
for s = -1, 1, 2 do lines("ufcp_pd" .. s, root, { { s * 0.52, -0.70 }, { s * 0.52, -0.98 } }, MW, 0.010) end
for s = -1, 1, 2 do lines("ufcp_ar" .. s, root, { { s * 0.74, -0.76 }, { s * 0.88, -0.84 }, { s * 0.74, -0.92 } }, MW, 0.022) end

-- Display brightness (Systems/mfi_common.lua): last, over everything
dim_sheet("ufcp_dim", root, 1.90, 1.075, "MFI_DIM")
