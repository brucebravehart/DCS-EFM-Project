-- Radar warning receiver: DCS's built-in avSimpleRWR, standing in for the RWR part of the Su-57's
-- L402 "Himalayas" EW suite (real performance and symbology are not public).
--
-- avSimpleRWR reads the globals below (sensors, contact count, lifetime) and publishes each contact as
-- cockpit parameters RWR_CONTACT_0<i>_<FIELD> (the Community A-4E-C uses the same ones):
--   AZIMUTH (rad, relative to the nose), ELEVATION, POWER (0..1), SIGNAL (1 search, 2 lock, 3 launch),
--   GENERAL_TYPE (0 EWR, 1 aircraft, 2 surface, 3 ship), TIME (s since last received), SOURCE, UNIT_TYPE.
-- This script turns them into display data for the MFI "EW" page and the HUD:
--   RWR_T<i>_VIS / _X / _Y / _DEG / _TYPE / _SIG / _LAUNCH   threat symbol i (x, y in display units, +-1 = ring)
--   RWR_COUNT, RWR_LOCK (any lock), RWR_LAUNCH (any launch, blinking), RWR_LAUNCH_RAW (steady, for the
--   countermeasure AUTO program in weapon_system.lua).
-- (verify) the azimuth sign: positive = left of the nose is assumed, as in the A-4E-C scope drawing.
dofile(LockOn_Options.script_path .. "Systems/common.lua")

device_timer_dt     = 0.1
MaxThreats          = 8
EmitterLiveTime     = 7.0       -- s a contact stays in the list after the last signal
RWR_detection_coeff = 0.85

-- Antennas (model frame, x fwd, y up, z right): two in the nose, two in the tail sting, 120 deg each,
-- for all-round coverage.
eyes = {
	{ position = { x =  9.20, y = -0.05, z =  0.25 }, orientation = { azimuth = math.rad( 45),  elevation = 0.0 }, field_of_view = math.rad(120) },
	{ position = { x =  9.20, y = -0.05, z = -0.25 }, orientation = { azimuth = math.rad(-45),  elevation = 0.0 }, field_of_view = math.rad(120) },
	{ position = { x = -10.0, y =  0.05, z =  0.15 }, orientation = { azimuth = math.rad( 135), elevation = 0.0 }, field_of_view = math.rad(120) },
	{ position = { x = -10.0, y =  0.05, z = -0.15 }, orientation = { azimuth = math.rad(-135), elevation = 0.0 }, field_of_view = math.rad(120) },
}

local dev = GetSelf()
local N = MaxThreats
local FRESH = 3.0               -- s: contacts older than this are not shown
local blink_t = 0

local function contact(i, field)
	local s = (i < 10) and ("_0" .. i .. "_") or ("_" .. i .. "_")
	return getp("RWR_CONTACT" .. s .. field)
end

-- EW panel (roadmap EW-5): receiver power switch (arg 142) and tone volume knob (arg 143). On at start.
local power_sw, volume = true, 0.8
dev:listen_command(device_commands.RWRPower); dev:listen_command(device_commands.RWRVolume)

local function clear()
	for i = 1, N do
		local p = "RWR_T" .. i .. "_"
		setp(p .. "VIS", 0); setp(p .. "LAUNCH", 0); setp(p .. "SIG", 0)
		setp(p .. "X", 0); setp(p .. "Y", 0); setp(p .. "TYPE", -1)
	end
	setp("RWR_COUNT", 0); setp("RWR_LOCK", 0); setp("RWR_LAUNCH", 0); setp("RWR_LAUNCH_RAW", 0)
end

-- Headset tones (roadmap EW-4; tools/sounds/make_sounds.py): two pings for a new emitter, a pulsed tone while
-- any radar tracks us, a fast warble on a missile launch. Lock and launch loops are mutually exclusive.
local snd, tone_state, known = {}, "", {}

local function tone(state)
	if state == tone_state then return end
	tone_state = state
	for k, s in pairs(snd) do
		if k ~= "new" then
			if k == state then pcall(function() s:play_continue() end) else pcall(function() s:stop() end) end
		end
	end
end

local function set_volume()
	for _, s in pairs(snd) do pcall(function() s:update(nil, volume, nil) end) end     -- pitch, gain, low-pass
end

function SetCommand(command, value)
	if command == device_commands.RWRPower then power_sw = on(value); set_arg(142, power_sw and 1 or 0)
	elseif command == device_commands.RWRVolume then
		volume = math.max(0, math.min(1, value)); set_arg(143, volume); set_volume()
	end
end

function post_initialize()
	clear()
	set_arg(142, 1); set_arg(143, volume)
	pcall(function()
		local host = create_sound_host("SU57_RWR_TONES", "HEADPHONES", 0, 0, 0)
		snd.new    = host:create_sound("Aircrafts/SU57/su57_rwr_new")
		snd.lock   = host:create_sound("Aircrafts/SU57/su57_rwr_lock")
		snd.launch = host:create_sound("Aircrafts/SU57/su57_rwr_launch")
	end)
	set_volume()
end

function update()
	-- avSimpleRWR starts switched off and reports nothing until powered (the A-4E-C does the same every frame)
	local powered = power_sw and ac_power()
	setp("RWR_OFF", powered and 0 or 1)
	try(dev, "set_power", powered)
	if not powered then clear(); tone(""); known = {}; return end
	blink_t = (blink_t + device_timer_dt) % 0.5
	local blink_on = blink_t < 0.25
	local count, lock, launch = 0, false, false
	for i = 1, N do
		local power = contact(i, "POWER")
		local shown = power > 0 and contact(i, "TIME") < FRESH
		local p = "RWR_T" .. i .. "_"
		if shown then
			count = count + 1
			local az = contact(i, "AZIMUTH")
			local sig = math.floor(contact(i, "SIGNAL") + 0.5)
			-- stronger (closer) emitters are drawn nearer the centre, as on Russian EW displays
			local r = math.max(0.25, math.min(0.85, 0.85 - 0.6 * power))
			setp(p .. "VIS", 1)
			setp(p .. "X", -r * math.sin(az))
			setp(p .. "Y",  r * math.cos(az))
			setp(p .. "DEG", math.floor(-math.deg(az) + 0.5) % 360)        -- bearing from the nose, clockwise
			setp(p .. "TYPE", contact(i, "GENERAL_TYPE"))
			setp(p .. "SIG", sig)
			setp(p .. "LAUNCH", (sig >= 3 and blink_on) and 1 or 0)
			if sig == 2 then lock = true end
			if sig >= 3 then launch = true end
			local src = contact(i, "SOURCE")
			if src ~= 0 and not known[src] and snd.new then pcall(function() snd.new:play_once() end) end
			if src ~= 0 then known[src] = EmitterLiveTime end
		else
			setp(p .. "VIS", 0); setp(p .. "LAUNCH", 0)
		end
	end
	setp("RWR_COUNT", count)
	setp("RWR_LOCK", lock and 1 or 0)
	setp("RWR_LAUNCH_RAW", launch and 1 or 0)
	setp("RWR_LAUNCH", (launch and blink_on) and 1 or 0)
	tone(launch and "launch" or (lock and "lock" or ""))
	for src, t in pairs(known) do                 -- forget emitters that have been silent for a while
		known[src] = t - device_timer_dt
		if known[src] <= 0 then known[src] = nil end
	end
end

switch_keys(dev, { [device_commands.RWRPowerToggle] = { { device_commands.RWRPower, 142, 1 } }, [device_commands.RWRVolumeCycle] = { { device_commands.RWRVolume, 143 }, steps = { 0, 0.5, 1 } } })

need_to_be_closed = false
