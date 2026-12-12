-- Su-57 keyboard profile: DCS common keyboard bindings + Su-57 commands with default keys.
-- Everything is passed explicitly: the dofile'd file cannot see this file's globals (see common_bindings.lua).
local build = dofile(folder .. "../common_bindings.lua")
return build({ folder = folder, keys = true, common = "Config/Input/Aircrafts/common_keyboard_binding.lua",
               external_profile = external_profile, tr = _, mirrors = iCommandToggleMirrors })
