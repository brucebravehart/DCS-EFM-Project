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

-- Time to go (min) at ground speed gs (m/s); 0 when not moving.
function NAV.ete_min(range, gs)
	if gs < 1 then return 0 end
	return range / gs / 60
end
