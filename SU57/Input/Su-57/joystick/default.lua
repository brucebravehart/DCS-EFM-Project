-- Su-57 joystick profile: DCS common joystick bindings + Su-57 commands and axes. Roll, pitch, rudder and thrust are
-- bound by default on the axes DCS knows for each stick / throttle; buttons come from ../stick_layouts.lua.
-- Everything is passed explicitly: the dofile'd file cannot see this file's globals (see common_bindings.lua).
local build = dofile(folder .. "../common_bindings.lua")
return build({ folder = folder, keys = false, common = "Config/Input/Aircrafts/common_joystick_binding.lua",
               external_profile = external_profile, tr = _, mirrors = iCommandToggleMirrors,
               assign = defaultDeviceAssignmentFor, thrust = MultiEngineDefaultDeviceAssignmentForThrust,
               device = deviceName })
