-- Helmet-mounted display logic (roadmap AV-15). Publishes HMD_VIS (1 = draw the helmet symbology) and
-- HMD_BRIGHT. The symbology hides while the head looks ahead (within HALF_AZ / HALF_EL of the nose), so it neither doubles
-- the HUD nor lies over the front panel. Head angles come from DCS's absolute view commands 2142 (azimuth) and 2143
-- (elevation), the same inputs the Su-35S community mod's HMD listens to; they arrive with head tracking or VR.
-- Without them (mouse / keyboard view) we cannot tell where the pilot looks: the HMD then shows only after the key is
-- pressed. Toggle: HMDToggle (LAlt+H), default from
-- Options > Special > Su-57 (hmdOn).
dofile(LockOn_Options.script_path .. "Systems/common.lua")

local dev = GetSelf()
local DT = 0.05
make_default_activity(DT)

local VIEW_AZ, VIEW_EL = 2142, 2143
local HALF_AZ, HALF_EL = 25, 35              -- deg: HUD and front panel seen from the seat
local on_ = plugin_flag("hmdOn", true)
local az, el, tracked, keyed = 0, 0, false, false

dev:listen_command(VIEW_AZ)
dev:listen_command(VIEW_EL)
dev:listen_command(device_commands.HMDToggle)

function SetCommand(command, value)
	if command == VIEW_AZ then az = value; tracked = true
	elseif command == VIEW_EL then el = value; tracked = true
	elseif command == device_commands.HMDToggle and on(value) then
		if not tracked and not keyed then on_ = true else on_ = not on_ end       -- first press without head tracking = show
		keyed = true
	end
end

-- The view commands carry degrees on some setups and -1..1 on others: values within +-1 are scaled to degrees
-- (the Su-35S mod notes -162..162 / -90..110 deg ranges).
local function deg_of(v, full) if math.abs(v) <= 1.0 then return v * full end return v end

function update()
	local a, e = deg_of(az, 162), deg_of(el, 90)
	local ahead = tracked and math.abs(a) < HALF_AZ and math.abs(e) < HALF_EL
	local vis = on_ and ac_power() and not ahead and (tracked or keyed)
	setp("HMD_VIS", vis and 1 or 0)
	setp("HMD_ON", on_ and 1 or 0)
end

need_to_be_closed = false
