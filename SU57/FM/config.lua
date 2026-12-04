-- Su-57 EFM configuration read by DCS (gear, mass properties, shake).
-- Gear sized for 25 t: main struts ~105 kN static each, nose ~32 kN (docs/DESIGN_REPORT.md section 4).
-- Positions in the DCS model frame (x fwd, y up, z right), metres. Must match SU57.lua gear positions.

FM = {
	center_of_mass    = { 0.0, 0.0, 0.0 },                 -- x, y, z
	moment_of_inertia = { 45000, 290000, 260000, 0 },      -- Ix (roll), Iy (yaw), Iz (pitch), Ixy

	suspension = {
		{ -- Nose gear
			mass = 120,
			pos  = { 5.60, -1.75, 0.00 },
			damage_element = 0,
			self_attitude  = true,          -- castors; steering comes from the EFM (ED_FM_SUSPENSION_0_WHEEL_YAW)
			wheel_axle_offset = 0.12,
			yaw_limit      = math.rad(60.0),
			damper_coeff   = 300.0,
			allowable_hard_contact_length = 0.20,

			amortizer_max_length    = 0.45,
			amortizer_basic_length  = 0.45,
			amortizer_reduce_length = 0.40,
			amortizer_spring_force_factor      = 1.2e6,
			amortizer_spring_force_factor_rate = 1,
			amortizer_static_force  = 32000.0,
			amortizer_direct_damper_force_factor = 45000,
			amortizer_back_damper_force_factor   = 30000,

			anti_skid_installed = false,
			wheel_radius                 = 0.33,
			wheel_static_friction_factor = 0.75,
			wheel_side_friction_factor   = 0.85,
			wheel_roll_friction_factor   = 0.025,
			wheel_glide_friction_factor  = 0.30,
			wheel_damage_force_factor    = 450.0,
			wheel_damage_speed           = 120,
			wheel_moment_of_inertia      = 0.25,
			wheel_brake_moment_max       = 0.0,

			arg_post           = 0,
			arg_amortizer      = 1,
			arg_wheel_rotation = 76,
			arg_wheel_yaw      = 2,
			arg_wheel_damage   = 134,
			collision_shell_name = "WHEEL_F",
		},
		{ -- Left main gear
			mass = 250,
			pos  = { -1.20, -1.65, -1.65 },
			damage_element = 3,
			self_attitude  = false,
			wheel_axle_offset = 0.25,
			yaw_limit      = math.rad(0.0),
			damper_coeff   = 250.0,
			allowable_hard_contact_length = 0.30,

			amortizer_max_length    = 0.40,
			amortizer_basic_length  = 0.40,
			amortizer_reduce_length = 0.36,
			amortizer_spring_force_factor      = 5.0e6,
			amortizer_spring_force_factor_rate = 2,
			amortizer_static_force  = 105000.0,
			amortizer_direct_damper_force_factor = 120000,
			amortizer_back_damper_force_factor   = 80000,

			anti_skid_installed = true,
			wheel_radius                 = 0.45,
			wheel_static_friction_factor = 0.75,
			wheel_side_friction_factor   = 0.90,
			wheel_roll_friction_factor   = 0.025,
			wheel_glide_friction_factor  = 0.30,
			wheel_damage_force_factor    = 650.0,
			wheel_damage_speed           = 120,
			wheel_moment_of_inertia      = 1.2,
			wheel_brake_moment_max       = 32000.0,   -- N m; scaled by ED_FM_SUSPENSION_1_RELATIVE_BRAKE_MOMENT

			arg_post           = 5,
			arg_amortizer      = 6,
			arg_wheel_rotation = 77,
			arg_wheel_yaw      = -1,
			arg_wheel_damage   = 136,
			collision_shell_name = "WHEEL_L",
		},
		{ -- Right main gear
			mass = 250,
			pos  = { -1.20, -1.65, 1.65 },
			damage_element = 5,
			self_attitude  = false,
			wheel_axle_offset = 0.25,
			yaw_limit      = math.rad(0.0),
			damper_coeff   = 250.0,
			allowable_hard_contact_length = 0.30,

			amortizer_max_length    = 0.40,
			amortizer_basic_length  = 0.40,
			amortizer_reduce_length = 0.36,
			amortizer_spring_force_factor      = 5.0e6,
			amortizer_spring_force_factor_rate = 2,
			amortizer_static_force  = 105000.0,
			amortizer_direct_damper_force_factor = 120000,
			amortizer_back_damper_force_factor   = 80000,

			anti_skid_installed = true,
			wheel_radius                 = 0.45,
			wheel_static_friction_factor = 0.75,
			wheel_side_friction_factor   = 0.90,
			wheel_roll_friction_factor   = 0.025,
			wheel_glide_friction_factor  = 0.30,
			wheel_damage_force_factor    = 650.0,
			wheel_damage_speed           = 120,
			wheel_moment_of_inertia      = 1.2,
			wheel_brake_moment_max       = 32000.0,

			arg_post           = 3,
			arg_amortizer      = 4,
			arg_wheel_rotation = 78,
			arg_wheel_yaw      = -1,
			arg_wheel_damage   = 135,
			collision_shell_name = "WHEEL_R",
		},
	},

	disable_built_in_oxygen_system = true,

	-- view shake (scaled by ed_fm_get_shake_amplitude)
	minor_shake_ampl = 0.21,
	major_shake_ampl = 0.5,

	debugLine = "{M}:%1.3f {IAS}:%4.1f {AoA}:%2.1f {ny}:%2.1f {nx}:%1.2f {AoS}:%2.1f {mass}:%2.1f",
	record_enabled = false,
}
