-- HUD control device: brightness and declutter; computes the warning text shown on the HUD.
dofile(LockOn_Options.script_path .. "Systems/common.lua")

local dev = GetSelf()
local DT = 0.05
make_default_activity(DT)

local bright, declutter, show_controls = 0.8, false, false
dev:listen_command(device_commands.HUDBright)
dev:listen_command(device_commands.HUDMode)
dev:listen_command(device_commands.ShowControls)

function SetCommand(command, value)
	if command == device_commands.HUDBright then bright = math.max(0, math.min(1, value)); set_arg(147, bright)
	elseif command == device_commands.HUDMode then set_arg(148, on(value) and 1 or 0); if on(value) then declutter = not declutter end
	elseif command == device_commands.ShowControls then if on(value) then show_controls = not show_controls end
	end
end

function update()
	local power = ac_power()
	setp("HUD_POWER", power and bright or 0)
	setp("HUD_DECLUTTER", declutter and 1 or 0)
	setp("SHOW_CONTROLS", show_controls and 1 or 0)   -- controls indicator (ControlsIndicator/)
	-- warnings in priority order: 1 ANGLE (stall), 2 LIMIT (limiter active), 3 DIRECT (FCS mode)
	local w = 0
	if getp("FM_STALL_WARN") > 0.5 then w = 1
	elseif getp("FM_LIMITER") > 0.5 then w = 2
	elseif getp("FCS_MODE") > 1.5 then w = 3 end
	setp("HUD_WARN", power and w or 0)
	-- Flight-path marker (roadmap HUD-2): below the waterline by AoA, sideways by sideslip, in HUD units
	-- (1 = 130 mrad). Kept inside the combiner; HUD_FPM_GHOST = 1 when it is held at the edge.
	local k = math.rad(1) * 1000 / 130
	local x, y = getp("FM_BETA") * k, -getp("FM_AOA") * k
	local cx, cy = math.max(-0.75, math.min(0.75, x)), math.max(-0.8, math.min(0.6, y))
	setp("HUD_FPM_X", cx); setp("HUD_FPM_Y", cy)
	setp("HUD_FPM_GHOST", (cx ~= x or cy ~= y) and 1 or 0)
	setp("HUD_FPM_VIS", (power and getp("FM_IAS") > 60) and 1 or 0)
end

need_to_be_closed = false
