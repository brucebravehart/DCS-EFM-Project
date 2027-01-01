-- Switches for the parts of the mod that depend on DCS internals or could not be tested yet.
-- If DCS does not start, or the jet misbehaves, set one line to false, save, and start DCS again. Everything else
-- keeps working. Read by entry.lua, SU57.lua and the cockpit scripts (Systems/common.lua).
SU57_FEATURES = {
	custom_missiles = true,    -- R-77M, R-74M2, R-37M, Kh-58UShK and the own FAB-500 (Weapons/SU57_Weapons.lua).
	                           -- false: only DCS's own R-77, R-73, FAB-500 and FAB-250
	strike_weapons  = true,    -- DCS's own Kh-31, Kh-35, Kh-29, Kh-59M, KAB-500 / KAB-1500 and RBK-500 on the pylons
	drop_tanks      = true,    -- PTB-2000 fuel tanks on wing stations 2 and 11
	ai_bay_doors    = true,    -- AI Su-57s open their weapon bays when they launch
	missile_warning = true,    -- missile approach warning (SU57_EFM.dll reads DCS's own missile sensor)
	datalink        = true,    -- data link: tracks from friendly AWACS and fighters
	irst            = true,    -- infrared search and track (OLS)
	mfi_font        = true,    -- our own typeface on the cockpit displays; false: DCS's standard one
	mfi_auto_pages  = true,    -- the right display picks its page by phase of flight; players switch it in Options > Special > Su-57
	assistant       = true,    -- the right display suggests the next action; players switch it in Options > Special > Su-57
	real_dispensers = true,    -- 42 chaff / flare cartridges as on the real jet; false: 96 + 96
	s70_wingman     = true,    -- S-70 Okhotnik, an unarmed AI wingman (S70.lua)
}
-- missile_warning, datalink and irst call DCS's own program code, so they only run on the DCS version they were
-- checked for (2.9.34.31370). On any other version they switch themselves off and the MFI shows "N/A". After a DCS
-- update: python tools/native/dcs_build.py --update, then SU57_EFM/build_mingw.bat (README.md, "After a DCS update").
