-- Weapons and countermeasures (avSimpleWeaponSystem).
-- Release logic: a store in a bay opens its doors (WPN_BAY_MAIN_CMD / WPN_BAY_SIDE_CMD -> FM animates
-- them, 0.9 s main / 0.6 s side, and adds their drag); the store is launched once FM_BAY_* reports
-- fully open, and the doors close 2 s later. Wing stores launch at once and add drag via WPN_STORES_CD.
-- Station numbers match SU57.lua: 1-3 left wing, 4 left side bay, 5-8 main bays, 9 right side bay, 10-12 right wing.
dofile(LockOn_Options.script_path .. "Systems/common.lua")

local dev = GetSelf()
local DT = 0.05
make_default_activity(DT)

local N_ST = 12
local BAY  = { [4] = "SIDE", [9] = "SIDE", [5] = "MAIN", [6] = "MAIN", [7] = "MAIN", [8] = "MAIN" }
local WING = { 1, 2, 3, 10, 11, 12 }
local MODE_AA, MODE_AG, MODE_GUN = 0, 1, 2

-- CLSID -> weapon mode (AA / AG) and per-store drag on a wing station
local KIND = {
	-- stock stand-ins currently on the pylons (SU57.lua, SU57_STOCK)
	["{B4C01D60-A8A3-4237-BD72-CA7655BC0FE9}"] = MODE_AA, ["{FBC29BFE-3D24-4C64-B81D-941239D12249}"] = MODE_AA,
	["{X-31P}"] = MODE_AG, ["{X-31A}"] = MODE_AG, ["{X-29L}"] = MODE_AG,
	-- custom Su-57 weapons (Weapons/SU57_Weapons.lua, not loaded yet)
	["{SU57_R77M}"] = MODE_AA, ["{SU57_R74M2}"] = MODE_AA, ["{SU57_R37M}"] = MODE_AA,
	["{SU57_KH58USHK}"] = MODE_AG, ["{SU57_KH59MK2}"] = MODE_AG, ["{SU57_KH69}"] = MODE_AG, ["{SU57_KAB500S}"] = MODE_AG,
}
local CD_STORE = 0.0012

local master_arm, mode, selected = false, MODE_AA, 0
local cm_mode = 0
local pending = nil            -- { station = n, bay = "MAIN"/"SIDE" } waiting for doors
local close_timer = { MAIN = 0, SIDE = 0 }
local cm_side = 0

for _, c in ipairs({ "MasterArm", "WeaponMode", "StationStep", "Jettison", "CMMode", "CMDispense",
                     "WeaponRelease", "ChaffOnce", "FlareOnce" }) do
	dev:listen_command(device_commands[c])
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

local function launch(n)
	try(dev, "launch_station", n - 1)
	if count(n) <= 0 then step_station() end
end

local function release()
	if not master_arm or mode == MODE_GUN then return end
	if selected == 0 or count(selected) == 0 then step_station() end
	if selected == 0 then return end
	local bay = BAY[selected]
	if bay then
		pending = { station = selected, bay = bay }
		setp("WPN_BAY_" .. bay .. "_CMD", 1)
	else
		launch(selected)
	end
end

local function dispense(chaff, flare)
	cm_side = 1 - cm_side
	if chaff then try(dev, "drop_chaff", 1, cm_side) end
	if flare then try(dev, "drop_flare", 1, cm_side) end
end

function post_initialize()
	setp("WPN_BAY_MAIN_CMD", 0); setp("WPN_BAY_SIDE_CMD", 0)
	step_station()
end

function SetCommand(command, value)
	local C = device_commands
	if command == C.MasterArm then master_arm = on(value); set_arg(135, master_arm and 1 or 0)
	elseif command == C.WeaponMode then
		mode = math.max(0, math.min(2, math.floor(value * 2 + 0.5))); set_arg(136, mode / 2); step_station()
	elseif command == C.StationStep then set_arg(137, on(value) and 1 or 0); if on(value) then step_station() end
	elseif command == C.WeaponRelease then if on(value) then release() end
	elseif command == C.Jettison then
		set_arg(138, on(value) and 1 or 0)
		if on(value) then for _, n in ipairs(WING) do try(dev, "emergency_jettison", n - 1) end end
	elseif command == C.CMMode then cm_mode = math.floor(value * 2 + 0.5); set_arg(139, cm_mode / 2)
	elseif command == C.CMDispense then set_arg(140, on(value) and 1 or 0); if on(value) and cm_mode > 0 then dispense(true, true) end
	elseif command == C.ChaffOnce then dispense(true, false)
	elseif command == C.FlareOnce then dispense(false, true)
	end
end

function update()
	-- bay sequencing
	if pending then
		if getp("FM_BAY_" .. pending.bay) >= 0.99 then
			launch(pending.station)
			close_timer[pending.bay] = 2.0
			pending = nil
		end
	end
	for _, bay in ipairs({ "MAIN", "SIDE" }) do
		if close_timer[bay] > 0 then
			close_timer[bay] = close_timer[bay] - DT
			if close_timer[bay] <= 0 and not (pending and pending.bay == bay) then setp("WPN_BAY_" .. bay .. "_CMD", 0) end
		end
	end
	-- external store drag
	local cd = 0
	for _, n in ipairs(WING) do if count(n) > 0 then cd = cd + CD_STORE end end
	setp("WPN_STORES_CD", cd)
	-- data for MFI stores page / HUD
	for n = 1, N_ST do setp("WPN_ST" .. n .. "_COUNT", count(n)) end
	setp("WPN_SELECTED", selected)
	setp("WPN_MODE", mode)
	setp("LAMP_MASTER_ARM", master_arm and 1 or 0)
end

need_to_be_closed = false
