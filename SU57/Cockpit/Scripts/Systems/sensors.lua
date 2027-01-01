-- Missile approach warning, data link and IRST: switches, alarm and display data. The sensing itself is DCS code that
-- SU57_EFM.dll runs (SU57_EFM/src/Native.cpp); it reports through cockpit parameters:
--   in  NAT_MWS (1 = on), NAT_MWS_DEV (device number), NAT_DL (0 off, 1 receive, 2 receive and send), NAT_IRST
--   out NAT_MWS_STATE / NAT_DL_STATE / NAT_IRST_STATE: 0 off, 1 working, 2 other DCS version, 3 failed, 4 starting
--       MWS_T<i>_VIS / _REL (rad, right +) / _EL / _TGO (s)       i = 1..8, most urgent first
--       DL_T<i>_VIS / _N / _E / _ALT / _HDG / _SPD / _IFF / _MEMBER / _ID       i = 1..24, nearest first
--       IRST_T<i>_VIS / _AZ (rad, right +) / _EL / _NUM           i = 1..16
-- Published for the displays:
--   SENS_MWS / SENS_DL / SENS_IRST  0 not fitted (SU57/features.lua), 1 off, 2 on, 3 not available, 4 receive only
--   MWS_S<i>_VIS / _X / _Y / _DEG (ring = 1, urgent near the centre), MWS_WARN (blinking), MWS_CLOCK, MWS_CLOSE (starts the
--   dispenser program in CM AUTO, weapon_system.lua), DL_S<i>_VIS / _X / _Y / _IFF / _DIR (map, ring 0.72),
--   DL_COUNT, IRST_S<i>_VIS / _DEG (map strobe) / _IFF / _HX / _HY (HUD units), IRST_COUNT
dofile(LockOn_Options.script_path .. "Systems/common.lua")
dofile(LockOn_Options.script_path .. "Systems/nav_math.lua")

local dev = GetSelf()
local DT = 0.1
make_default_activity(DT)
local sensor = get_base_data and get_base_data() or nil

local FITTED = { MWS = feature("missile_warning"), DL = feature("datalink"), IRST = feature("irst") }
local N_MWS, N_DL, N_IR = 8, 24, 16
local CLOSE_S = 12                  -- s to impact: dispense
local HUD_UNIT = 0.130              -- rad per HUD display unit (HUD_page.lua UNIT)
local R = 0.72                      -- ring radius of the map (map.lua)
local dl_mode, ir_on = 2, true      -- data link receives and sends, IRST on at start
local t, told, sound, sounding = 0, false, nil, false

dev:listen_command(device_commands.DatalinkMode)
dev:listen_command(device_commands.IRSTToggle)

function SetCommand(command, value)
	if not on(value) then return end
	if command == device_commands.DatalinkMode then dl_mode = (dl_mode + 2) % 3       -- send + receive, receive, off
	elseif command == device_commands.IRSTToggle then ir_on = not ir_on end
end

function post_initialize()
	pcall(function() sound = create_sound_host("SU57_MWS_TONES", "HEADPHONES", 0, 0, 0):create_sound("Aircrafts/SU57/su57_mws") end)
end

local function hide(prefix, first, n) for i = first, n do setp(prefix .. i .. "_VIS", 0) end end

local function switch(name, wanted)          -- value for the DLL, state for the displays
	local want = FITTED[name] and ac_power() and wanted or 0
	setp("NAT_" .. name, want)
	local state = getp("NAT_" .. name .. "_STATE")
	local show = not FITTED[name] and 0 or want == 0 and 1 or (state == 2 or state == 3) and 3 or (name == "DL" and want == 1) and 4 or 2
	setp("SENS_" .. name, show)
	return show == 2 or show == 4
end

local function missile_warning()
	local ok = switch("MWS", getp("RWR_OFF") < 0.5 and 1 or 0)        -- one switch for the whole warning suite (EW panel)
	local n, close = 0, false
	for i = 1, N_MWS do
		local m, s = "MWS_T" .. i .. "_", "MWS_S" .. i .. "_"
		local vis = ok and getp(m .. "VIS") > 0.5
		setp(s .. "VIS", vis and 1 or 0)
		if vis then
			n = n + 1
			local rel, tgo = getp(m .. "REL"), getp(m .. "TGO")
			local r = math.max(0.25, math.min(0.95, 0.25 + 0.7 * tgo / 30))
			setp(s .. "X", r * math.sin(rel)); setp(s .. "Y", r * math.cos(rel)); setp(s .. "DEG", math.deg(rel))
			if n == 1 then setp("MWS_CLOCK", (math.floor(math.deg(rel) / 30 + 0.5) - 1) % 12 + 1) end
			if tgo > 0 and tgo < CLOSE_S then close = true end
		end
	end
	setp("MWS_WARN", (n > 0 and t % 0.5 < 0.3) and 1 or 0)
	setp("MWS_CLOSE", close and 1 or 0)
	if sound and (n > 0) ~= sounding then
		sounding = n > 0
		if sounding then try(sound, "play_continue") else try(sound, "stop") end
	end
end

local function datalink()
	local ok = switch("DL", dl_mode)
	if not (ok and sensor) then hide("DL_S", 1, N_DL); setp("DL_COUNT", 0); return end
	local n, _, e = sensor.getSelfCoordinates()
	local hdg, rng = getp("FM_HEADING"), math.max(1, getp("MAP_RANGE_KM")) * 1000
	-- a contact our own radar shows is not drawn twice
	local own = {}
	for i = 1, 20 do
		local c = "RDR_C" .. i .. "_"
		if getp(c .. "VIS") > 0.5 then
			local r, az = getp(c .. "R"), getp(c .. "AZ")
			own[#own + 1] = { r * math.sin(az), r * math.cos(az), math.max(2000, 0.04 * r) }
		end
	end
	local count = 0
	for i = 1, N_DL do
		local d, s = "DL_T" .. i .. "_", "DL_S" .. i .. "_"
		local vis = getp(d .. "VIS") > 0.5
		if vis then
			count = count + 1
			local x, y, inside = NAV.map_xy(n, e, getp(d .. "N"), getp(d .. "E"), hdg, rng, R)
			vis = inside
			for _, o in ipairs(own) do
				if math.sqrt((x * rng / R - o[1]) ^ 2 + (y * rng / R - o[2]) ^ 2) < o[3] then vis = false end
			end
			setp(s .. "X", x); setp(s .. "Y", y); setp(s .. "IFF", getp(d .. "IFF"))
			setp(s .. "DIR", math.deg(getp(d .. "HDG")) - hdg)
		end
		setp(s .. "VIS", vis and 1 or 0)
	end
	setp("DL_COUNT", count)
end

-- Who is that heat source? The name comes from a data-link or radar track on the same bearing (within 1.5 deg), so it also
-- works with our own radar silent, as long as the link has the aircraft. 0 unknown, 1 friend, 2 hostile.
local function identify(az)
	local best, who = math.rad(1.5), 0
	local function try_track(a, iff)
		local d = math.abs((a - az + math.pi) % (2 * math.pi) - math.pi)
		if iff > 0.5 and d < best then best, who = d, iff end
	end
	if sensor and getp("DL_COUNT") > 0 then
		local n, _, e = sensor.getSelfCoordinates()
		local hdg = math.rad(getp("FM_HEADING"))
		for i = 1, N_DL do
			local d = "DL_T" .. i .. "_"
			if getp(d .. "VIS") > 0.5 then
				local dn, de = getp(d .. "N") - n, getp(d .. "E") - e
				local c, s = math.cos(hdg), math.sin(hdg)
				try_track((math.atan2 or math.atan)(-dn * s + de * c, dn * c + de * s), getp(d .. "IFF"))
			end
		end
	end
	for i = 1, 20 do
		local c = "RDR_C" .. i .. "_"
		if getp(c .. "VIS") > 0.5 then try_track(getp(c .. "AZ"), getp(c .. "IFF")) end
	end
	return who
end

local function irst()
	local ok = switch("IRST", ir_on and 1 or 0)
	local count = 0
	for i = 1, N_IR do
		local c, s = "IRST_T" .. i .. "_", "IRST_S" .. i .. "_"
		local vis = ok and getp(c .. "VIS") > 0.5
		if vis then
			count = count + 1
			local az, el = getp(c .. "AZ"), getp(c .. "EL")
			setp(s .. "IFF", identify(az))
			setp(s .. "DEG", math.deg(az)); setp(s .. "HX", az / HUD_UNIT); setp(s .. "HY", el / HUD_UNIT)
		end
		setp(s .. "VIS", vis and 1 or 0)
	end
	setp("IRST_COUNT", count)
end

function update()
	t = t + DT
	setp("NAT_MWS_DEV", devices.MWS)
	missile_warning(); datalink(); irst()
	if not told and t > 8 then
		told = true
		for name, what in pairs({ MWS = tr("Missile warning"), DL = tr("Data link"), IRST = tr("Infrared search") }) do
			local st = getp("NAT_" .. name .. "_STATE")
			if st == 2 then user_message(tr("Missile warning, data link and infrared search are off: they need an update for this DCS version. Everything else works."), 12); break
			elseif st == 3 then user_message(what .. ": " .. tr("switched off after an error. It works again after a restart of DCS."), 12) end
		end
	end
end

need_to_be_closed = false
