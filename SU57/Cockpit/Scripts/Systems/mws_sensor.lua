-- Missile approach warning sensor: DCS's own optical missile detector (device class avMLWS). It sees the rocket motors
-- of missiles through the apertures below, with terrain in the way taken into account; no mission script tells it about
-- launches. These globals are its configuration. SU57_EFM.dll runs it and reads it out (Native.cpp), Systems/sensors.lua
-- shows the result. Stands in for the ultraviolet sensors 101KS-U of the real jet (coverage and range not public).
arcade = false                                  -- true would report every launch, seen or not
angular_velocity_threshold = math.rad(5)        -- rad/s: a missile coming at us hardly moves across the view
message_legth = 3                               -- (sic) the class reads this spelling
notify_delta = 5
message_table = { [0] = 0, 0, 0, 0, 0, 0, 0, 0 } -- no voice messages from the class itself

local function eye(x, y, z, az, el)             -- m in the model frame, deg
	return { position = { x = x, y = y, z = z }, orientation = { azimuth = math.rad(az), elevation = math.rad(el) }, field_of_view = math.rad(120) }
end
eyes = {
	eye(8.0, 0.0, 0.0, 0, 0), eye(-9.0, 0.2, 0.0, 180, 0),             -- ahead, behind
	eye(4.5, 0.2, 0.8, 90, 0), eye(4.5, 0.2, -0.8, -90, 0),            -- right, left
	eye(1.0, 1.0, 0.0, 0, 90), eye(3.0, -0.8, 0.0, 0, -90),            -- above, below
}
need_to_be_closed = true                        -- the script has done its work once the sensor is configured
