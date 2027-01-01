-- Load test for an own map: registers "Su-57 Test Island B". No terrain data yet.
local function say(s)
	s = "SU57MAP B: " .. s
	if type(log) == "table" and log.write and log.INFO then log.write("SU57MAP", log.INFO, s)
	elseif print then print(s) end
end

say("entry.lua running from " .. tostring(current_mod_path) .. ", USE_TERRAIN4=" .. tostring(USE_TERRAIN4))

-- Marker: DCS logs "OBSOLETE mount_vfs_sound_path() used in <this file>" when this runs.
if mount_vfs_sound_path then mount_vfs_sound_path(current_mod_path .. "/Sounds") end

local self_ID = "Su57TestIslandB"

theatre =
{
	developerName	= "Su-57 mod project (not made or supported by Eagle Dynamics SA)";
	state			= "installed";
	type			= "terrain";
	version			= "0.0.4";
	update_id		= "SU57TESTISLANDB_terrain";
	Skins			= { { name = _("Su-57 Test Island B"), dir = "Theme" } };
	image			= "map.png";
	description		= "T4=" .. tostring(USE_TERRAIN4) .. " Load test for an own map. There is no terrain in it yet.";
	id				= self_ID;
	localizedName	= "Su-57 Test Island B";
	creditsFile		= "credits.txt";
	nodesMapFile	= "MissionGenerator/nodesMap.png";
	nodesFile		= "MissionGenerator/nodes.lua";
	nodesMapBorders	= { -100000, -100000, 100000, 100000 };	-- minX, minZ, maxX, maxZ (m)
}

declare_plugin(self_ID, theatre)
plugin_done()
say("map registered")
