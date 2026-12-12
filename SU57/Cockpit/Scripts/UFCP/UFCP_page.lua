-- Up-front control panel (ПУИ) display under the HUD, on connectors PNT_UFCP_* (tools/cockpit/build_cockpit.py).
-- Screen 0.16 x 0.08 m: with UNIT = 0.040 m the page spans x -2..2, y -1..1. Green text like the real panel.
-- Live values: RADIO_CHAN / RADIO_FREQ (Systems/radio_ctrl.lua; КАН knob or RCtrl+H / RShift+H), FM_FUEL (EFM).
UNIT = 0.040
dofile(LockOn_Options.script_path .. "display_elements.lua")

local F = "SU57_UFCP_FONT"
local S = 0.21                                       -- text height 0.21 * 40 mm = 8.4 mm

local root = group("ufcp_root", "ELEC_DC", 0.5, 1.5)  -- dark without DC power

label("ufcp_kan",  root, -1.80,  0.62, "КАН", "LeftCenter", S, F)
text("ufcp_chan",  root, -0.95,  0.62, "%02.0f", "RADIO_CHAN", "LeftCenter", S, F)
text("ufcp_freq",  root,  0.10,  0.62, "%7.3f", "RADIO_FREQ", "LeftCenter", S, F)
label("ufcp_rad",  root, -1.80,  0.20, "Р-862   АМ   ПРМ", "LeftCenter", S * 0.85, F)
label("ufcp_fuel_l", root, -1.80, -0.22, "ТОПЛ", "LeftCenter", S * 0.85, F)
text("ufcp_fuel",  root, -0.55, -0.22, "%5.0f КГ", "FM_FUEL", "LeftCenter", S * 0.85, F)
label("ufcp_nav",  root, -1.80, -0.64, "НАВ ТЧК", "LeftCenter", S * 0.85, F)
-- clock (Systems/nav.lua); the stopwatch replaces nothing, it sits under the clock while in use
text("ufcp_clk_h", root, 1.40, 0.20, "%02.0f:", "CLOCK_H", "RightCenter", S * 0.85, F)
text("ufcp_clk_m", root, 1.40, 0.20, "%02.0f", "CLOCK_M", "LeftCenter", S * 0.85, F)
local sw = group("ufcp_sw", "SW_VIS", 0.5, 1.5, root)
text("ufcp_sw_m", sw, 1.40, -0.22, "%02.0f:", "SW_M", "RightCenter", S * 0.85, F)
text("ufcp_sw_s", sw, 1.40, -0.22, "%02.0f", "SW_S", "LeftCenter", S * 0.85, F)
text("ufcp_wp",   root, -0.45, -0.64, "%02.0f", "NAV_WP", "LeftCenter", S * 0.85, F)
text("ufcp_rng",  root,  0.15, -0.64, "%5.1f КМ", "NAV_RANGE_KM", "LeftCenter", S * 0.85, F)
