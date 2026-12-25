-- Cockpit and external view settings for the Su-57.
ViewSettings = {
	Cockpit = {
		[1] = {
			CockpitLocalPoint      = { 5.35, 0.88, 0.00 },   -- = cockpit_local_point (mainpanel_init.lua); moving it moves
			                                                  -- the cockpit model with the camera, so head height is set by EYE_UP below
			CameraViewAngleLimits  = { 20.0, 140.0 },
			CameraAngleRestriction = { false, 90.0, 0.5 },
			CameraAngleLimits      = { 200, -90.0, 90.0 },
			EyePoint               = { 0.05, 0.10, 0.00 },
			ShoulderSize           = 0.25,
			Allow360rotation       = false,
			limits_6DOF            = { x = { -0.30, 0.45 }, y = { -0.30, 0.30 }, z = { -0.25, 0.25 }, roll = 90.0 },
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

-- Snap views. DCS gives the slots fixed meanings (Config/View/SnapViewsDefault.lua, Community A-4E-C Views.lua):
-- 1-10 the num-pad snap views, 11 / 12 left / right mirror, 13 the DEFAULT view the camera starts in,
-- 14 the default view in VR. hAngle > 0 looks left, vAngle > 0 looks up, viewAngle is the field of view.
-- The HUD centre is level with the eye (tools/cockpit/layout.py), so the default view looks slightly down
-- (3 deg) so the whole HUD sits in the upper middle of the screen with the MFIs below.
-- EYE_UP: head raised so the eye is level with the HUD centre and the boresight (where the collimated symbols sit)
-- runs through the combiner. Measured in DCS: without it the HUD centre was 7.4 deg above the eye, ~0.57 m ahead.
-- Same mechanism as the Community A-4E-C snap views (y_trans, metres).
-- 0.9.0: the new cockpit has its HUD 9 cm higher (layout.HUD_Y 0.098 -> 0.188), so the head went up by the same 9 cm.
local EYE_UP = 0.19                -- 0.075 measured + 0.09, +2.5 cm by user preference (HUD a bit lower in view)
local function snap(h, p, a) return { viewAngle = a or 75, hAngle = h, vAngle = p, x_trans = 0, y_trans = EYE_UP, z_trans = 0, rollAngle = 0 } end
SnapViews = {
	[1] = {
		[1]  = snap(  0, -26, 65),   -- forward and down
		[2]  = snap( 45, -35, 40),   -- left console
		[3]  = snap(  0, -48, 40),   -- main panel / MFIs
		[4]  = snap(-45, -35, 40),   -- right console
		[5]  = snap(  0, -10, 35),   -- HUD, zoomed
		[6]  = snap(  0,  -8, 35),   -- straight ahead, zoomed
		[7]  = snap(  0, -10, 35),   -- HUD, zoomed
		[8]  = snap( 70, -11, 69),   -- left
		[9]  = snap(  0,  30, 69),   -- up
		[10] = snap(-70, -11, 69),   -- right
		[11] = snap( 20,   8, 70),   -- left mirror
		[12] = snap(-20,   8, 70),   -- right mirror
		[13] = snap(  0,  -3, 75),   -- default view (start): HUD centred just above the middle of the screen
		[14] = snap(  0,  -3, 75),   -- default view, VR
	},
}
