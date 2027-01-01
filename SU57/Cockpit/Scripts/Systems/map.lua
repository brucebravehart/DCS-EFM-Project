-- MFI situation map (roadmap AV-14, MAP page): heading-up, own aircraft in the centre, range 20 / 40 / 80 / 160 km
-- (Options > Special > Su-57 "mapRange", then the MapRange key). A vector map drawn with our own symbols (the
-- Su-35S mod uses ED's A-10C chart tiles, which need that module's textures): route waypoints with the active
-- steerpoint, airfields and ILS runways, a north mark. Projection maths: nav_math.lua NAV.map_xy.
-- Publishes for MFI/MFI_pages.lua:
--   MAP_RANGE_KM, MAP_N_X / MAP_N_Y (north mark), MAP_WP<i>_VIS / _X / _Y (i = 1..12), MAP_AF<i>_VIS / _X / _Y
--   (i = 1..10), TAC_T<i>_VIS / _X / _Y / _IFF (radar tracks), in display units (ring 0.72 = the range).
dofile(LockOn_Options.script_path .. "Systems/common.lua")
dofile(LockOn_Options.script_path .. "Systems/nav_math.lua")

local dev = GetSelf()
local DT = 0.2
make_default_activity(DT)
local sensor = get_base_data and get_base_data() or nil

local RANGES = { 20, 40, 80, 160 }
local N_WP, N_AF, R = 12, 10, 0.72          -- R: outer ring radius on the page (MFI_pages.lua)
local range_i = math.max(1, math.min(4, math.floor(tonumber(plugin_option("mapRange", 2)) or 2)))
local route, fields = {}, {}

dev:listen_command(device_commands.MapRange)

function SetCommand(command, value)
	if command == device_commands.MapRange and on(value) then range_i = range_i % #RANGES + 1 end
end

-- Airfields: the terrain's airdrome reference points; if this DCS version gives none, the ILS localizers of the
-- map (Beacons.lua, as Systems/nav.lua reads them) stand in for the runways that have one.
local function load_fields()
	local ok, ad = pcall(get_terrain_related_data, "Airdromes")
	if ok and type(ad) == "table" then
		for _, a in pairs(ad) do
			local rp = type(a) == "table" and a.reference_point
			if rp and rp.x and rp.y then fields[#fields + 1] = { x = rp.x, z = rp.y } end
		end
	end
	if #fields == 0 then
		BEACON_TYPE_ILS_LOCALIZER = BEACON_TYPE_ILS_LOCALIZER or 16640
		_ = _ or function(s) return s end
		pcall(function()
			local f = get_terrain_related_data("beacons") or get_terrain_related_data("beaconsFile")
			if f then dofile(f) end
		end)
		for _, b in ipairs(beacons or {}) do
			if b.type == BEACON_TYPE_ILS_LOCALIZER and b.position then
				fields[#fields + 1] = { x = b.position[1], z = b.position[3] }
			end
		end
	end
	dev_log("MAP airfields=" .. #fields)
end

function post_initialize()
	local ok, r = pcall(get_mission_route)
	route = (ok and type(r) == "table") and r or {}
	pcall(load_fields)
end

local function hide(prefix, n) for i = 1, n do setp(prefix .. i .. "_VIS", 0); setp(prefix .. i .. "_SP", 0) end end

function update()
	local rng_m = RANGES[range_i] * 1000
	setp("MAP_RANGE_KM", RANGES[range_i])
	if not (sensor and ac_power()) then hide("MAP_WP", N_WP); hide("MAP_AF", N_AF); return end
	local n, _, e = sensor.getSelfCoordinates()
	n, e = n + getp("INS_DN"), e + getp("INS_DE")              -- where the navigation system thinks the jet is
	local hdg = getp("FM_HEADING")
	local nx, ny = NAV.map_xy(0, 0, 1, 0, hdg, 1, R)            -- a point due north at full scale
	setp("MAP_N_X", nx); setp("MAP_N_Y", ny)
	local steer = getp("NAV_WP")
	for i = 1, N_WP do
		local p = route[i]
		local vis, sp = 0, 0
		if p then
			local x, y, inside = NAV.map_xy(n, e, p.x, p.y, hdg, rng_m, R)
			if inside then
				if i == steer then sp = 1 else vis = 1 end
				setp("MAP_WP" .. i .. "_X", x); setp("MAP_WP" .. i .. "_Y", y)
			end
		end
		setp("MAP_WP" .. i .. "_VIS", vis); setp("MAP_WP" .. i .. "_SP", sp)     -- SP: the active steerpoint
	end
	-- nearest airfields inside the range
	local near = {}
	for _, f in ipairs(fields) do
		local x, y, inside, d = NAV.map_xy(n, e, f.x, f.z, hdg, rng_m, R)
		if inside then near[#near + 1] = { d = d, x = x, y = y } end
	end
	table.sort(near, function(a, b) return a.d < b.d end)
	-- radar tracks (Systems/radar.lua RDR_C<i>_AZ / _R, relative to the nose): the fused tactical picture
	for i = 1, 20 do
		local c, t = "RDR_C" .. i .. "_", "TAC_T" .. i .. "_"
		local r = getp(c .. "R")
		if getp(c .. "VIS") > 0.5 and r <= rng_m then
			local az = getp(c .. "AZ")
			setp(t .. "VIS", 1); setp(t .. "IFF", getp(c .. "IFF"))
			setp(t .. "X", r / rng_m * R * math.sin(az)); setp(t .. "Y", r / rng_m * R * math.cos(az))
		else setp(t .. "VIS", 0) end
	end
	for i = 1, N_AF do
		local f = near[i]
		setp("MAP_AF" .. i .. "_VIS", f and 1 or 0)
		if f then setp("MAP_AF" .. i .. "_X", f.x); setp("MAP_AF" .. i .. "_Y", f.y) end
	end
end

need_to_be_closed = false
