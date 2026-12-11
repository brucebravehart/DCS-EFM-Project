-- Weapons and countermeasures (avSimpleWeaponSystem).
-- Release logic: a store in a bay opens its doors (WPN_BAY_MAIN_CMD / WPN_BAY_SIDE_CMD -> FM animates
-- them, 0.9 s main / 0.6 s side, and adds their drag); the store is launched once FM_BAY_* reports
-- fully open, and the doors close 2 s later. Wing stores launch at once and add drag via WPN_STORES_CD.
-- Station numbers match SU57.lua: 1-3 left wing, 4 left side bay, 5-8 main bays, 9 right side bay, 10-12 right wing.
dofile(LockOn_Options.script_path .. "Systems/common.lua")

local dev = GetSelf()
local DT = 0.05
make_default_activity(DT)

local N_ST = 12
local BAY  = { [4] = "SIDE", [9] = "SIDE", [5] = "MAIN", [6] = "MAIN", [7] = "MAIN", [8] = "MAIN" }
local WING = { 1, 2, 3, 10, 11, 12 }
local MODE_AA, MODE_AG, MODE_GUN = 0, 1, 2

-- CLSID -> weapon mode (AA / AG) and per-store drag on a wing station
local KIND = {
	-- stock stand-ins currently on the pylons (SU57.lua, SU57_STOCK)
	["{B4C01D60-A8A3-4237-BD72-CA7655BC0FE9}"] = MODE_AA, ["{FBC29BFE-3D24-4C64-B81D-941239D12249}"] = MODE_AA,
	["{X-31P}"] = MODE_AG, ["{X-31A}"] = MODE_AG, ["{X-29L}"] = MODE_AG,
	-- custom Su-57 weapons (Weapons/SU57_Weapons.lua, not loaded yet)
	["{SU57_R77M}"] = MODE_AA, ["{SU57_R74M2}"] = MODE_AA, ["{SU57_R37M}"] = MODE_AA,
	["{SU57_KH58USHK}"] = MODE_AG, ["{SU57_KH59MK2}"] = MODE_AG, ["{SU57_KH69}"] = MODE_AG, ["{SU57_KAB500S}"] = MODE_AG,
}
local CD_STORE = 0.0012

-- Countermeasure programs: { time s, chaff, flares } per salvo. The real Su-57 programs are not public;
-- these are plausible estimates. CM mode switch (arg 139): 0 OFF, 1 MAN (dispense button runs PROG_MAN),
-- 2 AUTO (as MAN, plus PROG_AUTO runs by itself when the RWR reports a missile launch).
local PROG_MAN  = { { 0.0, 1, 2 }, { 0.3, 1, 2 } }
local PROG_AUTO = { { 0.0, 2, 1 }, { 0.25, 2, 1 }, { 0.5, 2, 1 }, { 0.75, 2, 1 } }   -- radar threat: chaff-heavy
local AUTO_REPEAT = 2.0          -- s between AUTO programs while the launch warning lasts

local master_arm, mode, selected = false, MODE_AA, 0
local cm_mode = 0
local program, prog_t, auto_wait = {}, 0, 0
local pending = nil            -- { station = n, bay = "MAIN"/"SIDE" } waiting for doors
local close_timer = { MAIN = 0, SIDE = 0 }
local cm_side = 0

for _, c in ipairs({ "MasterArm", "WeaponMode", "StationStep", "Jettison", "CMMode", "CMDispense",
                     "WeaponRelease", "ChaffOnce", "FlareOnce" }) do
	dev:listen_command(device_commands[c])
end

local function info(n)                     -- n = 1-based station
	local i = try(dev, "get_station_info", n - 1)
	if type(i) ~= "table" then return nil end
	return i
end

local function count(n) local i = info(n); return i and i.count or 0 end
local function clsid(n) local i = info(n); return i and i.CLSID or "" end

local function step_station()
	for k = 1, N_ST do
		local n = ((selected + k - 1) % N_ST) + 1
		if count(n) > 0 and KIND[clsid(n)] == mode then selected = n; return end
	end
	selected = 0
end

-- HUD weapon block (roadmap HUD-3), R-73 seeker cue and tones (W-7 / HUD-9a), gun pipper (HUD-4).
-- The seeker and gun values come from the stock avSimpleWeaponSystem, read the same way as the Community
-- A-4E-C (WS_IR_MISSILE_* for its AIM-9, WS_GUN_PIPER_* with set_target_range): angles in radians, published
-- for the HUD in HUD units (1 = 130 mrad, HUD_page.lua UNIT).
local R77, R73 = "{B4C01D60-A8A3-4237-BD72-CA7655BC0FE9}", "{FBC29BFE-3D24-4C64-B81D-941239D12249}"
local GUN_RANGE = 500                          -- m, gun sight range
local GUN_FALLBACK_Y = -0.27                   -- fixed pipper (35 mrad below the waterline) if DCS gives no pipper
local HUD_RAD = 1000 / 130                     -- radians -> HUD units
local ir_station, tone_state, gun_set = 0, "", false
local snd = {}

local function clampu(v) return math.max(-0.85, math.min(0.85, v)) end

local function tone(state)                     -- "", "seek" or "lock"
	if state == tone_state then return end
	tone_state = state
	for k, s in pairs(snd) do
		if k == state then pcall(function() s:play_continue() end) else pcall(function() s:stop() end) end
	end
end

local function hud_weapons()
	local cl = selected > 0 and clsid(selected) or ""
	local typ = 0
	if mode == MODE_GUN then typ = 3 elseif cl == R77 then typ = 1 elseif cl == R73 then typ = 2
	elseif KIND[cl] == MODE_AG then typ = 4 end
	local total = 0
	if cl ~= "" then for n = 1, N_ST do if clsid(n) == cl then total = total + count(n) end end end
	setp("HUD_WPN_TYPE", typ); setp("HUD_WPN_COUNT", total); setp("HUD_WPN_ARM", master_arm and 1 or 0)

	-- R-73: the seeker runs while the station is selected (A-4E-C check_sidewinder); lock from the weapon system
	local ir = master_arm and mode == MODE_AA and cl == R73
	if ir and ir_station ~= selected then try(dev, "select_station", selected - 1); ir_station = selected end
	if not ir then ir_station = 0 end
	local lock = ir and getp("WS_IR_MISSILE_LOCK") > 0.5
	local az, el = 0, 0
	if lock then az, el = getp("WS_IR_MISSILE_TARGET_AZIMUTH"), getp("WS_IR_MISSILE_TARGET_ELEVATION")
	elseif ir then az, el = getp("WS_IR_MISSILE_SEEKER_DESIRED_AZIMUTH"), getp("WS_IR_MISSILE_SEEKER_DESIRED_ELEVATION") end
	setp("HUD_IR_VIS", ir and 1 or 0); setp("HUD_IR_LOCK", lock and 1 or 0)
	setp("HUD_IR_X", clampu(az * HUD_RAD)); setp("HUD_IR_Y", clampu(el * HUD_RAD))
	tone(lock and "lock" or (ir and "seek" or ""))

	-- gun: DCS computes the pipper once a target range is set
	local gun = mode == MODE_GUN
	if gun and not gun_set then try(dev, "set_target_range", GUN_RANGE); gun_set = true end
	if not gun then gun_set = false end
	local gx, gy = getp("WS_GUN_PIPER_AZIMUTH"), getp("WS_GUN_PIPER_ELEVATION")
	if gx == 0 and gy == 0 then gy = GUN_FALLBACK_Y / HUD_RAD end
	setp("HUD_GUN_VIS", gun and 1 or 0)
	setp("HUD_GUN_X", clampu(gx * HUD_RAD)); setp("HUD_GUN_Y", clampu(gy * HUD_RAD))
end

local function launch(n)
	try(dev, "launch_station", n - 1)
	if count(n) <= 0 then step_station() end
end

-- Gun: Space (WeaponRelease) in GUN mode pulls the trigger through DCS's own fire commands, as the Community
-- A-4E-C does (iCommandPlaneFire 84 / iCommandPlaneFireOff 85). LAlt+Space sends 84 / 85 directly in any mode.
local GUN_FIRE, GUN_FIRE_OFF = 84, 85
local gun_firing = false
local function gun_trigger(down)
	if down and not gun_firing then dispatch_action(nil, GUN_FIRE); gun_firing = true
	elseif not down and gun_firing then dispatch_action(nil, GUN_FIRE_OFF); gun_firing = false end
end

local function release()
	if not master_arm then return end
	if mode == MODE_GUN then gun_trigger(true) return end
	if selected == 0 or count(selected) == 0 then step_station() end
	if selected == 0 then return end
	local bay = BAY[selected]
	if bay then
		pending = { station = selected, bay = bay }
		setp("WPN_BAY_" .. bay .. "_CMD", 1)
	else
		launch(selected)
	end
end

local function dispense(n_chaff, n_flare)
	cm_side = 1 - cm_side          -- alternate the two dispensers (chaff_flare_dispenser in SU57.lua)
	if n_chaff > 0 then try(dev, "drop_chaff", n_chaff, cm_side) end
	if n_flare > 0 then try(dev, "drop_flare", n_flare, cm_side) end
end

local function start_program(p)
	program, prog_t = {}, 0
	for i, s in ipairs(p) do program[i] = s end
end

local function run_program()
	if #program == 0 then return end
	prog_t = prog_t + DT
	while program[1] and program[1][1] <= prog_t + 1e-6 do
		dispense(program[1][2], program[1][3])
		table.remove(program, 1)
	end
end

function post_initialize()
	setp("WPN_BAY_MAIN_CMD", 0); setp("WPN_BAY_SIDE_CMD", 0)
	local birth = LockOn_Options.init_conditions.birth_place
	if birth == "GROUND_HOT" or birth == "AIR_HOT" then cm_mode = 1 end   -- hot start: countermeasures MAN
	if aircraft_property("CM_AUTO") then cm_mode = 2 end                -- mission-editor option: program AUTO
	dev_log("ME CM_AUTO=" .. tostring(aircraft_property("CM_AUTO")) .. " cm_mode=" .. cm_mode)
	set_arg(139, cm_mode / 2)
	step_station()
	-- seeker tones in the pilot's headset (Sounds/sdef/Aircrafts/SU57, tools/sounds/make_sounds.py)
	pcall(function()
		local host = create_sound_host("SU57_WPN_TONES", "HEADPHONES", 0, 0, 0)
		snd.seek = host:create_sound("Aircrafts/SU57/su57_ir_seek")
		snd.lock = host:create_sound("Aircrafts/SU57/su57_ir_lock")
	end)
end

function SetCommand(command, value)
	local C = device_commands
	if command == C.MasterArm then master_arm = on(value); set_arg(135, master_arm and 1 or 0)
		if not master_arm then gun_trigger(false) end
	elseif command == C.WeaponMode then
		mode = math.max(0, math.min(2, math.floor(value * 2 + 0.5))); set_arg(136, mode / 2); step_station()
		if mode ~= MODE_GUN then gun_trigger(false) end
	elseif command == C.StationStep then set_arg(137, on(value) and 1 or 0); if on(value) then step_station() end
	elseif command == C.WeaponRelease then if on(value) then release() else gun_trigger(false) end
	elseif command == C.Jettison then
		set_arg(138, on(value) and 1 or 0)
		if on(value) then for _, n in ipairs(WING) do try(dev, "emergency_jettison", n - 1) end end
	elseif command == C.CMMode then cm_mode = math.floor(value * 2 + 0.5); set_arg(139, cm_mode / 2)
	elseif command == C.CMDispense then set_arg(140, on(value) and 1 or 0); if on(value) and cm_mode > 0 then start_program(PROG_MAN) end
	elseif command == C.ChaffOnce then dispense(1, 0)      -- single-shot keys work in any mode
	elseif command == C.FlareOnce then dispense(0, 1)
	end
end

function update()
	-- countermeasures
	run_program()
	auto_wait = math.max(0, auto_wait - DT)
	if cm_mode == 2 and getp("RWR_LAUNCH_RAW") > 0.5 and auto_wait <= 0 and #program == 0 then
		start_program(PROG_AUTO); auto_wait = AUTO_REPEAT
	end
	setp("CM_MODE", cm_mode)
	setp("CM_CHAFF", try(dev, "get_chaff_count") or 0)
	setp("CM_FLARE", try(dev, "get_flare_count") or 0)
	-- bay sequencing
	if pending then
		if getp("FM_BAY_" .. pending.bay) >= 0.99 then
			launch(pending.station)
			close_timer[pending.bay] = 2.0
			pending = nil
		end
	end
	for _, bay in ipairs({ "MAIN", "SIDE" }) do
		if close_timer[bay] > 0 then
			close_timer[bay] = close_timer[bay] - DT
			if close_timer[bay] <= 0 and not (pending and pending.bay == bay) then setp("WPN_BAY_" .. bay .. "_CMD", 0) end
		end
	end
	-- external store drag
	local cd = 0
	for _, n in ipairs(WING) do if count(n) > 0 then cd = cd + CD_STORE end end
	setp("WPN_STORES_CD", cd)
	-- data for MFI stores page / HUD
	for n = 1, N_ST do setp("WPN_ST" .. n .. "_COUNT", count(n)) end
	setp("WPN_SELECTED", selected)
	setp("WPN_MODE", mode)
	hud_weapons()
	setp("LAMP_MASTER_ARM", master_arm and 1 or 0)
end

need_to_be_closed = false
