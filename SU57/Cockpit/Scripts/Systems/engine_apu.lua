-- Engines and APU panel. Drives the FM parameters APU_SWITCH, ENG_START_L / ENG_START_R.
-- Start sequence (cold): Battery ON -> APU ON (wait ~12 s, APU RPM > 95 %) -> Engine master ON ->
-- Start button. The FM spins the core with the APU air starter, lights at 22 % N2 and settles at 66 %.
-- "Autostart" (LWin+Home) is handled inside the FM.
dofile(LockOn_Options.script_path .. "Systems/common.lua")

local dev = GetSelf()
local DT = 0.05
make_default_activity(DT)

local apu, pumpL, pumpR, masterL, masterR = false, false, false, false, false
local start_pulse = { L = 0, R = 0 }

for _, c in ipairs({ "APU", "EngStartL", "EngStartR", "FuelPumpL", "FuelPumpR", "EngMasterL", "EngMasterR" }) do
	dev:listen_command(device_commands[c])
end

function post_initialize()
	local birth = LockOn_Options.init_conditions.birth_place
	local hot = birth == "GROUND_HOT" or birth == "AIR_HOT"
	pumpL, pumpR, masterL, masterR = hot, hot, hot, hot
	for _, a in ipairs({ 108, 109, 110, 111 }) do set_arg(a, hot and 1 or 0) end
	setp("APU_SWITCH", 0); setp("ENG_START_L", 0); setp("ENG_START_R", 0)
end

function SetCommand(command, value)
	local C = device_commands
	if command == C.APU then apu = on(value); set_arg(105, apu and 1 or 0)
	elseif command == C.FuelPumpL then pumpL = on(value); set_arg(108, pumpL and 1 or 0)
	elseif command == C.FuelPumpR then pumpR = on(value); set_arg(109, pumpR and 1 or 0)
	elseif command == C.EngMasterL then masterL = on(value); set_arg(110, masterL and 1 or 0)
	elseif command == C.EngMasterR then masterR = on(value); set_arg(111, masterR and 1 or 0)
	elseif command == C.EngStartL then
		set_arg(106, on(value) and 1 or 0)
		if on(value) and masterL and dc_power() then start_pulse.L = 0.5 end
	elseif command == C.EngStartR then
		set_arg(107, on(value) and 1 or 0)
		if on(value) and masterR and dc_power() then start_pulse.R = 0.5 end
	end
end

function update()
	setp("APU_SWITCH", (apu and dc_power()) and 1 or 0)
	-- The FM latches a start on a short pulse; holding it would restart after a shutdown.
	setp("ENG_START_L", start_pulse.L > 0 and 1 or 0)
	setp("ENG_START_R", start_pulse.R > 0 and 1 or 0)
	start_pulse.L = math.max(0, start_pulse.L - DT)
	start_pulse.R = math.max(0, start_pulse.R - DT)
	setp("ENG_PUMP_L", pumpL and 1 or 0)
	setp("ENG_PUMP_R", pumpR and 1 or 0)
end

need_to_be_closed = false
