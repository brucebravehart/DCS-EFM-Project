-- Waypoint navigation (roadmap AV-4): steerpoints from the mission route (get_mission_route, as the Community
-- A-4E-C Nav/nav.lua), own position from get_base_data(). Publishes for the MFI NAV page, UFCP and HUD:
--   NAV_VALID (1 with a route), NAV_WP (index), NAV_COUNT, NAV_BRG (deg true), NAV_RANGE_KM, NAV_ETE_MIN,
--   NAV_REL (deg, + = right), HUD_STEER_X (HUD units, steering tick under the heading).
-- Steerpoint select: ТЧК knob on the up-front panel (arg 150, 0.05 per waypoint) or Next / Previous bindings.
-- Past the last waypoint it wraps to waypoint 1, the departure point ("home").
dofile(LockOn_Options.script_path .. "Systems/common.lua")
dofile(LockOn_Options.script_path .. "Systems/nav_math.lua")

local dev = GetSelf()
local DT = 0.1
make_default_activity(DT)
local sensor = get_base_data and get_base_data() or nil

local route, wp = {}, 1
for _, c in ipairs({ "NavNext", "NavPrev", "NavKnob" }) do dev:listen_command(device_commands[c]) end

local function show_knob() set_arg(150, (wp - 1) * 0.05) end

function post_initialize()
	local ok, r = pcall(get_mission_route)
	route = (ok and type(r) == "table") and r or {}
	wp = NAV.first(#route)
	show_knob()
	dev_log("NAV route points=" .. #route)
end

function SetCommand(command, value)
	local C = device_commands
	if #route == 0 then return end
	if command == C.NavNext and on(value) then wp = NAV.step(wp, #route, 1)
	elseif command == C.NavPrev and on(value) then wp = NAV.step(wp, #route, -1)
	elseif command == C.NavKnob then wp = math.max(1, math.min(#route, math.floor(value / 0.05 + 0.5) + 1)) end
	show_knob()
end

function update()
	local p = route[wp]
	if not (p and sensor and dc_power()) then setp("NAV_VALID", 0); setp("HUD_STEER_X", 0); return end
	local n, _, e = sensor.getSelfCoordinates()
	local vn, _, ve = sensor.getSelfVelocity()
	local brg, rng = NAV.bearing_range(n, e, p.x, p.y)
	local rel = NAV.relative(brg, getp("FM_HEADING"))
	setp("NAV_VALID", 1); setp("NAV_WP", wp); setp("NAV_COUNT", #route)
	setp("NAV_BRG", brg); setp("NAV_RANGE_KM", rng / 1000); setp("NAV_REL", rel)
	setp("NAV_ETE_MIN", NAV.ete_min(rng, math.sqrt(vn * vn + ve * ve)))
	setp("HUD_STEER_X", math.max(-0.6, math.min(0.6, rel * 0.02)))
end

need_to_be_closed = false
