-- Gear lever, parking brake, canopy, emergency gear. The FM owns the mechanisms; this device turns
-- cockpit switches into the same DCS commands the keyboard sends (IDs from SU57_EFM/src/Inputs.h).
dofile(LockOn_Options.script_path .. "Systems/common.lua")

local dev = GetSelf()
local DT = 0.1
make_default_activity(DT)

local CMD = { GearUp = 430, GearDown = 431, WheelBrakeOn = 74, WheelBrakeOff = 75, Canopy = 71 }
local parking, canopy_open = false, false

for _, c in ipairs({ "GearLever", "ParkingBrake", "CanopySw", "EmergGear" }) do
	dev:listen_command(device_commands[c])
end

function post_initialize()
	local birth = LockOn_Options.init_conditions.birth_place
	set_arg(120, birth == "AIR_HOT" and 0 or 1)
	canopy_open = birth == "GROUND_COLD"     -- matches ed_fm_cold_start (canopy open)
	set_arg(122, canopy_open and 1 or 0)
end

function SetCommand(command, value)
	local C = device_commands
	if command == C.GearLever then
		local down = on(value)
		if not down and getp("FM_WOW") > 0.5 then set_arg(120, 1); hint(tr("The gear lever is locked on the ground")); return end   -- weight-on-wheels lock
		dispatch_action(nil, down and CMD.GearDown or CMD.GearUp)
		set_arg(120, down and 1 or 0)
	elseif command == C.ParkingBrake then
		parking = on(value)
		dispatch_action(nil, parking and CMD.WheelBrakeOn or CMD.WheelBrakeOff)
		set_arg(121, parking and 1 or 0)
	elseif command == C.CanopySw then
		local want = on(value)
		if want ~= canopy_open then dispatch_action(nil, CMD.Canopy); canopy_open = want end
		set_arg(122, canopy_open and 1 or 0)
	elseif command == C.EmergGear then
		-- emergency bottle (roadmap FM-8): the FM blows the gear down once, without hydraulics and past a jam
		if on(value) then dispatch_action(nil, CMD.GearDown); set_arg(120, 1) end
		setp("GEAR_EMERG_CMD", on(value) and 1 or 0)
		set_arg(123, on(value) and 1 or 0)
	end
end

function update()
	setp("LAMP_CANOPY", canopy_open and 1 or 0)
	-- three-green / transit lamp parameter for the HUD and MFI
	local g = getp("FM_GEAR")
	setp("GEAR_STATE", (g > 0.99 and 2) or (g < 0.01 and 0) or 1)
end

switch_keys(dev, { [device_commands.ParkingToggle] = { { device_commands.ParkingBrake, 121 } } })

need_to_be_closed = false
