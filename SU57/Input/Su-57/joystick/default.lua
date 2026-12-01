-- Su-57 joystick profile: DCS common joystick bindings + Su-57 commands and axes (no default buttons).
-- Everything is passed explicitly: the dofile'd file cannot see this file's globals (see common_bindings.lua).
local build = dofile(folder .. "../common_bindings.lua")
return build({ folder = folder, keys = false, common = "Config/Input/Aircrafts/common_joystick_binding.lua",
               external_profile = external_profile, tr = _ })
