-- Su-57 aircraft definition. Numbers match SU57_EFM/src/Data.h (open sources + estimates).
-- The EFM (SU57_EFM.dll) flies the human aircraft; SFM_Data below is only used by AI.

-- External model: Shapes/Su-57.edm, exported from Shapes/Source/su57_base.obj with ED's Blender exporter
-- (tools/exterior/build_exterior.py). Draw args follow the table in README.md.
local SHAPE = "Su-57"   -- Shapes/Su-57.edm, built by tools/exterior/build_exterior.py

local function wing_store(clsids)
	local t = {}
	for i, c in ipairs(clsids) do t[i] = (type(c) == "table") and c or { CLSID = c } end
	return t
end
-- Store pushed off by an ejector although the pylon is a rail (Type = 1 per launcher, as the stock Su-34 / J-11A do)
local function ejected(clsid, dx) return { CLSID = clsid, Type = 1, attach_point_position = dx and { dx, 0, 0 } or nil } end
-- ED's missile models have their origin well behind the middle (measured: R-77 0.63 m, R-73 0.44 m), so on a station that is
-- centred they stick out at the front. attach_point_position moves the store (x, y, z in m) from the hanging point.
local function moved(clsid, dx) return { CLSID = clsid, attach_point_position = { dx, 0, 0 } } end
local R77_BAY, R73_BAY, R77_WING, R73_WING = -0.63, -0.44, -0.35, -0.20

-- Stock DCS weapons (CLSIDs as used by the Su-34 / MiG-29 in this DCS install). Always available, also with
-- custom_missiles = false in features.lua.
SU57_STOCK = {
	R77  = "{B4C01D60-A8A3-4237-BD72-CA7655BC0FE9}",   -- R-77
	R73  = "{FBC29BFE-3D24-4C64-B81D-941239D12249}",   -- R-73
	-- Free-fall bombs: pylon stores of the stock J-11A (CoreMods/aircraft/ChinaAssetPack) and Su-34 payloads
	FAB500 = "{37DCC01E-9E02-432F-B61D-10C166CA2798}", -- FAB-500 M62
	FAB250 = "{3C612111-C7AD-476E-8A8E-2485812F4E5C}", -- FAB-250
	-- "{X-31P}" etc. are launcher-internal IDs and made db_scan assert here (db_units.lua:34): use the pylon stores below.
}
-- Stock guided weapons and the cluster bomb: pylon stores of the stock Su-24M / Su-30 / Su-34 payloads, with their launcher.
SU57_STRIKE = {
	KH31A = "{4D13E282-DF46-4B23-864A-A9423DFDE504}", KH31P = "{D8F2C90B-887B-4B9E-9FE2-996BC9E9AF03}",
	KH35  = "{2234F529-1D57-4496-8BB0-0150F9BDBBD2}", KH59M = "{40AB87E8-BEFB-4D85-90D9-B2753ACF9514}",
	KH29T = "{B4FC81C9-B861-4E87-BBDC-A1158E648EBF}", KH29L = "{3468C652-E830-4E73-AFA9-B5F260AB7C3D}",
	KAB500L = "{BA565F89-2373-4A84-9502-A0E017D3A44A}", KAB500KR = "{E2C426E3-8B10-4E09-B733-9CDC26520F48}",
	KAB500S = "{KAB_500S_LOADOUT}", KAB1500L = "{39821727-F6E2-45B3-B1F0-490CC8921D1E}",
	RBK500 = "{D5435F26-F120-4FA3-9867-34ACE562EF1B}",
}
local W = SU57_STOCK
-- R-77 on a wing pylon hangs on the AKU-170 ejector, the R-73 on a rail
local AA_WING_OUT = wing_store({ ejected(W.R77, R77_WING), moved(W.R73, R73_WING) })
local WING_MID    = wing_store({ ejected(W.R77, R77_WING), moved(W.R73, R73_WING), ejected(W.FAB500), ejected(W.FAB250) })
local NACELLE     = wing_store({ ejected(W.R77, R77_WING), moved(W.R73, R73_WING), ejected(W.FAB500), ejected(W.FAB250) })
local MAIN_BAY    = wing_store({ moved(W.R77, R77_BAY), W.FAB500, W.FAB250 })
local SIDE_BAY    = wing_store({ moved(W.R73, R73_BAY) })

-- Own weapons (Weapons/SU57_Weapons.lua). The R-37M is too long for the bays. The Kh-58UShK has a second store with its
-- fins folded for the main bays.
local FEATURES = SU57_FEATURES or {}
local function add(list, ...) for _, e in ipairs({ ... }) do list[#list + 1] = (type(e) == "table") and e or { CLSID = e } end end
if FEATURES.custom_missiles then
	local R77M, R74M2, R37M, KH58 = "{SU57_R77M}", "{SU57_R74M2}", "{SU57_R37M}", "{SU57_KH58USHK}"
	add(AA_WING_OUT, ejected(R77M), R74M2)
	add(WING_MID, ejected(R77M), R74M2, ejected(R37M), ejected(KH58), ejected("{SU57_FAB500}"))
	add(NACELLE, ejected(R77M), R74M2, ejected(R37M), ejected(KH58), ejected("{SU57_FAB500}"))
	add(MAIN_BAY, R77M, "{SU57_FAB500}", "{SU57_KH58USHK_BAY}")
	add(SIDE_BAY, R74M2)
end
if FEATURES.strike_weapons then
	local S = SU57_STRIKE
	for _, wing in ipairs({ WING_MID, NACELLE }) do
		for _, k in ipairs({ "KH31A", "KH31P", "KH35", "KH29T", "KH29L", "KAB500L", "KAB500KR", "KAB500S", "RBK500" }) do add(wing, ejected(S[k])) end
	end
	add(WING_MID, ejected(S.KH59M), ejected(S.KAB1500L))        -- too thick for the ground clearance under the engines
	add(MAIN_BAY, S.KAB500L, S.KAB500KR, S.KAB500S, S.RBK500)
end
-- PTB-2000 drop tank (stock, the Su-24M's), burnt first by the EFM (Fuel.h)
if FEATURES.drop_tanks then add(WING_MID, ejected("{16602053-4A12-40A2-B214-AB60D481B20E}")) end

-- pylon(number, type, x, y, z, params, launchers). Positions in the model frame (x fwd, y up, z right).
-- type 0 = rail launch (the missile fires off the rail at once); type 1 = ejector: the store is pushed away along
-- eject_dir, falls clear and then lights its motor. Stock DCS uses 1 on every ejector station (F-14B Phoenix and
-- belly stations, F/A-18C fuselage AIM-7 / AIM-120 stations with eject_dir), 0 on rails (F-14B glove LAU-7).
-- The Su-57's main bays have UVKU-50 ejection launchers (straight down out of the bay); the side bays have
-- VPU-50 rails, and the wing pylons are rails.
local EJECT_DOWN = { 0, -1, 0 }
local function st(n, x, y, z, launchers, eject_dir)
	local params = { use_full_connector_position = true, connector = "Pylon" .. n }
	-- The wing pylons are part of the exterior model and show only while the station carries something: argument
	-- 307 + station is 0 on an empty station and 1 with a store (the way the stock C-101 and F-16C do it).
	if n <= 3 or n >= 10 then
		params.arg, params.arg_value = 307 + n, 0
		for _, l in ipairs(launchers) do l.arg_value = 1 end
	end
	if eject_dir then params.eject_dir = eject_dir end
	-- Bay stations report "loaded" on a draw argument no part of the model uses (331 .. 336). The DLL opens the bay
	-- doors of an AI Su-57 when one of them changes (SU57_EFM/src/AiDoors.cpp).
	if FEATURES.ai_bay_doors and n >= 4 and n <= 9 then params.arg, params.arg_value = 327 + n, 1 end
	return pylon(n, eject_dir and 1 or 0, x, y, z, params, launchers)
end

SU57 = {
	Name             = 'Su-57',
	DisplayName      = _('Su-57'),
	DisplayNameShort = _('Su-57'),
	ViewSettings     = ViewSettings,
	-- Picture / Rate / CanopyGeometry: present in every stock aircraft; db_scan asserts without them
	Picture          = "Su-57.png",   -- ImagesGUI/Su-57.png (tools/menu_art/make_menu_art.py), as the stock J-11A / JF-17 do
	Rate             = 50,            -- reward points in multiplayer
	CanopyGeometry   = makeAirplaneCanopyGeometry(LOOK_GOOD, LOOK_GOOD, LOOK_AVERAGE),

	HumanCockpit     = true,
	HumanCockpitPath = current_mod_path .. '/Cockpit/',

	Shape = SHAPE,
	-- Engine sounds: Sounds/Sounders/Aircraft/Planes/SU57.lua (tools/sounds/make_sounds.py), as the A-4E-C's sounderName
	sounderName = "Aircraft/Planes/SU57",
	shape_table_data = {
		-- own shape name: without "name" the entry is registered as the file name ("su-27"), which the
		-- stock Su-27 already declares
		{ name = "Su-57", file = SHAPE, life = 20, vis = 3, desrt = 'su-27-oblomok', fire = { 300, 2 }, username = 'Su-57',
		  index = WSTYPE_PLACEHOLDER, classname = "lLandPlane", positioning = "BYNORMAL", drawonmap = true },
		-- debris shape "su-27-oblomok" is already declared by the stock Su-27; declaring it again breaks db_scan
	},

	-- WorldID is required by db_scan (like the stock aircraft and the A-4E-C mod); without it
	-- db_units.lua:34 asserts
	-- Only the model previews (loadout screen, static objects, encyclopedia) set these arguments: all weapon bays open.
	encyclopediaAnimation = { args = { [26] = 1, [338] = 1, [27] = 1 } },

	WorldID     = WSTYPE_PLACEHOLDER,
	mapclasskey = "P0091000024",
	attribute   = { wsType_Air, wsType_Airplane, wsType_Fighter, WSTYPE_PLACEHOLDER, "Multirole fighters", "Refuelable" },
	Categories  = { "{78EFB7A2-FD52-4b57-A6A6-3BF0E1D6555F}", "Interceptor" },
	Countries   = { "Russia", "Algeria", "CJTF Red", "CJTF Blue", "USAF Aggressors" },   -- names as in DCS's db_countries
	country_of_origin = "RUS",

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
	nose_gear_pos              = { 3.41, -1.75, 0.00 },
	nose_gear_amortizer_direct_stroke    = 0,
	nose_gear_amortizer_reversal_stroke  = -0.25,
	nose_gear_amortizer_normal_weight_stroke = -0.12,
	nose_gear_wheel_diameter   = 0.66,
	main_gear_pos              = { -2.58, -1.60, 2.57 },
	main_gear_amortizer_direct_stroke    = 0,
	main_gear_amortizer_reversal_stroke  = -0.25,
	main_gear_amortizer_normal_weight_stroke = -0.12,
	main_gear_wheel_diameter   = 1.00,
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
	air_refuel_receptacle_pos = { 7.64, 1.05, -0.50 },   -- tip of the raised probe (build_exterior.py add_probe)
	wing_tip_pos = { -4.95, -0.05, 7.00 },

	engines_count   = 2,
	-- The flame is part of the model (args 28 / 29, build_exterior.py add_afterburner), so that it swings with the nozzles: DCS's own
	-- effect is fixed to the airframe. It gets an empty picture here and only lights up the surroundings.
	engines_nozzles = {
		[1] = { pos = { -8.37, 0.00, -1.44 }, elevation = 0, diameter = 0.90, exhaust_length_ab = 10.0, exhaust_length_ab_K = 0.76, smokiness_level = 0.05,
		        afterburner_effect_texture = "su57_no_flame", afterburner_circles_count = 16, afterburner_circles_pos = { 0.0, 0.72 },
		        afterburner_circles_scale = 0.95, afterburner_light_color = { 0.86, 0.74, 1.0 } },
		[2] = { pos = { -8.37, 0.00,  1.44 }, elevation = 0, diameter = 0.90, exhaust_length_ab = 10.0, exhaust_length_ab_K = 0.76, smokiness_level = 0.05,
		        afterburner_effect_texture = "su57_no_flame", afterburner_circles_count = 16, afterburner_circles_pos = { 0.0, 0.72 },
		        afterburner_circles_scale = 0.95, afterburner_light_color = { 0.86, 0.74, 1.0 } },
	},

	crew_members = {
		-- pilot_name is required (stand-in: the stock J-11A pilot shape); seat / canopy 0 = default. Without
		-- pilot_name (and with seat 17 / canopy 41) db_scan asserted
		-- (db_units.lua:34).
		[1] = { pilot_name = "pilot_j11a", ejection_seat_name = 0, drop_canopy_name = 0, pos = { 6.6, 1.15, 0 },
		        pilot_body_arg = 50, canopy_arg = 38, can_be_playable = true, role = "pilot", role_display_name = _("Pilot"),
		        -- G tolerance (anti-g suit). 5 as in the Community A-4E-C and the stock JF-17; without it DCS
		        -- uses its default, an unsuited pilot.
		        g_suit = 5.0 },
	},

	fires_pos = {
		[1] = { -0.5, 0.2, 0 },
		[2] = { -1.0, 0.0, -2.6 },
		[3] = { -1.0, 0.0,  2.6 },
		[4] = { -7.5, -0.1, -1.55 },
		[5] = { -7.5, -0.1,  1.55 },
	},

	-- Countermeasures
	-- The real jet has three UV-50 dispensers with 14 cartridges of 50 mm each, two firing up and one down.
	passivCounterm = FEATURES.real_dispensers and {
		CMDS_Edit = true,
		SingleChargeTotal = 42,
		chaff = { default = 21, increment = 3, chargeSz = 1 },
		flare = { default = 21, increment = 3, chargeSz = 1 },
	} or {
		CMDS_Edit = true,
		SingleChargeTotal = 192,
		chaff = { default = 96, increment = 24, chargeSz = 1 },
		flare = { default = 96, increment = 24, chargeSz = 1 },
	},
	chaff_flare_dispenser = FEATURES.real_dispensers and {
		[1] = { dir = { 0,  1, -0.6 }, pos = { -7.6, 0.35, -0.45 } },
		[2] = { dir = { 0,  1,  0.6 }, pos = { -7.6, 0.35,  0.45 } },
		[3] = { dir = { 0, -1,  0 },   pos = { -7.6, -0.35, 0 } },
	} or {
		[1] = { dir = { 0, -1, -1 }, pos = { -4.5, -0.30, -0.60 } },
		[2] = { dir = { 0, -1,  1 }, pos = { -4.5, -0.30,  0.60 } },
	},

	-- AI sensors: stock stand-ins until N036 / 101KS are modelled (report section 8). RWR = "Abstract RWR" also
	-- feeds DCS's avSimpleRWR device (Cockpit/Scripts/Systems/rwr.lua), as in the Community A-4E-C.
	Sensors = { RADAR = "N-011M", IRST = "OLS-27", RWR = "Abstract RWR" },
	Countermeasures = { ECM = { "Sorbciya" } },
	HumanRadio = { frequency = 124.0, editable = true, minFrequency = 100.000, maxFrequency = 400.000, modulation = MODULATION_AM },
	-- Mission-editor radio presets (Radio tab), read by Systems/radio_ctrl.lua through get_aircraft_mission_data("Radio"),
	-- as in the Community A-4E-C. Channel 1 = the HumanRadio frequency.
	panelRadio = {
		[1] = {
			name = _("R-862 V/UHF"),
			range = { { min = 100.0, max = 399.975 } },
			channels = {
				[1] = { name = _("Channel 1"), default = 124.0, modulation = _("AM"), connect = true },
				[2] = { name = _("Channel 2"), default = 251.0, modulation = _("AM") },
				[3] = { name = _("Channel 3"), default = 252.0, modulation = _("AM") },
				[4] = { name = _("Channel 4"), default = 253.0, modulation = _("AM") },
				[5] = { name = _("Channel 5"), default = 254.0, modulation = _("AM") },
				[6] = { name = _("Channel 6"), default = 255.0, modulation = _("AM") },
				[7] = { name = _("Channel 7"), default = 256.0, modulation = _("AM") },
				[8] = { name = _("Channel 8"), default = 257.0, modulation = _("AM") },
				[9] = { name = _("Channel 9"), default = 258.0, modulation = _("AM") },
				[10] = { name = _("Channel 10"), default = 259.0, modulation = _("AM") },
				[11] = { name = _("Channel 11"), default = 260.0, modulation = _("AM") },
				[12] = { name = _("Channel 12"), default = 261.0, modulation = _("AM") },
				[13] = { name = _("Channel 13"), default = 262.0, modulation = _("AM") },
				[14] = { name = _("Channel 14"), default = 263.0, modulation = _("AM") },
				[15] = { name = _("Channel 15"), default = 264.0, modulation = _("AM") },
				[16] = { name = _("Channel 16"), default = 265.0, modulation = _("AM") },
				[17] = { name = _("Channel 17"), default = 266.0, modulation = _("AM") },
				[18] = { name = _("Channel 18"), default = 267.0, modulation = _("AM") },
				[19] = { name = _("Channel 19"), default = 268.0, modulation = _("AM") },
				[20] = { name = _("Channel 20"), default = 269.0, modulation = _("AM") },
			},
		},
	},
	-- Mission-editor failures (roadmap FM-6), handled by SU57_EFM.dll ed_fm_on_planned_failure (ids are the FM's).
	Failures = {
		{ id = "ENG_L", label = _("Left engine flameout"),         enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "ENG_R", label = _("Right engine flameout"),        enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "GEN_L", label = _("Left generator"),               enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "GEN_R", label = _("Right generator"),              enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "HYD",   label = _("Hydraulic system 1 (slower controls, no gear)"), enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "HYD2",  label = _("Hydraulic system 2 (slower controls)"), enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "FIRE_L", label = _("Left engine fire"),            enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "FIRE_R", label = _("Right engine fire"),           enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "FCS",   label = _("FCS computer (DIRECT mode)"),   enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "GEAR",  label = _("Landing gear jammed"),          enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
		{ id = "PITOT", label = _("Air data (IAS frozen)"),        enable = false, hh = 0, mm = 0, mmint = 1, prob = 100 },
	},
	-- Mission-editor options (Additional Properties), read in the cockpit Lua with get_aircraft_property().
	AddPropAircraft = {
		{ id = "TVC_OFF", control = "checkbox", label = _("Thrust vectoring off at start"), defValue = false, playerOnly = true },
		{ id = "HUD_DECLUTTER", control = "checkbox", label = _("Decluttered HUD at start"), defValue = false, playerOnly = true },
		{ id = "ENGINE_TYPE", control = "comboList", label = _("Engines"), defValue = 1, wCtrl = 150, playerOnly = true,
		  values = { { id = 1, dispName = "AL-41F1 (Su-57)" }, { id = 2, dispName = "AL-51F1 (Su-57M1)" } } },
		{ id = "BINGO", control = "comboList", label = _("Bingo fuel (kg)"), defValue = 2000, wCtrl = 150, playerOnly = true,
		  values = { { id = 1000, dispName = "1000" }, { id = 1500, dispName = "1500" }, { id = 2000, dispName = "2000" },
		             { id = 2500, dispName = "2500" }, { id = 3000, dispName = "3000" }, { id = 4000, dispName = "4000" },
		             { id = 5000, dispName = "5000" } } },
		{ id = "CM_AUTO", control = "checkbox", label = _("Countermeasures AUTO at start"), defValue = false,
		  playerOnly = true },
		{ id = "PANEL_LIGHTS", control = "checkbox", label = _("Panel lighting on at start"), defValue = false,
		  playerOnly = true },
		{ id = "RADIO_CHANNEL", control = "comboList", label = _("Radio channel at start"), defValue = 1, wCtrl = 150,
		  playerOnly = true,
		  values = { { id = 1, dispName = "1" }, { id = 2, dispName = "2" }, { id = 3, dispName = "3" }, { id = 4, dispName = "4" }, { id = 5, dispName = "5" }, { id = 6, dispName = "6" }, { id = 7, dispName = "7" }, { id = 8, dispName = "8" }, { id = 9, dispName = "9" }, { id = 10, dispName = "10" }, { id = 11, dispName = "11" }, { id = 12, dispName = "12" }, { id = 13, dispName = "13" }, { id = 14, dispName = "14" }, { id = 15, dispName = "15" }, { id = 16, dispName = "16" }, { id = 17, dispName = "17" }, { id = 18, dispName = "18" }, { id = 19, dispName = "19" }, { id = 20, dispName = "20" } } },
	},

	Guns = {
		gun_mount("GSh_30_1", { count = 150 }, {
			muzzle_pos_connector = "Gun_point",
			muzzle_pos = { 3.90, 0.10, 0.96 },
			ejector_pos_connector = "Gun_point",
			supply_position = { 3.5, 0.3, -0.7 },
		}),
	},
	ammo_type = { _("HE-T / AP-T"), _("HE-T") },

	-- 12 stations: 4 wing, 2 under the engines, 2 side bays (R-74M2), 4 main bays. The front of a wing pylon (half its length ahead of the station,
	-- WING_PYLONS in build_exterior.py) stays behind the leading edge: x -0.84 / -2.08 at the inner / outer one.
	Pylons = {
		st(1,  -3.27, -0.42, -5.00, AA_WING_OUT),  -- left wing outer
		st(2,  -2.36, -0.46, -3.90, WING_MID),     -- left wing inner
		st(3,  -1.20, -1.33, -1.28, NACELLE),      -- under the left engine
		st(4,  -0.01, -0.08, -2.67, SIDE_BAY),     -- left side bay (wing-root fairing)
		st(5,   0.20,  0.05, -0.29, MAIN_BAY, EJECT_DOWN),     -- main bay front left (UVKU-50 ejector)
		st(6,  -5.10,  0.05, -0.29, MAIN_BAY, EJECT_DOWN),     -- main bay rear left
		st(7,  -5.10,  0.05,  0.29, MAIN_BAY, EJECT_DOWN),     -- main bay rear right
		st(8,   0.20,  0.05,  0.29, MAIN_BAY, EJECT_DOWN),     -- main bay front right
		st(9,  -0.01, -0.08,  2.67, SIDE_BAY),     -- right side bay
		st(10, -1.20, -1.33,  1.28, NACELLE),
		st(11, -2.36, -0.46,  3.90, WING_MID),
		st(12, -3.27, -0.42,  5.00, AA_WING_OUT),
	},

	-- Only tasks that have a payload in UnitPayloads/Su-57.lua: air-to-air, and free-fall bombs (roadmap W-2).
	-- SEAD comes with the Kh-58UShK. Antiship and pinpoint strike with strike_weapons.
	Tasks = {
		aircraft_task(CAP), aircraft_task(Escort), aircraft_task(FighterSweep), aircraft_task(Intercept),
		aircraft_task(CAS), aircraft_task(GroundAttack), aircraft_task(RunwayAttack),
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
			hMaxEng = 20, dcx_eng = 0.0124, cemax = 0.69, cefor = 1.9, dpdh_m = 7200, dpdh_f = 9000,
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

	-- Damage cells must match the collision shells of Shapes/Su-57.edm exactly (SHELLS in
	-- tools/exterior/build_exterior.py), or DCS reports "Corrupt damage model" / "No property record for cell".
	-- Cells used by the EFM (ed_fm_on_damage): wings 23/35 L, 24/36 R, tail 55, engines 17 L, 18 R.
	Damage = {
		[0]  = { critical_damage = 5, args = { 146 } },  -- NOSE_CENTER
		[3]  = { critical_damage = 8, args = { 65 } },   -- COCKPIT
		[9]  = { critical_damage = 3, args = { 154 } },  -- FUSELAGE_LEFT_SIDE
		[10] = { critical_damage = 3, args = { 153 } },  -- FUSELAGE_RIGHT_SIDE
		[11] = { critical_damage = 1, args = { 167 } },  -- ENGINE_L (intake)
		[12] = { critical_damage = 1, args = { 161 } },  -- ENGINE_R (intake)
		[17] = { critical_damage = 2, args = { 168 } },  -- ENGINE_L_OUT
		[18] = { critical_damage = 2, args = { 162 } },  -- ENGINE_R_OUT
		[23] = { critical_damage = 5, args = { 223 } },  -- WING_L_OUT
		[24] = { critical_damage = 5, args = { 213 } },  -- WING_R_OUT
		[35] = { critical_damage = 6, args = { 225 }, deps_cells = { 23, 37 } },  -- WING_L_IN
		[36] = { critical_damage = 6, args = { 215 }, deps_cells = { 24, 38 } },  -- WING_R_IN
		[37] = { critical_damage = 2, args = { 228 } },  -- FLAP_L_IN
		[38] = { critical_damage = 2, args = { 218 } },  -- FLAP_R_IN
		[39] = { critical_damage = 2, args = { 244 } },  -- FIN_L_TOP
		[40] = { critical_damage = 2, args = { 241 } },  -- FIN_R_TOP
		[51] = { critical_damage = 2, args = { 240 } },  -- ELEVATOR_L_IN
		[52] = { critical_damage = 2, args = { 238 } },  -- ELEVATOR_R_IN
		[55] = { critical_damage = 2, args = { 159 } },  -- TAIL
		[59] = { critical_damage = 2, args = { 148 } },  -- NOSE_BOTTOM
		[82] = { critical_damage = 2, args = { 152 } },  -- FUSELAGE_BOTTOM
		[83] = { critical_damage = 3, args = { 134 } },  -- WHEEL_F
		[84] = { critical_damage = 3, args = { 136 } },  -- WHEEL_L
		[85] = { critical_damage = 3, args = { 135 } },  -- WHEEL_R
	},
	DamageParts = {},

	-- External lights. The player's lights are driven by the cockpit lights device (Systems/lights.lua);
	-- lights_data lets DCS drive the same model args for AI and other players' aircraft. Slot order as in
	-- the stock aircraft / Community A-4E-C: 1 strobes, 2 taxi+landing, 3 nav, 4 formation, 5 tips,
	-- 6 refuel, 7 anti-collision. The args match the fake lights in Shapes/Su-57.edm.
	-- Model args sent to other players in multiplayer (roadmap ME-7; the A-4E-C keeps this under ~32 entries).
	-- Written by the EFM (EFM.cpp) or Systems/lights.lua. Light args are also covered by lights_data, so they are
	-- the first to drop when a new arg (drag chute) needs a slot. Formation lights and strobes (194, 195) were dropped for the flame.
	net_animation = {
		0, 3, 5,            -- gear struts (nose, right, left)
		2,                  -- nose-wheel steering
		11, 12, 13, 14,     -- flaperons / ailerons
		15, 16, 17, 18,     -- stabilators, rudders
		21,                 -- airbrake
		22,                 -- refuelling probe
		26, 338, 27,        -- weapon bay doors (front main, rear main, side)
		340,                -- gun port
		35,                 -- drag chute (EFM.cpp FM_CHUTE_ARG)
		38,                 -- canopy
		89, 90,             -- nozzle area (left/right)
		91, 92, 93, 94,     -- TVC nozzle pitch / yaw
		28, 29,             -- afterburner flame (left / right)
		190, 191, 192, 193, -- lights (taxi 200 and landing 208 come from lights_data)
	},

	lights_data = {
		typename = "collection",
		lights = {
			[1] = { typename = "collection", lights = {
				{ typename = "argnatostrobelight", argument = 193, period = 1.2, phase_shift = 0.0 },
				{ typename = "argnatostrobelight", argument = 194, period = 1.2, phase_shift = 0.5 },
			} },
			[2] = { typename = "collection", lights = {
				{ typename = "argumentlight", argument = 200 },   -- taxi
				{ typename = "argumentlight", argument = 208 },   -- landing
			} },
			[3] = { typename = "collection", lights = {
				{ typename = "argumentlight", argument = 190 },   -- left red
				{ typename = "argumentlight", argument = 191 },   -- right green
				{ typename = "argumentlight", argument = 192 },   -- tail white
			} },
			[4] = { typename = "collection", lights = {
				{ typename = "argumentlight", argument = 195 },   -- formation strips
			} },
			[5] = {},
			[6] = {},
			[7] = {},
		},
	},
}

if FEATURES.custom_missiles then SU57.Tasks[#SU57.Tasks + 1] = aircraft_task(SEAD) end
if FEATURES.strike_weapons then
	SU57.Tasks[#SU57.Tasks + 1] = aircraft_task(AntishipStrike); SU57.Tasks[#SU57.Tasks + 1] = aircraft_task(PinpointStrike)
end

add_aircraft(SU57)
