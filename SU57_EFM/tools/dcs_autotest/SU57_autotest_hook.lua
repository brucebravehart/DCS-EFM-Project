-- SU57 autotest hook (installed to Saved Games/DCS/Scripts/Hooks by run_autotest.ps1).
-- Does NOTHING unless Saved Games/DCS/SU57_autotest/request.txt exists, so normal play is unaffected.
-- When active: starts SU57_autotest.miz from the main menu, presses FLY on the briefing, flies a
-- scripted input sequence through Export.LoSetCommand, logs telemetry to telemetry.csv, then exits DCS.
local lfs = require('lfs')
local W = lfs.writedir() .. 'SU57_autotest/'
local req = lfs.attributes(W .. 'request.txt')
if not req then return end
-- Ignore a stale trigger (e.g. left behind by an interrupted run): run_autotest.ps1 writes it seconds
-- before starting DCS, so anything older than 30 minutes is not a test run.
if os.time() - (req.modification or 0) > 1800 then
	log.write('SU57_AUTOTEST', log.WARNING, 'stale request.txt ignored (delete Saved Games/DCS/SU57_autotest/request.txt)')
	return
end

local UpdateManager = require('UpdateManager')
local hooklog = io.open(W .. 'hook.log', 'w')
local function L(fmt, ...)
	local ok, s = pcall(string.format, fmt, ...)
	s = os.date('%H:%M:%S ') .. (ok and s or tostring(fmt))
	if hooklog then hooklog:write(s, '\n'); hooklog:flush() end
	log.write('SU57_AUTOTEST', log.INFO, s)
end
local function finish(status)
	local f = io.open(W .. 'result.txt', 'w')
	if f then f:write(status, '\n'); f:close() end
	L('finish: %s', status)
	pcall(Sim.exitProcess)
end

-- Test plan: { t_start, t_end, command, value } in seconds of flight time. Axis commands:
-- 2001 pitch (+ = pull), 2002 roll (+ = right), 2003 rudder, 2004 throttle (-1 = full AB, +1 = idle).
local DURATION = 75
local PLAN = {
	{ 0,  15, 2004, -0.24 },              -- ~MIL-ish throttle (0.62 FM throttle), hands off: stability
	{ 15, 20, 2001,  0.5 },               -- half pull: g response
	{ 20, 25, 2001,  0.0 },
	{ 25, 27, 2002,  1.0 },               -- full right roll
	{ 27, 29, 2002, -1.0 },               -- full left roll
	{ 29, 35, 2002,  0.0 },
	{ 35, 50, 2004, -1.0 },               -- full afterburner
	{ 50, 55, 2001,  1.0 },               -- full pull at speed: g limit
	{ 55, 62, 2001,  0.0 },
	{ 62, 75, 2004,  0.3 },               -- reduce power
}
local function readNumber(name, default)
	local f = io.open(W .. 'request.txt'); if not f then return default end
	local s = f:read('*a'); f:close()
	return tonumber(s:match(name .. '%s*=%s*([%d%.]+)')) or default
end
DURATION = readNumber('duration', DURATION)

local cb = {}
local t_flight0, last_sample, sent = nil, -1, {}
local tel

L('hook active, writedir=%s duration=%d', lfs.writedir(), DURATION)

-- 1) start the mission once the main menu has been up for a few seconds.
-- Started like Quaggles' dcs-unit-tester: _G.module_mission.play({file, command = 'mission'}, '', file).
-- The tick comes from whichever source actually runs in the main menu (the GUI's own UpdateManager,
-- or onSimulationFrame); each source logs once when it first fires.
local t_menu = os.time()
local MENU_ONLY = readNumber('menu_only', 0) == 1
local started = false
local seen_tick = {}
if MENU_ONLY then L('menu-only run: not starting a mission') end

-- editor = 1: run_autotest.ps1 started DCS with --editor <miz> and presses Ctrl+P (the editor's Fly
-- hotkey) itself, because the GUI's mission module is not reachable from the hooks' Lua state
-- (require('me_mission') fails there: module 'DcsWeb' not found).
local EDITOR_START = readNumber('editor', 0) == 1
if EDITOR_START then L('editor start: waiting for Ctrl+P from run_autotest.ps1') end

local function start_mission(source)
	if not seen_tick[source] then seen_tick[source] = true; L('tick source active: %s', source) end
	if EDITOR_START then return true end
	if MENU_ONLY or started or os.time() - t_menu < 8 then return started end
	started = true
	local miz = W .. 'SU57_autotest.miz'
	local ok, err = pcall(function()
		local mm = _G.module_mission or require('me_mission')
		return mm.play({ file = miz, command = 'mission' }, '', miz)
	end)
	L('play(%s) via %s -> %s %s', miz, source, tostring(ok), tostring(err))
	if not ok then finish('ERROR play failed: ' .. tostring(err)) end
	return true
end
for name, um in pairs({ global = _G.UpdateManager, required = UpdateManager }) do
	if um and um.add then
		pcall(um.add, function() return start_mission('UpdateManager.' .. name) end)
	end
end

-- 2) past the briefing: press FLY if a briefing shows, and unpause once the mission runs
-- (dcs-unit-tester just unpauses with setPause(false))
function cb.onShowBriefing()
	L('briefing shown')
	local ok, err = pcall(function() require('BriefingDialog').Fly_onChange() end)
	L('Fly -> %s %s', tostring(ok), tostring(err))
end

function cb.onMissionLoadBegin() L('mission load begin') end
function cb.onMissionLoadEnd() L('mission load end') end
function cb.onSimulationStart()
	L('simulation start, mission=%s', tostring(Sim.getMissionName()))
	pcall(Sim.setPause, false)
end
function cb.onSimulationStop() L('simulation stop'); if t_flight0 and tel then tel:close(); tel = nil end end
function cb.onGameEvent(ev, a1, a2, a3) L('game event %s %s %s %s', tostring(ev), tostring(a1), tostring(a2), tostring(a3)) end

local function get(fn, ...)
	local f = Export[fn]; if not f then return nil end
	local ok, r = pcall(f, ...); if ok then return r end
end

-- 3) fly the plan and log telemetry
function cb.onSimulationFrame()
	if not started and not EDITOR_START then start_mission('onSimulationFrame') return end
	if Sim.getModelTime() <= 0 and not EDITOR_START then return end   -- still in the main menu
	if Sim.getPause() and t_flight0 == nil then pcall(Sim.setPause, false) end
	local mt = Sim.getModelTime()
	local self = get('LoGetSelfData')
	if not self then return end
	if not t_flight0 then
		t_flight0 = mt
		L('player aircraft: %s', tostring(self.Name))
		tel = io.open(W .. 'telemetry.csv', 'w')
		tel:write('t,alt_m,ias_kmh,mach,aoa_deg,g_y,pitch_deg,bank_deg,hdg_deg,vvi_ms,rpm_l,rpm_r,fuel_kg,cmd_pitch,cmd_roll,cmd_thr\n')
	end
	local t = mt - t_flight0
	local cmd = { [2001] = 0, [2002] = 0, [2004] = 0 }
	for i, p in ipairs(PLAN) do
		if t >= p[1] and t < p[2] then
			cmd[p[3]] = p[4]
			if not sent[i] then sent[i] = true; L('t=%.1f cmd %d = %.2f', t, p[3], p[4]) end
		end
	end
	for c, v in pairs(cmd) do pcall(Export.LoSetCommand, c, v) end

	if t - last_sample >= 0.25 and tel then
		last_sample = t
		local d = math.deg
		local acc = get('LoGetAccelerationUnits') or {}
		local eng = get('LoGetEngineInfo') or {}
		local rpm = eng.RPM or {}
		local fuel = eng.fuel_internal
		tel:write(string.format('%.2f,%.1f,%.1f,%.3f,%.2f,%.2f,%.2f,%.2f,%.1f,%.2f,%.1f,%.1f,%s,%.2f,%.2f,%.2f\n',
			t, (self.LatLongAlt or {}).Alt or -1, (get('LoGetIndicatedAirSpeed') or 0) * 3.6, get('LoGetMachNumber') or 0,
			get('LoGetAngleOfAttack') or 0, acc.y or 0, d(self.Pitch or 0), d(self.Bank or 0), d(self.Heading or 0),
			get('LoGetVerticalVelocity') or 0, rpm.left or -1, rpm.right or -1, tostring(fuel or ''),
			cmd[2001], cmd[2002], cmd[2004]))
		tel:flush()
	end
	if t > DURATION then
		if tel then tel:close(); tel = nil end
		finish('DONE flight_time=' .. string.format('%.1f', t))
	end
end

function cb.onSimulationPause() L('paused') end
Sim.setUserCallbacks(cb)
