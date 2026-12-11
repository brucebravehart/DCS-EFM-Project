-- Cockpit device commands (clickables and key bindings that go to Lua devices).
-- Flight controls, throttle, gear, flaps, airbrake, canopy and brakes go straight to the EFM as
-- DCS iCommands (see SU57_EFM/src/Inputs.h) and are not listed here.
local count = 3000
local function counter() count = count + 1; return count end

device_commands = {
	-- electric
	Battery = counter(), GenL = counter(), GenR = counter(),
	-- engines / APU
	APU = counter(), EngStartL = counter(), EngStartR = counter(),
	FuelPumpL = counter(), FuelPumpR = counter(), EngMasterL = counter(), EngMasterR = counter(),
	-- FCS
	FCSMode = counter(), FCSModeCycle = counter(), FCSReset = counter(), TVCEnable = counter(),
	OverridePaddle = counter(),
	-- gear / canopy
	GearLever = counter(), ParkingBrake = counter(), CanopySw = counter(), EmergGear = counter(),
	-- lights
	NavLights = counter(), AntiColl = counter(), LandTaxi = counter(), Formation = counter(), PanelLights = counter(),
	-- weapons
	MasterArm = counter(), WeaponMode = counter(), StationStep = counter(), Jettison = counter(),
	CMMode = counter(), CMDispense = counter(), WeaponRelease = counter(), ChaffOnce = counter(), FlareOnce = counter(),
	-- displays
	MFILPage = counter(), MFIRPage = counter(), HUDBright = counter(), HUDMode = counter(),
	ShowControls = counter(),   -- controls indicator on / off (ControlsIndicator/)
	-- warnings
	MasterCaution = counter(), WarnTest = counter(),
	-- radio presets (Systems/radio_ctrl.lua); appended so earlier IDs stay the same
	RadioChanUp = counter(), RadioChanDown = counter(), RadioChanKnob = counter(),
	NavNext = counter(), NavPrev = counter(), NavKnob = counter(),
}
