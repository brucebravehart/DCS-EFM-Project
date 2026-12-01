-- Su-57 mouse profile: Su-57 commands and axes without default buttons (DCS has no common mouse profile).
-- Everything is passed explicitly: the dofile'd file cannot see this file's globals (see common_bindings.lua).
local build = dofile(folder .. "../common_bindings.lua")
return build({ folder = folder, keys = false, common = nil, external_profile = external_profile, tr = _ })
