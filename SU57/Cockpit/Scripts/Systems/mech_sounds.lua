-- Mechanism sounds in the cockpit (roadmap SN-3, SN-7): a running loop while the gear, bay doors, canopy or airbrake
-- moves and a thump when it stops; a thump when a store leaves; a thump when the drag chute opens.
-- Sounds are original synthesis (tools/sounds/make_sounds.py); "3D" cockpit host as the Community A-4E-C uses.
dofile(LockOn_Options.script_path .. "Systems/common.lua")

local dev = GetSelf()
local DT = 0.05
make_default_activity(DT)

local function ext_arg(n)                        -- external draw argument (written by EFM.cpp ed_fm_set_draw_args)
	local ok, v = pcall(get_aircraft_draw_argument_value, n)
	return ok and tonumber(v) or 0
end

-- name, position source, loop sound, end thump
local MECH = {
	{ get = function() return getp("FM_GEAR") end,     loop = "su57_mech_gear",   stop = "su57_mech_thump" },
	{ get = function() return getp("FM_BAY_MAIN") end, loop = "su57_mech_bay",    stop = "su57_mech_clunk" },
	{ get = function() return getp("FM_BAY_REAR") end, loop = "su57_mech_bay",    stop = "su57_mech_clunk" },
	{ get = function() return getp("FM_BAY_SIDE") end, loop = "su57_mech_bay",    stop = "su57_mech_clunk" },
	{ get = function() return ext_arg(38) end,         loop = "su57_mech_canopy", stop = "su57_mech_clunk" },
	{ get = function() return ext_arg(21) end,         loop = "su57_mech_hyd" },
}
local HOLD = 0.2                                 -- s without movement before a mechanism counts as stopped
local thump, released, chute

-- Loops that follow the airflow and the ground roll (roadmap SN-5): get() = loudness 0..1, pitch() = playback rate
local function clamp01(x) return math.max(0, math.min(1, x)) end
local FLOW = {
	{ loop = "su57_air_wind",                        -- slipstream: from 250 km/h IAS, full at 1300
	  get = function() return clamp01((getp("FM_IAS") - 250) / 1050) ^ 1.3 end,
	  pitch = function() return 0.8 + 0.4 * clamp01(getp("FM_MACH") / 1.5) end },
	{ loop = "su57_air_buffet", get = function() return clamp01(getp("FM_WOW") > 0.5 and 0 or getp("FM_BUFFET")) end },
	{ loop = "su57_gear_roll",                       -- wheels on the runway, pitch with the ground speed
	  get = function() return getp("FM_WOW") > 0.5 and clamp01((getp("FM_TAS") - 8) / 150) ^ 0.7 or 0 end,
	  pitch = function() return 0.6 + 0.7 * clamp01(getp("FM_TAS") / 300) end },
}
local settle = 1.0                               -- s after spawn in which positions jump to their start values

function post_initialize()
	pcall(function()
		local host = create_sound_host("SU57_MECH", "3D", 0, 0, 0)
		for _, m in ipairs(MECH) do
			m.snd = host:create_sound("Aircrafts/SU57/" .. m.loop)
			m.end_snd = m.stop and host:create_sound("Aircrafts/SU57/" .. m.stop)
		end
		for _, f in ipairs(FLOW) do f.snd = host:create_sound("Aircrafts/SU57/" .. f.loop) end
		thump = host:create_sound("Aircrafts/SU57/su57_mech_release")
	end)
	dev_log("MECH_SOUNDS loaded=" .. tostring(thump ~= nil))
end

local function play(s, how) if s then pcall(function() s[how](s) end) end end

function update()
	settle = settle - DT
	for _, m in ipairs(MECH) do
		local v = m.get()
		local moving = settle <= 0 and m.last and math.abs(v - m.last) > 1e-4
		m.last = v
		if moving then
			m.still = 0
			if not m.on then m.on = true; play(m.snd, "play_continue") end
		elseif m.on then
			m.still = m.still + DT
			if m.still >= HOLD then m.on = false; play(m.snd, "stop"); play(m.end_snd, "play_once") end
		end
	end
	for _, f in ipairs(FLOW) do
		local g = f.get()
		f.gain = (f.gain or 0) + (g - (f.gain or 0)) * 0.2           -- 0.25 s smoothing
		if f.gain > 0.02 then
			if not f.on then f.on = true; play(f.snd, "play_continue") end
			if f.snd then pcall(function() f.snd:update(f.pitch and f.pitch() or nil, f.gain, nil) end) end
		elseif f.on then f.on = false; play(f.snd, "stop") end
	end
	local r, c = getp("SND_RELEASE"), getp("FM_CHUTE")
	if released and r > released then play(thump, "play_once") end
	if chute and settle <= 0 and c > 0.5 and chute <= 0.5 then play(thump, "play_once") end
	released, chute = r, c
end

need_to_be_closed = false
