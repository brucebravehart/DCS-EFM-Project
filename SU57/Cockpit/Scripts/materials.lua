-- Display materials and fonts (HUD green, MFI colours).
dofile(LockOn_Options.common_script_path .. "Fonts/symbols_locale.lua")
dofile(LockOn_Options.common_script_path .. "Fonts/fonts_cmn.lua")

materials = materials or {}
materials["SU57_HUD"]   = { 40, 255, 80, 255 }
materials["SU57_MFI"]   = { 96, 255, 96, 255 }       -- MFI symbols: green, as in Su-57 cockpit photos
materials["SU57_MFI_DIM"] = { 18, 80, 34, 255 }    -- MFI fills (attitude-ball ground half)
materials["SU57_MFI_MASK"] = { 255, 0, 255, 0 }    -- MFI stencil mask (never visible)
materials["SU57_WHITE"]  = { 226, 238, 230, 255 }
materials["SU57_YELLOW"] = { 240, 226, 70, 255 }    -- frame of the tactical plot (night photo)
materials["SU57_CYAN"]   = { 120, 220, 255, 255 }
materials["SU57_GREY"]   = { 92, 112, 98, 255 }      -- grid lines
materials["SU57_FILL"]   = { 10, 40, 20, 255 }      -- panel fill behind dials and key labels
materials["SU57_UFCP_BG"] = { 54, 53, 45, 255 }     -- grey page of the up-front display (night photo)
materials["SU57_SCREEN"] = { 12, 25, 15, 255 }        -- lit LCD black: the photo shows no true black on a running display
materials["SU57_PLOT"]   = { 22, 27, 23, 255 }      -- grey ground of the ring plot
materials["SU57_BLOCK"]  = { 12, 40, 20, 255 }       -- green-black ground of the instrument blocks
materials["SU57_LIT"]    = { 20, 95, 35, 255 }      -- lit key label
materials["SU57_RCD_BG"] = { 34, 42, 31, 255 }
materials["SU57_RCD_LN"] = { 185, 215, 120, 255 }
materials["SU57_PIC"]   = { 255, 255, 255, 255 }   -- pictures keep their own colours
materials["SU57_GREEN"] = { 60, 220, 60, 255 }
materials["SU57_AMBER"] = { 255, 180, 0, 255 }
materials["SU57_RED"]   = { 255, 40, 40, 255 }
materials["SU57_BG"]    = { 0, 0, 0, 255 }        -- MFI screen background (black, as the MFI-35)
materials["SU57_HUD_MASK"] = { 255, 0, 255, 64 }   -- HUD glass clip mask (invisible; purple when shown for debugging)

fonts = fonts or {}
fonts["SU57_HUD_FONT"]   = { fontdescription_cmn["font_general_loc"], 10, { 40, 255, 80, 255 } }
fonts["SU57_MFI_FONT"]   = { fontdescription_cmn["font_general_loc"], 10, { 96, 255, 96, 255 } }
fonts["SU57_AMBER_FONT"] = { fontdescription_cmn["font_general_loc"], 10, { 255, 180, 0, 255 } }
fonts["SU57_RED_FONT"]   = { fontdescription_cmn["font_general_loc"], 10, { 255, 40, 40, 255 } }
fonts["SU57_KB_FONT"]    = { fontdescription_cmn["font_general_loc"], 10, { 24, 26, 30, 255 } }     -- kneeboard route card
fonts["SU57_UFCP_FONT"]  = { fontdescription_cmn["font_general_loc"], 10, { 90, 230, 110, 255 } }

fonts["SU57_DIM_FONT"]   = { fontdescription_cmn["font_general_loc"], 10, { 58, 140, 66, 255 } }      -- systems without a failure
fonts["SU57_WHITE_FONT"] = { fontdescription_cmn["font_general_loc"], 10, { 232, 242, 236, 255 } }
fonts["SU57_CYAN_FONT"]  = { fontdescription_cmn["font_general_loc"], 10, { 120, 220, 255, 255 } }
fonts["SU57_YELLOW_FONT"] = { fontdescription_cmn["font_general_loc"], 10, { 240, 226, 70, 255 } }
fonts["SU57_BLACK_FONT"] = { fontdescription_cmn["font_general_loc"], 10, { 4, 16, 6, 255 } }       -- on lit key labels

-- Pictures painted by tools/cockpit/make_display_art.py (texture, tint): as the Community A-4E-C declares its own
textures = textures or {}
textures["SU57_SYM"]  = { "su57_mfi_sym.dds",  materials["SU57_PIC"] }
textures["SU57_SYM2"] = { "su57_mfi_sym2.dds", materials["SU57_PIC"] }
textures["SU57_SYM3"] = { "su57_mfi_sym3.dds", materials["SU57_PIC"] }
textures["SU57_BALL"] = { "su57_mfi_ball.dds", materials["SU57_PIC"] }
