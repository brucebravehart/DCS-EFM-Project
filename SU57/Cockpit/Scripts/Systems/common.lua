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
local _args = {}                         -- last position of every switch this device moved
function set_arg(arg, v)                 -- move a cockpit switch/lamp argument
	_args[arg] = v
	_panel = _panel or GetDevice(0)
	if _panel then _panel:set_argument_value(arg, v) end
end

function on(v) return v ~= nil and v > 0.5 end

-- One-key versions of cockpit switches. map[key command] = { { switch command, its argument, position before it was ever
-- moved }, ... } plus an optional steps = { positions }. A press moves the switch to the other (next) position through the
-- device's own SetCommand; several switches in one entry follow the first. Call it after SetCommand is defined.
function switch_keys(dev, map)
	local inner = SetCommand
	for c in pairs(map) do dev:listen_command(c) end
	function SetCommand(command, value)
		local e = map[command]
		if not e then return inner(command, value) end
		if not on(value) then return end
		local now, new = _args[e[1][2]] or e[1][3] or 0, nil
		if e.steps then
			for _, s in ipairs(e.steps) do if s > now + 0.01 then new = s; break end end
			new = new or e.steps[1]
		else new = now > 0.5 and 0 or 1 end
		for _, s in ipairs(e) do inner(s[1], new) end
	end
end

-- Calls a method on a C++ device if it exists; never lets an API mismatch stop the script.
function try(obj, method, ...)
	if obj and obj[method] then
		local ok, r = pcall(obj[method], obj, ...)
		if ok then return r end
	end
	return nil
end

-- Mission clock between 19:00 and 06:00 when the cockpit loads: HUD and displays then start dimmed.
function night_start()
	if get_absolute_model_time == nil then return false end
	local ok, t = pcall(get_absolute_model_time)
	local h = ok and tonumber(t) and (t / 3600) % 24
	return h ~= nil and h ~= false and (h >= 19 or h < 6)
end

function ac_power() return getp("ELEC_AC") > 0.5 end
function dc_power() return getp("ELEC_DC") > 0.5 end

-- Mission-editor option (SU57.lua AddPropAircraft) or nil when unset / outside a mission.
-- Developer log line (dev_flags.lua SU57_DEV_LOG): "SU57_DEV <text>" in dcs.log, read by dcs_autotest/analyze.py
function dev_log(text)
	if SU57_DEV_LOG == nil then pcall(dofile, LockOn_Options.script_path .. "dev_flags.lua") end
	if not SU57_DEV_LOG then return end
	local s = "SU57_DEV " .. tostring(text)
	if log and log.alert then log.alert(s) else print(s) end
end

function aircraft_property(id)
	if get_aircraft_property == nil then return nil end
	local ok, v = pcall(get_aircraft_property, id)
	if ok then return v end
	return nil
end

-- Mission-editor checkbox as a boolean. DCS hands an unticked box over as the number 0, and 0 counts as true in Lua:
-- "if aircraft_property(id)" switched thrust vectoring off in every flight until 0.16.0.
function aircraft_flag(id)
	local v = aircraft_property(id)
	return v == true or v == "true" or (tonumber(v) or 0) > 0.5
end

-- Switch from SU57/features.lua. If the file cannot be read the optional parts stay off.
function feature(name)
	if SU57_FEATURES == nil then pcall(dofile, LockOn_Options.script_path .. "../../features.lua") end
	if SU57_FEATURES == nil then SU57_FEATURES = {}; dev_log("features.lua not read") end
	return SU57_FEATURES[name] == true
end

-- Player option from the Su-57 page of Options > Special (SU57/Options, roadmap PK-6), or default when unset.
function plugin_option(name, default)
	if get_plugin_option_value == nil then return default end
	local ok, v = pcall(get_plugin_option_value, "Su-57", name, "local")
	if ok and v ~= nil then return v end
	return default
end

-- The same for a checkbox. As with mission-editor boxes, an unticked one may arrive as the number 0, which Lua counts as true.
function plugin_flag(name, default)
	local v = plugin_option(name, default)
	return v == true or v == "true" or (tonumber(v) or 0) > 0.5
end

dofile(LockOn_Options.script_path .. "translate.lua")         -- tr()

-- Cockpit hint: one line that says why a control did nothing (Options > Special > Su-57, Cockpit hints). The same line
-- comes back after HINT_PAUSE seconds at the earliest, so holding or hammering a key does not fill the screen.
local HINT_PAUSE, hint_at, hints_on = 6, {}, nil
function hint(text)
	if hints_on == nil then hints_on = plugin_flag("pilotHints", true) end
	if not hints_on then return end
	local now = get_absolute_model_time and get_absolute_model_time() or 0
	local last = hint_at[text]
	if last and now >= last and now - last < HINT_PAUSE then return end
	hint_at[text] = now
	user_message(text, 6)
end

-- On-screen message (top right, as DCS's own failure messages), if the API is there.
function user_message(text, seconds)
	if print_message_to_user then pcall(print_message_to_user, text, seconds or 8) end
end
