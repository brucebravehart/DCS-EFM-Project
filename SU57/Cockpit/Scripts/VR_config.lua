-- VR hand controllers: grab the centre stick and the throttle with the VR hands (DCS VR_capture, same structure as
-- the Community A-4E-C). Stick args 231 / 232 and throttle arg 233 are the cockpit model's
-- (tools/cockpit/build_cockpit.py); THROTTLE_HANDLE is the connector on the throttle grip.
VR_capture =
{
	stick =
	{
		range_roll  = math.rad(14.0),   -- = R14 in build_stick: full deflection of the modelled stick
		range_pitch = math.rad(14.0),

		left_turn  = { 0, 0, 0 },
		left_shift = { -0.06, 0.04, -0.01 },

		right_turn  = { 0, 0, 180 },
		right_shift = { -0.06, -0.04, -0.01 },
	},
	throttle =
	{
		arg       = 233,
		connector = "THROTTLE_HANDLE",

		left_turn  = { -20, 0, 90 },
		left_shift = { -0.08, 0.0, 0.02 },

		right_turn  = { -20, 0, 90 },
		right_shift = { -0.08, 0.0, 0.02 },
	},
}
