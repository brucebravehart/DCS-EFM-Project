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
	-- flight aids (Systems/flight_aids.lua): autopilot, drag chute, bingo; ECM on the weapon system
	APAtt = counter(), APAlt = counter(), APLevel = counter(), APOff = counter(),
	DragChute = counter(), BingoUp = counter(), BingoDown = counter(), ECM = counter(),
	EjectHold = counter(), HMDToggle = counter(), MapRange = counter(),
	RadarPower = counter(), RadarMode = counter(), RadarArrays = counter(), RadarLband = counter(),
	RadarIFF = counter(), RadarLock = counter(), RadarNext = counter(), RadarRangeUp = counter(),
	RadarRangeDown = counter(), RadarCurUp = counter(), RadarCurDown = counter(), RadarCurLeft = counter(),
	RadarCurRight = counter(),
	JettisonSel = counter(), Stopwatch = counter(),
	-- 0.7.0: fire handles, crossfeed, fuel dump, refuelling probe, flood light, EW panel, direct MFI page keys
	FireHandleL = counter(), FireHandleR = counter(), Crossfeed = counter(), FuelDump = counter(), Probe = counter(),
	FloodLight = counter(), RWRPower = counter(), RWRVolume = counter(), CMProgram = counter(),
	MFILSelect = counter(), MFIRSelect = counter(), TacanNext = counter(), TacanPrev = counter(), GlonassToggle = counter(),
	BingoKnob = counter(), ProbeToggle = counter(), CrossfeedToggle = counter(), FuelDumpToggle = counter(),
	-- 0.10.0: data link and IRST (Systems/sensors.lua)
	DatalinkMode = counter(), IRSTToggle = counter(),
	-- 0.12.0: one-key versions of the switches (switch_keys in Systems/common.lua) and axes read by devices
	BatteryToggle = counter(), GensToggle = counter(), APUToggle = counter(), PumpsToggle = counter(), MastersToggle = counter(),
	ParkingToggle = counter(), TVCToggle = counter(), NavLightsToggle = counter(), AntiCollToggle = counter(), LandTaxiCycle = counter(),
	PanelLightsCycle = counter(), FloodLightCycle = counter(), FormationCycle = counter(), MasterArmToggle = counter(),
	CMModeCycle = counter(), RWRPowerToggle = counter(), RWRVolumeCycle = counter(), HUDBrightCycle = counter(),
	RadarCurXAxis = counter(), RadarCurYAxis = counter(), HUDBrightAxis = counter(), PanelLightsAxis = counter(),
	-- 0.13.0: route and approach autopilot, auto-throttle (Systems/flight_aids.lua)
	APRoute = counter(), APApproach = counter(), ATToggle = counter(), ATUp = counter(), ATDown = counter(),
	-- marked target for the automatic bomb release, automatic jammer (Systems/weapon_system.lua)
	MarkSight = counter(), MarkPoint = counter(), MarkClear = counter(), ECMAuto = counter(),
	-- 0.18.0: brightness of the displays (Systems/mfi_common.lua)
	MFIBright = counter(), MFIBrightUp = counter(), MFIBrightDown = counter(), MFIBrightCycle = counter(), MFIBrightAxis = counter(),
	-- 0.19.0: weapon bays opened by hand (Systems/weapon_system.lua)
	BayDoors = counter(), BayToggle = counter(), BayMainToggle = counter(), BaySideToggle = counter(),
}

-- Axes without a stock DCS command. They carry no cockpit device, so DCS passes them straight to the flight model
-- (SU57_EFM/src/Inputs.h, the Axis* ids): keep both lists the same.
axis_commands = {
	BrakeBoth = 3201, BrakeLeft = 3202, BrakeRight = 3203, BrakeDiff = 3204,
	RudderLeft = 3205, RudderRight = 3206, ThrottleSlew = 3207,
}
