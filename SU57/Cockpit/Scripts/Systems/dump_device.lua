-- Probe device (roadmap AV-11, after the A-4E-C's dump_device.lua): logs the methods DCS exposes on this device's
-- class to dcs.log, one "SU57_DUMP <class> <name> <type>" line each. Only created when dev_flags.lua says so.
dofile(LockOn_Options.script_path .. "devices.lua")
local dev = GetSelf()

local function out(s)
	if log and log.alert then log.alert(s) else print(s) end
end

-- Which probe am I? Devices of one class share a metatable, so match ours against each probe's.
local function class_name()
	local mine = getmetatable(dev)
	for id, cls in pairs(SU57_DUMP_NAMES or {}) do
		local ok, other = pcall(GetDevice, id)
		if ok and other ~= nil and rawequal(getmetatable(other), mine) then return cls end
	end
	return "unknown_class"
end

local dumped = false
local function dump()
	if dumped then return end
	dumped = true
	local cls = class_name()
	local ok, err = pcall(function()
		local seen, n = {}, 0
		local function list(t, via)
			if type(t) ~= "table" then return end
			for k, v in pairs(t) do
				if not seen[k] then seen[k] = true; n = n + 1; out(string.format("SU57_DUMP %s %s %s%s", cls, tostring(k), type(v), via)) end
			end
		end
		local m = getmetatable(dev)
		if type(m) == "table" then
			list(m, "")
			list(rawget(m, "__index"), " (__index)")
		end
		out(string.format("SU57_DUMP %s done: %d entries", cls, n))
	end)
	if not ok then out("SU57_DUMP " .. cls .. " error: " .. tostring(err)) end
end

function post_initialize() dump() end
function update() dump() end
function SetCommand(command, value) end
if make_default_activity then pcall(make_default_activity, 1.0) end
need_to_be_closed = false
