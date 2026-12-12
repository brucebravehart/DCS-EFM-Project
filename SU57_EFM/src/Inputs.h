#pragma once
// DCS input command IDs (Scripts/Input/command_defs.lua). Values marked (verify) should be
// checked against the command_defs.lua of the installed DCS version.
enum Cmd {
    JoystickPitch = 2001, JoystickRoll = 2002, PedalYaw = 2003,
    ThrottleAxis = 2004, ThrottleAxisLeft = 2005, ThrottleAxisRight = 2006,
    WheelBrakeLeftAxis = 2112, WheelBrakeRightAxis = 2113,          // (verify)
    PitchUp = 195, PitchUpStop = 196, PitchDown = 193, PitchDownStop = 194,
    RollLeft = 197, RollLeftStop = 198, RollRight = 199, RollRightStop = 200,
    RudderLeft = 201, RudderLeftStop = 202, RudderRight = 203, RudderRightStop = 204,
    TrimUp = 95, TrimDown = 96, TrimLeft = 93, TrimRight = 94, TrimRudderLeft = 98, TrimRudderRight = 99, TrimReset = 97,
    EnginesOn = 309, EnginesOff = 310, LeftEngineOn = 311, RightEngineOn = 312, LeftEngineOff = 313, RightEngineOff = 314,
    ThrottleUp = 1032, ThrottleDown = 1033, ThrottleLeftUp = 161, ThrottleLeftDown = 162, ThrottleRightUp = 163, ThrottleRightDown = 164,
    GearToggle = 68, GearUp = 430, GearDown = 431, WheelBrakeOn = 74, WheelBrakeOff = 75,
    AirBrake = 73, AirBrakeOn = 147, AirBrakeOff = 148,
    FlapsToggle = 72, FlapsUp = 145, FlapsDown = 146,
    Canopy = 71,
    // Own axes (SU57/Cockpit/Scripts/command_defs.lua axis_commands). An axis binding without a cockpit device goes
    // straight to ed_fm_set_command, as the Community A-4E-C does with its wheel-brake axes.
    AxisBrakeBoth = 3201, AxisBrakeLeft = 3202, AxisBrakeRight = 3203, AxisBrakeDiff = 3204,
    AxisRudderLeft = 3205, AxisRudderRight = 3206, AxisThrottleSlew = 3207,
};
