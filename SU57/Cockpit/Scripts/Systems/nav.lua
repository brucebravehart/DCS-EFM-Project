-- Waypoint navigation (roadmap AV-4): steerpoints from the mission route (get_mission_route, as the Community
-- A-4E-C Nav/nav.lua), own position from get_base_data(). Publishes for the MFI NAV page, UFCP and HUD:
--   NAV_VALID (1 with a route), NAV_WP (index), NAV_COUNT, NAV_BRG (deg true), NAV_RANGE_KM, NAV_ETE_MIN,
--   NAV_REL (deg, + = right), HUD_STEER_X (HUD units, steering tick under the heading).
-- Steerpoint select: ТЧК knob on the up-front panel (arg 150, 0.05 per waypoint) or Next / Previous bindings.
-- Past the last waypoint it wraps to waypoint 1, the departure point ("home").
dofile(LockOn_Options.script_path .. "Systems/common.lua")
dofile(LockOn_Options.script_path .. "Systems/nav_math.lua")

local dev = GetSelf()
local DT = 0.1
make_default_activity(DT)
local sensor = get_base_data and get_base_data() or nil

local route, wp = {}, 1
local leg, route_done = {}, false                -- route autopilot, see guide()

-- Clock and stopwatch (roadmap AV-10), shown on the MFI NAV page and the up-front panel: CLOCK_H / _M / _S (mission
-- time of day) and SW_VIS, SW_M, SW_S. One button: start, stop, reset.
local sw_state, sw_time = 0, 0                   -- 0 off, 1 running, 2 stopped
local function clock_update()
	local ok, t = pcall(get_absolute_model_time)
	t = ok and tonumber(t) or 0
	setp("CLOCK_H", math.floor(t / 3600) % 24); setp("CLOCK_M", math.floor(t / 60) % 60); setp("CLOCK_S", math.floor(t) % 60)
	if sw_state == 1 then sw_time = sw_time + DT end
	setp("SW_VIS", sw_state > 0 and 1 or 0)
	setp("SW_M", math.floor(sw_time / 60 + 1e-6) % 100); setp("SW_S", math.floor(sw_time + 1e-6) % 60)
end
local ils_locs, ils_gss, stations = {}, {}, {}

-- INS alignment (roadmap AV-10): after a cold start the platform needs ALIGN_S seconds with DC power and the jet
-- standing still; while it moves (taxi, flight) satellite aiding carries on at half speed. No steering until done.
-- Hot and air starts begin aligned. Losing all DC power on the ground starts it again. INS_OK, INS_PCT.
local ALIGN_S = 90
local align = ALIGN_S
local function ins_update(speed)
	if not dc_power() then
		if getp("FM_WOW") > 0.5 then align = 0 end
	elseif align < ALIGN_S then align = math.min(ALIGN_S, align + (speed < 0.5 and 1 or 0.5) * DT) end
	setp("INS_OK", align >= ALIGN_S and 1 or 0); setp("INS_PCT", math.floor(align / ALIGN_S * 100))
	return align >= ALIGN_S
end

-- Satellite correction (GLONASS). With it the position is good to a few metres. Switched off, the inertial platform runs on
-- its own and drifts 1.85 km per hour in one direction; switched on again, the error is taken out within seconds.
-- NAV_SAT, INS_ERR_KM, INS_DN / INS_DE (m, added to the true position by everything that steers or draws the map).
local DRIFT = 1850 / 3600
local sat_on, err, err_dir = true, 0, nil
local function drift_update()
	if sat_on then err = math.max(0, err - math.max(50, err) * DT)
	elseif getp("FM_WOW") < 0.5 then
		err_dir = err_dir or math.random() * 2 * math.pi
		err = err + DRIFT * DT
	end
	if err == 0 then err_dir = nil end
	setp("NAV_SAT", sat_on and 1 or 0); setp("INS_ERR_KM", err / 1000)
	setp("INS_DN", err * math.cos(err_dir or 0)); setp("INS_DE", err * math.sin(err_dir or 0))
end

-- Radio beacons (roadmap AV-7): TACAN, VORTAC, VOR(/DME) and RSBN stations of the map. The nearest one is picked until
-- the pilot steps through the list (nearest first) with the beacon keys. Line of sight limits the range.
--   BCN_VALID, BCN_NAME (callsign), BCN_CH (TACAN channel or 0), BCN_BRG, BCN_REL, BCN_RANGE_KM
local bcn, bcn_t = nil, 0
local function beacon_list(n, alt, e)
	local near = {}
	for _, s in ipairs(stations) do
		local brg, rng = NAV.bearing_range(n, e, s.x, s.z)
		if rng < NAV.radio_horizon(alt, s.y) then near[#near + 1] = { s = s, d = rng } end
	end
	table.sort(near, function(a, b) return a.d < b.d end)
	return near
end
local function beacon_step(dir)
	if not sensor then return end
	local near = beacon_list(sensor.getSelfCoordinates())
	if #near == 0 then bcn = nil; return end
	local i = dir > 0 and 0 or 2
	for k, q in ipairs(near) do if q.s == bcn then i = k end end
	bcn = near[NAV.step(math.max(1, i), #near, i == 0 and 0 or dir)].s
end
local function beacon_update(n, alt, e)
	bcn_t = bcn_t - DT
	if not bcn and bcn_t <= 0 then bcn_t = 2; local near = beacon_list(n, alt, e); bcn = near[1] and near[1].s end
	if not bcn then setp("BCN_VALID", 0); return end
	local brg, rng = NAV.bearing_range(n, e, bcn.x, bcn.z)
	if rng > NAV.radio_horizon(alt, bcn.y) * 1.05 then setp("BCN_VALID", 0); bcn = nil; return end
	setp("BCN_VALID", 1); setp("BCN_NAME", bcn.name); setp("BCN_CH", bcn.ch); setp("BCN_BRG", brg)
	setp("BCN_REL", NAV.relative(brg, getp("FM_HEADING"))); setp("BCN_RANGE_KM", rng / 1000)
end

-- ILS beacons of the map (Mods/terrains/<map>/Beacons.lua, read as the Community A-4E-C Mission/beacons.lua does).
-- The file uses the BEACON_TYPE_* globals and _() of Scripts/World/Radio/BeaconTypes.lua; define what it needs.
local function load_ils()
	BEACON_TYPE_ILS_LOCALIZER = BEACON_TYPE_ILS_LOCALIZER or 16640
	BEACON_TYPE_ILS_GLIDESLOPE = BEACON_TYPE_ILS_GLIDESLOPE or 16896
	BEACON_TYPE_VOR, BEACON_TYPE_VOR_DME, BEACON_TYPE_TACAN = 1, 3, 4
	BEACON_TYPE_VORTAC, BEACON_TYPE_RSBN = 5, 128
	local STATION = { [1] = true, [3] = true, [4] = true, [5] = true, [128] = true }
	_ = _ or function(s) return s end
	local ok = pcall(function()
		local f = get_terrain_related_data("beacons") or get_terrain_related_data("beaconsFile")
		if f then dofile(f) end
	end)
	for _, b in ipairs((ok and beacons) or {}) do
		if b.position and STATION[b.type] then
			stations[#stations + 1] = { x = b.position[1], y = b.position[2], z = b.position[3],
			                            name = tostring(b.callsign or "?"), ch = tonumber(b.channel) or 0 }
		end
		if b.position and b.direction then
			local r = { x = b.position[1], y = b.position[2], z = b.position[3], dir = b.direction, freq = b.frequency }
			if b.type == BEACON_TYPE_ILS_LOCALIZER then ils_locs[#ils_locs + 1] = r
			elseif b.type == BEACON_TYPE_ILS_GLIDESLOPE then ils_gss[#ils_gss + 1] = r end
		end
	end
	dev_log("NAV ILS localizers=" .. #ils_locs .. " glideslopes=" .. #ils_gss .. " beacons=" .. #stations)
end

-- ILS steering for the HUD (gear down only): HUD_ILS_VIS, HUD_ILS_LOC (HUD units, + = course to the right,
-- full scale 2.5 deg = 0.3), HUD_ILS_GS_VIS, HUD_ILS_GS (+ = glide path above, full scale 0.7 deg = 0.3),
-- ILS_RANGE_KM, ILS_COURSE.
local ils_t, ils_loc, ils_gs = 0, nil, nil
local appr = nil                                  -- { course, vertical speed } for the approach autopilot
local function ils_update(n, alt, e, hdg, gs)
	appr = nil
	setp("HUD_ILS_VIS", 0); setp("HUD_ILS_GS_VIS", 0)
	if getp("GEAR_STATE") < 1.5 or #ils_locs == 0 then ils_loc = nil; return end
	ils_t = ils_t - DT
	if ils_t <= 0 or not ils_loc then ils_t = 2; ils_loc, ils_gs = NAV.ils_select(n, alt, e, hdg, ils_locs, ils_gss) end
	if not ils_loc then return end
	local d, g, rng, course, r_gs = NAV.ils(n, alt, e, hdg, ils_loc, ils_gs)
	if not d then ils_loc = nil; return end
	appr = { NAV.approach(d, g, rng, course, r_gs, gs) }
	setp("HUD_ILS_VIS", 1); setp("HUD_ILS_LOC", math.max(-0.36, math.min(0.36, d / 2.5 * 0.3)))
	setp("ILS_RANGE_KM", rng / 1000); setp("ILS_COURSE", course)
	if g then setp("HUD_ILS_GS_VIS", 1); setp("HUD_ILS_GS", math.max(-0.36, math.min(0.36, -g / 0.7 * 0.3))) end
end
for _, c in ipairs({ "NavNext", "NavPrev", "NavKnob", "Stopwatch", "TacanNext", "TacanPrev", "GlonassToggle" }) do dev:listen_command(device_commands[c]) end

local function show_knob() set_arg(150, (wp - 1) * 0.05) end

function post_initialize()
	local ok, r = pcall(get_mission_route)
	route = (ok and type(r) == "table") and r or {}
	wp = NAV.first(#route)
	if LockOn_Options.init_conditions.birth_place == "GROUND_COLD" then align = 0 end
	show_knob()
	dev_log("NAV route points=" .. #route)
	pcall(load_ils)
end

function SetCommand(command, value)
	local C = device_commands
	if command == C.TacanNext or command == C.TacanPrev then
		if on(value) then beacon_step(command == C.TacanNext and 1 or -1) end
		return
	end
	if command == C.GlonassToggle then
		if on(value) then sat_on = not sat_on end
		return
	end
	if command == C.Stopwatch then
		set_arg(157, on(value) and 1 or 0)
		if on(value) then
			sw_state = (sw_state + 1) % 3
			if sw_state == 0 then sw_time = 0 end
		end
		return
	end
	if #route == 0 then return end
	if command == C.NavNext and on(value) then wp = NAV.step(wp, #route, 1)
	elseif command == C.NavPrev and on(value) then wp = NAV.step(wp, #route, -1)
	elseif command == C.NavKnob then wp = math.max(1, math.min(#route, math.floor(value / 0.05 + 0.5) + 1)) end
	leg.min = nil
	show_knob()
end

-- Autopilot guidance for SU57_EFM.dll: AP_NAV_OK 0 none / 1 route / 2 ILS approach, AP_NAV_TRK (course over the ground,
-- deg true), AP_NAV_ALT (m, 0 = stay), AP_NAV_VS (m/s). While the route mode flies, waypoints change by themselves; after
-- the last one the FM goes over to altitude hold. The approach is offered whenever the ILS is received (gear down).
local function guide(n, e, gs)
	local mode = getp("FM_AP_MODE")
	if mode ~= 4 then route_done = false; leg.min = nil end
	if mode == 5 or (mode ~= 4 and getp("AP_WANT") == 5) then
		setp("AP_NAV_OK", appr and 2 or 0)
		if appr then setp("AP_NAV_TRK", appr[1]); setp("AP_NAV_VS", appr[2]) end
		return
	end
	local p = route[wp]
	if not p or route_done or getp("INS_OK") < 0.5 then setp("AP_NAV_OK", 0); return end
	local brg, rng = NAV.bearing_range(n, e, p.x, p.y)
	if mode == 4 and NAV.reached(leg, rng, gs) then
		leg.min = nil
		if wp >= #route then route_done = true; setp("AP_NAV_OK", 0); return end
		wp = wp + 1; show_knob()
		brg = NAV.bearing_range(n, e, route[wp].x, route[wp].y)
	end
	setp("AP_NAV_OK", 1); setp("AP_NAV_TRK", brg); setp("AP_NAV_ALT", NAV.route_alt(route, wp))
end

function update()
	clock_update(); drift_update()
	local gs = 0
	if sensor then local a, _, b = sensor.getSelfVelocity(); gs = math.sqrt(a * a + b * b) end
	if sensor and dc_power() then
		local n, alt, e = sensor.getSelfCoordinates()
		ils_update(n, alt, e, getp("FM_HEADING"), gs)
		beacon_update(n, alt, e)
		guide(n + getp("INS_DN"), e + getp("INS_DE"), gs)
	else setp("AP_NAV_OK", 0); setp("HUD_ILS_VIS", 0); setp("HUD_ILS_GS_VIS", 0); setp("BCN_VALID", 0) end
	local aligned = ins_update(gs)
	setp("NAV_NOROUTE", #route == 0 and 1 or 0)
	local p = route[wp]
	if not (p and sensor and dc_power() and aligned) then setp("NAV_VALID", 0); setp("HUD_STEER_X", 0); return end
	local n, _, e = sensor.getSelfCoordinates()
	local vn, _, ve = sensor.getSelfVelocity()
	local brg, rng = NAV.bearing_range(n + getp("INS_DN"), e + getp("INS_DE"), p.x, p.y)
	local rel = NAV.relative(brg, getp("FM_HEADING"))
	setp("NAV_VALID", 1); setp("NAV_WP", wp); setp("NAV_COUNT", #route)
	setp("NAV_BRG", brg); setp("NAV_RANGE_KM", rng / 1000); setp("NAV_REL", rel)
	setp("NAV_ETE_MIN", NAV.ete_min(rng, math.sqrt(vn * vn + ve * ve)))
	setp("HUD_STEER_X", math.max(-0.6, math.min(0.6, rel * 0.02)))
end

need_to_be_closed = false
