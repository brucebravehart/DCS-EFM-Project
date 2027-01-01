-- Pilot assistant: one short suggestion at the top of the right display (MFI/MFI_pages.lua ADVICE). The real aircraft is said
-- to suggest actions to its single pilot; how it does so is not public, so the rules here are our own. It only suggests:
-- nothing is switched, and a red warning that is not acknowledged hides it. Options > Special > Su-57 switches it off.
--   MFI_ADVICE: 0 none, 1 break left, 2 break right, 3 hold course (missile abeam), 4 dispensers on, 5 jammer on, 6 gear down,
--   7 gear up, 8 drag chute, 9 return to base, 10 weapons empty, 11 master arm on, 12 launch, 13 close in
dofile(LockOn_Options.script_path .. "Systems/common.lua")

local DT = 0.1
make_default_activity(DT)
local ACTIVE = feature("assistant") and plugin_flag("assistant", true)
local MIN_SHOW = 1.5                  -- s a suggestion stays at least, unless a more urgent one replaces it
local shown, shown_t = 0, 0
local flown, had_stores, last_break = false, false, 0

-- A missile loses most energy when it has to follow a target that flies across its path: turn so that it comes from the side.
local function beam(deg)              -- deg: bearing of the missile from the nose, right positive
	local d = (deg + 180) % 360 - 180
	local off = math.abs(d) - 90
	if math.abs(off) < 15 then return 3 end
	local left = (d >= 0) == (off < 0)
	if math.abs(d) < 8 or math.abs(d) > 172 then left = last_break ~= 2 end       -- dead ahead or astern: stay with the first turn
	last_break = left and 1 or 2
	return last_break
end

local function threat()
	if getp("MWS_CLOSE") > 0.5 then return beam(getp("MWS_S1_DEG")) end
	for i = 1, 8 do
		local t = "RWR_T" .. i .. "_"
		if getp(t .. "VIS") > 0.5 and getp(t .. "LAUNCH") > 0.5 then return beam(getp(t .. "DEG")) end
	end
	last_break = 0
	if getp("RWR_LOCK") > 0.5 then
		if getp("CM_MODE") < 0.5 then return 4 end
		if getp("ECM_ON") < 0.5 and getp("ECM_AUTO") < 0.5 then return 5 end
	end
	return 0
end

local function flying()
	local ias, vy, gear = getp("FM_IAS"), getp("FM_VVI"), getp("GEAR_STATE")
	local agl = getp("RALT_VALID") > 0.5 and getp("RALT_M") or 99999
	if gear == 0 and agl < 400 and ias < 420 and vy < -1 then return 6 end
	if gear == 2 and ias > 450 and vy > 2 then return 7 end
	if getp("LAMP_BINGO") > 0.5 then return 9 end
	local stores = getp("GUN_ROUNDS")
	for n = 1, 12 do if getp("WPN_ST" .. n .. "_TYPE") ~= 11 then stores = stores + getp("WPN_ST" .. n .. "_COUNT") end end     -- 11 = drop tank
	if stores > 0 then had_stores = true elseif had_stores then return 10 end
	local typ = getp("HUD_WPN_TYPE")
	if getp("RDR_LOCK") > 0.5 and getp("RDR_L_IFF") ~= 1 and (typ == 1 or typ == 2 or (typ >= 7 and typ <= 9)) then
		if getp("RDR_IN_ZONE") > 0 then return getp("LAMP_MASTER_ARM") > 0.5 and 12 or 11 end
		if getp("LAMP_MASTER_ARM") > 0.5 and getp("RDR_L_RANGE") > getp("RDR_RMAX") then return 13 end
	end
	return 0
end

local function advice()
	if not ACTIVE or not ac_power() or getp("MFI_ALERT_W") > 1.5 then return 0 end
	if getp("FM_WOW") > 0.5 then      -- landing roll
		return (flown and getp("FM_CHUTE") == 0 and getp("FM_IAS") > 180 and getp("FM_THROTTLE") < 0.2) and 8 or 0
	end
	flown = true
	local a = threat()
	return a > 0 and a or flying()
end

function update()
	local a = advice()
	shown_t = shown_t + DT
	if a ~= shown and (shown == 0 or shown_t >= MIN_SHOW or (a > 0 and a < shown)) then shown, shown_t = a, 0 end
	if getp("MFI_ALERT_W") > 1.5 or not ac_power() then shown = 0 end
	setp("MFI_ADVICE", shown)
end

need_to_be_closed = false
