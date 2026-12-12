-- Flight aids: autopilot requests (the logic is in SU57_EFM.dll, roadmap FM-7), drag chute (FM-12),
-- radar altimeter (AV-5) and bingo fuel (EN-4).
--   Autopilot: AP_REQ_MODE 0 off / 1 attitude hold / 2 altitude hold / 3 return to level; AP_REQ_N counts requests.
--              The FM answers in FM_AP_MODE (it drops out on stick input, on the ground or in DIRECT).
--   Chute:     CHUTE_CMD 1 = release, 2 = jettison. FM_CHUTE 0 stowed / 1 out / 2 gone (torn off above ~330 km/h).
--   Radar altitude: RALT_M (FM_AGL, valid below 1500 m and 60 deg bank / pitch), RALT_VALID.
--   Bingo:     BINGO_KG (mission-editor option BINGO, keys +/- 500 kg), LAMP_BINGO.
dofile(LockOn_Options.script_path .. "Systems/common.lua")

local dev = GetSelf()
local DT = 0.1
make_default_activity(DT)

local req_n = 0
local chute_cmd = 0
local bingo = 2000
local RALT_MAX = 1500

-- Ejection on a long press (as the Su-35S community mod 2.0.37): hold the eject key for EJECT_HOLD seconds
-- (Options > Special > Su-57), then the seat fires through DCS's own eject command (iCommandPlaneEject 83, which
-- DCS wants three times). Releasing early cancels. Replaces the stock "press three times" binding.
local EJECT = 83
local eject_hold = (tonumber(plugin_option("ejectHoldTenths", 10)) or 10) / 10
local eject_t, eject_sent = nil, 0

for _, c in ipairs({ "APAtt", "APAlt", "APLevel", "APOff", "DragChute", "BingoUp", "BingoDown", "BingoKnob", "EjectHold" }) do
	dev:listen_command(device_commands[c])
end

local function ap_request(mode)
	req_n = req_n + 1
	setp("AP_REQ_MODE", mode)
	setp("AP_REQ_N", req_n)
end

function post_initialize()
	setp("AP_REQ_MODE", 0); setp("AP_REQ_N", 0); setp("CHUTE_CMD", 0)
	bingo = tonumber(aircraft_property("BINGO")) or 2000
	set_arg(156, bingo / 10000)
	dev_log("ME BINGO=" .. tostring(aircraft_property("BINGO")) .. " bingo=" .. bingo)
end

function SetCommand(command, value)
	local C = device_commands
	if command == C.EjectHold then
		if on(value) then eject_t = eject_t or 0 else eject_t = nil; eject_sent = 0 end
		return
	end
	if command == C.BingoKnob then                        -- 0.05 per step = 500 kg
		bingo = math.max(0, math.min(9000, math.floor(value / 0.05 + 0.5) * 500)); set_arg(156, bingo / 10000); return
	end
	local button = ({ [C.APAtt] = 151, [C.APAlt] = 152, [C.APLevel] = 153, [C.APOff] = 154, [C.DragChute] = 155 })[command]
	if button then set_arg(button, on(value) and 1 or 0) end
	if not on(value) then return end
	if command == C.APAtt then ap_request(getp("FM_AP_MODE") == 1 and 0 or 1)       -- the keys toggle
	elseif command == C.APAlt then ap_request(getp("FM_AP_MODE") == 2 and 0 or 2)
	elseif command == C.APLevel then ap_request(3)
	elseif command == C.APOff then ap_request(0)
	elseif command == C.DragChute then
		-- first press releases the chute, the second jettisons it (on the runway, before taxiing off)
		local st = getp("FM_CHUTE")
		if st == 0 then chute_cmd = 1 elseif st == 1 then chute_cmd = 2 end
		setp("CHUTE_CMD", chute_cmd)
	elseif command == C.BingoUp then bingo = math.min(9000, bingo + 500)
	elseif command == C.BingoDown then bingo = math.max(0, bingo - 500)
	end
	set_arg(156, bingo / 10000)
end

function update()
	-- ejection hold timer; the three eject commands go out one per update once the hold time is reached
	if eject_t then
		eject_t = eject_t + DT
		setp("EJECT_HOLD", math.min(1, eject_t / math.max(0.1, eject_hold)))
		if eject_t >= eject_hold and eject_sent < 3 then dispatch_action(nil, EJECT); eject_sent = eject_sent + 1 end
	else setp("EJECT_HOLD", 0) end
	-- radar altimeter: needs DC power, works up to 1500 m and within 60 deg of level
	local agl = getp("FM_AGL")
	local roll, pitch = math.abs(getp("FM_ROLL")), math.abs(getp("FM_PITCH"))
	local valid = dc_power() and agl < RALT_MAX and roll < 60 and pitch < 60
	setp("RALT_M", valid and math.max(0, agl) or 0)
	setp("RALT_VALID", valid and 1 or 0)
	-- bingo
	setp("BINGO_KG", bingo)
	setp("LAMP_BINGO", (dc_power() and getp("FM_FUEL") < bingo and getp("FM_WOW") < 0.5) and 1 or 0)
	-- autopilot annunciation for the HUD / MFI: 1 ATT, 2 ALT, 3 LVL
	setp("AP_MODE", ac_power() and getp("FM_AP_MODE") or 0)
end

need_to_be_closed = false
