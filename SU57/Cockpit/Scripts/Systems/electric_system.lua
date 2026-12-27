-- Electric system: battery (DC), two engine-driven generators (AC). Publishes ELEC_DC / ELEC_AC.
-- Loss of AC power drops the FCS into DIRECT (handled in fcs_panel.lua).
dofile(LockOn_Options.script_path .. "Systems/common.lua")

local dev = GetSelf()
local DT = 0.1
make_default_activity(DT)

local battery, genL, genR = false, false, false

dev:listen_command(device_commands.Battery)
dev:listen_command(device_commands.GenL)
dev:listen_command(device_commands.GenR)

function post_initialize()
	local birth = LockOn_Options.init_conditions.birth_place
	local hot = birth == "GROUND_HOT" or birth == "AIR_HOT"
	-- Generator switches are left ON (as in the real jet), so a cold start via autostart still gets AC
	-- power once the engines pass 60 % N2; otherwise the FCS would drop into DIRECT after take-off.
	battery, genL, genR = hot, true, true
	set_arg(100, hot and 1 or 0); set_arg(101, 1); set_arg(102, 1)
	try(dev, "DC_Battery_on", hot)
	try(dev, "AC_Generator_1_on", true)
	try(dev, "AC_Generator_2_on", true)
end

function SetCommand(command, value)
	if command == device_commands.Battery then
		battery = on(value); try(dev, "DC_Battery_on", battery); set_arg(100, battery and 1 or 0)
	elseif command == device_commands.GenL then
		genL = on(value); try(dev, "AC_Generator_1_on", genL); set_arg(101, genL and 1 or 0)
	elseif command == device_commands.GenR then
		genR = on(value); try(dev, "AC_Generator_2_on", genR); set_arg(102, genR and 1 or 0)
	end
end

function update()
	local rpmL, rpmR = getp("FM_RPM_L"), getp("FM_RPM_R")
	local apu = getp("FM_APU_RPM")
	-- FM_FAIL_GEN_*: mission-editor generator failures (SU57_EFM.dll ed_fm_on_planned_failure)
	local gL = genL and rpmL > 60 and getp("FM_FAIL_GEN_L") < 0.5
	local gR = genR and rpmR > 60 and getp("FM_FAIL_GEN_R") < 0.5
	local ac = gL or gR or (battery and apu > 0.9)      -- APU generator on the ground
	setp("ELEC_DC", (battery or ac) and 1 or 0)
	setp("ELEC_AC", ac and 1 or 0)
	setp("ELEC_GEN_L", gL and 1 or 0)
	setp("ELEC_GEN_R", gR and 1 or 0)
end

local C = device_commands
switch_keys(dev, { [C.BatteryToggle] = { { C.Battery, 100 } }, [C.GensToggle] = { { C.GenL, 101 }, { C.GenR, 102 } } })

need_to_be_closed = false
