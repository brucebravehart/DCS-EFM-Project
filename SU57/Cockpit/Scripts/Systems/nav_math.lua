-- Pure navigation maths for Systems/nav.lua (no DCS calls, so tools/check/nav_test.py can run it offline).
-- DCS world / mission coordinates: x = north, z (mission "y") = east, metres.
NAV = NAV or {}

-- True bearing (deg, 0..360) and range (m) from own position to a waypoint.
function NAV.bearing_range(n, e, wn, we)
	local dn, de = wn - n, we - e
	local atan2 = math.atan2 or math.atan             -- DCS is Lua 5.1 (atan2); 5.3+ (offline test) has atan(y, x)
	local brg = math.deg(atan2(de, dn)) % 360
	return brg, math.sqrt(dn * dn + de * de)
end

-- Radio line of sight (m) between heights above sea level (4/3 earth radius), capped at 400 km for a station's power.
function NAV.radio_horizon(alt, station_alt)
	return math.min(400000, 4120 * (math.sqrt(math.max(0, alt)) + math.sqrt(math.max(0, station_alt or 0) + 10)))
end

-- Bearing relative to the heading, -180..180 (positive = right).
function NAV.relative(brg, hdg)
	return (brg - hdg + 540) % 360 - 180
end

-- Step through waypoints 1..n with wrap-around (1 = the departure point, "home").
function NAV.step(i, n, dir)
	if n < 1 then return 1 end
	return (i - 1 + dir) % n + 1
end

-- First steerpoint: waypoint 2 when the route has one (waypoint 1 is where the jet started).
function NAV.first(n)
	return n >= 2 and 2 or 1
end

-- Kneeboard route card: one row of strings per waypoint { number, course, leg km, alt m, speed km/h, leg time }.
-- route = get_mission_route(): x north, y east; alt (m) and speed (m/s) when the mission gives them.
function NAV.route_card(route)
	local rows = {}
	for i, w in ipairs(route) do
		local crs, dist, time = "-", "-", "-"
		local prev = route[i - 1]
		if prev and w.x and prev.x then
			local b, r = NAV.bearing_range(prev.x, prev.y, w.x, w.y)
			crs = string.format("%03d", math.floor(b + 0.5) % 360)
			dist = string.format("%.0f", r / 1000)
			local v = tonumber(w.speed)
			if v and v > 1 then
				local s = math.floor(r / v + 0.5)
				time = string.format("%02d:%02d", math.floor(s / 60), s % 60)
			end
		end
		local alt, spd = tonumber(w.alt), tonumber(w.speed)
		rows[i] = { tostring(i), crs, dist, alt and string.format("%.0f", alt) or "-",
		            (spd and spd > 1) and string.format("%.0f", spd * 3.6) or "-", time }
	end
	return rows
end

-- Time to go (min) at ground speed gs (m/s); 0 when not moving.
function NAV.ete_min(range, gs)
	if gs < 1 then return 0 end
	return range / gs / 60
end

-- ILS (roadmap AV-6). Terrain beacons (Mods/terrains/<map>/Beacons.lua): a localizer's `direction` is the true
-- bearing from the antenna back along the runway towards the approach (Batumi RWY 13: LOC -54.4, course 125.6),
-- so the landing course is direction + 180. Returns localizer and glideslope deviations in degrees:
--   loc > 0: the course is to the right (fly right); gs > 0: the aircraft is above the 3 deg glide path.
-- nil when the aircraft is outside the coverage (35 km, +-35 deg of the course, heading within 90 deg of it).
NAV.GS_ANGLE = 3.0
function NAV.ils(n, alt, e, hdg, loc, gs)
	local brg, rng = NAV.bearing_range(loc.x, loc.z, n, e)       -- from the localizer to the aircraft
	local d = NAV.relative(brg, loc.dir)
	local course = (loc.dir + 180) % 360
	if rng > 35000 or math.abs(d) > 35 or math.abs(NAV.relative(course, hdg)) > 90 then return nil end
	local g = nil
	if gs then
		local _, r = NAV.bearing_range(gs.x, gs.z, n, e)
		if r < 20000 and r > 50 then g = math.deg(math.atan((alt - gs.y) / r)) - NAV.GS_ANGLE end
		if g then return d, g, rng, course, r end
	end
	return d, g, rng, course
end

-- Pick the localizer the jet is flying down: the nearest one whose coverage contains it. beacons = list of
-- { x, y, z, dir, freq } localizers; glideslopes paired by frequency.
function NAV.ils_select(n, alt, e, hdg, locs, gss)
	local best, bd = nil, 1e12
	for _, l in ipairs(locs) do
		local d, _, r = NAV.ils(n, alt, e, hdg, l, nil)
		if d and r < bd then best, bd = l, r end
	end
	if not best then return nil end
	local gsb, gd = nil, 1e12
	for _, g in ipairs(gss) do
		if g.freq == best.freq then
			local _, r = NAV.bearing_range(g.x, g.z, best.x, best.z)
			if r < gd and r < 5000 then gsb, gd = g, r end
		end
	end
	return best, gsb
end

-- Autopilot guidance (roadmap FM-14, FM-16); SU57_EFM.dll flies it.
-- Waypoint reached: within a second of it (at least 300 m), or flown past close by. s keeps the smallest
-- distance since this waypoint was selected (s.min = nil when a new one is).
function NAV.reached(s, rng, gs)
	s.min = math.min(s.min or rng, rng)
	return rng < math.max(300, gs) or (s.min < 2500 and rng > s.min + 200)
end

-- Altitude to fly to waypoint i (m above sea level). A landing point and a height above ground give no usable
-- altitude: then the last one before it counts, or 0 = stay at the present altitude.
function NAV.route_alt(route, i)
	for k = i, 1, -1 do
		local w = route[k]
		local kind = tostring(w.type or "") .. tostring(w.action or "") .. tostring(w.alt_type or "")
		local alt = tonumber(w.alt)
		if alt and alt > 100 and not kind:find("Land") and not kind:find("TakeOff") and not kind:find("RADIO") then return alt end
	end
	return 0
end

-- ILS approach: course over the ground (deg) and vertical speed (m/s) from the deviations NAV.ils returns. Turns onto
-- the localizer at up to 30 deg, stays level until the glide path comes down to the jet, then follows it.
function NAV.approach(d, g, rng, course, r_gs, gs)
	local off = rng * math.sin(math.rad(d))                       -- m, + = the course is to the right
	local trk = course + math.max(-30, math.min(30, math.deg(math.atan(off / 1200))))
	if not (g and r_gs) or math.abs(d) > 5 then return trk % 360, 0 end
	local path = -gs * math.tan(math.rad(NAV.GS_ANGLE))
	local high = r_gs * (math.tan(math.rad(g + NAV.GS_ANGLE)) - math.tan(math.rad(NAV.GS_ANGLE)))
	return trk % 360, math.max(1.8 * path, math.min(0, path - 0.15 * high))
end

-- Heading-up map projection (Systems/map.lua): position of point (pn, pe) seen from own position (n, e) with
-- heading hdg (deg), on a display where radius `ring` = range_m. Returns x (right), y (up), inside, distance.
function NAV.map_xy(n, e, pn, pe, hdg, range_m, ring)
	local brg, d = NAV.bearing_range(n, e, pn, pe)
	local rel = math.rad(NAV.relative(brg, hdg))
	local r = d / range_m * ring
	return r * math.sin(rel), r * math.cos(rel), d <= range_m, d
end
