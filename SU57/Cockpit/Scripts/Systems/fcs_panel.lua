-- FCS panel. Writes FCS_MODE for the FM: 0 = NORM, 1 = OVERRIDE, 2 = DIRECT.
--   NORM     g +9/-3, AoA 26 deg clean / 20 deg gear down
--   OVERRIDE AoA limit 70 deg, post-stall with TVC (switch, or hold the stick paddle)
--   DIRECT   rate damping only; selected automatically when AC power is lost
dofile(LockOn_Options.script_path .. "Systems/common.lua")

local dev = GetSelf()
local DT = 0.05
make_default_activity(DT)

local NORM, OVR, DIRECT = 0, 1, 2
local switch_mode = NORM     -- position of the 3-way switch
local paddle = false
local tvc = true

for _, c in ipairs({ "FCSMode", "FCSModeCycle", "FCSReset", "TVCEnable", "OverridePaddle" }) do
	dev:listen_command(device_commands[c])
end

function post_initialize()
	if aircraft_property("TVC_OFF") then tvc = false end           -- mission-editor option (roadmap ME-5)
	set_arg(115, 0); set_arg(117, tvc and 1 or 0)
	setp("FCS_MODE", NORM)
	dev_log("ME TVC_OFF=" .. tostring(aircraft_property("TVC_OFF")) .. " tvc=" .. tostring(tvc))
end

function SetCommand(command, value)
	local C = device_commands
	if command == C.FCSMode then
		-- clickable and key bindings both send 0 / 0.5 / 1 = NORM / OVERRIDE / DIRECT
		switch_mode = math.max(0, math.min(2, math.floor(value * 2 + 0.5)))
		set_arg(115, switch_mode / 2)
	elseif command == C.FCSModeCycle then
		switch_mode = (switch_mode + 1) % 3
		set_arg(115, switch_mode / 2)
	elseif command == C.OverridePaddle then
		paddle = on(value)
	elseif command == C.FCSReset then
		set_arg(116, on(value) and 1 or 0)
		if on(value) then switch_mode = NORM; set_arg(115, 0) end
	elseif command == C.TVCEnable then
		tvc = on(value); set_arg(117, tvc and 1 or 0)
	end
end

function update()
	local mode = switch_mode
	if paddle and mode == NORM then mode = OVR end
	if not ac_power() and getp("FM_WOW") < 0.5 and getp("FM_IAS") > 100 then mode = DIRECT end
	setp("FCS_MODE", mode)
	setp("FCS_TVC_ENABLE", tvc and 1 or 0)   -- for displays
	setp("FCS_TVC_OFF", tvc and 0 or 1)      -- read by SU57_EFM.dll (inverted: unset = TVC on)
	setp("LAMP_FCS_NORM", mode == NORM and 1 or 0)
	setp("LAMP_FCS_OVR",  mode == OVR and 1 or 0)
	setp("LAMP_FCS_DIR",  mode == DIRECT and 1 or 0)
end

switch_keys(dev, { [device_commands.TVCToggle] = { { device_commands.TVCEnable, 117, 1 } } })

need_to_be_closed = false
