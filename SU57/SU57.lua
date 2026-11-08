-- Su-57 aircraft definition. Numbers match SU57_EFM/src/Data.h (open sources + estimates).
-- The EFM (SU57_EFM.dll) flies the human aircraft; SFM_Data below is only used by AI.

-- External model. No Su-57.edm exists yet (see SU57_REPORT.md, section 8), so a stock shape is used
-- as a stand-in so the aircraft can be spawned and the FM tested. When Shapes/Su-57.edm is exported,
-- set SHAPE = "Su-57". Draw args of the stand-in do not match the table in the report.
local SHAPE = "su-27"

local function wing_store(clsids)
	local t = {}
	for i, c in ipairs(clsids) do t[i] = { CLSID = c } end
	return t
end

local W = SU57_W
local AA_WING_OUT = wing_store({ W.R77M.clsid })
local WING_MID    = wing_store({ W.R77M.clsid, W.R37M.clsid, W.KH69.clsid, W.KAB500S.clsid })
local WING_IN     = wing_store({ W.R77M.clsid, W.R37M.clsid, W.KH58USHK.clsid, W.KH59MK2.clsid, W.KH69.clsid, W.KAB500S.clsid })
local MAIN_BAY    = wing_store({ W.R77M.clsid, W.KH59MK2.clsid, W.KH69.clsid, W.KAB500S.clsid })
local SIDE_BAY    = wing_store({ W.R74M2.clsid })

-- pylon(number, type, x, y, z, params, launchers). Positions in the model frame (x fwd, y up, z right).
local function st(n, x, y, z, launchers)
	return pylon(n, 0, x, y, z, { use_full_connector_position = true, connector = "Pylon" .. n }, launchers)
end

SU57 = {
	Name             = 'Su-57',
	DisplayName      = _('Su-57'),
	DisplayNameShort = _('Su-57'),
	ViewSettings     = ViewSettings,

	HumanCockpit     = true,
	HumanCockpitPath = current_mod_path .. '/Cockpit/',

	Shape = SHAPE,
	shape_table_data = {
		{ file = SHAPE, life = 20, vis = 3, desrt = 'su-27-oblomok', fire = { 300, 2 }, username = 'Su-57',
		  index = WSTYPE_PLACEHOLDER, classname = "lLandPlane", positioning = "BYNORMAL", drawonmap = true },
		{ name = "su-27-oblomok", file = "su-27-oblomok", fire = { 240, 2 } },
	},

	mapclasskey = "P0091000024",
	attribute   = { wsType_Air, wsType_Airplane, wsType_Fighter, WSTYPE_PLACEHOLDER, "Multirole fighters", "Refuelable" },
	Categories  = { "{78EFB7A2-FD52-4b57-A6A6-3BF0E1D6555F}", "Interceptor" },

	-- Mass (kg)
	M_empty    = 18500,
	M_nominal  = 25000,
	M_max      = 35000,
	M_fuel_max = 10300,
	H_max      = 20000,
	average_fuel_consumption = 0.30,
	CAS_min    = 56,
	V_opt      = 250,
	V_take_off = 75,
	V_land     = 72,
	has_afteburner  = true,
	has_speedbrake  = true,
	has_differential_stabilizer = true,
	radar_can_see_ground = true,

	-- Gear (model frame) - matches FM/config.lua
	nose_gear_pos              = { 5.60, -1.75, 0.00 },
	nose_gear_amortizer_direct_stroke    = 0,
	nose_gear_amortizer_reversal_stroke  = -0.25,
	nose_gear_amortizer_normal_weight_stroke = -0.12,
	nose_gear_wheel_diameter   = 0.66,
	main_gear_pos              = { -1.20, -1.65, 2.20 },
	main_gear_amortizer_direct_stroke    = 0,
	main_gear_amortizer_reversal_stroke  = -0.25,
	main_gear_amortizer_normal_weight_stroke = -0.12,
	main_gear_wheel_diameter   = 0.90,
	tand_gear_max  = 0.58,
	AOA_take_off   = 0.17,

	stores_number   = 12,
	bank_angle_max  = 85,
	Ny_min          = -3.0,
	Ny_max          = 9.0,
	Ny_max_e        = 9.0,
	V_max_sea_level = 389,     -- m/s, M1.25 at SL (report section 6)
	V_max_h         = 627,     -- m/s, M2.13 at 11 km
	wing_area       = 78.8,
	wing_span       = 14.1,
	wing_type       = 0,
	thrust_sum_max  = 18000,   -- kgf, 2 x 88.3 kN
	thrust_sum_ab   = 29000,   -- kgf, 2 x 142.2 kN
	Vy_max          = 330,
	length          = 20.1,
	height          = 4.6,
	flaps_maneuver  = 0.5,
	Mach_max        = 2.25,
	range           = 3500,
	RCS             = 0.3,
	IR_emission_coeff    = 0.6,
	IR_emission_coeff_ab = 3.0,
	detection_range_max  = 250,
	crew_size  = 1,
	is_tanker  = false,
	tanker_type = 2,           -- probe
	air_refuel_receptacle_pos = { 7.6, 1.1, -0.6 },
	wing_tip_pos = { -3.6, 0.15, 7.05 },

	engines_count   = 2,
	engines_nozzles = {
		[1] = { pos = { -8.60, -0.15, -1.55 }, elevation = 0, diameter = 1.10, exhaust_length_ab = 7.0, exhaust_length_ab_K = 0.76, smokiness_level = 0.05 },
		[2] = { pos = { -8.60, -0.15,  1.55 }, elevation = 0, diameter = 1.10, exhaust_length_ab = 7.0, exhaust_length_ab_K = 0.76, smokiness_level = 0.05 },
	},

	crew_members = {
		[1] = { ejection_seat_name = 17, drop_canopy_name = 41, pos = { 6.6, 1.15, 0 }, canopy_pos = { 6.6, 1.15, 0 } },
	},

	fires_pos = {
		[1] = { -0.5, 0.2, 0 },
		[2] = { -1.0, 0.0, -2.6 },
		[3] = { -1.0, 0.0,  2.6 },
		[4] = { -7.5, -0.1, -1.55 },
		[5] = { -7.5, -0.1,  1.55 },
	},

	-- Countermeasures
	passivCounterm = {
		CMDS_Edit = true,
		SingleChargeTotal = 192,
		chaff = { default = 96, increment = 24, chargeSz = 1 },
		flare = { default = 96, increment = 24, chargeSz = 1 },
	},
	chaff_flare_dispenser = {
		[1] = { dir = { 0, -1, -1 }, pos = { -4.5, -0.30, -0.60 } },
		[2] = { dir = { 0, -1,  1 }, pos = { -4.5, -0.30,  0.60 } },
	},

	-- AI sensors: stock stand-ins until N036 / 101KS are modelled (report section 8).
	Sensors = { RADAR = "N-019M", IRST = "OLS-27", RWR = "Abstract RWR" },
	Countermeasures = { ECM = "AN/ALQ-135" },
	HumanRadio = { frequency = 124.0, editable = true, minFrequency = 100.000, maxFrequency = 400.000, modulation = MODULATION_AM },

	Guns = {
		gun_mount("GSh_30_1", { count = 150 }, {
			muzzle_pos_connector = "Gun_point",
			muzzle_pos = { 5.10, 0.55, -0.95 },
			ejector_pos_connector = "Gun_point",
			supply_position = { 3.5, 0.3, -0.7 },
		}),
	},
	ammo_type = { _("HE-T / AP-T"), _("HE-T") },

	-- 12 stations: 6 wing, 2 side bays (R-74M2), 4 main bays.
	Pylons = {
		st(1,  -2.80, -0.25, -6.10, AA_WING_OUT),  -- left wing outer
		st(2,  -1.90, -0.30, -4.60, WING_MID),     -- left wing mid
		st(3,  -0.90, -0.40, -3.20, WING_IN),      -- left wing inner
		st(4,   2.60, -0.25, -1.75, SIDE_BAY),     -- left side bay (LERX root)
		st(5,   0.60, -0.95, -0.45, MAIN_BAY),     -- main bay front left
		st(6,  -2.20, -0.95, -0.45, MAIN_BAY),     -- main bay rear left
		st(7,  -2.20, -0.95,  0.45, MAIN_BAY),     -- main bay rear right
		st(8,   0.60, -0.95,  0.45, MAIN_BAY),     -- main bay front right
		st(9,   2.60, -0.25,  1.75, SIDE_BAY),     -- right side bay
		st(10, -0.90, -0.40,  3.20, WING_IN),
		st(11, -1.90, -0.30,  4.60, WING_MID),
		st(12, -2.80, -0.25,  6.10, AA_WING_OUT),
	},

	Tasks = {
		aircraft_task(CAP), aircraft_task(Escort), aircraft_task(FighterSweep), aircraft_task(Intercept),
		aircraft_task(SEAD), aircraft_task(CAS), aircraft_task(GroundAttack), aircraft_task(PinpointStrike),
		aircraft_task(AntishipStrike),
	},
	DefaultTask = aircraft_task(CAP),

	-- AI flight model, built from the same numbers as the EFM (Data.h).
	SFM_Data = {
		aerodynamics = {
			Cy0 = 0, Mzalfa = 4.6, Mzalfadt = 0.8, kjx = 2.6, kjz = 0.00125, Czbe = -0.016,
			cx_gear = 0.028, cx_flap = 0.030, cy_flap = 0.28, cx_brk = 0.070,
			table_data = {
			--   M     Cx0     Cya     B      B4    Omxmax Aldop Cymax
				{0.0,  0.0195, 0.0529, 0.150, 0.032, 2.0, 26, 1.48},
				{0.2,  0.0195, 0.0545, 0.150, 0.032, 3.0, 26, 1.48},
				{0.4,  0.0195, 0.0559, 0.151, 0.032, 4.1, 26, 1.48},
				{0.6,  0.0195, 0.0559, 0.151, 0.032, 4.1, 26, 1.40},
				{0.8,  0.0200, 0.0602, 0.152, 0.032, 4.1, 24, 1.30},
				{0.9,  0.0225, 0.0612, 0.160, 0.035, 4.0, 22, 1.20},
				{0.95, 0.0290, 0.0620, 0.170, 0.040, 3.8, 20, 1.10},
				{1.0,  0.0380, 0.0610, 0.190, 0.050, 3.6, 18, 1.00},
				{1.1,  0.0430, 0.0593, 0.215, 0.060, 3.4, 16, 0.95},
				{1.2,  0.0425, 0.0570, 0.232, 0.070, 3.2, 15, 0.90},
				{1.5,  0.0395, 0.0506, 0.280, 0.090, 2.8, 14, 0.80},
				{2.0,  0.0360, 0.0384, 0.360, 0.120, 2.2, 12, 0.70},
				{2.4,  0.0350, 0.0349, 0.420, 0.140, 1.8, 10, 0.60},
			},
		},
		engine = {
			Nmg = 66, MinRUD = 0, MaxRUD = 1, MaksRUD = 0.8, ForsRUD = 0.82, typeng = 1,
			hMaxEng = 20, dcx_eng = 0.0124, cemax = 0.69, cefor = 1.9, dpdh_m = 5800, dpdh_f = 9000,
			table_data = {
			--   M    Pmax    Pfor   (N, both engines, sea level)
				{0.0, 176600, 284400},
				{0.4, 162470, 290090},
				{0.8, 167770, 327060},
				{1.2, 185430, 355500},
				{1.6, 185430, 398160},
				{2.0, 150110, 375410},
				{2.2, 123620, 327060},
				{2.5,  70640, 312840},
			},
		},
	},

	-- Damage elements used by the EFM (ed_fm_on_damage): wings 23/29/35 L, 24/30/36 R,
	-- tail 53-56, engines 13/17/103 L, 14/18/104 R.
	Damage = {
		[0]   = { critical_damage = 5,  args = { 146 } },  -- nose
		[3]   = { critical_damage = 8,  args = { 65 } },   -- cockpit
		[13]  = { critical_damage = 6,  args = { 166 } },  [14]  = { critical_damage = 6, args = { 167 } },
		[17]  = { critical_damage = 6,  args = { 168 } },  [18]  = { critical_damage = 6, args = { 169 } },
		[23]  = { critical_damage = 10, args = { 223 }, deps_cells = { 29, 35 } },
		[24]  = { critical_damage = 10, args = { 213 }, deps_cells = { 30, 36 } },
		[29]  = { critical_damage = 7,  args = { 224 }, deps_cells = { 35 } },
		[30]  = { critical_damage = 7,  args = { 214 }, deps_cells = { 36 } },
		[35]  = { critical_damage = 6,  args = { 225 } },  [36]  = { critical_damage = 6, args = { 215 } },
		[53]  = { critical_damage = 5,  args = { 248 } },  [54]  = { critical_damage = 5, args = { 247 } },
		[55]  = { critical_damage = 5,  args = { 240 } },  [56]  = { critical_damage = 5, args = { 242 } },
		[103] = { critical_damage = 4 }, [104] = { critical_damage = 4 },
	},
	DamageParts = {},

	-- Lights are driven from the cockpit lights device (draw args 190-195, 200, 208).
	lights_data = { typename = "collection", lights = {} },
}

add_aircraft(SU57)
