-- S-70 Okhotnik: unarmed AI wingman that scouts for the Su-57 (roadmap AV-20). Not flyable. Figures are estimates from public
-- sources (span about 20 m, length about 14 m, one AL-41F1-class engine, about 1000 km/h); little is published.
-- Laid out like the stock AI drones (WingLoong-I, MQ-9). Model: tools/drone. Orders: Missions/Scripts/s70_wingman.lua.
S70 = {
	Name = "S-70", DisplayName = _("S-70 Okhotnik"), DisplayNameShort = "S-70",
	Picture = "S-70.png",
	Rate = 40,
	Shape = "su57_s70",
	shape_table_data = {
		{ name = "su57_s70", file = "su57_s70", life = 18, vis = 3, desrt = "self", fire = { 300, 2 }, username = "S-70",
		  index = WSTYPE_PLACEHOLDER, classname = "lLandPlane", positioning = "BYNORMAL", drawonmap = true },
	},
	WorldID     = WSTYPE_PLACEHOLDER,
	mapclasskey = "P0091000023",
	attribute   = { wsType_Air, wsType_Airplane, wsType_Battleplane, WSTYPE_PLACEHOLDER, "Battleplanes", "UAVs" },
	Countries   = { "Russia", "CJTF Red", "CJTF Blue", "USAF Aggressors" },
	country_of_origin = "RUS",

	M_empty = 11000, M_nominal = 17000, M_max = 22000, M_fuel_max = 8000,
	H_max = 13000, average_fuel_consumption = 0.25, CAS_min = 65, V_opt = 230, V_take_off = 75, V_land = 70,
	V_max_sea_level = 278, V_max_h = 278, Vy_max = 60, Mach_max = 0.92,
	Ny_min = -1, Ny_max = 4, Ny_max_e = 4, AOA_take_off = 0.14, bank_angle_max = 60,
	has_afteburner = false, has_speedbrake = false, has_differential_stabilizer = false,

	-- gear as in tools/drone/s70_shape.py (GEAR)
	nose_gear_pos = { 3.35, -2.15, 0 }, main_gear_pos = { -1.95, -2.15, 2.05 },
	nose_gear_amortizer_direct_stroke = 0, nose_gear_amortizer_reversal_stroke = 0, nose_gear_amortizer_normal_weight_stroke = 0,
	main_gear_amortizer_direct_stroke = 0, main_gear_amortizer_reversal_stroke = 0, main_gear_amortizer_normal_weight_stroke = 0,
	nose_gear_wheel_diameter = 0.62, main_gear_wheel_diameter = 0.94, tand_gear_max = 0.577,

	wing_area = 116, wing_span = 19.4, wing_type = 0, length = 14.1, height = 3.5, flaps_maneuver = 0.5,
	thrust_sum_max = 9000, thrust_sum_ab = 9000, range = 5000,
	RCS = 0.1, IR_emission_coeff = 0.3, IR_emission_coeff_ab = 0,
	wing_tip_pos = { -5.2, -0.1, 9.6 }, brakeshute_name = 0,
	stores_number = 0, singleInFlight = true,
	detection_range_max = 150, radar_can_see_ground = true,

	engines_count = 1,
	engines_nozzles = { [1] = { pos = { -7.1, 0.10, 0 }, elevation = 0, diameter = 0.95, exhaust_length_ab = 0.5, exhaust_length_ab_K = 0, smokiness_level = 0.05 } },
	crew_members = {},                 -- as the stock drones
	fires_pos = { [1] = { -0.5, 0.3, 0 }, [2] = { -1.5, 0, -2.5 }, [3] = { -1.5, 0, 2.5 }, [4] = { -6.5, 0.1, 0 }, [5] = { -5.0, 0.2, 0 } },
	CanopyGeometry = makeAirplaneCanopyGeometry(LOOK_BAD, LOOK_BAD, LOOK_BAD),

	-- Sensor names must exist in DCS: the radar DCS gives the Su-30 / our AI Su-57, and the cameras of the stock MQ-9.
	Sensors = { RADAR = "N-011M", OPTIC = { "RQ-1 Predator CAM", "RQ-1 Predator FLIR" }, RWR = "Abstract RWR" },
	HumanRadio = { frequency = 127.5, modulation = MODULATION_AM },
	EPLRS = true,                      -- shares what it sees, like the stock drones

	Tasks = { aircraft_task(Reconnaissance) },
	DefaultTask = aircraft_task(Reconnaissance),
	Pylons = {},

	SFM_Data = {
		aerodynamics = {
			Cy0 = 0, Mzalfa = 4.4, Mzalfadt = 0.8, kjx = 2.3, kjz = 0.00125, Czbe = -0.010,
			cx_gear = 0.015, cx_flap = 0.020, cy_flap = 0.15, cx_brk = 0.030,
			table_data = {
			--    M    Cx0    Cya    B      B4     Omxmax Aldop Cymax
				{ 0.0, 0.0095, 0.052, 0.095, 0.010, 0.8, 18, 0.95 },
				{ 0.4, 0.0095, 0.054, 0.095, 0.010, 1.5, 18, 0.95 },
				{ 0.7, 0.0098, 0.058, 0.098, 0.012, 1.5, 16, 0.85 },
				{ 0.8, 0.0108, 0.060, 0.102, 0.015, 1.4, 14, 0.75 },
				{ 0.9, 0.0180, 0.060, 0.120, 0.030, 1.2, 11, 0.60 },
				{ 1.0, 0.0450, 0.055, 0.180, 0.060, 0.8,  8, 0.45 },
			},
		},
		engine = {
			Nmg = 66, MinRUD = 0, MaxRUD = 1, MaksRUD = 1, ForsRUD = 1, typeng = 0,
			hMaxEng = 16, dcx_eng = 0.0080, cemax = 0.69, cefor = 0.69, dpdh_m = 4000, dpdh_f = 4000,
			table_data = {
			--    M    Pmax   Pfor  (N, sea level)
				{ 0.0, 88000, 88000 }, { 0.4, 81000, 81000 }, { 0.8, 82000, 82000 }, { 1.0, 80000, 80000 },
			},
		},
	},

	-- Cells must match the collision shells of su57_s70-collision.edm (SHELLS in tools/drone/build_s70.py).
	Damage = {
		[0]  = { critical_damage = 3 }, [82] = { critical_damage = 6 }, [55] = { critical_damage = 4 },
		[35] = { critical_damage = 6, deps_cells = { 23 } }, [36] = { critical_damage = 6, deps_cells = { 24 } },
		[23] = { critical_damage = 4 }, [24] = { critical_damage = 4 },
		[83] = { critical_damage = 3 }, [84] = { critical_damage = 3 }, [85] = { critical_damage = 3 },
	},
	DamageParts = {},
	net_animation = { 0, 3, 5, 11, 12, 190, 191, 192, 193 },
	lights_data = { typename = "collection", lights = {
		[1] = { typename = "collection", lights = { { typename = "argnatostrobelight", argument = 193, period = 1.2, phase_shift = 0 } } },
		[2] = {},
		[3] = { typename = "collection", lights = { { typename = "argumentlight", argument = 190 }, { typename = "argumentlight", argument = 191 }, { typename = "argumentlight", argument = 192 } } },
		[4] = {}, [5] = {}, [6] = {}, [7] = {},
	} },
}

add_aircraft(S70)
