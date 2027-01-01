-- Sh-121 / N036 "Byelka" radar complex: modes, arrays, cursor, lock, IFF and launch zones (roadmap AV-1, W-1).
--
-- The real complex (published data, see docs/RADAR.md):
--   N036-1-01   nose X-band AESA, 1514 T/R modules: search, track-while-scan, single-target track, ground modes
--   N036B-1-01  two side-looking X-band arrays in the forward-fuselage cheeks (404 modules each): widen the field
--               of regard to the sides
--   N036L-1-01  two L-band arrays in the wing leading edges: coarse early detection, also of stealthy aircraft
--   N036Sh      IFF antennas ("Pokosnik") in the LEVCONs, a system of their own
-- Detection and the single-target track (STT) that guides radar missiles come from DCS's own radar
-- (Systems/radar_n036.lua, class avSimpleRadar). This device steers it through cockpit parameters, the same set
-- the Su-35S community mod drives (pattern only):
--   in : RADAR_TDC_AZIMUTH (rad) / RADAR_TDC_RANGE (m) / RADAR_TDC_RANGE_CARRET_SIZE (m) = where to lock,
--        SCAN_ZONE_ORIGIN_AZIMUTH / _ELEVATION (rad), RADAR_PITCH_STABILIZATION / RADAR_BANK_STABILIZATION
--   out: RADAR_CONTACT_<nn>_RANGE / AZIMUTH / ELEVATION / VX / VZ / FRIENDLY / TIME, RADAR_STT_RANGE / AZIMUTH /
--        ELEVATION (the locked target)
-- The lock itself is DCS's lock command pair (509 start, 510 finish) aimed by the cursor parameters; a radar
-- missile launched while the STT is held is guided by DCS to that target.
--
-- Modes (RDR_MODE): 1 search (RWS, "ОБЗ"), 2 track-while-scan ("СНП": tracks with velocity vectors and numbers),
-- 3 ground / sea surface targets ("ЗМЛ"). Arrays (RDR_WIDE): 0 nose only +-60 deg, 1 nose + cheek arrays
-- +-120 deg. IFF (RDR_IFF_ACTIVE): friend / hostile marks on every track; off = all unknown. L-band (RDR_LBAND): coarse
-- marks on the tactical page (RDR_LB<i>_VIS / _X / _Y) for what DCS's radar reports outside the sector the X-band arrays
-- search, rounded to 5 deg and 5 km, no height, no lock. It cannot see anything DCS's radar does not report.
--
-- Published for the MFI radar page (MFI/MFI_pages.lua, B-scope: x = azimuth, y = range), the tactical page
-- (Systems/map.lua) and the HUD (HUD/HUD_page.lua): see the setp() calls below.
dofile(LockOn_Options.script_path .. "Systems/common.lua")

local dev = GetSelf()
local DT = 0.05
make_default_activity(DT)
local sensor = get_base_data and get_base_data() or nil

local N_SLOTS = 30          -- DCS contact slots read
local N_SHOW = 20           -- symbols on the displays
local RANGES = { 10, 20, 40, 80, 160, 320 }
local LOCK_START, LOCK_FINISH, CHANGE_LOCK = 509, 510, 100
local X_HALF, Y_LO, Y_HI = 0.80, -0.70, 0.50       -- B-scope area on the MFI page (MFI_pages.lua RX, RY0, RY1)

local power = 0             -- 0 off, 1 standby, 2 radiating
local mode, wide, lband = 1, 0, 1
local range_i = 4
local cur_x, cur_y = 0, 0   -- cursor, B-scope page units
local slew_x, slew_y = 0, 0
local axis_x, axis_y = 0, 0 -- the same from a mini-stick (-1..1)
local lock_step = 0         -- 1: start sent, 2: finish sent (waiting for STT)
local lock_wait, unlock_wait = 0, 0
local slots = {}            -- per DCS slot: last range and the time it last changed
local clock = 0
local iff_on = true
local N_LB, LB_KM = 6, 150    -- L-band marks shown, km they reach

local function wrap_pi(a) return (a + math.pi) % (2 * math.pi) - math.pi end
local atan2 = math.atan2 or math.atan      -- Lua 5.1 (DCS) has atan2; newer Lua folds it into atan

local C = device_commands
for _, c in ipairs({ "RadarPower", "RadarMode", "RadarArrays", "RadarLband", "RadarIFF", "RadarLock", "RadarNext",
                     "RadarRangeUp", "RadarRangeDown", "RadarCurUp", "RadarCurDown", "RadarCurLeft", "RadarCurRight", "RadarCurXAxis", "RadarCurYAxis" }) do
	dev:listen_command(C[c])
end

local function az_half() return wide == 1 and 120 or 60 end
local function range_m() return RANGES[range_i] * 1000 end
local function locked() return getp("RADAR_STT_RANGE") > 1 end

local function contact(i, what)
	return getp(string.format("RADAR_CONTACT_%02d_%s", i, what))
end

-- B-scope position of a contact (azimuth rad, range m)
local function bscope(az, r)
	return X_HALF * math.deg(az) / az_half(), Y_LO + (Y_HI - Y_LO) * r / range_m()
end

-- Aim DCS's lock gate at (az, r) and send the lock command pair (one per update).
local function lock_at(az, r)
	setp("RADAR_TDC_AZIMUTH", az)
	setp("RADAR_TDC_RANGE", r)
	setp("RADAR_TDC_RANGE_CARRET_SIZE", math.max(3000, 0.1 * r))
	dispatch_action(nil, LOCK_START)
	lock_step, lock_wait = 1, 2.0
end

local function unlock()
	-- (verify in DCS) DCS's "change lock" command drops the track on the FC3 jets; if the track is still held
	-- half a second later, the lock gate is aimed at empty space and the lock pair sent again.
	dispatch_action(nil, CHANGE_LOCK)
	unlock_wait = 0.5
end

local shown = {}            -- display list built each update: { az, r, el, vx, vz, friendly }

local function designate(next_one)
	local best, bd = nil, 1e9
	if next_one then
		-- step to the next track by range after the locked one
		local lr = getp("RADAR_STT_RANGE")
		for _, c in ipairs(shown) do
			if c.r > lr + 500 and c.r < bd then best, bd = c, c.r end
		end
		if not best then for _, c in ipairs(shown) do if c.r < bd then best, bd = c, c.r end end end
	else
		for _, c in ipairs(shown) do
			local x, y = bscope(c.az, c.r)
			local d = (x - cur_x) ^ 2 + (y - cur_y) ^ 2
			if d < bd and d < 0.04 then best, bd = c, d end
		end
	end
	if best then lock_at(best.az, best.r) end
	return best ~= nil
end

-- mini-stick: dead zone, then finer near the centre
local function stick(v) local a = math.max(0, math.abs(v) - 0.10) / 0.90; return (v < 0 and -1 or 1) * a * (0.4 + 0.6 * a) end

function SetCommand(command, value)
	if command == C.RadarPower then
		if on(value) then power = (power + 1) % 3; if power < 2 and locked() then unlock() end end
	elseif command == C.RadarMode and on(value) then mode = mode % 3 + 1
	elseif command == C.RadarArrays and on(value) then wide = 1 - wide
	elseif command == C.RadarLband and on(value) then lband = 1 - lband
	elseif command == C.RadarIFF and on(value) then iff_on = not iff_on
	elseif command == C.RadarLock and on(value) then
		if power < 2 then hint(tr("The radar is not transmitting: switch it ON")) return end
		if locked() then unlock() elseif not designate(false) then hint(tr("No target under the radar cursor")) end
	elseif command == C.RadarNext and on(value) then
		if power < 2 then hint(tr("The radar is not transmitting: switch it ON"))
		elseif not designate(true) then hint(tr("The radar has no targets")) end
	elseif command == C.RadarRangeUp and on(value) then range_i = math.min(#RANGES, range_i + 1)
	elseif command == C.RadarRangeDown and on(value) then range_i = math.max(1, range_i - 1)
	elseif command == C.RadarCurUp then slew_y = on(value) and 1 or 0
	elseif command == C.RadarCurDown then slew_y = on(value) and -1 or 0
	elseif command == C.RadarCurLeft then slew_x = on(value) and -1 or 0
	elseif command == C.RadarCurRight then slew_x = on(value) and 1 or 0
	elseif command == C.RadarCurXAxis then axis_x = stick(value)
	elseif command == C.RadarCurYAxis then axis_y = -stick(value)      -- forward (-1) = far
	end
end

function post_initialize()
	-- in the air: radiating; hot on the ground: standby; cold and dark: off
	local birth = LockOn_Options.init_conditions and LockOn_Options.init_conditions.birth_place
	power = (birth == "AIR_HOT") and 2 or ((birth == "GROUND_COLD") and 0 or 1)
	setp("SCAN_ZONE_ORIGIN_AZIMUTH", 0)
	setp("SCAN_ZONE_ORIGIN_ELEVATION", 0)
	setp("RADAR_TDC_RANGE", range_m() / 2)
end

-- Launch zone of the selected missile (HUD_WPN_TYPE: 1 R-77, 2 R-73, 7 R-77M, 8 R-74M2, 9 R-37M) against the locked target, km.
-- Head-on maximum range by launch altitude, scaled for target aspect and launch Mach. Our estimate from the
-- published R-77 / R-73 figures and DCS's own launch-zone tables for missiles of the class (AIM-120B: 33 km at
-- 5 km and 65 km at 10 km head-on); the HUD and MFI marks are an aid, not DCS's exact fly-out.
-- The Su-57's own missiles: tools/weapons/flyout.py, the figures they are declared with, less 10 %.
local ZONES = {
	[1] = { alt = { 0, 5000, 10000, 15000 }, rmax = { 22, 40, 65, 80 }, tail = 0.30, rmin = 1.0, rne = 0.40 },
	[2] = { alt = { 0, 5000, 10000, 15000 }, rmax = { 12, 20, 28, 30 }, tail = 0.35, rmin = 0.5, rne = 0.50 },
	[7] = { alt = { 0, 1000, 5000, 10000, 15000 }, rmax = { 30, 36, 104, 134, 140 }, tail = 0.22, rmin = 1.0, rne = 0.35 },
	[8] = { alt = { 0, 1000, 5000, 10000, 15000 }, rmax = { 13, 16, 23, 35, 36 }, tail = 0.32, rmin = 0.4, rne = 0.50 },
	[9] = { alt = { 0, 1000, 5000, 10000, 15000 }, rmax = { 24, 26, 134, 234, 250 }, tail = 0.10, rmin = 3.0, rne = 0.30 },
}
local function interp(xs, ys, x)
	if x <= xs[1] then return ys[1] end
	for i = 2, #xs do
		if x <= xs[i] then return ys[i - 1] + (ys[i] - ys[i - 1]) * (x - xs[i - 1]) / (xs[i] - xs[i - 1]) end
	end
	return ys[#ys]
end

local function clear_display()
	for i = 1, N_SHOW do setp("RDR_C" .. i .. "_VIS", 0); setp("RDR_C" .. i .. "_LOCK", 0) end
	setp("RDR_LOCK", 0); setp("HUD_TD_VIS", 0); setp("HUD_RS_VIS", 0); setp("RDR_SHOOT", 0)
	setp("RDR_IN_ZONE", 0)
	for i = 1, N_LB do setp("RDR_LB" .. i .. "_VIS", 0) end
end

function update()
	clock = clock + DT
	local ac = ac_power()
	if not ac then power = math.min(power, 0) end
	local tx = ac and power == 2
	setp("RADAR_TX", tx and 1 or 0)
	setp("RDR_POWER", ac and power or 0)
	setp("RDR_MODE", mode); setp("RDR_WIDE", wide); setp("RDR_LBAND", lband)
	setp("RDR_RANGE_KM", RANGES[range_i]); setp("RDR_AZ_HALF", az_half())
	local ident = iff_on
	setp("RDR_IFF_ACTIVE", ident and 1 or 0)

	-- cursor
	cur_x = math.max(-X_HALF, math.min(X_HALF, cur_x + (slew_x + axis_x) * 0.8 * DT))
	cur_y = math.max(Y_LO, math.min(Y_HI, cur_y + (slew_y + axis_y) * 0.8 * DT))
	setp("RDR_CUR_X", cur_x); setp("RDR_CUR_Y", cur_y)
	setp("RDR_CUR_RANGE_KM", RANGES[range_i] * (cur_y - Y_LO) / (Y_HI - Y_LO))

	-- radar stabilisation and scan zone: the AESA beams are steered against the horizon; ground mode looks down
	if sensor then
		setp("RADAR_PITCH_STABILIZATION", sensor.getPitch())
		setp("RADAR_BANK_STABILIZATION", sensor.getRoll())
	end
	setp("SCAN_ZONE_ORIGIN_ELEVATION", mode == 3 and math.rad(-10) or 0)

	-- lock command pair, one command per update
	if lock_step == 1 then dispatch_action(nil, LOCK_FINISH); lock_step = 2 end
	if lock_step == 2 then
		lock_wait = lock_wait - DT
		if locked() or lock_wait <= 0 then lock_step = 0 end
	end
	if unlock_wait > 0 then
		unlock_wait = unlock_wait - DT
		if unlock_wait <= 0 and locked() then
			setp("RADAR_TDC_RANGE", 1); setp("RADAR_TDC_RANGE_CARRET_SIZE", 1)
			dispatch_action(nil, LOCK_START); lock_step = 1; lock_wait = 0.5
		end
	end

	if not tx then clear_display(); return end

	-- contacts: a DCS slot is live while its range keeps changing (robust whatever TIME means in this version)
	local own_alt = getp("FM_ALT")
	local own_hdg = getp("FM_HEADING")
	local own_v = getp("FM_TAS") / 3.6
	shown = {}
	local coarse, cells = {}, {}
	for i = 1, N_SLOTS do
		local r = contact(i, "RANGE")
		local s = slots[i] or { r = 0, t = -99 }; slots[i] = s
		if r > 0 and math.abs(r - s.r) > 0.01 then s.t = clock end
		s.r = r
		if r > 0 and clock - s.t < 3.0 then
			local az, el = contact(i, "AZIMUTH"), contact(i, "ELEVATION")
			local alt = own_alt + r * math.sin(el)
			local ok = math.abs(math.deg(az)) <= az_half() and r <= range_m()
			if mode == 3 then ok = ok and alt < own_alt - 300 else ok = ok and (alt > 50 or own_alt < 300) end
			if ok then
				shown[#shown + 1] = { az = az, r = r, el = el, alt = alt, vx = contact(i, "VX"), vz = contact(i, "VZ"),
				                      friendly = contact(i, "FRIENDLY") }
			elseif lband == 1 and mode ~= 3 and math.abs(math.deg(az)) > az_half() and math.abs(math.deg(az)) <= 120 and r <= LB_KM * 1000 and alt > 50 then
				local a, d = 5 * math.floor(math.deg(az) / 5 + 0.5), 5 * math.max(1, math.floor(r / 5000 + 0.5))
				if not cells[a * 1000 + d] then cells[a * 1000 + d] = true; coarse[#coarse + 1] = { a = math.rad(a), d = d } end
			end
		end
	end
	table.sort(shown, function(a, b) return a.r < b.r end)
	table.sort(coarse, function(a, b) return a.d < b.d end)
	local map_km = math.max(1, getp("MAP_RANGE_KM"))
	for i = 1, N_LB do
		local c, p = coarse[i], "RDR_LB" .. i .. "_"
		local v = c and c.d <= map_km
		setp(p .. "VIS", v and 1 or 0)
		if v then setp(p .. "X", 0.72 * c.d / map_km * math.sin(c.a)); setp(p .. "Y", 0.72 * c.d / map_km * math.cos(c.a)) end
	end

	-- the locked target: STT data, matched to the nearest contact for its velocity
	local L = nil
	if locked() then
		local lr, laz = getp("RADAR_STT_RANGE"), getp("RADAR_STT_AZIMUTH")
		local bd = 1e9
		for _, c in ipairs(shown) do
			local d = math.abs(c.r - lr) / 1000 + math.abs(math.deg(c.az - laz))
			if d < bd then L, bd = c, d end
		end
		if not L or bd > 10 then
			L = { az = laz, r = lr, el = getp("RADAR_STT_ELEVATION"), vx = 0, vz = 0, friendly = 0 }
			L.alt = own_alt + lr * math.sin(L.el)
		end
		L.r, L.az, L.el = lr, laz, getp("RADAR_STT_ELEVATION")
	end

	for i = 1, N_SHOW do
		local c, p = shown[i], "RDR_C" .. i .. "_"
		if c then
			local x, y = bscope(c.az, c.r)
			setp(p .. "VIS", 1); setp(p .. "X", x); setp(p .. "Y", y)
			setp(p .. "AZ", c.az); setp(p .. "R", c.r)
			setp(p .. "ALT", c.alt / 1000)
			-- IFF: 1 friend, 2 no reply (hostile); 0 unknown (interrogator off)
			setp(p .. "IFF", ident and (c.friendly > 0.5 and 1 or 2) or 0)
			-- velocity vector, drawn relative to the display "up" (own heading)
			local spd = math.sqrt(c.vx * c.vx + c.vz * c.vz)
			setp(p .. "VV", spd > 30 and 1 or 0)
			setp(p .. "HDG", atan2(c.vz, c.vx) - math.rad(own_hdg))
			setp(p .. "LOCK", (L == c) and 1 or 0)
			setp(p .. "NUM", i)
		else
			setp(p .. "VIS", 0); setp(p .. "LOCK", 0)
		end
	end
	setp("RDR_COUNT", #shown)

	if not L then
		setp("RDR_LOCK", 0); setp("HUD_TD_VIS", 0); setp("HUD_RS_VIS", 0); setp("RDR_SHOOT", 0)
		setp("RDR_IN_ZONE", 0)
		return
	end

	-- locked-target data block
	setp("RDR_LOCK", 1)
	local tgt_spd = math.sqrt(L.vx * L.vx + L.vz * L.vz)
	local los = math.rad(own_hdg) + L.az                       -- world bearing to the target
	local tgt_hdg = atan2(L.vz, L.vx)
	local vc = own_v * math.cos(L.az) - tgt_spd * math.cos(tgt_hdg - los)
	local aspect = math.deg(math.abs(wrap_pi(tgt_hdg - (los + math.pi))))   -- 0 = nose on to us
	setp("RDR_L_RANGE", L.r / 1000); setp("RDR_L_ALT", L.alt)
	setp("RDR_L_SPD", tgt_spd * 3.6); setp("RDR_L_VC", vc * 3.6); setp("RDR_L_ASPECT", aspect)
	setp("RDR_L_HDG", math.deg(tgt_hdg) % 360)
	setp("RDR_L_IFF", ident and (L.friendly > 0.5 and 1 or 2) or 0)

	-- launch zone for the selected missile
	local wt = math.floor(getp("HUD_WPN_TYPE") + 0.5)
	local z = ZONES[wt]
	local rk = L.r / 1000
	if z then
		local head = interp(z.alt, z.rmax, own_alt) * math.max(0.6, 1 + 0.5 * (getp("FM_MACH") - 0.9))
		local f = z.tail + (1 - z.tail) * (1 + math.cos(math.rad(aspect))) / 2
		local rmax = head * f
		local rne = rmax * z.rne
		setp("RDR_RMAX", rmax); setp("RDR_RNE", rne); setp("RDR_RMIN", z.rmin)
		local zone = (rk <= rmax and rk >= z.rmin) and ((rk <= rne) and 2 or 1) or 0
		setp("RDR_IN_ZONE", zone)
		setp("RDR_SHOOT", (zone > 0 and (zone == 2 or clock % 0.5 < 0.25)) and 1 or 0)
		-- HUD range scale (0..1 of the scale height): target, Rmax, NEZ, Rmin
		local scale = math.max(10, math.ceil(math.max(rk, rmax) * 1.25 / 10) * 10)
		setp("HUD_RS_VIS", 1); setp("HUD_RS_SCALE", scale)
		setp("HUD_RS_TGT", math.min(1, rk / scale)); setp("HUD_RS_RMAX", rmax / scale)
		setp("HUD_RS_RNE", rne / scale); setp("HUD_RS_RMIN", z.rmin / scale)
	else
		setp("RDR_IN_ZONE", 0); setp("RDR_SHOOT", 0); setp("HUD_RS_VIS", 0)
	end

	-- HUD target designator: a box over the target (1 HUD unit = 130 mrad), held at the edge with a cross
	local k = 1000 / 130
	local x, y = L.az * k, L.el * k
	local cx, cy = math.max(-0.75, math.min(0.75, x)), math.max(-0.8, math.min(0.6, y))
	setp("HUD_TD_VIS", 1); setp("HUD_TD_X", cx); setp("HUD_TD_Y", cy)
	setp("HUD_TD_OFF", (cx ~= x or cy ~= y) and 1 or 0)

	-- R-73 seeker slaved to the radar line of sight
	if wt == 2 then
		setp("WS_IR_MISSILE_SEEKER_DESIRED_AZIMUTH", L.az)
		setp("WS_IR_MISSILE_SEEKER_DESIRED_ELEVATION", L.el)
	end
end

need_to_be_closed = false
