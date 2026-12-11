-- Radio preset control for the R-862 (UHF_RADIO device, avUHF_ARC_164).
-- Channels come from the mission editor's Radio tab (SU57.lua panelRadio) through get_aircraft_mission_data("Radio"),
-- as in the Community A-4E-C utils.lua GetRadioChannels(); without mission data the panelRadio defaults are used.
-- Publishes RADIO_CHAN / RADIO_FREQ (MHz) for the MFI footer. The radio menu can still set any frequency.
dofile(LockOn_Options.script_path .. "Systems/common.lua")
dofile(LockOn_Options.script_path .. "devices.lua")

local dev = GetSelf()
local DT = 0.2
make_default_activity(DT)

local DEFAULTS = { 124.0, 251.0, 252.0, 253.0, 254.0, 255.0, 256.0, 257.0, 258.0, 259.0,
                   260.0, 261.0, 262.0, 263.0, 264.0, 265.0, 266.0, 267.0, 268.0, 269.0 }   -- = SU57.lua panelRadio
local channels, chan = DEFAULTS, 1

dev:listen_command(device_commands.RadioChanUp)
dev:listen_command(device_commands.RadioChanDown)
dev:listen_command(device_commands.RadioChanKnob)

local function mission_channels()
	if get_aircraft_mission_data == nil then return nil end
	local ok, radio = pcall(get_aircraft_mission_data, "Radio")
	if not ok or type(radio) ~= "table" or type(radio[1]) ~= "table" then return nil end
	local c = radio[1].channels
	if type(c) == "table" and #c > 0 then return c end
	return nil
end

local function tune()
	local f = channels[chan] or DEFAULTS[chan] or 124.0
	local radio = GetDevice(devices.UHF_RADIO)
	if radio then try(radio, "set_frequency", f * 1e6) end
	setp("RADIO_CHAN", chan); setp("RADIO_FREQ", f)
	set_arg(149, (chan - 1) * 0.05)            -- channel knob on the up-front panel follows the keys
end

function post_initialize()
	channels = mission_channels() or DEFAULTS
	chan = math.max(1, math.min(#channels, math.floor(tonumber(aircraft_property("RADIO_CHANNEL")) or 1)))
	dev_log("ME RADIO_CHANNEL=" .. tostring(aircraft_property("RADIO_CHANNEL")) .. " chan=" .. chan .. " channels=" .. #channels)
	tune()
end

function SetCommand(command, value)
	if command == device_commands.RadioChanUp then chan = chan % #channels + 1; tune()
	elseif command == device_commands.RadioChanDown then chan = (chan - 2) % #channels + 1; tune()
	elseif command == device_commands.RadioChanKnob then
		local c = math.floor(value / 0.05 + 0.5) + 1
		if c ~= chan then chan = math.max(1, math.min(#channels, c)); tune() end
	end
end

function update() end

need_to_be_closed = false
