-- External lights (draw args 190-195, 200, 208 on the external model), cockpit panel lighting (arg 300) and flood
-- light (arg 301, the lamps on the canopy bow; roadmap CP-4).
dofile(LockOn_Options.script_path .. "Systems/common.lua")

local dev = GetSelf()
local DT = 0.05
make_default_activity(DT)

local nav, anticoll, landtaxi, formation, panel, flood = false, false, 0, 0, 0, 0
local t = 0

for _, c in ipairs({ "NavLights", "AntiColl", "LandTaxi", "Formation", "PanelLights", "FloodLight" }) do
	dev:listen_command(device_commands[c])
end

local function ext(arg, v) set_aircraft_draw_argument_value(arg, v) end

function post_initialize()
	-- Mission-editor option "Cockpit panel lighting on at start" (SU57.lua AddPropAircraft PANEL_LIGHTS)
	if aircraft_property("PANEL_LIGHTS") then panel = 0.8; set_arg(129, panel) end
	dev_log("ME PANEL_LIGHTS=" .. tostring(aircraft_property("PANEL_LIGHTS")) .. " panel=" .. panel)
end

function SetCommand(command, value)
	local C = device_commands
	if command == C.NavLights then nav = on(value); set_arg(125, nav and 1 or 0)
	elseif command == C.AntiColl then anticoll = on(value); set_arg(126, anticoll and 1 or 0)
	elseif command == C.LandTaxi then landtaxi = math.floor(value * 2 + 0.5); set_arg(127, landtaxi / 2)   -- 0 off, 1 taxi, 2 landing
	elseif command == C.Formation then formation = math.max(0, math.min(1, value)); set_arg(128, formation)
	elseif command == C.PanelLights then panel = math.max(0, math.min(1, value)); set_arg(129, panel)
	elseif command == C.PanelLightsAxis then panel = (1 - value) / 2; set_arg(129, panel)                      -- forward = bright
	elseif command == C.FloodLight then flood = math.max(0, math.min(1, value)); set_arg(130, flood)
	end
end

function update()
	t = t + DT
	local pwr = dc_power()
	local gear_down = getp("FM_GEAR") > 0.9
	ext(190, (pwr and nav) and 1 or 0)                                       -- nav left
	ext(191, (pwr and nav) and 1 or 0)                                       -- nav right
	ext(192, (pwr and nav) and 1 or 0)                                       -- tail
	ext(193, (pwr and anticoll and (t % 1.2) < 0.1) and 1 or 0)              -- anti-collision strobe (upper)
	ext(194, (pwr and anticoll and ((t + 0.6) % 1.2) < 0.1) and 1 or 0)      -- anti-collision strobe (lower)
	ext(195, pwr and formation or 0)                                         -- formation strips
	ext(200, (pwr and gear_down and landtaxi == 1) and 1 or 0)               -- taxi light
	ext(208, (pwr and gear_down and landtaxi == 2) and 1 or 0)               -- landing light
	setp("PANEL_LIGHTS", pwr and panel or 0)
	set_arg(300, pwr and panel or 0)                                          -- panel backlighting (cockpit model glow)
	set_arg(301, pwr and flood or 0)                                          -- flood light brightness
end

local C = device_commands
dev:listen_command(C.PanelLightsAxis)
switch_keys(dev, { [C.NavLightsToggle] = { { C.NavLights, 125 } }, [C.AntiCollToggle] = { { C.AntiColl, 126 } },
                   [C.LandTaxiCycle] = { { C.LandTaxi, 127 }, steps = { 0, 0.5, 1 } }, [C.FormationCycle] = { { C.Formation, 128 }, steps = { 0, 0.5, 1 } },
                   [C.PanelLightsCycle] = { { C.PanelLights, 129 }, steps = { 0, 0.5, 1 } }, [C.FloodLightCycle] = { { C.FloodLight, 130 }, steps = { 0, 0.5, 1 } } })

need_to_be_closed = false
