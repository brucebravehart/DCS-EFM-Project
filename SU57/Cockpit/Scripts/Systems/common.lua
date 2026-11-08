-- Shared helpers for the Su-57 Lua devices.
dofile(LockOn_Options.script_path .. "command_defs.lua")
dofile(LockOn_Options.script_path .. "devices.lua")

local _params = {}
function P(name)                         -- cached cockpit parameter handle
	local h = _params[name]
	if not h then h = get_param_handle(name); _params[name] = h end
	return h
end
function getp(name) return P(name):get() end
function setp(name, v) P(name):set(v) end

local _panel
function set_arg(arg, v)                 -- move a cockpit switch/lamp argument
	_panel = _panel or GetDevice(0)
	if _panel then _panel:set_argument_value(arg, v) end
end

function on(v) return v ~= nil and v > 0.5 end

-- Calls a method on a C++ device if it exists; never lets an API mismatch stop the script.
function try(obj, method, ...)
	if obj and obj[method] then
		local ok, r = pcall(obj[method], obj, ...)
		if ok then return r end
	end
	return nil
end

function ac_power() return getp("ELEC_AC") > 0.5 end
function dc_power() return getp("ELEC_DC") > 0.5 end
