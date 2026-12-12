-- Helmet-mounted display indicator (roadmap AV-15). Type HELMET: DCS draws it in front of the pilot's eyes and it
-- moves with the head (as the Su-35S community mod's HMD_init.lua). Units: SetScale(FOV) in HMD_page.lua.
dofile(LockOn_Options.common_script_path .. "devices_defs.lua")
indicator_type = indicator_types.HELMET
purposes       = { render_purpose.GENERAL }
page_subsets   = { [1] = LockOn_Options.script_path .. "HMD/HMD_page.lua" }
pages          = { { 1 } }
init_pageID    = 1
use_parser     = false
