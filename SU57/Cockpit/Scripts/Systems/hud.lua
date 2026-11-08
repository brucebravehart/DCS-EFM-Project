-- HUD control device: brightness and declutter; computes the warning text shown on the HUD.
dofile(LockOn_Options.script_path .. "Systems/common.lua")

local dev = GetSelf()
local DT = 0.05
make_default_activity(DT)

local bright, declutter = 0.8, false
dev:listen_command(device_commands.HUDBright)
dev:listen_command(device_commands.HUDMode)

function SetCommand(command, value)
	if command == device_commands.HUDBright then bright = math.max(0, math.min(1, value)); set_arg(147, bright)
	elseif command == device_commands.HUDMode then set_arg(148, on(value) and 1 or 0); if on(value) then declutter = not declutter end
	end
end

function update()
	local power = ac_power()
	setp("HUD_POWER", power and bright or 0)
	setp("HUD_DECLUTTER", declutter and 1 or 0)
	-- warnings in priority order: 1 ANGLE (stall), 2 LIMIT (limiter active), 3 DIRECT (FCS mode)
	local w = 0
	if getp("FM_STALL_WARN") > 0.5 then w = 1
	elseif getp("FM_LIMITER") > 0.5 then w = 2
	elseif getp("FCS_MODE") > 1.5 then w = 3 end
	setp("HUD_WARN", power and w or 0)
end

need_to_be_closed = false
