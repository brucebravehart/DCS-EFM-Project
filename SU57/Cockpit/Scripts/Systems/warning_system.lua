-- Warnings and annunciators: master caution, engine fire, low fuel, generator failure.
dofile(LockOn_Options.script_path .. "Systems/common.lua")

local dev = GetSelf()
local DT = 0.1
make_default_activity(DT)

local acknowledged = {}
ap_off_t = 0          -- seconds left of the "AP OFF" caution after an autopilot disconnect (global: used above)
local test = false

dev:listen_command(device_commands.MasterCaution)
dev:listen_command(device_commands.WarnTest)

local conditions = {
	LOW_FUEL = function() return getp("FM_FUEL") < 1500 end,
	GEN_L    = function() return getp("FM_RPM_L") > 60 and getp("ELEC_GEN_L") < 0.5 end,
	GEN_R    = function() return getp("FM_RPM_R") > 60 and getp("ELEC_GEN_R") < 0.5 end,
	FIRE_L   = function() return getp("FM_FIRE_L") > 0.5 end,
	FIRE_R   = function() return getp("FM_FIRE_R") > 0.5 end,
	-- two hydraulic systems, one per engine (roadmap FM-8); on the ground only a failure counts, not a stopped engine
	HYD      = function() return (getp("FM_HYD1") < 0.5 and getp("FM_WOW") < 0.5) or getp("FM_FAIL_HYD") > 0.5 end,
	HYD2     = function() return (getp("FM_HYD2") < 0.5 and getp("FM_WOW") < 0.5) or getp("FM_FAIL_HYD2") > 0.5 end,
	-- emergency oxygen bottle in use because the engines give no air for the generator (AV-16)
	OXY      = function() return getp("FM_WOW") < 0.5 and getp("FM_OXY_S") < 590 end,
	-- mission-editor failures and flight aids (FM_FAIL_*: SU57_EFM.dll, BINGO / AP: Systems/flight_aids.lua)
	ENG_L    = function() return getp("FM_FAIL_ENG_L") > 0.5 end,
	ENG_R    = function() return getp("FM_FAIL_ENG_R") > 0.5 end,
	FCS      = function() return getp("FM_FAIL_FCS") > 0.5 or (getp("FCS_MODE") == 2 and getp("FM_WOW") < 0.5) end,
	GEAR     = function() return getp("FM_FAIL_GEAR") > 0.5 end,
	AIR_DATA = function() return getp("FM_FAIL_PITOT") > 0.5 end,
	BINGO    = function() return getp("LAMP_BINGO") > 0.5 end,
	AP_OFF   = function() return ap_off_t > 0 end,
}
-- Warnings (red, continuous tone) and cautions (amber, single chime). Order = order on the MFI caution page.
local ORDER = { "FIRE_L", "FIRE_R", "ENG_L", "ENG_R", "FCS", "HYD", "GEN_L", "GEN_R", "GEAR", "AIR_DATA",
                "LOW_FUEL", "BINGO", "AP_OFF", "HYD2", "OXY" }
local WARNING = { FIRE_L = true, FIRE_R = true, ENG_L = true, ENG_R = true, FCS = true }
local was_active, ap_prev = {}, 0
-- Text messages when a system fails (as the Su-35S community mod 2.0.30), Options > Special > Su-57.
local FAIL_MSG = {
	{ "FM_FAIL_ENG_L", tr("Left engine failure") }, { "FM_FAIL_ENG_R", tr("Right engine failure") },
	{ "FM_FAIL_GEN_L", tr("Left generator failure") }, { "FM_FAIL_GEN_R", tr("Right generator failure") },
	{ "FM_FAIL_HYD", tr("Hydraulic system 1 failure: slower controls, use the emergency gear extension") },
	{ "FM_FAIL_HYD2", tr("Hydraulic system 2 failure: slower controls") },
	{ "FM_FIRE_L", tr("Left engine fire: pull the left fire handle") }, { "FM_FIRE_R", tr("Right engine fire: pull the right fire handle") },
	{ "FM_FAIL_FCS", tr("Flight control computer failure: DIRECT mode, fly gently") }, { "FM_FAIL_GEAR", tr("Landing gear jammed: use the emergency gear extension") },
	{ "FM_FAIL_PITOT", tr("Air data failure: the airspeed reading is frozen") },
}
local fail_seen = {}
local show_fail_msg = plugin_flag("failureMessages", true)
local function failure_messages()
	for _, f in ipairs(FAIL_MSG) do
		local a = getp(f[1]) > 0.5
		if a and not fail_seen[f[1]] and show_fail_msg then user_message(f[2], 10) end
		fail_seen[f[1]] = a
	end
end
local snd = {}
local settle = 1.0        -- s after spawn before anything is judged: the flight model has not exported its values yet

-- Voice warnings (roadmap SN-4, phrases from tools/sounds/make_voice.py), Options > Special > Su-57.
-- One phrase at a time, highest priority first (list order). A phrase speaks when its condition becomes true and
-- then every `rep` seconds while it stays true (rep = nil: once per onset). Ground-only conditions are filtered.
local voice_on = plugin_flag("voiceWarnings", true)
local function air() return getp("FM_WOW") < 0.5 end
local function ralt() return getp("RALT_VALID") > 0.5 and getp("RALT_M") or 99999 end
local function gear_up() return getp("GEAR_STATE") < 1.5 end
local VOICE = {
	{ "pullup",   function() local v = getp("FM_VVI"); return air() and gear_up() and v < -15 and ralt() / -v < 6 end, 2 },
	{ "fire_l",   function() return conditions.FIRE_L() end, 6 },
	{ "fire_r",   function() return conditions.FIRE_R() end, 6 },
	{ "launch",   function() return getp("RWR_LAUNCH_RAW") > 0.5 or getp("MWS_CLOSE") > 0.5 end, 4 },
	{ "angle",    function() return air() and getp("FM_STALL_WARN") > 0.5 end, 3 },
	{ "overg",    function() return getp("FM_NZ") > 9.3 end, 3 },
	{ "eng_l",    function() return air() and (conditions.ENG_L() or getp("FM_ENG_STATE_L") == 4) end, nil },
	{ "eng_r",    function() return air() and (conditions.ENG_R() or getp("FM_ENG_STATE_R") == 4) end, nil },
	{ "fcs",      function() return conditions.FCS() end, nil },
	{ "hyd",      function() return conditions.HYD() or conditions.HYD2() end, nil },
	{ "gen",      function() return conditions.GEN_L() or conditions.GEN_R() end, nil },
	{ "speed",    function() return getp("FM_IAS") > 1450 or getp("FM_MACH") > 2.25 end, 5 },
	{ "altitude", function() return air() and gear_up() and ralt() < 50 and getp("FM_IAS") > 300 end, nil },
	{ "gear",     function() return air() and gear_up() and ralt() < 250 and getp("FM_IAS") < 380 and getp("FM_VVI") < -1 end, 5 },
	{ "fuel600",  function() return air() and getp("FM_FUEL") < 600 end, nil },
	{ "fuel1500", function() return air() and getp("FM_FUEL") < 1500 and getp("FM_FUEL") >= 600 end, nil },
	{ "bingo",    function() return conditions.BINGO() end, nil },
	{ "apoff",    function() return ap_off_t > 4.5 end, nil },
	{ "chute",    function() return getp("FM_CHUTE") == 1 end, nil },
}
local vstate, vsnd = {}, {}     -- per phrase: { active, next_t }; sound handles
local vclock, vplaying = 0, nil
local function voice_update()
	vclock = vclock + DT
	if vplaying and vplaying:is_playing() then return end
	vplaying = nil
	for _, v in ipairs(VOICE) do
		local name, cond, rep = v[1], v[2], v[3]
		local st = vstate[name] or { active = false, next_t = 0 }; vstate[name] = st
		local a = cond()
		if a and (not st.active or (rep and vclock >= st.next_t)) and not vplaying then
			if voice_on and vsnd[name] then vsnd[name]:play_once(); vplaying = vsnd[name] end
			st.next_t = vclock + (rep or 1e9)
		end
		st.active = a
	end
	-- low-altitude cue on the HUD (roadmap AV-5): gear up, below 50 m radar altitude
	setp("HUD_LOWALT", (vstate.altitude and vstate.altitude.active or (vstate.pullup and vstate.pullup.active)) and 1 or 0)
end

function SetCommand(command, value)
	if command == device_commands.MasterCaution then
		set_arg(160, on(value) and 1 or 0)
		if on(value) then for k, f in pairs(conditions) do if f() then acknowledged[k] = true end end end
	elseif command == device_commands.WarnTest then
		set_arg(161, on(value) and 1 or 0)
		test = on(value)
	end
end

function post_initialize()
	-- warning tones in the pilot's headset (Sounds/sdef/Aircrafts/SU57, tools/sounds/make_sounds.py)
	pcall(function()
		local host = create_sound_host("SU57_WARN_TONES", "HEADPHONES", 0, 0, 0)
		snd.warn = host:create_sound("Aircrafts/SU57/su57_warning")
		snd.caut = host:create_sound("Aircrafts/SU57/su57_caution")
		snd.apoff = host:create_sound("Aircrafts/SU57/su57_ap_off")
	end)
	-- voice: its own host, so a phrase and a tone can sound together
	pcall(function()
		local vh = create_sound_host("SU57_VOICE", "HEADPHONES", 0, 0, 0)
		for _, v in ipairs(VOICE) do vsnd[v[1]] = vh:create_sound("Aircrafts/SU57/voice/su57_v_" .. v[1]) end
	end)
end

local function play(s, loop)
	if not s then return end
	if loop then if not s:is_playing() then s:play_continue() end else s:play_once() end
end
local function stop(s) if s and s:is_playing() then s:stop() end end

function update()
	settle = settle - DT
	if settle > 0 then return end
	failure_messages()
	if dc_power() then voice_update() end
	-- autopilot disconnect: caution for 5 s plus its own tone, unless the pilot switched it off with the AP OFF key
	local ap = getp("FM_AP_MODE")
	if ap_prev > 0 and ap == 0 and getp("AP_REQ_MODE") ~= 0 then ap_off_t = 5; play(snd.apoff) end
	ap_prev = ap
	ap_off_t = math.max(0, ap_off_t - DT)
	if not dc_power() then
		stop(snd.warn)
		for i, k in ipairs(ORDER) do setp("CAUT_" .. i, 0) end
		setp("MFI_ALERT", 0); setp("MFI_ALERT_W", 0)
		for _, l in ipairs({ "MASTER_CAUTION", "LOW_FUEL", "GEN_L", "GEN_R", "FIRE_L", "FIRE_R" }) do setp("LAMP_" .. l, 0) end
		return
	end
	local caution, warning, new_caution = false, false, false
	for k, f in pairs(conditions) do
		local active = f()
		if not active then acknowledged[k] = nil end
		if active and not acknowledged[k] then
			caution = true
			if WARNING[k] then warning = true end
			if not was_active[k] and not WARNING[k] then new_caution = true end
		end
		was_active[k] = active
		if k ~= "HYD" and k ~= "HYD2" then setp("LAMP_" .. k, (active or test) and 1 or 0) end
	end
	setp("LAMP_MASTER_CAUTION", (caution or test) and 1 or 0)
	setp("WARN_HYD", (conditions.HYD() or conditions.HYD2()) and 1 or 0)
	-- MFI caution page (AV-8): CAUT_i = 0 clear, 1 caution (amber), 2 warning (red); acknowledged ones stay listed
	local n = 0
	for i, k in ipairs(ORDER) do
		local a = was_active[k] or test
		setp("CAUT_" .. i, a and (WARNING[k] and 2 or 1) or 0)
		if a then n = n + 1 end
	end
	setp("CAUT_COUNT", n)
	-- message at the top of every display page: the first condition of ORDER that is not acknowledged yet
	local msg, sev = 0, 0
	for i, k in ipairs(ORDER) do
		if was_active[k] and not acknowledged[k] then msg, sev = i, WARNING[k] and 2 or 1; break end
	end
	setp("MFI_ALERT", msg); setp("MFI_ALERT_W", sev)
	-- tones (SN-4): warnings sound until acknowledged with Master Caution; a new caution chimes once
	if warning then play(snd.warn, true) else stop(snd.warn) end
	if new_caution and getp("FM_WOW") < 0.5 then play(snd.caut) end
end

need_to_be_closed = false
