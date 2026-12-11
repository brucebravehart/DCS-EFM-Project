-- Developer switches. All off for normal flying; the test checklist (docs/TEST_CHECKLIST.md) says when to turn
-- them on. After changing this file, restart DCS (cockpit scripts are read at mission start).

-- Roadmap AV-11: create one probe device per class below and log its methods to dcs.log ("SU57_DUMP" lines).
-- Creating an unknown or unhappy class can crash DCS at mission start: if it does, delete that class from the
-- list and try again. Empty list = no probe devices.
SU57_DEV_DUMP = false
SU57_DEV_DUMP_CLASSES = {
	"avSimpleRadar", "avMLWS", "avR73seeker", "avIRSensor", "avPadlock", "avMissionTargetManager",
	"avA_RV_Altimeter", "avTransponder", "avAutostartDevice", "avDispenseProgram",
}

-- Roadmap ME-2: devices log the mission-editor options they read at spawn ("SU57_DEV" lines in dcs.log).
SU57_DEV_LOG = false
