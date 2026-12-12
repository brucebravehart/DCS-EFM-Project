-- N036 "Byelka" radar: DCS's built-in simple radar (avSimpleRadar) does the detection and the single-target track
-- that guides radar missiles. Systems/radar.lua drives it through cockpit parameters (cursor, scan zone, lock).
-- The device reads the `perfomance` table below (DCS's own spelling); the same class and table layout are used by
-- the Su-35S community mod (pattern only, nothing copied). Values are ours, from the published N036 data:
-- nose X-band AESA (N036-1-01) +-60 deg, plus the two cheek X-band arrays (N036B-1-01) that widen the field of
-- regard to about +-120 deg; 400 km instrumented range. Detection of a given target still follows DCS's radar model
-- (target RCS, aspect, clutter), the same for every radar in DCS.
dofile(LockOn_Options.script_path .. "Systems/common.lua")

local dev = GetSelf()
update_time_step = 0.05
device_timer_dt  = 0.05
make_default_activity(update_time_step)

perfomance = {
	roll_compensation_limits  = { math.rad(-180), math.rad(180) },
	pitch_compensation_limits = { math.rad(-60), math.rad(60) },
	tracking_azimuth          = { -math.rad(120), math.rad(120) },   -- nose + cheek arrays
	tracking_elevation        = { -math.rad(60), math.rad(60) },
	scan_volume_azimuth       = math.rad(240),                       -- full width (left + right)
	scan_volume_elevation     = math.rad(80),
	scan_beam                 = math.rad(90),
	scan_speed                = math.rad(360),                       -- electronic scan: fast
	max_available_distance    = 400000.0,
	dead_zone                 = 300.0,
	ground_clutter = {                                               -- spot RCS = A + B * random + C * random
		sea          = { 0, 0, 0 },
		land         = { 0, 2, 2 },
		artificial   = { 1, 4, 4 },
		rays_density = 0.1,
		max_distance = 80000,
	},
}

function update()
	try(dev, "set_power", getp("RADAR_TX") > 0.5)
end

need_to_be_closed = false
