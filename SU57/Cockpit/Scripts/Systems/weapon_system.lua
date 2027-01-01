-- Weapons and countermeasures (avSimpleWeaponSystem).
-- Release logic: a store in a bay opens the doors of that bay only (WPN_BAY_MAIN_CMD front main bay, WPN_BAY_REAR_CMD rear
-- main bay, WPN_BAY_SIDE_CMD side bays -> FM animates them, 0.9 s main / 0.6 s side, and adds their drag); the store is launched once FM_BAY_* reports
-- fully open, and the doors close 2 s later. Wing stores launch at once and add drag via WPN_STORES_CD.
-- Station numbers match SU57.lua: 1-3 left wing, 4 left side bay, 5-8 main bays, 9 right side bay, 10-12 right wing.
dofile(LockOn_Options.script_path .. "Systems/common.lua")
dofile(LockOn_Options.script_path .. "Systems/ballistics.lua")

local dev = GetSelf()
local DT = 0.05
make_default_activity(DT)

local N_ST = 12
local BAY  = { [4] = "SIDE", [9] = "SIDE", [5] = "MAIN", [6] = "REAR", [7] = "REAR", [8] = "MAIN" }
local WING = { 1, 2, 3, 10, 11, 12 }
local MODE_AA, MODE_AG, MODE_GUN = 0, 1, 2

-- CLSID -> weapon mode (AA / AG) and per-store drag on a wing station
local KIND = {
	-- stock weapons (SU57.lua, SU57_STOCK)
	["{B4C01D60-A8A3-4237-BD72-CA7655BC0FE9}"] = MODE_AA, ["{FBC29BFE-3D24-4C64-B81D-941239D12249}"] = MODE_AA,
	["{37DCC01E-9E02-432F-B61D-10C166CA2798}"] = MODE_AG, ["{3C612111-C7AD-476E-8A8E-2485812F4E5C}"] = MODE_AG,
	-- own weapons (Weapons/SU57_Weapons.lua)
	["{SU57_R77M}"] = MODE_AA, ["{SU57_R74M2}"] = MODE_AA, ["{SU57_R37M}"] = MODE_AA,
	["{SU57_KH58USHK}"] = MODE_AG, ["{SU57_FAB500}"] = MODE_AG, ["{SU57_KH58USHK_BAY}"] = MODE_AG,
	-- stock strike weapons a pilot can use (SU57.lua, SU57_STRIKE): the Kh-31P finds radars by itself, Kh-31A and Kh-35
	-- take the radar's locked ship, the RBK-500 falls like a bomb. The others (KAB, Kh-29, Kh-59M) need an aiming system
	-- the cockpit does not have, so only AI pilots use them: they have no mode here and cannot be selected.
	["{D8F2C90B-887B-4B9E-9FE2-996BC9E9AF03}"] = MODE_AG, ["{4D13E282-DF46-4B23-864A-A9423DFDE504}"] = MODE_AG,
	["{2234F529-1D57-4496-8BB0-0150F9BDBBD2}"] = MODE_AG, ["{D5435F26-F120-4FA3-9867-34ACE562EF1B}"] = MODE_AG,
}
local KH31P, KH31A = "{D8F2C90B-887B-4B9E-9FE2-996BC9E9AF03}", "{4D13E282-DF46-4B23-864A-A9423DFDE504}"
local KH35, RBK500 = "{2234F529-1D57-4496-8BB0-0150F9BDBBD2}", "{D5435F26-F120-4FA3-9867-34ACE562EF1B}"
local NEEDS_LOCK = { [KH31A] = true, [KH35] = true }        -- anti-ship: radar in ground / sea mode with a lock
-- Drag of one store on a wing station (on the wing area); heavier stores have their own value. The drop tank has no
-- weapon mode, so it is never selected for release: the jettison button drops it with everything else under the wings.
local TANK = "{16602053-4A12-40A2-B214-AB60D481B20E}"
local CD_STORE = 0.0012
local CD_BIG = { ["{SU57_R37M}"] = 0.0020, ["{SU57_KH58USHK}"] = 0.0024, [TANK] = 0.0030, [KH31P] = 0.0024, [KH31A] = 0.0024,
                 [KH35] = 0.0022, [RBK500] = 0.0016 }

-- Countermeasure programs: { time s, chaff, flares } per salvo. The real Su-57 programs are not public;
-- these are plausible estimates. CM mode switch (arg 139): 0 OFF, 1 MAN (dispense button runs PROG_MAN),
-- 2 AUTO (as MAN, plus PROG_AUTO runs by itself when the RWR reports a missile launch, PROG_MWS when the missile
-- approach warning has one close).
local PROG_MAN  = { { 0.0, 1, 2 }, { 0.3, 1, 2 } }
-- Player-set manual program (Options > Special > Su-57, roadmap EW-6): salvos, interval, chaff / flare mix.
do
	local n = math.max(1, math.min(8, math.floor(tonumber(plugin_option("cmSalvos", 2)) or 2)))
	local dt = ({ 0.25, 0.5, 1.0 })[tonumber(plugin_option("cmInterval", 1)) or 1] or 0.25
	local mix = ({ { 1, 1 }, { 2, 1 }, { 1, 2 }, { 0, 2 }, { 2, 0 } })[tonumber(plugin_option("cmMix", 3)) or 3] or { 1, 2 }
	PROG_MAN = {}
	for i = 1, n do PROG_MAN[i] = { (i - 1) * dt, mix[1], mix[2] } end
end
-- Manual programs the PROG button steps through (roadmap EW-5): 1 = the one above, then fixed mixes.
local PROGS = { PROG_MAN, { { 0.0, 2, 0 }, { 0.3, 2, 0 }, { 0.6, 2, 0 } }, { { 0.0, 0, 2 }, { 0.3, 0, 2 }, { 0.6, 0, 2 } },
                { { 0.0, 1, 1 }, { 0.5, 1, 1 }, { 1.0, 1, 1 }, { 1.5, 1, 1 } } }
local prog_n = 1
local PROG_AUTO = { { 0.0, 2, 1 }, { 0.25, 2, 1 }, { 0.5, 2, 1 }, { 0.75, 2, 1 } }   -- radar threat: chaff-heavy
local PROG_MWS = { { 0.0, 1, 2 }, { 0.3, 1, 2 }, { 0.6, 1, 2 }, { 0.9, 1, 2 } }       -- missile warning: seeker type unknown
-- Three UV-50 dispensers of 14 cartridges (42 in all, SU57.lua): short programs, or it is empty after the second missile.
-- features.lua real_dispensers = false: 96 + 96 as before 0.17.0, and the longer programs above.
local REAL_CM = feature("real_dispensers")
if REAL_CM then
	PROG_AUTO = { { 0.0, 1, 0 }, { 0.3, 1, 1 }, { 0.6, 1, 0 } }
	PROG_MWS = { { 0.0, 1, 1 }, { 0.3, 0, 1 }, { 0.6, 1, 1 } }
end
local CM_FULL = REAL_CM and 21 or 96
local AUTO_REPEAT = REAL_CM and 5.0 or 2.0          -- s between AUTO programs while the launch warning lasts

local master_arm, mode, selected = false, MODE_AA, 0
local cm_mode = 0
local program, prog_t, auto_wait = {}, 0, 0
local pending = nil            -- { station = n, bay = "MAIN"/"REAR"/"SIDE" } waiting for doors
local close_timer = { MAIN = 0, REAR = 0, SIDE = 0 }
-- Bays opened by hand (switch 187: AUTO / MAIN / ALL, and three keys): these stay open until closed by hand, the release
-- logic only shuts the doors it opened itself. Works on the ground and in the air; open doors cost speed (EFM.cpp).
local manual = { MAIN = false, REAR = false, SIDE = false }
local function door(bay, v) setp("WPN_BAY_" .. bay .. "_CMD", (v == 1 or manual[bay]) and 1 or 0) end
local cm_side = 0
local gun_door = 0             -- s the gun port still stays open

for _, c in ipairs({ "CMProgram", "JettisonSel", "ECM", "ECMAuto", "MarkSight", "MarkPoint", "MarkClear", "MasterArm", "WeaponMode", "StationStep", "Jettison", "CMMode", "CMDispense",
                     "WeaponRelease", "ChaffOnce", "FlareOnce", "BayDoors", "BayToggle", "BayMainToggle", "BaySideToggle" }) do
	dev:listen_command(device_commands[c])
end

-- Gun rounds (roadmap W-9): the simple weapon system reports no gun count, so count the trigger time at the GSh-30-1's
-- 1500 rounds a minute from the full 150 (SU57.lua Guns); rearming restores it. LAlt+Space (84 / 85) counts too.
local GUN_FULL, GUN_RATE = 150, 1500 / 60
local gun_rounds, gun_on = GUN_FULL, false
dev:listen_command(84); dev:listen_command(85)
try(dev, "listen_event", "WeaponRearmComplete"); try(dev, "listen_event", "UnlimitedWeaponStationRestore")
function CockpitEvent(event)
	if event == "WeaponRearmComplete" or event == "UnlimitedWeaponStationRestore" then gun_rounds = GUN_FULL end
end

local function info(n)                     -- n = 1-based station
	local i = try(dev, "get_station_info", n - 1)
	if type(i) ~= "table" then return nil end
	return i
end

local function count(n) local i = info(n); return i and i.count or 0 end
local function clsid(n) local i = info(n); return i and i.CLSID or "" end

local function step_station()
	for k = 1, N_ST do
		local n = ((selected + k - 1) % N_ST) + 1
		if count(n) > 0 and KIND[clsid(n)] == mode then selected = n; return end
	end
	selected = 0
end

-- HUD weapon block (roadmap HUD-3), R-73 seeker cue and tones (W-7 / HUD-9a), gun pipper (HUD-4).
-- The seeker and gun values come from the stock avSimpleWeaponSystem, read the same way as the Community
-- A-4E-C (WS_IR_MISSILE_* for its AIM-9, WS_GUN_PIPER_* with set_target_range): angles in radians, published
-- for the HUD in HUD units (1 = 130 mrad, HUD_page.lua UNIT).
local R77, R73 = "{B4C01D60-A8A3-4237-BD72-CA7655BC0FE9}", "{FBC29BFE-3D24-4C64-B81D-941239D12249}"
local FAB500, FAB250 = "{37DCC01E-9E02-432F-B61D-10C166CA2798}", "{3C612111-C7AD-476E-8A8E-2485812F4E5C}"
local BOMB = { [FAB500] = BALL.BOMBS.FAB500, ["{SU57_FAB500}"] = BALL.BOMBS.FAB500, [FAB250] = BALL.BOMBS.FAB250,
               [RBK500] = BALL.BOMBS.FAB500 }                -- the container; its bomblets spread round that point
-- store code for the HUD weapon block (HUD_WPN_TYPE; 3 = gun) and the MFI stores page (WPN_ST<n>_TYPE)
local CODE = { [R77] = 1, [R73] = 2, [FAB500] = 5, [FAB250] = 6, ["{SU57_FAB500}"] = 5, ["{SU57_R77M}"] = 7,
               ["{SU57_R74M2}"] = 8, ["{SU57_R37M}"] = 9, ["{SU57_KH58USHK}"] = 10, ["{SU57_KH58USHK_BAY}"] = 10, [TANK] = 11,
               [KH31P] = 12, [KH31A] = 12, [KH35] = 13, [RBK500] = 14 }
local IR = { [R73] = true, ["{SU57_R74M2}"] = true }       -- heat-seeking missiles
local GUN_RANGE = 500                          -- m, gun sight range
local GUN_FALLBACK_Y = -0.27                   -- fixed pipper (35 mrad below the waterline) if DCS gives no pipper
local HUD_RAD = 1000 / 130                     -- radians -> HUD units
local ir_station, tone_state, gun_set = 0, "", false
local snd = {}

local function clampu(v) return math.max(-0.85, math.min(0.85, v)) end

local function tone(state)                     -- "", "seek" or "lock"
	if state == tone_state then return end
	tone_state = state
	for k, s in pairs(snd) do
		if k == state then pcall(function() s:play_continue() end) else pcall(function() s:stop() end) end
	end
end

local function hud_weapons()
	local cl = selected > 0 and clsid(selected) or ""
	local typ = 0
	if mode == MODE_GUN then typ = 3 elseif CODE[cl] then typ = CODE[cl] elseif KIND[cl] == MODE_AG then typ = 4 end
	local total = 0
	if cl ~= "" then for n = 1, N_ST do if clsid(n) == cl then total = total + count(n) end end end
	if typ == 3 then total = math.floor(gun_rounds + 0.5) end
	setp("GUN_ROUNDS", math.floor(gun_rounds + 0.5))
	setp("HUD_WPN_TYPE", typ); setp("HUD_WPN_COUNT", total); setp("HUD_WPN_ARM", master_arm and 1 or 0)

	-- R-73 / R-74M2: the seeker runs while the station is selected (A-4E-C check_sidewinder); lock from the weapon system
	local ir = master_arm and mode == MODE_AA and IR[cl] or false
	if ir and ir_station ~= selected then try(dev, "select_station", selected - 1); ir_station = selected end
	if not ir then ir_station = 0 end
	local lock = ir and getp("WS_IR_MISSILE_LOCK") > 0.5
	local az, el = 0, 0
	if lock then az, el = getp("WS_IR_MISSILE_TARGET_AZIMUTH"), getp("WS_IR_MISSILE_TARGET_ELEVATION")
	elseif ir then az, el = getp("WS_IR_MISSILE_SEEKER_DESIRED_AZIMUTH"), getp("WS_IR_MISSILE_SEEKER_DESIRED_ELEVATION") end
	setp("HUD_IR_VIS", ir and 1 or 0); setp("HUD_IR_LOCK", lock and 1 or 0)
	setp("HUD_IR_X", clampu(az * HUD_RAD)); setp("HUD_IR_Y", clampu(el * HUD_RAD))
	tone(lock and "lock" or (ir and "seek" or ""))

	-- gun: DCS computes the pipper once a target range is set
	local gun = mode == MODE_GUN
	if gun and not gun_set then try(dev, "set_target_range", GUN_RANGE); gun_set = true end
	if not gun then gun_set = false end
	local gx, gy = getp("WS_GUN_PIPER_AZIMUTH"), getp("WS_GUN_PIPER_ELEVATION")
	if gx == 0 and gy == 0 then gy = GUN_FALLBACK_Y / HUD_RAD end
	setp("HUD_GUN_VIS", gun and 1 or 0)
	setp("HUD_GUN_X", clampu(gx * HUD_RAD)); setp("HUD_GUN_Y", clampu(gy * HUD_RAD))
end

-- CCIP (roadmap HUD-8): where a bomb lands if the release button is pressed now. For a bay station the doors need
-- BAY_TIME to open first, so the release point is moved on by the time still needed. No wind, no ejector push.
--   HUD_CCIP_VIS, _X, _Y (HUD units), _OFF (1 = outside the HUD, held at the edge), _KM (ground distance), _S (fall time)
local BAY_TIME = { MAIN = 0.9, REAR = 0.9, SIDE = 0.6 }       -- EFM.cpp bay door rates
local sensor = get_base_data and get_base_data() or nil
local Terrain
pcall(function() Terrain = require("terrain") end)
local ccip_t = 0

local function ground_model(y)
	local flat = y - getp("FM_AGL")               -- without terrain data: level ground at the height below us
	return function(gx, gz)
		if Terrain then
			local ok, h = pcall(Terrain.GetHeight, gx, gz)
			if ok and h then return h end
		end
		return flat
	end
end

-- Marked target and automatic release (roadmap HUD-11). MarkSight marks the ground under the small HUD cross
-- (SIGHT_EL below the aircraft axis), MarkPoint the steerpoint. With a mark set and a bomb selected, holding the release
-- button hands over to the computer: it opens the bay and drops when the impact point reaches the mark.
--   HUD_SIGHT_VIS; HUD_MARK_VIS, _X, _Y, _OFF; HUD_CCRP_VIS, _X (steer until the line is centred), _T (s), _ON (button held)
local SIGHT_EL = -0.045
local MAX_SIDE = 200                              -- m: a mark further off the track is not bombed
local mark, auto, auto_door = nil, false, false
local launch                                      -- defined below
local function set_mark(x, y, z) mark = x and { x, y, z } or nil; auto = false end
local function mark_sight()
	if not sensor then return end
	local x, y, z = sensor.getSelfCoordinates()
	local dn, du, de = BALL.from_body(0, SIGHT_EL, getp("FM_HEADING"), getp("FM_PITCH"), getp("FM_ROLL"))
	set_mark(BALL.sight(x, y, z, dn, du, de, ground_model(y)))
end
local function mark_point()
	if not sensor or getp("NAV_VALID") < 0.5 then return end
	local x, y, z = sensor.getSelfCoordinates()
	local a, r = math.rad(getp("NAV_BRG")), getp("NAV_RANGE_KM") * 1000
	local mx, mz = x + r * math.cos(a), z + r * math.sin(a)
	set_mark(mx, ground_model(y)(mx, mz), mz)
end
local function door_back()                        -- released the button after the computer had opened the bay
	if auto_door and BAY[selected] then close_timer[BAY[selected]] = 0.1 end
	auto_door = false
end

local function show_mark(bomb)
	local vis = mark and sensor and mode == MODE_AG
	setp("HUD_SIGHT_VIS", (bomb and not mark) and 1 or 0)
	setp("HUD_MARK_VIS", vis and 1 or 0)
	if not vis then return end
	local x, y, z = sensor.getSelfCoordinates()
	local az, el = BALL.to_body(mark[1] - x, mark[2] - y, mark[3] - z, getp("FM_HEADING"), getp("FM_PITCH"), getp("FM_ROLL"))
	local px, py = az * HUD_RAD, el * HUD_RAD
	local cx, cy = math.max(-0.75, math.min(0.75, px)), math.max(-0.78, math.min(0.6, py))
	setp("HUD_MARK_X", cx); setp("HUD_MARK_Y", cy); setp("HUD_MARK_OFF", (cx ~= px or cy ~= py) and 1 or 0)
end

local function ccip()
	local b = selected > 0 and BOMB[clsid(selected)]
	local ready = b and sensor and master_arm and mode == MODE_AG and getp("FM_WOW") < 0.5
	show_mark(ready)
	if not (ready and mark) then setp("HUD_CCRP_VIS", 0) end
	if auto and not (ready and mark) then auto = false; door_back() end
	if not ready then setp("HUD_CCIP_VIS", 0); return end
	ccip_t = ccip_t - DT
	if ccip_t > 0 and not mark then return end
	ccip_t = 0.1
	local x, y, z = sensor.getSelfCoordinates()
	local vx, vy, vz = sensor.getSelfVelocity()
	local ground = ground_model(y)
	local bay = BAY[selected]
	local wait = bay and (1 - getp("FM_BAY_" .. bay)) * BAY_TIME[bay] or 0
	local ix, iy, iz, tof = BALL.impact(b, x + vx * wait, y + vy * wait, z + vz * wait, vx, vy, vz, ground)
	if not ix then setp("HUD_CCIP_VIS", 0); setp("HUD_CCRP_VIS", 0); return end
	if mark then
		local _, right, togo = BALL.ccrp(mark[1], mark[3], ix, iz, vx, vz)
		local dist = math.max(500, math.sqrt((mark[1] - x) ^ 2 + (mark[3] - z) ^ 2))
		setp("HUD_CCRP_VIS", togo > -1 and 1 or 0); setp("HUD_CCRP_ON", auto and 1 or 0)
		setp("HUD_CCRP_X", math.max(-0.75, math.min(0.75, right / dist * HUD_RAD)))
		setp("HUD_CCRP_T", math.max(0, math.min(99, togo)))
		if auto and bay and togo < 4 and togo > -1 and math.abs(right) < MAX_SIDE then
			door(bay, 1); close_timer[bay] = 0; auto_door = true
		end
		if auto and togo <= DT / 2 and togo > -1 and math.abs(right) < MAX_SIDE and (not bay or getp("FM_BAY_" .. bay) >= 0.99) then
			auto, auto_door = false, false
			launch(selected)
			if bay then close_timer[bay] = 2.0 end
		end
		setp("HUD_CCIP_VIS", 0); return
	end
	local az, el = BALL.to_body(ix - x, iy - y, iz - z, getp("FM_HEADING"), getp("FM_PITCH"), getp("FM_ROLL"))
	local px, py = az * HUD_RAD, el * HUD_RAD
	local cx, cy = math.max(-0.75, math.min(0.75, px)), math.max(-0.78, math.min(0.6, py))
	setp("HUD_CCIP_X", cx); setp("HUD_CCIP_Y", cy); setp("HUD_CCIP_OFF", (cx ~= px or cy ~= py) and 1 or 0)
	setp("HUD_CCIP_KM", math.sqrt((ix - x) ^ 2 + (iz - z) ^ 2) / 1000); setp("HUD_CCIP_S", tof + wait)
	setp("HUD_CCIP_VIS", 1)
end

launch = function(n)
	try(dev, "launch_station", n - 1)
	setp("SND_RELEASE", getp("SND_RELEASE") + 1)          -- separation thump (Systems/mech_sounds.lua)
	if count(n) <= 0 then step_station() end
end

-- Gun: Space (WeaponRelease) in GUN mode pulls the trigger through DCS's own fire commands, as the Community
-- A-4E-C does (iCommandPlaneFire 84 / iCommandPlaneFireOff 85). LAlt+Space sends 84 / 85 directly in any mode.
local GUN_FIRE, GUN_FIRE_OFF = 84, 85
local gun_firing = false
local function gun_trigger(down)
	if down and not gun_firing then dispatch_action(nil, GUN_FIRE); gun_firing = true
	elseif not down and gun_firing then dispatch_action(nil, GUN_FIRE_OFF); gun_firing = false end
end

-- Ground interlock (roadmap W-3): with weight on wheels the armament circuits stay safe, as in the real jet,
-- whatever the master arm switch says. The HUD shows "SAFE GND" (HUD_WPN_GND).
local function armed() return master_arm and getp("FM_WOW") < 0.5 end

-- ECM (roadmap EW-7): the jet's jammer (SU57.lua Countermeasures ECM) via the device ECM API.
-- Automatic mode (roadmap EW-11): silent until a radar locks us, a missile is launched or one is close, then on until 10 s
-- after the threat has gone. A jammer that runs all the time tells everyone where the jet is. ECM_AUTO; DCS itself only
-- knows on and off, so there are no separate jamming techniques.
local ecm, ecm_auto, ecm_hold = false, false, 0
local ECM_HOLD = 10
local function set_ecm(v)
	ecm = v and dc_power()
	try(dev, "set_ECM_status", ecm)
end

-- Nothing to fire in this mode: say which case it is.
local function nothing_to_fire()
	local other, ai_only
	for n = 1, N_ST do
		if count(n) > 0 and clsid(n) ~= TANK then
			if KIND[clsid(n)] then other = true else ai_only = true end
		end
	end
	if other then hint(tr("No weapon for this mode: change the weapon mode"))
	elseif ai_only then hint(tr("These weapons can only be used by AI pilots"))
	else hint(tr("No missiles or bombs left")) end
end

local function release()
	if getp("FM_WOW") > 0.5 then hint(tr("Weapons are locked while the jet is on the ground")) return end
	if not master_arm then hint(tr("Master arm is SAFE")) return end
	if mode == MODE_GUN then
		if gun_rounds <= 0 then hint(tr("The gun is empty")) end
		gun_trigger(true) return
	end
	if selected == 0 or count(selected) == 0 then step_station() end
	if selected == 0 then nothing_to_fire() return end
	if mark and BOMB[clsid(selected)] then auto = true return end          -- the computer drops at the mark
	if NEEDS_LOCK[clsid(selected)] and not (getp("RDR_LOCK") > 0.5 and getp("RDR_MODE") == 3) then
		hint(tr("This missile needs a ship locked with the radar in ground mode")) return
	end
	local bay = BAY[selected]
	if bay then
		pending = { station = selected, bay = bay }
		door(bay, 1)
	else
		launch(selected)
	end
end

-- Selective jettison (roadmap W-4): drops the selected store unarmed, airborne only, whatever the master arm says.
-- A store in a bay waits for its doors like a normal release.
local function jettison_now(n)
	try(dev, "emergency_jettison", n - 1)
	setp("SND_RELEASE", getp("SND_RELEASE") + 1)
	if count(n) <= 0 then step_station() end
end
local function jettison_selected()
	if getp("FM_WOW") > 0.5 then hint(tr("Stores cannot be jettisoned on the ground")) return end
	if getp("FM_WOW") > 0.5 or selected == 0 or count(selected) == 0 or mode == MODE_GUN then return end
	local bay = BAY[selected]
	if not bay then jettison_now(selected) return end
	pending = { station = selected, bay = bay, jettison = true }
	door(bay, 1)
end

local function manual_bays(main, side)
	manual.MAIN, manual.REAR, manual.SIDE = main, main, side
	for bay in pairs(manual) do
		if manual[bay] then door(bay, 1)
		elseif close_timer[bay] <= 0 and not (pending and pending.bay == bay) and not (auto_door and BAY[selected] == bay) then door(bay, 0) end
	end
	set_arg(187, (main and side) and 1 or (main or side) and 0.5 or 0)
	setp("WPN_BAY_MAN", (main or side) and 1 or 0)
end

local function dispense(n_chaff, n_flare)
	cm_side = (cm_side + 1) % (REAL_CM and 3 or 2)          -- one dispenser after the other (chaff_flare_dispenser in SU57.lua)
	if n_chaff > 0 then try(dev, "drop_chaff", n_chaff, cm_side) end
	if n_flare > 0 then try(dev, "drop_flare", n_flare, cm_side) end
end

local function start_program(p)
	program, prog_t = {}, 0
	for i, s in ipairs(p) do program[i] = s end
end

local function run_program()
	if #program == 0 then return end
	prog_t = prog_t + DT
	while program[1] and program[1][1] <= prog_t + 1e-6 do
		dispense(program[1][2], program[1][3])
		table.remove(program, 1)
	end
end

function post_initialize()
	setp("WPN_BAY_MAIN_CMD", 0); setp("WPN_BAY_REAR_CMD", 0); setp("WPN_BAY_SIDE_CMD", 0)
	local birth = LockOn_Options.init_conditions.birth_place
	if birth == "GROUND_HOT" or birth == "AIR_HOT" then cm_mode = 1 end   -- hot start: countermeasures MAN
	if aircraft_flag("CM_AUTO") then cm_mode = 2 end                -- mission-editor option: program AUTO
	dev_log("ME CM_AUTO=" .. tostring(aircraft_property("CM_AUTO")) .. " cm_mode=" .. cm_mode)
	set_arg(139, cm_mode / 2)
	step_station()
	-- seeker tones in the pilot's headset (Sounds/sdef/Aircrafts/SU57, tools/sounds/make_sounds.py)
	pcall(function()
		local host = create_sound_host("SU57_WPN_TONES", "HEADPHONES", 0, 0, 0)
		snd.seek = host:create_sound("Aircrafts/SU57/su57_ir_seek")
		snd.lock = host:create_sound("Aircrafts/SU57/su57_ir_lock")
	end)
end

function SetCommand(command, value)
	local C = device_commands
	if command == 84 then gun_on = true elseif command == 85 then gun_on = false
	elseif command == C.CMProgram then set_arg(144, on(value) and 1 or 0); if on(value) then prog_n = prog_n % #PROGS + 1 end
	elseif command == C.MasterArm then master_arm = on(value); set_arg(135, master_arm and 1 or 0)
		if not master_arm then gun_trigger(false) end
	elseif command == C.WeaponMode then
		mode = math.max(0, math.min(2, math.floor(value * 2 + 0.5))); set_arg(136, mode / 2); step_station()
		if mode ~= MODE_GUN then gun_trigger(false) end
	elseif command == C.StationStep then set_arg(137, on(value) and 1 or 0); if on(value) then step_station() end
	elseif command == C.WeaponRelease then if on(value) then release() else gun_trigger(false); if auto then auto = false; door_back() end end
	elseif command == C.MarkSight then if on(value) then mark_sight() end
	elseif command == C.MarkPoint then if on(value) then mark_point() end
	elseif command == C.MarkClear then if on(value) then set_mark(nil); door_back() end
	elseif command == C.ECMAuto then if on(value) then ecm_auto = not ecm_auto; ecm_hold = 0; set_ecm(false) end
	elseif command == C.Jettison then
		set_arg(138, on(value) and 1 or 0)
		if on(value) then
			if getp("FM_WOW") > 0.5 then hint(tr("Stores cannot be jettisoned on the ground"))
			else for _, n in ipairs(WING) do try(dev, "emergency_jettison", n - 1) end end
		end
	elseif command == C.JettisonSel then if on(value) then jettison_selected() end
	elseif command == C.ECM then set_arg(141, on(value) and 1 or 0); if on(value) then ecm_auto = false; set_ecm(not ecm) end
	elseif command == C.CMMode then cm_mode = math.floor(value * 2 + 0.5); set_arg(139, cm_mode / 2)
	elseif command == C.CMDispense then set_arg(140, on(value) and 1 or 0); 
		if on(value) then
			if cm_mode == 0 then hint(tr("Countermeasures switch is OFF"))
			elseif getp("CM_CHAFF") + getp("CM_FLARE") <= 0 then hint(tr("No chaff or flares left"))
			else start_program(PROGS[prog_n]) end
		end
	elseif command == C.BayDoors then manual_bays(value > 0.25, value > 0.75)
	elseif command == C.BayToggle then if on(value) then local v = not (manual.MAIN or manual.SIDE); manual_bays(v, v) end
	elseif command == C.BayMainToggle then if on(value) then manual_bays(not manual.MAIN, manual.SIDE) end
	elseif command == C.BaySideToggle then if on(value) then manual_bays(manual.MAIN, not manual.SIDE) end
	elseif command == C.ChaffOnce then dispense(1, 0)      -- single-shot keys work in any mode
	elseif command == C.FlareOnce then dispense(0, 1)
	end
end

function update()
	if gun_firing and not armed() then gun_trigger(false) end
	if gun_firing or gun_on then gun_rounds = math.max(0, gun_rounds - GUN_RATE * DT); gun_door = 1.0 end
	gun_door = math.max(0, gun_door - DT); setp("WPN_GUN_DOOR", gun_door > 0 and 1 or 0)      -- the muzzle cover turns away while firing
	if ecm_auto and dc_power() then
		if getp("RWR_LOCK") > 0.5 or getp("RWR_LAUNCH_RAW") > 0.5 or getp("MWS_CLOSE") > 0.5 then ecm_hold = ECM_HOLD
		else ecm_hold = math.max(0, ecm_hold - DT) end
		if (ecm_hold > 0) ~= ecm then set_ecm(ecm_hold > 0) end
	end
	if ecm and not dc_power() then set_ecm(false) end
	setp("ECM_AUTO", (ecm_auto and dc_power()) and 1 or 0)
	if ecm then local s = try(dev, "get_ECM_status"); if s == false then ecm = false end end
	setp("ECM_ON", ecm and 1 or 0)
	setp("HUD_WPN_GND", (master_arm and getp("FM_WOW") > 0.5) and 1 or 0)
	-- countermeasures
	run_program()
	auto_wait = math.max(0, auto_wait - DT)
	if cm_mode == 2 and getp("RWR_LAUNCH_RAW") > 0.5 and auto_wait <= 0 and #program == 0 then
		start_program(PROG_AUTO); auto_wait = AUTO_REPEAT
	elseif cm_mode == 2 and getp("MWS_CLOSE") > 0.5 and auto_wait <= 0 and #program == 0 then
		start_program(PROG_MWS); auto_wait = AUTO_REPEAT             -- a missile is near (Systems/mws.lua)
	end
	setp("CM_MODE", cm_mode); setp("CM_PROG", prog_n)
	setp("CM_CHAFF", try(dev, "get_chaff_count") or 0)
	setp("CM_FLARE", try(dev, "get_flare_count") or 0)
	for _, k in ipairs({ "CHAFF", "FLARE" }) do setp("CM_" .. k .. "_PCT", math.min(100, 100 * getp("CM_" .. k) / CM_FULL)) end
	-- bay sequencing
	if pending then
		if getp("FM_BAY_" .. pending.bay) >= 0.99 then
			if pending.jettison then jettison_now(pending.station) else launch(pending.station) end
			close_timer[pending.bay] = 2.0
			pending = nil
		end
	end
	for _, bay in ipairs({ "MAIN", "REAR", "SIDE" }) do
		if close_timer[bay] > 0 then
			close_timer[bay] = close_timer[bay] - DT
			if close_timer[bay] <= 0 and not (pending and pending.bay == bay) then door(bay, 0) end
		end
	end
	-- external store drag
	local cd = 0
	for _, n in ipairs(WING) do if count(n) > 0 then cd = cd + (CD_BIG[clsid(n)] or CD_STORE) end end
	setp("WPN_STORES_CD", cd)
	-- data for MFI stores page / HUD
	for n = 1, N_ST do
		local c = count(n)
		setp("WPN_ST" .. n .. "_COUNT", c)
		setp("WPN_ST" .. n .. "_TYPE", c > 0 and (CODE[clsid(n)] or 4) or 0)      -- 0 empty, 4 other store
	end
	setp("WPN_SELECTED", selected)
	setp("WPN_MODE", mode)
	hud_weapons()
	ccip()
	setp("LAMP_MASTER_ARM", master_arm and 1 or 0)
end

switch_keys(dev, { [device_commands.MasterArmToggle] = { { device_commands.MasterArm, 135 } }, [device_commands.CMModeCycle] = { { device_commands.CMMode, 139 }, steps = { 0, 0.5, 1 } } })

need_to_be_closed = false
