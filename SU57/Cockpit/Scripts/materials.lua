-- Display materials and fonts (HUD green, MFI colours).
dofile(LockOn_Options.common_script_path .. "Fonts/symbols_locale.lua")
dofile(LockOn_Options.common_script_path .. "Fonts/fonts_cmn.lua")

materials = materials or {}
materials["SU57_HUD"]   = { 0, 255, 50, 255 }      -- pure green: red and blue in it only turn the symbols white against the sky
materials["SU57_MFI"]   = { 112, 222, 138, 255 }       -- MFI symbols: green, as in Su-57 cockpit photos
materials["SU57_MFI_DIM"] = { 40, 76, 58, 255 }    -- MFI fills (attitude-ball ground half)
materials["SU57_MFI_MASK"] = { 255, 0, 255, 0 }    -- MFI stencil mask (never visible)
materials["SU57_WHITE"]  = { 232, 242, 236, 255 }
materials["SU57_YELLOW"] = { 244, 214, 92, 255 }    -- frame of the tactical plot (night photo)
materials["SU57_CYAN"]   = { 110, 205, 245, 255 }
materials["SU57_GREY"]   = { 60, 88, 72, 255 }      -- grid lines
materials["SU57_FILL"]   = { 0, 0, 0, 255 }        -- black: anything above 0 glows at night
materials["SU57_UFCP_BG"] = { 0, 0, 0, 255 }     -- black: anything above 0 glows at night
materials["SU57_SCREEN"] = { 0, 0, 0, 255 }        -- black: anything above 0 glows at night
materials["SU57_PLOT"]   = { 0, 0, 0, 255 }        -- black: anything above 0 glows at night
materials["SU57_BLOCK"]  = { 0, 0, 0, 255 }        -- black: anything above 0 glows at night
materials["SU57_LIT"]    = { 30, 88, 60, 255 }      -- lit key label
materials["SU57_RCD_BG"] = { 0, 0, 0, 255 }
materials["SU57_RCD_LN"] = { 185, 215, 120, 255 }
materials["SU57_PIC"]   = { 255, 255, 255, 255 }   -- pictures keep their own colours
materials["SU57_GREEN"] = { 60, 220, 60, 255 }
materials["SU57_AMBER"] = { 255, 184, 56, 255 }
materials["SU57_RED"]   = { 255, 70, 58, 255 }
materials["SU57_BG"]    = { 0, 0, 0, 255 }        -- MFI screen background (black, as the MFI-35)
materials["SU57_HUD_MASK"] = { 255, 0, 255, 64 }   -- HUD glass clip mask (invisible; purple when shown for debugging)

-- Display font of our own (MFI/font.lua, su57_font_*.dds; tools/cockpit/make_display_art.py) in the grid of the stock font.
-- features.lua mfi_font = false goes back to the stock one.
local FNT = fontdescription_cmn["font_general_loc"]
pcall(dofile, LockOn_Options.script_path .. "../../features.lua")
if not SU57_FEATURES or SU57_FEATURES.mfi_font ~= false then
	dofile(LockOn_Options.script_path .. "MFI/font.lua")
	FNT = { class = "ceMultiTexPolyFont", size = { 7, 7 }, resolution = { 1024, 1024 }, default = { 96, 146 } }
	for i, n in ipairs({ "en", "ru", "ex" }) do
		local set = {}
		for k, code in ipairs(SU57_FONT_SETS[n]) do set[k] = { code, 96, 146 } end
		addCharsetMultitex(FNT, "su57_font_" .. n .. ".dds", i - 1, set)
	end
end

fonts = fonts or {}
fonts["SU57_HUD_FONT"]   = { fontdescription_cmn["font_general_loc"], 10, { 0, 255, 50, 255 } }
fonts["SU57_MFI_FONT"]   = { FNT, 10, { 138, 186, 156, 255 } }
fonts["SU57_AMBER_FONT"] = { FNT, 10, { 255, 184, 56, 255 } }
fonts["SU57_RED_FONT"]   = { FNT, 10, { 255, 84, 70, 255 } }
fonts["SU57_KB_FONT"]    = { fontdescription_cmn["font_general_loc"], 10, { 24, 26, 30, 255 } }     -- kneeboard route card
fonts["SU57_UFCP_FONT"]  = { FNT, 10, { 90, 230, 110, 255 } }

fonts["SU57_DIM_FONT"]   = { FNT, 10, { 66, 100, 82, 255 } }      -- systems without a failure
fonts["SU57_WHITE_FONT"] = { FNT, 10, { 236, 245, 240, 255 } }
fonts["SU57_CYAN_FONT"]  = { FNT, 10, { 110, 205, 245, 255 } }
fonts["SU57_YELLOW_FONT"] = { FNT, 10, { 244, 214, 92, 255 } }
fonts["SU57_BLACK_FONT"] = { FNT, 10, { 4, 16, 6, 255 } }       -- on lit key labels

-- Pictures painted by tools/cockpit/make_display_art.py (texture, tint): as the Community A-4E-C declares its own
textures = textures or {}
textures["SU57_SYM"]  = { "su57_mfi_sym.dds",  materials["SU57_PIC"] }
textures["SU57_SYM2"] = { "su57_mfi_sym2.dds", materials["SU57_PIC"] }
textures["SU57_SYM3"] = { "su57_mfi_sym3.dds", materials["SU57_PIC"] }
textures["SU57_UI"]   = { "su57_mfi_ui.dds",   materials["SU57_PIC"] }
fonts["SU57_GREEN_FONT"] = { FNT, 10, { 112, 226, 140, 255 } }      -- state "good"
textures["SU57_BALL"] = { "su57_mfi_ball.dds", materials["SU57_PIC"] }
