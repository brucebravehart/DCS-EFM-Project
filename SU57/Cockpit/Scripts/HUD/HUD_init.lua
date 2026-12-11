dofile(LockOn_Options.common_script_path .. "devices_defs.lua")
indicator_type = indicator_types.COLLIMATOR
purposes       = { render_purpose.GENERAL, render_purpose.HUD_ONLY_VIEW }
page_subsets   = { [1] = LockOn_Options.script_path .. "HUD/HUD_page.lua" }
pages          = { { 1 } }
init_pageID    = 1
use_parser     = false
-- Collimation distance: DCS's own value for this cockpit, as the stock F/A-18C HUD (AVQ32_init.lua) uses it;
-- 0.15 (the Community A-4E-C's fixed value) if this DCS version does not provide it. [2] / [3] would shift the
-- optical centre (the F/A-18C puts it 4 deg low); ours is on the boresight.
local auto = auto_collimator_default_distance_factor
collimator_default_distance_factor = { (auto and auto[1]) or 0.15, 0, 0 }
