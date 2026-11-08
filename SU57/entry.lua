-- Su-57 (EFM) - DCS mod entry point.
-- Install: copy this SU57 folder to  %USERPROFILE%/Saved Games/DCS/Mods/aircraft/SU57
-- Requires bin/SU57_EFM.dll (build SU57_EFM, Release|x64, or SU57_EFM/build_mingw.bat).
local self_ID = "Su-57 EFM by Robert"

declare_plugin(self_ID, {
	installed     = true,
	dirName       = current_mod_path,
	displayName   = _("Su-57"),
	developerName = _("Robert"),
	version       = "0.2.0",
	state         = "installed",
	info          = _("Su-57 (T-50) with a custom external flight model: Goman-Khrabrov stall model, NDI fly-by-wire, 3D TVC, internal bays."),
	binaries      = { 'SU57_EFM.dll' },
	InputProfiles = { ["Su-57"] = current_mod_path .. '/Input/Su-57' },
	LogBook      = { { name = _("Su-57"), type = "Su-57" } },
})

mount_vfs_model_path   (current_mod_path .. "/Shapes")
mount_vfs_liveries_path(current_mod_path .. "/Liveries")
mount_vfs_texture_path (current_mod_path .. "/Liveries/Su-57/default")

-- Weapons must be declared before the aircraft that references their CLSIDs.
dofile(current_mod_path .. '/Weapons/SU57_Weapons.lua')
dofile(current_mod_path .. '/Views.lua')
dofile(current_mod_path .. '/SU57.lua')
make_view_settings('Su-57', ViewSettings, SnapViews)

-- External flight model
local cfg_path = current_mod_path .. "/FM/config.lua"
dofile(cfg_path)
FM[1]          = self_ID
FM[2]          = 'SU57_EFM.dll'
FM.config_path = cfg_path

-- No comm.lua: DCS falls back to the default radio menu (HumanRadio in SU57.lua).
make_flyable('Su-57', current_mod_path .. '/Cockpit/Scripts/', FM)

plugin_done()
