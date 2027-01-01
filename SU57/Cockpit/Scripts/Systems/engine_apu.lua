-- Engines and APU panel. Drives the FM parameters APU_SWITCH, ENG_START_L / ENG_START_R.
-- Start sequence (cold): Battery ON -> APU ON (wait ~12 s, APU RPM > 95 %) -> Engine master ON ->
-- Start button. The FM spins the core with the APU air starter, lights at 22 % N2 and settles at 66 %.
-- Autostart / autostop (RShift+Home / End) run inside the FM; FM_AUTO_SEQ tells this device to move the
-- switches with it (1 = autostart running: battery, pumps, masters ON; 2 = autostop: pumps and masters OFF).
-- Crossfeed (КОЛЬЦ, roadmap EN-6): with it ON one running pump feeds both engines, so a failed pump does not cost an
-- engine. Fire handles (EN-5): FIRE_HANDLE_x makes the FM shut that engine's fuel and fire its extinguisher bottle.
-- Fuel dump (EN-7) and the refuelling probe (FM-9b) are commands to the FM: FUEL_DUMP_CMD, PROBE_CMD.
-- Fuel reaches an engine only with a pump AND its master ON: ENG_FUEL_CUT_x = 1 otherwise (0 = normal, so the
-- FM sees "fuel on" before this script first runs, e.g. on hot and air starts).
dofile(LockOn_Options.script_path .. "Systems/common.lua")

local dev = GetSelf()
local DT = 0.05
make_default_activity(DT)

local apu, pumpL, pumpR, masterL, masterR = false, false, false, false, false
local xfeed, dump, probe = false, false, false
local fire = { L = false, R = false }
local start_pulse = { L = 0, R = 0 }

for _, c in ipairs({ "APU", "EngStartL", "EngStartR", "FuelPumpL", "FuelPumpR", "EngMasterL", "EngMasterR",
                     "FireHandleL", "FireHandleR", "Crossfeed", "CrossfeedToggle", "FuelDump", "FuelDumpToggle", "Probe", "ProbeToggle" }) do
	dev:listen_command(device_commands[c])
end

function post_initialize()
	local al51 = tonumber(aircraft_property("ENGINE_TYPE")) == 2          -- mission-editor option: 1 AL-41F1, 2 AL-51F1
	setp("ENG_AL51", al51 and 1 or 0); dev_log("ME ENGINE_TYPE=" .. tostring(aircraft_property("ENGINE_TYPE")))
	local birth = LockOn_Options.init_conditions.birth_place
	local hot = birth == "GROUND_HOT" or birth == "AIR_HOT"
	pumpL, pumpR, masterL, masterR = hot, hot, hot, hot
	for _, a in ipairs({ 108, 109, 110, 111 }) do set_arg(a, hot and 1 or 0) end
	setp("APU_SWITCH", 0); setp("ENG_START_L", 0); setp("ENG_START_R", 0)
end

-- Why a start button did nothing. The FM needs air: the APU above 90 %, or the other engine above 60 %.
local START = {
	L = { pump = tr("Left fuel pump is OFF"), master = tr("Left engine master is OFF") },
	R = { pump = tr("Right fuel pump is OFF"), master = tr("Right engine master is OFF") },
}
local NO_POWER = tr("No electrical power: battery is OFF")
local function start_hint(side, master, pump, other)
	local state = getp("FM_ENG_STATE_" .. side)
	if state > 0.5 and state < 3.5 then return end                      -- turning or running already (4 = flamed out)
	if not dc_power() then hint(NO_POWER)
	elseif not master then hint(START[side].master)
	elseif not (pump or xfeed) then hint(START[side].pump)
	elseif getp("FM_APU_RPM") <= 0.9 and getp("FM_RPM_" .. other) <= 60 then hint(tr("No air for the start: wait until the APU is running")) end
end

function SetCommand(command, value)
	local C = device_commands
	if command == C.APU then apu = on(value); set_arg(105, apu and 1 or 0)
		if apu and not dc_power() then hint(NO_POWER) end
	elseif command == C.FuelPumpL then pumpL = on(value); set_arg(108, pumpL and 1 or 0)
	elseif command == C.FuelPumpR then pumpR = on(value); set_arg(109, pumpR and 1 or 0)
	elseif command == C.EngMasterL then masterL = on(value); set_arg(110, masterL and 1 or 0)
	elseif command == C.EngMasterR then masterR = on(value); set_arg(111, masterR and 1 or 0)
	elseif command == C.Crossfeed or command == C.CrossfeedToggle then
		if command == C.Crossfeed then xfeed = on(value) elseif on(value) then xfeed = not xfeed end
		set_arg(104, xfeed and 1 or 0)
	elseif command == C.FuelDump or command == C.FuelDumpToggle then
		if command == C.FuelDump then dump = on(value) elseif on(value) then dump = not dump end
		set_arg(103, dump and 1 or 0)
	elseif command == C.Probe or command == C.ProbeToggle then
		if command == C.Probe then probe = on(value) elseif on(value) then probe = not probe end
		set_arg(131, probe and 1 or 0)
	elseif command == C.FireHandleL then fire.L = on(value); set_arg(112, fire.L and 1 or 0)
	elseif command == C.FireHandleR then fire.R = on(value); set_arg(113, fire.R and 1 or 0)
	elseif command == C.EngStartL then
		set_arg(106, on(value) and 1 or 0)
		if on(value) then start_hint("L", masterL, pumpL, "R") end
		if on(value) and masterL and dc_power() then start_pulse.L = 0.5 end
	elseif command == C.EngStartR then
		set_arg(107, on(value) and 1 or 0)
		if on(value) then start_hint("R", masterR, pumpR, "L") end
		if on(value) and masterR and dc_power() then start_pulse.R = 0.5 end
	end
end

local function set_pumps_masters(v)
	pumpL, pumpR, masterL, masterR = v, v, v, v
	for _, a in ipairs({ 108, 109, 110, 111 }) do set_arg(a, v and 1 or 0) end
end

local last_seq = 0
local function follow_autostart()
	local seq = getp("FM_AUTO_SEQ")
	if seq == last_seq then return end
	if last_seq == 1 and seq == 0 then user_message(tr("Autostart complete. Both engines are running."), 10) end
	last_seq = seq
	if seq == 1 then
		set_pumps_masters(true)
		user_message(tr("Autostart in progress. Keep the throttles at idle."), 10)
		local elec = GetDevice(devices.ELECTRIC_SYSTEM)      -- battery ON, as a click (moves the switch too)
		if elec then pcall(function() elec:performClickableAction(device_commands.Battery, 1, false) end) end
	elseif seq == 2 then
		set_pumps_masters(false)
	end
end

function update()
	follow_autostart()
	setp("APU_SWITCH", (apu and dc_power()) and 1 or 0)
	setp("APU_PCT", getp("FM_APU_RPM") * 100)            -- FM gives 0..1; the MFI ENG page shows percent (test 2-4)
	-- The FM latches a start on a short pulse; holding it would restart after a shutdown.
	setp("ENG_START_L", start_pulse.L > 0 and 1 or 0)
	setp("ENG_START_R", start_pulse.R > 0 and 1 or 0)
	start_pulse.L = math.max(0, start_pulse.L - DT)
	start_pulse.R = math.max(0, start_pulse.R - DT)
	setp("ENG_PUMP_L", pumpL and 1 or 0)
	setp("ENG_PUMP_R", pumpR and 1 or 0)
	local feed_l, feed_r = pumpL or (xfeed and pumpR), pumpR or (xfeed and pumpL)
	setp("ENG_FUEL_CUT_L", (feed_l and masterL) and 0 or 1)
	setp("ENG_FUEL_CUT_R", (feed_r and masterR) and 0 or 1)
	setp("ENG_XFEED", xfeed and 1 or 0)
	setp("FIRE_HANDLE_L", fire.L and 1 or 0); setp("FIRE_HANDLE_R", fire.R and 1 or 0)
	setp("FUEL_DUMP_CMD", (dump and dc_power()) and 1 or 0)
	setp("PROBE_CMD", probe and 1 or 0)
end

local C = device_commands
switch_keys(dev, { [C.APUToggle] = { { C.APU, 105 } }, [C.PumpsToggle] = { { C.FuelPumpL, 108 }, { C.FuelPumpR, 109 } },
                   [C.MastersToggle] = { { C.EngMasterL, 110 }, { C.EngMasterR, 111 } } })

need_to_be_closed = false
