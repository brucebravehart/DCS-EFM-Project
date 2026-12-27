-- HUD control device: brightness and declutter; computes the warning text shown on the HUD.
dofile(LockOn_Options.script_path .. "Systems/common.lua")

local dev = GetSelf()
local DT = 0.05
make_default_activity(DT)

local bright, declutter, show_controls = 0.8, false, false
dev:listen_command(device_commands.HUDBright)
dev:listen_command(device_commands.HUDMode)
dev:listen_command(device_commands.ShowControls)

-- Units (roadmap AC-3, Options > Special > Su-57): 1 metric, 2 imperial. The HUD and the MFI flight data read the DISP_*
-- values: speed km/h or kt, heights m or ft, vertical speed m/s or ft/s, distance km or nm.
local imperial = (tonumber(plugin_option("units", 1)) or 1) == 2
local K_SPD, K_ALT, K_DIST = imperial and 0.539957 or 1, imperial and 3.28084 or 1, imperial and 0.539957 or 1

function post_initialize()
	if aircraft_property("HUD_DECLUTTER") then declutter = true end   -- mission-editor option (roadmap ME-5)
	dev_log("ME HUD_DECLUTTER=" .. tostring(aircraft_property("HUD_DECLUTTER")) .. " declutter=" .. tostring(declutter))
end

function SetCommand(command, value)
	if command == device_commands.HUDBright then bright = math.max(0, math.min(1, value)); set_arg(147, bright)
	elseif command == device_commands.HUDBrightAxis then bright = (1 - value) / 2; set_arg(147, bright)       -- forward = bright
	elseif command == device_commands.HUDMode then set_arg(148, on(value) and 1 or 0); if on(value) then declutter = not declutter end
	elseif command == device_commands.ShowControls then if on(value) then show_controls = not show_controls end
	end
end

function update()
	local power = ac_power()
	setp("UNITS_IMP", imperial and 1 or 0)
	setp("DISP_IAS", getp("FM_IAS") * K_SPD); setp("DISP_ALT", getp("FM_ALT") * K_ALT)
	setp("DISP_VVI", getp("FM_VVI") * K_ALT); setp("DISP_RALT", getp("RALT_M") * K_ALT)
	setp("DISP_NAV_RANGE", getp("NAV_RANGE_KM") * K_DIST); setp("DISP_BCN_RANGE", getp("BCN_RANGE_KM") * K_DIST)
	setp("DISP_ILS_RANGE", getp("ILS_RANGE_KM") * K_DIST); setp("DISP_CCIP_RANGE", getp("HUD_CCIP_KM") * K_DIST)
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
	-- Heading tape (roadmap HUD-5): 0.02 HUD units per degree (the scale of the steering tick), numbers every 10 deg.
	local hdg = getp("FM_HEADING") % 360
	local base = math.floor(hdg / 10) * 10
	setp("HUD_HDG_SHIFT", -(hdg - base) * 0.02)
	for k = -2, 2 do
		local v = ((base + k * 10) % 360) / 10
		setp("HUD_HDG_T" .. (k + 2), v == 0 and 36 or v)
	end
	setp("HUD_ZERO", 0); setp("HUD_ONE", 1)
	-- Landing AoA bracket (roadmap HUD-6), gear down and airborne: on speed (13 deg AoA, est.) when the flight-path
	-- marker sits in the middle of the bracket. Slow (high AoA): the marker rides above it. 0.03 units per degree.
	local on_speed = 13
	local off = math.max(-0.10, math.min(0.10, (getp("FM_AOA") - on_speed) * 0.03))
	setp("HUD_AOAB_VIS", (power and getp("GEAR_STATE") > 1.5 and getp("FM_WOW") < 0.5) and 1 or 0)
	setp("HUD_AOAB_X", cx - 0.14); setp("HUD_AOAB_Y", cy - off)
end

dev:listen_command(device_commands.HUDBrightAxis)
switch_keys(dev, { [device_commands.HUDBrightCycle] = { { device_commands.HUDBright, 147, 1 }, steps = { 0.3, 0.6, 1 } } })

need_to_be_closed = false
