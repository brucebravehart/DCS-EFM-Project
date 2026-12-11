-- Display materials and fonts (HUD green, MFI colours).
dofile(LockOn_Options.common_script_path .. "Fonts/symbols_locale.lua")
dofile(LockOn_Options.common_script_path .. "Fonts/fonts_cmn.lua")

materials = materials or {}
materials["SU57_HUD"]   = { 40, 255, 80, 255 }
materials["SU57_MFI"]   = { 230, 230, 230, 255 }
materials["SU57_GREEN"] = { 60, 220, 60, 255 }
materials["SU57_AMBER"] = { 255, 180, 0, 255 }
materials["SU57_RED"]   = { 255, 40, 40, 255 }
materials["SU57_BG"]    = { 5, 10, 20, 255 }
materials["SU57_HUD_MASK"] = { 255, 0, 255, 64 }   -- HUD glass clip mask (invisible; purple when shown for debugging)

fonts = fonts or {}
fonts["SU57_HUD_FONT"]   = { fontdescription_cmn["font_general_loc"], 10, { 40, 255, 80, 255 } }
fonts["SU57_MFI_FONT"]   = { fontdescription_cmn["font_general_loc"], 10, { 230, 230, 230, 255 } }
fonts["SU57_AMBER_FONT"] = { fontdescription_cmn["font_general_loc"], 10, { 255, 180, 0, 255 } }
fonts["SU57_RED_FONT"]   = { fontdescription_cmn["font_general_loc"], 10, { 255, 40, 40, 255 } }
fonts["SU57_UFCP_FONT"]  = { fontdescription_cmn["font_general_loc"], 10, { 90, 230, 110, 255 } }
