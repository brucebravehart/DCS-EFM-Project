-- Su-57 joystick profile: DCS common joystick bindings + Su-57 commands and axes (no default buttons).
SU57_INPUT_FOLDER = folder
KEYS = false
dofile(folder .. "../common_bindings.lua")
return su57_profile("Config/Input/Aircrafts/common_joystick_binding.lua")
