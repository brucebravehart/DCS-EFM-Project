-- Shared logic for the two 15" MFIs. SIDE ("L" or "R") is set by mfi_left.lua / mfi_right.lua.
-- Pages: 0 = engines/fuel, 1 = flight/FCS, 2 = stores, 3 = EW (RWR threats, countermeasures), 4 = NAV,
-- 5 = cautions (Systems/warning_system.lua), 6 = tactical situation (Systems/map.lua), 7 = radar (Systems/radar.lua).
-- Page shown is written to MFI_<SIDE>_PAGE.
-- The left display always stays on the page the pilot chose. The right one follows the phase of flight (the real jet's
-- "intelligent support" shows what matters at the moment): engines while starting, stores with master arm on, flight
-- otherwise; a missile launch calls up the EW page and a red warning the caution page, and the page before comes back
-- when it is over. A page key always wins until the next change of phase. Options > Special > Su-57 switches it off.
-- MFI_AUTO = 1 while the page was picked that way.
dofile(LockOn_Options.script_path .. "Systems/common.lua")

local dev = GetSelf()
local DT = 0.1
make_default_activity(DT)

local cmd = (SIDE == "L") and device_commands.MFILPage or device_commands.MFIRPage
local arg = (SIDE == "L") and 145 or 146
local page = (SIDE == "L") and 6 or 1             -- tactical plot left, flight instruments right (night photo)
dev:listen_command(cmd)
-- Direct page keys on the bezel (roadmap AV-9): value (page + 1) / 10; clickables 170-177 left, 178-185 right, in the
-- order of the page labels (MFI_pages.lua KEYS: one row along the bottom)
local sel = (SIDE == "L") and device_commands.MFILSelect or device_commands.MFIRSelect
local KEY_ARG, KEY_PAGE = (SIDE == "L") and 170 or 178, { 7, 6, 0, 1, 2, 3, 4, 5 }
dev:listen_command(sel)

-- Brightness of the displays, the up-front panel and the right-console display: one knob, handled by the left device.
-- MFI_DIM = 1 - brightness, the opacity of the black sheet over each screen (display_elements.dim_sheet); never quite dark.
local LEVELS, BMIN = { 0.08, 0.15, 0.25, 0.4, 0.6, 0.8, 1 }, 0.04
local bright = night_start() and 0.25 or 1
if SIDE == "L" then
	for _, c in ipairs({ "MFIBright", "MFIBrightUp", "MFIBrightDown", "MFIBrightCycle", "MFIBrightAxis" }) do dev:listen_command(device_commands[c]) end
end
local function set_bright(v) bright = math.max(0, math.min(1, v)); set_arg(186, bright) end
local function brightness_command(command, value)
	local C = device_commands
	if command == C.MFIBright then set_bright(value)
	elseif command == C.MFIBrightAxis then set_bright((1 - value) / 2)          -- forward = bright
	elseif not on(value) then return
	elseif command == C.MFIBrightUp then
		for _, l in ipairs(LEVELS) do if l > bright + 0.01 then return set_bright(l) end end
	elseif command == C.MFIBrightDown then
		for i = #LEVELS, 1, -1 do if LEVELS[i] < bright - 0.01 then return set_bright(LEVELS[i]) end end
	elseif command == C.MFIBrightCycle then set_bright(bright > 0.5 and 0.25 or 1) end     -- night / day
end
function post_initialize() if SIDE == "L" then set_arg(186, bright) end end

local auto_on = SIDE == "R" and feature("mfi_auto_pages") and plugin_flag("autoPages", true)
local PHASE_PAGE = { start = 0, flight = 1, combat = 2 }
local CALL_PAGE = { threat = 3, failure = 5 }
local phase, phase_t, picked = nil, 0, false      -- current phase, how long another one has lasted, page picked by us
local auto_seen
local call, call_t = nil, 0                       -- page called up by an event, seconds it still stays
local function choose(pg) page, picked, call, call_t = pg, false, nil, 0 end

local function auto_page()
	local running = getp("FM_ENG_STATE_L") == 3 and getp("FM_ENG_STATE_R") == 3
	local ph = (getp("FM_WOW") > 0.5 and not running and "start") or (getp("FM_WOW") < 0.5 and getp("LAMP_MASTER_ARM") > 0.5 and "combat") or "flight"
	if phase == nil then phase = ph; page = PHASE_PAGE[ph]; picked = true
	elseif ph ~= phase then
		phase_t = phase_t + DT
		if phase_t >= 1 then phase, phase_t = ph, 0; page = PHASE_PAGE[ph]; picked = true end
	else phase_t = 0 end
	local ev = (getp("MFI_THREAT") >= 2 and "threat") or (getp("MFI_ALERT_W") >= 2 and "failure") or nil
	if ev and ev ~= auto_seen then call, call_t = ev, 4 end      -- once per event: the pilot may leave the page again
	auto_seen = ev
	if call and ev ~= call then call_t = call_t - DT; if call_t <= 0 then call = nil end end
end

-- values the pages show in another form than the systems publish them
local function page_values()
	for s, args in pairs({ L = { 91, 93, 89 }, R = { 92, 94, 90 } }) do      -- nozzles: pitch, yaw, area (EFM.cpp)
		setp("MFI_TVC_" .. s .. "Y", get_aircraft_draw_argument_value(args[1])); setp("MFI_TVC_" .. s .. "X", get_aircraft_draw_argument_value(args[2]))
		setp("MFI_NZA_" .. s, 100 * get_aircraft_draw_argument_value(args[3]))
	end
	setp("MFI_BAYS", math.max(getp("FM_BAY_MAIN"), getp("FM_BAY_REAR"), getp("FM_BAY_SIDE")))
	setp("MFI_OXY", getp("FM_OXY_S") / 60)
	setp("MFI_MAP_HALF", getp("MAP_RANGE_KM") / 2)
	for i = 1, 6 do setp("MFI_C" .. i .. "_KM", getp("RDR_C" .. i .. "_R") / 1000) end
	setp("MFI_THREAT", (getp("MWS_CLOSE") > 0.5 and 3) or (getp("RWR_LAUNCH_RAW") > 0.5 and 2) or (getp("RWR_LOCK") > 0.5 and 1) or 0)
end

function SetCommand(command, value)
	if command == cmd then
		set_arg(arg, on(value) and 1 or 0)
		if on(value) then choose(((call and CALL_PAGE[call] or page) + 1) % 8) end
	elseif command == sel then
		local pg = math.floor(value * 10 + 0.5) - 1
		for i, k in ipairs(KEY_PAGE) do
			set_arg(KEY_ARG + i - 1, k == pg and 1 or 0)
			if k == pg then choose(pg) end
		end
	elseif SIDE == "L" then brightness_command(command, value) end
end

-- cockpit language for every display (lang_ru.lua): Options > Special > Su-57, 1 Russian, 2 English
-- 3 (default) = DCS's own setting, Options > Gameplay > Avionics Language: "native" or "english"
local lang = tonumber(plugin_option("cockpitLang", 3)) or 3
if lang == 3 then lang = LockOn_Options.avionics_language == "english" and 2 or 1 end
local lang_en = lang == 2 and 1 or 0

function update()
	if SIDE == "L" then page_values(); setp("MFI_DIM", 1 - math.max(BMIN, bright)) end
	if auto_on then auto_page(); setp("MFI_AUTO", (picked or call) and 1 or 0) end
	setp("MFI_" .. SIDE .. "_PAGE", ac_power() and (call and CALL_PAGE[call] or page) or -1)   -- -1 = blank (no power)
	setp("COCKPIT_LANG_EN", lang_en)
end

need_to_be_closed = false
