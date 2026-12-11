-- Shared logic for the two 15" MFIs. SIDE ("L" or "R") is set by mfi_left.lua / mfi_right.lua.
-- Pages: 0 = engines/fuel, 1 = flight/FCS, 2 = stores, 3 = EW (RWR threats, countermeasures), 4 = NAV.
-- Page shown is written to MFI_<SIDE>_PAGE.
dofile(LockOn_Options.script_path .. "Systems/common.lua")

local dev = GetSelf()
local DT = 0.1
make_default_activity(DT)

local cmd = (SIDE == "L") and device_commands.MFILPage or device_commands.MFIRPage
local arg = (SIDE == "L") and 145 or 146
local page = (SIDE == "L") and 0 or 1
dev:listen_command(cmd)

function SetCommand(command, value)
	if command == cmd then
		set_arg(arg, on(value) and 1 or 0)
		if on(value) then page = (page + 1) % 5 end
	end
end

function update()
	setp("MFI_" .. SIDE .. "_PAGE", ac_power() and page or -1)   -- -1 = blank (no power)
end

need_to_be_closed = false
