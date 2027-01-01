-- Main panel: cockpit model, lighting, and gauges/annunciators (args 200-234).
-- Su-57 cockpit: Cockpit/Shape/Cockpit_Su-57.edm, built by tools/cockpit/build_cockpit.py (layout: tools/cockpit/layout.py)
-- (stick 231/232, throttle 233, switches 100-161 with connectors PNT_100..161, PNT_HUD_* / PNT_MFI_*;
-- gauge needles 200/202/204/212, annunciators 217-230 and 234, gear lever 120).
dofile(LockOn_Options.script_path .. "VR_config.lua")   -- VR hand grips on stick / throttle (Community A-4E-C does the same)
local COCKPIT_SHAPE = "Cockpit_Su-57"

shape_name        = COCKPIT_SHAPE
is_EDM            = true
new_model_format  = true
ambient_light     = { 255, 255, 255 }
ambient_color_day_texture    = { 72, 100, 160 }
ambient_color_night_texture  = { 40, 60, 150 }
ambient_color_from_devices   = { 50, 50, 40 }
ambient_color_from_panels    = { 35, 25, 25 }
dusk_border                  = 0.4
draw_pilot                   = false
external_model_canopy_arg    = 38
use_external_views           = false
cockpit_local_point          = { 5.35, 0.88, 0.00 }   -- = COCKPIT_ORIGIN in tools/exterior/geometry.py
day_texture_set_value        = 0.0
night_texture_set_value      = 0.1

local controllers = LoRegisterPanelControls()

local function gauge(arg, param, input, output)
	local g = CreateGauge("parameter")
	g.arg_number     = arg
	g.input          = input
	g.output         = output or { 0, 1 }
	g.parameter_name = param
	return g
end

-- Flight instruments (standby)
gauge(200, "FM_IAS",   { 0, 1600 })          -- km/h
gauge(201, "FM_MACH",  { 0, 2.5 })
gauge(202, "FM_ALT",   { 0, 20000 })         -- m
gauge(203, "FM_VVI",   { -150, 150 }, { -1, 1 })
gauge(204, "FM_AOA",   { -10, 70 }, { -0.125, 0.875 })
gauge(205, "FM_NZ",    { -3, 10 }, { -0.23, 0.77 })
-- Engines
gauge(206, "FM_RPM_L", { 0, 110 })
gauge(207, "FM_RPM_R", { 0, 110 })
gauge(208, "FM_EGT_L", { 0, 1200 })
gauge(209, "FM_EGT_R", { 0, 1200 })
gauge(210, "FM_FF_L",  { 0, 40000 })         -- kg/h
gauge(211, "FM_FF_R",  { 0, 40000 })
gauge(212, "FM_FUEL",  { 0, 10300 })
-- Configuration
gauge(213, "FM_GEAR",  { 0, 1 })
gauge(214, "FM_FLAP",  { 0, 1 })
gauge(215, "FM_HYD",   { 0, 1 })
gauge(216, "FM_APU_RPM", { 0, 1 })
-- Annunciators (0 = off, 1 = lit)
gauge(217, "FM_STALL_WARN", { 0, 1 })
gauge(218, "FM_LIMITER",    { 0, 1 })
gauge(219, "LAMP_FCS_NORM", { 0, 1 })
gauge(220, "LAMP_FCS_OVR",  { 0, 1 })
gauge(221, "LAMP_FCS_DIR",  { 0, 1 })
gauge(222, "FM_BAY_MAIN",   { 0, 1 })
gauge(223, "FM_BAY_SIDE",   { 0, 1 })
gauge(224, "LAMP_MASTER_CAUTION", { 0, 1 })
gauge(225, "LAMP_FIRE_L",   { 0, 1 })
gauge(226, "LAMP_FIRE_R",   { 0, 1 })
gauge(227, "LAMP_LOW_FUEL", { 0, 1 })
gauge(228, "LAMP_GEN_L",    { 0, 1 })
gauge(229, "LAMP_GEN_R",    { 0, 1 })
gauge(230, "LAMP_MASTER_ARM", { 0, 1 })
-- Controls in the cockpit
gauge(231, "FM_STICK_PITCH", { -1, 1 }, { -1, 1 })
gauge(232, "FM_STICK_ROLL",  { -1, 1 }, { -1, 1 })
gauge(233, "FM_THROTTLE",    { 0, 1 })
gauge(234, "LAMP_CANOPY",    { 0, 1 })
gauge(235, "FM_PEDAL",       { -1, 1 }, { -1, 1 })   -- rudder pedals (tools/cockpit/build_cockpit.py build_pedals)

need_to_be_closed = true

-- Rear-view mirrors (roadmap CP-8): DCS renders one rear view and shows it on the model's mirror-shader surfaces
-- (build_cockpit.py mirror_material). Mirror position in the cockpit frame; angles and clipping in our own layout.
mirrors_data = {
	center_point    = { 0.65, 0.30, 0.00 },       -- the middle mirror on the canopy bow
	width           = 1.2,
	aspect          = 2.5,
	rotation        = math.rad(-8),
	animation_speed = 2.0,
	near_clip       = 0.1,
	middle_clip     = 10,
	far_clip        = 60000,
}
mirrors_draw            = CreateGauge()
mirrors_draw.arg_number = 16
mirrors_draw.input      = { 0, 1 }
mirrors_draw.output     = { 1, 0 }
mirrors_draw.controller = controllers.mirrors_draw
-- Mirrors switched off in the graphics options: DCS renders no picture for them and the glass would show noise. Argument 16
-- = 1 draws the glass back into the frame (tools/cockpit/parts.py), as the stock TF-51D folds its mirror away.
args_initial_state = args_initial_state or {}
if not LockOn_Options.cockpit.mirrors then args_initial_state[16] = 1.0 end

-- Depth range of the cockpit render (m from the eye), as in the Community A-4E-C: the near plane at 5 cm keeps
-- the HUD glass and panel close to the eye from being clipped.
Z_test = {
	near = 0.05,
	far  = 4.0,
}

-- Cockpit livery: Liveries/Cockpit_Su-57/default (as in the Community A-4E-C)
livery = "default"
