-- Free-fall bomb trajectory for the CCIP pipper (roadmap HUD-8). Pure maths, no DCS calls, so
-- tools/check/ballistics_test.py can run it offline. DCS world axes: x north, y up, z east; metres, seconds.
BALL = BALL or {}

-- Drag data: mass (kg), caliber (m), cx = subsonic drag coefficient on the caliber area. Compared with ED's own
-- characteristic fall times, the subsonic drag of the stock bombs is the 4th cx_coeff value: 0.14 Mk-82 family,
-- 0.168 FAB-250M-62 and most streamlined bombs, 0.236 older blunt ones. The FAB figures in DCS itself are not in a
-- readable file, so the two below are by type (M62 streamlined, plain FAB-250 blunt); masses / calibers are public.
BALL.BOMBS = {
	FAB500 = { mass = 506, caliber = 0.40, cx = 0.168 },
	FAB250 = { mass = 250, caliber = 0.325, cx = 0.236 },
}

local G = 9.80665

-- ISA air density (kg/m3) and speed of sound (m/s)
function BALL.air(h)
	local T = 288.15 - 0.0065 * math.max(0, math.min(h, 11000))
	local rho = 1.225 * (T / 288.15) ^ 4.2559
	if h > 11000 then rho = rho * math.exp(-(h - 11000) / 6341.6) end
	return rho, 20.0468 * math.sqrt(T)
end

local function drag(b, h, v)                         -- deceleration per unit of speed (1/s)
	local rho, a = BALL.air(h)
	local rise = math.max(0, math.min(1, (v / a - 0.85) / 0.3))          -- transonic drag rise (estimate)
	return 0.5 * rho * v * (b.cx + 0.3 * rise) * math.pi * b.caliber ^ 2 / 4 / b.mass
end

-- Impact point of bomb b released at (x, y, z) with velocity (vx, vy, vz). ground(x, z) gives the terrain height.
-- Returns x, y, z, time of fall; nil when it does not land within t_max.
function BALL.impact(b, x, y, z, vx, vy, vz, ground, dt, t_max)
	dt, t_max = dt or 0.2, t_max or 90
	local t = 0
	while t < t_max do
		-- midpoint rule
		local k = drag(b, y, math.sqrt(vx * vx + vy * vy + vz * vz))
		local mx, my, mz = vx - k * vx * dt / 2, vy - (G + k * vy) * dt / 2, vz - k * vz * dt / 2
		local k2 = drag(b, y + vy * dt / 2, math.sqrt(mx * mx + my * my + mz * mz))
		local nx, ny, nz = x + mx * dt, y + my * dt, z + mz * dt
		local h = ground(nx, nz)
		if ny <= h then
			local above = y - ground(x, z)
			local f = above / math.max(1e-6, above + h - ny)         -- where the last step crosses the ground
			f = math.max(0, math.min(1, f))
			return x + (nx - x) * f, y + (ny - y) * f, z + (nz - z) * f, t + dt * f
		end
		x, y, z = nx, ny, nz
		vx, vy, vz = vx - k2 * mx * dt, vy - (G + k2 * my) * dt, vz - k2 * mz * dt
		t = t + dt
	end
	return nil
end

-- World offset (north, up, east) -> angles seen from the cockpit: azimuth (+ right) and elevation (+ up) from the
-- aircraft axis, radians. hdg, pitch, roll in degrees (roll + = right wing down).
function BALL.to_body(dn, du, de, hdg, pitch, roll)
	local atan2 = math.atan2 or math.atan                  -- DCS is Lua 5.1; 5.3+ (offline test) has atan(y, x)
	local h, p, r = math.rad(hdg), math.rad(pitch), math.rad(roll)
	local fwd, right = dn * math.cos(h) + de * math.sin(h), de * math.cos(h) - dn * math.sin(h)
	local f = fwd * math.cos(p) + du * math.sin(p)
	local u = du * math.cos(p) - fwd * math.sin(p)
	local rr = right * math.cos(r) - u * math.sin(r)
	local uu = u * math.cos(r) + right * math.sin(r)
	return atan2(rr, f), atan2(uu, math.sqrt(f * f + rr * rr))
end
