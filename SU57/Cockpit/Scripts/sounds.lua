-- Cockpit sound IDs used by clickabledata.lua; sounds_init.lua (loaded by DCS by name) maps them to sdefs in
-- Sounds/sdef/Aircrafts/SU57 (tools/sounds/make_sounds.py). Same scheme as the Community A-4E-C.
local count = 0
local function counter() count = count + 1; return count end
SND_TOGGLE  = counter()
SND_KNOB    = counter()
SND_PUSH    = counter()
SND_RELEASE = counter()
SND_LEVER   = counter()
