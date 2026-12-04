-- V/UHF radio (R-862 class, modelled with DCS's avUHF_ARC_164 radio controller).
-- Talks through the intercom device (Radio/intercom.lua); powered by the electric system.
dofile(LockOn_Options.common_script_path .. "Radio.lua")
dofile(LockOn_Options.script_path .. "devices.lua")
local gettext = require("i_18n")
_ = gettext.translate

local dev = GetSelf()

innerNoise         = getInnerNoise(2.5E-6, 10.0)   -- V/m (dB S+N/N)
frequency_accuracy = 500.0                         -- Hz
band_width         = 12E3                          -- Hz
power              = 10.0                          -- W
goniometer = { isLagElement = true, T1 = 0.3, bias = { { valmin = math.rad(0), valmax = math.rad(360), bias = math.rad(1) } } }
agr = {
	input_signal_deviation  = rangeUtoDb(4E-6, 0.5),
	output_signal_deviation = 5 - (-4),
	input_signal_linear_zone = 10.0,
	regulation_time         = 0.25,
}

GUI = {
	range = { min = 100E6, max = 399.975E6, step = 25E3 },   -- Hz, as HumanRadio in SU57.lua
	displayName = _("V/UHF Radio R-862"),
	AM = true,
	FM = false,
}

device_timer_dt = 1.0

function post_initialize()
	dev:set_frequency(124E6)             -- default; the radio menu / mission frequency changes it
	dev:set_modulation(MODULATION_AM)
end

need_to_be_closed = false
