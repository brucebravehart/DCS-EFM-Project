-- Su-57 (EFM) - DCS mod entry point.
-- Install: copy this SU57 folder to  %USERPROFILE%/Saved Games/DCS/Mods/aircraft/SU57
-- Requires bin/SU57_EFM.dll (build SU57_EFM, Release|x64, or SU57_EFM/build_mingw.bat).
local self_ID = "Su-57 EFM by Robert"

declare_plugin(self_ID, {
	installed     = true,
	dirName       = current_mod_path,
	displayName   = _("Su-57"),
	shortName     = "Su-57",             -- campaign list and file menu
	fileMenuName  = _("Su-57"),
	developerName = _("Robert"),
	version       = "0.21.0",
	state         = "installed",
	info          = _("The Su-57 is Russia's fifth-generation multirole fighter: a low radar signature, weapons carried inside the airframe, supersonic flight without afterburner and engines that steer the jet by thrust. This free community mod brings a clickable cockpit, an active phased-array radar with side arrays, infrared search, data link and missile warning, and air-to-air, anti-radar, anti-ship and bombing loadouts. New here? Start with the 14 lessons in Training. The manual is in the mod folder: Docs/Su-57 Pilot Manual.pdf."),
	binaries      = { 'SU57_EFM.dll' },
	-- Module tile / main menu art (Skins/1/icon*.png, Skins/1/ME/*.png; built by tools/menu_art/make_menu_art.py)
	Skins         = { { name = _("Su-57"), dir = "Skins/1" } },
	-- Instant Action missions (Missions/QuickStart/*.miz; built by tools/missions/make_quickstart.py)
	Missions      = { { name = _("Su-57"), dir = "Missions", CLSID = "{Su-57 EFM missions}" } },
	InputProfiles = { ["Su-57"] = current_mod_path .. '/Input/Su-57' },
	LogBook      = { { name = _("Su-57"), type = "Su-57" } },
	encyclopedia_path = current_mod_path .. '/Encyclopedia',
	-- Su-57 page in Options > Special (Options/*, built by tools/options/make_options.py). nameId is the first
	-- argument of get_plugin_option_value in the cockpit Lua.
	Options = { { name = _("Su-57"), nameId = "Su-57", dir = "Options", CLSID = "{Su-57 EFM options}" } },
})

mount_vfs_texture_path (current_mod_path .. "/Skins/1/ME")            -- loading window / main menu background
mount_vfs_model_path   (current_mod_path .. "/Shapes")
mount_vfs_liveries_path(current_mod_path .. "/Liveries")
mount_vfs_texture_path (current_mod_path .. "/Liveries/Su-57/default")
mount_vfs_model_path   (current_mod_path .. "/Cockpit/Shape")
mount_vfs_texture_path (current_mod_path .. "/Cockpit/Textures")
mount_vfs_texture_path (current_mod_path .. "/Textures")              -- gear and light textures (tools/exterior)
mount_vfs_sound_path   (current_mod_path .. "/Sounds")                -- engine and switch sounds (tools/sounds)

-- Optional parts, each with its own switch (features.lua)
dofile(current_mod_path .. '/features.lua')
-- Own weapons (tools/weapons/gen_lua.py). Declared before the aircraft, whose pylons name them.
if SU57_FEATURES.custom_missiles then dofile(current_mod_path .. '/Weapons/SU57_Weapons.lua') end
dofile(current_mod_path .. '/Views.lua')
dofile(current_mod_path .. '/SU57.lua')
if SU57_FEATURES.s70_wingman then dofile(current_mod_path .. '/S70.lua') end   -- AI only

-- External flight model
local cfg_path = current_mod_path .. "/FM/config.lua"
dofile(cfg_path)
FM[1]          = self_ID
FM[2]          = 'SU57_EFM.dll'
FM.config_path = cfg_path

-- No comm.lua: DCS falls back to the default radio menu (HumanRadio in SU57.lua).
make_flyable('Su-57', current_mod_path .. '/Cockpit/Scripts/', FM)
-- after the aircraft is declared, like the Community A-4E-C entry.lua
make_view_settings('Su-57', ViewSettings, SnapViews)

plugin_done()
