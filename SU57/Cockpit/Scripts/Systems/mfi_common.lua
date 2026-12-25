-- Shared logic for the two 15" MFIs. SIDE ("L" or "R") is set by mfi_left.lua / mfi_right.lua.
-- Pages: 0 = engines/fuel, 1 = flight/FCS, 2 = stores, 3 = EW (RWR threats, countermeasures), 4 = NAV,
-- 5 = cautions (Systems/warning_system.lua), 6 = tactical situation (Systems/map.lua), 7 = radar (Systems/radar.lua).
-- Page shown is written to MFI_<SIDE>_PAGE.
dofile(LockOn_Options.script_path .. "Systems/common.lua")

local dev = GetSelf()
local DT = 0.1
make_default_activity(DT)

local cmd = (SIDE == "L") and device_commands.MFILPage or device_commands.MFIRPage
local arg = (SIDE == "L") and 145 or 146
local page = (SIDE == "L") and 6 or 1             -- tactical plot left, flight instruments right (night photo)
dev:listen_command(cmd)
-- Direct page keys on the bezel (roadmap AV-9): value (page + 1) / 10; clickables 170-177 left, 178-185 right, in the
-- order of the page labels (MFI_pages.lua KEYS: one row along the bottom)
local sel = (SIDE == "L") and device_commands.MFILSelect or device_commands.MFIRSelect
local KEY_ARG, KEY_PAGE = (SIDE == "L") and 170 or 178, { 7, 6, 0, 1, 2, 3, 4, 5 }
dev:listen_command(sel)

function SetCommand(command, value)
	if command == cmd then
		set_arg(arg, on(value) and 1 or 0)
		if on(value) then page = (page + 1) % 8 end
	elseif command == sel then
		local pg = math.floor(value * 10 + 0.5) - 1
		for i, k in ipairs(KEY_PAGE) do
			set_arg(KEY_ARG + i - 1, k == pg and 1 or 0)
			if k == pg then page = pg end
		end
	end
end

-- cockpit language for every display (lang_ru.lua): Options > Special > Su-57, 1 Russian (default), 2 English
local lang_en = (tonumber(plugin_option("cockpitLang", 1)) or 1) == 2 and 1 or 0

function update()
	setp("MFI_" .. SIDE .. "_PAGE", ac_power() and page or -1)   -- -1 = blank (no power)
	setp("COCKPIT_LANG_EN", lang_en)
end

need_to_be_closed = false
