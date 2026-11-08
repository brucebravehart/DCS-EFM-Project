-- Warnings and annunciators: master caution, engine fire, low fuel, generator failure.
dofile(LockOn_Options.script_path .. "Systems/common.lua")

local dev = GetSelf()
local DT = 0.1
make_default_activity(DT)

local acknowledged = {}
local test = false

dev:listen_command(device_commands.MasterCaution)
dev:listen_command(device_commands.WarnTest)

local conditions = {
	LOW_FUEL = function() return getp("FM_FUEL") < 1500 end,
	GEN_L    = function() return getp("FM_RPM_L") > 60 and getp("ELEC_GEN_L") < 0.5 end,
	GEN_R    = function() return getp("FM_RPM_R") > 60 and getp("ELEC_GEN_R") < 0.5 end,
	FIRE_L   = function() return getp("FM_EGT_L") > 1050 end,
	FIRE_R   = function() return getp("FM_EGT_R") > 1050 end,
	HYD      = function() return getp("FM_HYD") < 0.5 and getp("FM_WOW") < 0.5 end,
}

function SetCommand(command, value)
	if command == device_commands.MasterCaution then
		set_arg(160, on(value) and 1 or 0)
		if on(value) then for k, f in pairs(conditions) do if f() then acknowledged[k] = true end end end
	elseif command == device_commands.WarnTest then
		set_arg(161, on(value) and 1 or 0)
		test = on(value)
	end
end

function update()
	if not dc_power() then
		for _, l in ipairs({ "MASTER_CAUTION", "LOW_FUEL", "GEN_L", "GEN_R", "FIRE_L", "FIRE_R" }) do setp("LAMP_" .. l, 0) end
		return
	end
	local caution = false
	for k, f in pairs(conditions) do
		local active = f()
		if not active then acknowledged[k] = nil end
		if active and not acknowledged[k] then caution = true end
		if k ~= "HYD" then setp("LAMP_" .. k, (active or test) and 1 or 0) end
	end
	setp("LAMP_MASTER_CAUTION", (caution or test) and 1 or 0)
	setp("WARN_HYD", conditions.HYD() and 1 or 0)
end

need_to_be_closed = false
