-- Cockpit and external view settings for the Su-57.
ViewSettings = {
	Cockpit = {
		[1] = {
			CockpitLocalPoint      = { 5.35, 0.88, 0.00 },   -- = cockpit_local_point (mainpanel_init.lua)
			CameraViewAngleLimits  = { 20.0, 140.0 },
			CameraAngleRestriction = { false, 90.0, 0.5 },
			CameraAngleLimits      = { 200, -90.0, 90.0 },
			EyePoint               = { 0.05, 0.10, 0.00 },
			ShoulderSize           = 0.25,
			Allow360rotation       = false,
			limits_6DOF            = { x = { -0.30, 0.45 }, y = { -0.30, 0.20 }, z = { -0.25, 0.25 }, roll = 90.0 },
		},
	},
	Chase = {
		LocalPoint = { -10.0, 3.0, 0.0 },
		AnglesDefault = { 180.0, -8.0 },
	},
	Arcade = {
		LocalPoint = { -21.5, 6.0, 0.0 },
		AnglesDefault = { 0.0, -8.0 },
	},
}

-- Default snap views (Num-pad). Same entry repeated for all 13 slots.
local function snap(h, p, a) return { viewAngle = a or 75, hAngle = h, vAngle = p, x_trans = 0, y_trans = 0, z_trans = 0, rollAngle = 0 } end
SnapViews = {
	[1] = {
		snap(  0,  -8), snap( 45, -20), snap(  0, -20), snap(-45, -20), snap( 90, -8),
		snap(  0,  -8, 70), snap(-90, -8), snap( 45, 10), snap( 0, 25), snap(-45, 10),
		snap(  0, -12, 50), snap(130,  5), snap(-130, 5),
	},
}
