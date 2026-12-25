-- Su-57 EFM configuration read by DCS (gear, mass properties, shake).
-- The gear follows the Community A-4E-C (Entry/Suspension.lua): shared settings as locals at the top, wheel damage
-- elements = the WHEEL_F / WHEEL_L / WHEEL_R damage cells (83 / 84 / 85, also in SU57.lua's Damage table and the
-- collision shells of Su-57.edm), leg inertia, friction and damping scaled from the A-4E-C to the Su-57's weight.
--
-- Wheel positions measured off photos (0.8.0; before, the wheelbase was too long and the track too narrow).
-- Loads: CG at x = 0 between the nose wheel (x 3.41) and the mains (x -2.58), so 43% on the nose and 28% on each
-- main; at 35 t (M_max) 148 kN nose, 98 kN per main. amortizer_static_force is a preload that must exceed that
-- load (A-4E-C mains: 1.3 x the load at max weight; ED EFM template: 202 kN per main on a Su-27).
--
-- pos is the TOP of the shock absorber, not the wheel: DCS hangs the amortizer (amortizer_max_length) and the wheel
-- (wheel_radius) below it. = wheel axle of SU57.lua (nose_gear_pos / main_gear_pos, where DCS spawns the jet,
-- ground at y = -2.10) + amortizer length. (The A-4E-C has no pos: its model animates the struts, args 1 / 6, so DCS
-- reads the geometry from it. Su-57.edm animates only the gear legs, so pos is given here, as in the ED template.)
-- Positions in the DCS model frame (x fwd, y up, z right), metres.

-- Nose gear
local NOSE_STROKE        = 0.45
local NOSE_STATIC_FORCE  = 205000.0    -- 1.4 x nose load at 35 t
local NOSE_SPRING, NOSE_SPRING_RATE = 2400000.0, 1
local NOSE_DAMPER        = 120000.0    -- extension; compression 0.75 x (A-4E-C ratio)

-- Main gear
local MAIN_STROKE        = 0.40
local MAIN_STATIC_FORCE  = 200000.0    -- 2 x main load at 35 t (hard landings)
local MAIN_SPRING, MAIN_SPRING_RATE = 50000.0, 3
local MAIN_DAMPER        = 150000.0    -- extension; compression 0.75 x (A-4E-C: 70 kN for an 11 t jet)
local MAIN_BRAKE_MOMENT  = 32000.0     -- N m at full brake (scaled by ED_FM_SUSPENSION_n_RELATIVE_BRAKE_MOMENT)
local DAMPER_COEFF       = 100.0       -- A-4E-C

-- Tyre friction (A-4E-C values)
local MAIN_FRICTION = { static = 1.00, side = 0.43, roll = 0.04, glide = 0.20 }
local NOSE_FRICTION = { static = 0.65, side = 0.55, roll = 0.05, glide = 0.60 }

local function main_gear(side, args)   -- side -1 left, +1 right
	return {
		mass = 250,
		pos  = { -2.58, -1.60 + MAIN_STROKE, 2.57 * side },
		damage_element    = args.cell,
		moment_of_inertia = { 100.0, 10.0, 100.0 },   -- leg
		self_attitude     = false,
		wheel_axle_offset = 0.0,
		yaw_limit         = 0.0,
		damper_coeff      = DAMPER_COEFF,
		allowable_hard_contact_length = 0.30,

		amortizer_min_length    = 0.0,
		amortizer_max_length    = MAIN_STROKE,
		amortizer_basic_length  = MAIN_STROKE,
		amortizer_reduce_length = MAIN_STROKE,
		amortizer_spring_force_factor      = MAIN_SPRING,
		amortizer_spring_force_factor_rate = MAIN_SPRING_RATE,
		amortizer_static_force  = MAIN_STATIC_FORCE,
		amortizer_direct_damper_force_factor = MAIN_DAMPER * 0.75,
		amortizer_back_damper_force_factor   = MAIN_DAMPER,

		anti_skid_installed = true,
		wheel_radius                 = 0.50,
		wheel_static_friction_factor = MAIN_FRICTION.static,
		wheel_side_friction_factor   = MAIN_FRICTION.side,
		wheel_roll_friction_factor   = MAIN_FRICTION.roll,
		wheel_glide_friction_factor  = MAIN_FRICTION.glide,
		wheel_damage_force_factor    = 650.0,
		wheel_damage_speed           = 200.0,
		wheel_moment_of_inertia      = 4.0,
		wheel_brake_moment_max       = MAIN_BRAKE_MOMENT,
		wheel_kz_factor              = 0.52,
		noise_k                      = 0.4,

		arg_post           = args.post,
		arg_amortizer      = args.amortizer,
		arg_wheel_rotation = args.rotation,
		arg_wheel_yaw      = -1,
		arg_wheel_damage   = args.damage_arg,
		collision_shell_name = args.shell,
	}
end

FM = {
	center_of_mass    = { 0.0, 0.0, 0.0 },                 -- x, y, z
	moment_of_inertia = { 45000, 290000, 260000, 0 },      -- Ix (roll), Iy (yaw), Iz (pitch), Ixy

	suspension = {
		{ -- Nose gear: castors, steered by the EFM (ED_FM_SUSPENSION_0_WHEEL_YAW)
			mass = 120,
			pos  = { 3.41, -1.75 + NOSE_STROKE, 0.00 },
			damage_element    = 83,                          -- WHEEL_F
			moment_of_inertia = { 10.0, 0.5, 10.0 },         -- leg
			self_attitude     = true,
			wheel_axle_offset = 0.12,
			yaw_limit         = math.rad(60.0),
			damper_coeff      = DAMPER_COEFF,
			allowable_hard_contact_length = 0.20,

			amortizer_min_length    = 0.0,
			amortizer_max_length    = NOSE_STROKE,
			amortizer_basic_length  = NOSE_STROKE,
			amortizer_reduce_length = NOSE_STROKE,
			amortizer_spring_force_factor      = NOSE_SPRING,
			amortizer_spring_force_factor_rate = NOSE_SPRING_RATE,
			amortizer_static_force  = NOSE_STATIC_FORCE,
			amortizer_direct_damper_force_factor = NOSE_DAMPER * 0.75,
			amortizer_back_damper_force_factor   = NOSE_DAMPER,

			anti_skid_installed = false,
			wheel_radius                 = 0.33,
			wheel_static_friction_factor = NOSE_FRICTION.static,
			wheel_side_friction_factor   = NOSE_FRICTION.side,
			wheel_roll_friction_factor   = NOSE_FRICTION.roll,
			wheel_glide_friction_factor  = NOSE_FRICTION.glide,
			wheel_damage_force_factor    = 450.0,
			wheel_damage_speed           = 200.0,
			wheel_moment_of_inertia      = 0.6,
			wheel_brake_moment_max       = 0.0,
			wheel_kz_factor              = 0.3,
			noise_k                      = 1.0,

			arg_post           = 0,
			arg_amortizer      = 1,
			arg_wheel_rotation = 76,
			arg_wheel_yaw      = 2,
			arg_wheel_damage   = 134,
			collision_shell_name = "WHEEL_F",
		},
		main_gear(-1, { cell = 84, post = 5, amortizer = 6, rotation = 77, damage_arg = 136, shell = "WHEEL_L" }),
		main_gear( 1, { cell = 85, post = 3, amortizer = 4, rotation = 78, damage_arg = 135, shell = "WHEEL_R" }),
	},

	disable_built_in_oxygen_system = true,

	-- view shake (scaled by ed_fm_get_shake_amplitude)
	minor_shake_ampl = 0.21,
	major_shake_ampl = 0.5,

	debugLine = "{M}:%1.3f {IAS}:%4.1f {AoA}:%2.1f {ny}:%2.1f {nx}:%1.2f {AoS}:%2.1f {mass}:%2.1f",
	record_enabled = false,
}
