-- Intercom: connects the pilot's radio menu / VoIP to the V/UHF radio (Radio/uhf_radio.lua).
dofile(LockOn_Options.script_path .. "devices.lua")
local dev = GetSelf()

GUI = {}

function post_initialize()
	dev:set_communicator(devices.UHF_RADIO)
	dev:make_setup_for_communicator()
end

function SetCommand(command, value) end

need_to_be_closed = false
