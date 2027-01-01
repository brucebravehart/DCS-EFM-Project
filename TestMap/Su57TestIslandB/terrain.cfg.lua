-- Our own, unencrypted map config (load test).
-- Writes every setting DCS asks for and does not find here to dcs.log
-- and, where file access exists, to Saved Games\DCS\Logs\su57_map_keys_b.txt.
local out
if type(io) == "table" and io.open and type(lfs) == "table" and lfs.writedir then
	local ok, f = pcall(io.open, lfs.writedir() .. "Logs/su57_map_keys_b.txt", "w")
	if ok then out = f end
end
local tolog = type(log) == "table" and log.write and log.INFO and log
local toprint = print
local function say(s)
	s = "SU57MAP B: " .. s
	if out then out:write(s, "\n"); out:flush() end
	if tolog then pcall(tolog.write, "SU57MAP", tolog.INFO, s)
	elseif toprint then pcall(toprint, s) end
end

say("plain terrain.cfg.lua is running")

-- Known from the Mission Editor's own code. Bounds and camera in km {north, up, east}.
id = "Su57TestIslandB"
SW_bound = { -100, 0, -100 }
NE_bound = { 100, 0, 100 }
defaultcamera = { 0, 0, 0 }
defaultBullseye = {	-- metres
	blue = { x = -20000, y = 0 },
	red = { x = 20000, y = 0 },
	neutrals = { x = 0, y = 0 },
}
defaultDateTime = { year = 2016, month = 6, day = 21, hour = 8, minute = 0 }
SummerTimeDelta = 3
WinterTimeDelta = 3

-- Asked for by DCS while it loads the modules (first test, 2026-12-27).
-- WGS84 transverse Mercator; the map origin (0, 0) is 43 N 33 E, open water in the Black Sea.
-- The meaning of dcs_origin_* is a guess.
a = 6378137.0
b = 6356752.314245
k0 = 0.9996
long0 = 33
feasting = 0
fnorthing = -4760814.7961
dcs_origin_x = 0
dcs_origin_y = 0
LatitudeCenter = 43
LongitudeCenter = 33
utmzone = 36
standDescriptionVersion = 1
seaEnabled = true
Airdromes = {}

if type(setmetatable) == "function" and type(_G) == "table" then
	local seen = {}
	setmetatable(_G, { __index = function(_, key)
		if not seen[key] then
			seen[key] = true
			say("asked for missing setting: " .. tostring(key))
		end
		return nil
	end })
	say("watching for missing settings")
else
	say("cannot watch for missing settings here")
end
