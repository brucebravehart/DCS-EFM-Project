-- Su-57 keyboard profile: DCS common keyboard bindings + Su-57 commands with default keys.
SU57_INPUT_FOLDER = folder
KEYS = true
dofile(folder .. "../common_bindings.lua")
return su57_profile("Config/Input/Aircrafts/common_keyboard_binding.lua")
