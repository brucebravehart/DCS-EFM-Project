# Su-57 mod: feature roadmap

A prioritised list of what is done, what still needs testing, and what can still be built. It is grounded in
the code as of commit `9a97897` plus the uncommitted working tree. `README.md` ("What is still open") stays the
short public checklist. This file holds the details: effort, priority, feasibility, dependencies, a "done
when" test, and the files each item touches.

*Revision 3 (final): revised against the critic's round-1 and round-2 reviews. The responses, including the
points I disagree with, are at the end.*

**`README.md` was synced with these statuses on 2026-12-11; keep both in step (see T-5).**

**Progress 2026-12-11 (second session):** next-10 items 1-10 are built: gates T-3 / T-4 / T-6 pass offline (plus `tools/check/nav_test.py`); the rest is built-untested and listed in `docs/TEST_CHECKLIST.md` rounds 1a / 1b / 2. Offline finding: with TVC off the fmsim post-stall pull still reaches 73.9 deg AoA, so the 73 deg figure does not depend on TVC in the model.
"User-confirmed" items cite *user, chat 2026-12-11*. That day the user reported:
- engine sounds and switch clicks are heard
- liveries change in the ME and in game
- panel lighting works at night
- the kneeboard opens
- the afterburner effect is visible
- the radio knob changes the up-front display

## How to read this

| Column | Values |
|---|---|
| **Status** | `done` (confirmed in DCS, or verified offline where noted) · `built-untested` (in the repo, not yet seen in DCS) · `todo` · `blocked` (no known way to build it today) |
| **Eff.** | `S` (under a day, a few files) · `M` (a few days, new device or generator work) · `L` (a week or more, or many unknowns) |
| **Pri.** | `P1` (next, high value or unblocks others) · `P2` (worthwhile) · `P3` (nice to have) |
| **Feas.** | **High**: proven pattern (stock or A-4E-C) and our own data. **Med**: depends on an unverified DCS convention. **Low**: depends on an undocumented DCS API |
| **Dep.** | IDs that must be done first |
| **Done when** | Acceptance check for P1 and P2 items. `[off]` = can be verified offline (fmsim, Lua check, generator diff). `[DCS]` = needs a user test in DCS, with the one-line check to run |

Items marked **(wishlist)** are recorded so they are not forgotten. They are not planned.

### Hard limits

1. **No documented target API.** Cockpit Lua has no documented way to see other aircraft or missiles; the
   A-4E-C radar reads only terrain height. Candidate classes do exist, though. The A-4E-C's
   `Cockpit/Scripts/dump_device.lua` lists these as present in DCS:
   - `avSimpleRadar` (:347)
   - `avMLWS` (:260)
   - `avR73seeker` (:289)
   - `avIRSensor` (:210)
   - `avPadlock` (:282)
   - `avMissionTargetManager` (:272)
   - `avA_RV_Altimeter` (:93; `avRadarAltimeterBase` fails, :295)
   - `avTransponder` (:389) and `avIFF_APX_72` (:200)
   - `avAutostartDevice` (:109)
   - `avDispenseProgram` (:180) and `avUV_26` (:405)

   Since 0.10.0 the flight-model DLL uses `avMLWS`, `avIRSensor` and DCS's data-link network directly
   (`SU57_EFM/src/Native.cpp`). These interfaces are not documented by ED and can change with every DCS update.
2. **Early custom missile declarations broke DCS startup** because they were incomplete. 0.10.0 declares the full field
   set and checks it offline (`tools/check/weapons_test.py`); DCS has not confirmed it yet. **Use only pylon-store CLSIDs**: launcher-internal IDs such as `{X-31P}` made
   `db_units.lua:34` assert.
3. **No real Su-57 flight data is public**, so the flight model is estimated.
4. **The developer cannot launch DCS; the user tests.** Test rounds are batched (see "Test rounds").
5. **Artist-quality exterior and damage geometry** are beyond procedural generation.

### Code facts the items build on

**Mod structure**
- 15 cockpit devices (`devices.lua`). New devices are appended as ID 16 and up, so existing IDs stay stable.
- **35 clickables** on args 100-161 (`clickabledata.lua:35-79`; the header comment at `:1` says 34 and is
  stale). `command_defs.lua` appends new commands at the end.
- `Systems/mfi_common.lua:18` cycles pages with `% 4`; any new MFI page must change this.
- `UnitPayloads/Su-57.lua` has **4 payloads**, all task 11 (CAP). `SU57.lua:234` nevertheless advertises
  SEAD, CAS, GroundAttack, PinpointStrike and AntishipStrike.
- `SU57.lua` has `lights_data`, but **no `net_animation` table**. The A-4E-C declares one (`A-4E-C.lua:519`,
  with the comment "32 limit").

**Flight model interface**
- The EFM reads only these Lua parameters: `FCS_MODE`, `APU_SWITCH`, `ENG_START_L/R`, `WPN_BAY_*_CMD` and
  `WPN_STORES_CD` (`EFM.cpp:49-50`). `FCS_TVC_ENABLE`, `ENG_PUMP_L/R` and the engine master switches are
  ignored by the DLL.
- Autostart and autostop (RShift+Home / RShift+End → commands 309 / 310) run inside the FM. The cockpit switch
  positions do not follow them.
- **An unset parameter reads as 0.** `Param::get()` returns 0 both in DCS (`Params.h:22`) and offline
  (`Params.h:9`), and fmsim sets only `FCS_MODE`. **Rule:** any new Lua→DLL parameter must read 0 = normal
  operation. Use inverted sense (for example `ENG_FUEL_CUT_L/R`, `FCS_TVC_OFF`). This avoids two failures:
  every fmsim case flaming out (or losing TVC), and a race before the first Lua update on hot and air starts.
- `SU57_EFM/tools/fmsim/out/summary.txt` is **0 bytes** (4 Dec). `sim.cpp:226` writes it, so the last run did
  not finish or was not rerun. The reference values live in `docs/DESIGN_REPORT.md` §6 (lines 134-150).

**Patterns the A-4E-C proves**
- `avSimpleWeaponSystem` publishes `WS_IR_MISSILE_LOCK`, `WS_IR_MISSILE_TARGET_AZIMUTH/ELEVATION` and
  `WS_IR_MISSILE_SEEKER_DESIRED_AZIMUTH/ELEVATION` (`weapon_system.lua:554-558`). It also offers
  `WS_GUN_PIPER_ELEVATION/AZIMUTH` together with `set_target_range()` (`:561-562`). Our `WEAPON_SYSTEM` is
  the same class (`device_init.lua:17`).
- `CMS:set_ECM_status(true/false)` toggles ECM (`countermeasures.lua:461-464`).
- `ed_fm_on_planned_failure` with a `Failures` table: `ExternalFM/FM/Scooter.cpp:1110`, `A-4E-C.lua:852`.
- Refuelling: `ED_FM_CAN_ACCEPT_FUEL_FROM_TANKER` returns `1000.0` and arg 22 is driven from the FM
  (`Scooter.cpp:909-910`). Ours returns `1` (`EFM.cpp:360`) and sets `tanker_type` and
  `air_refuel_receptacle_pos` (`SU57.lua:120-122`).
- Navigation, kneeboard, comms and training:
  - `get_mission_route()`, `sensor_data.getSelfCoordinates()` and `Terrain.GetHeight` / `getRunwayList`
    (`Nav/nav.lua`)
  - a route kneeboard page (`KNEEBOARD/pages/11.lua`)
  - `avILS` (`Systems/ils.lua`)
  - a custom `comm.lua`, passed to `make_flyable`
  - training missions (`Missions/EN/Training/lessons.lua`)
- Accessibility axes: single-axis differential brake, dual-axis rudder, throttle slew
  (`Input/joystick/default.lua:700-709`).

---

## 1. Flight model (`SU57_EFM/src`)

| ID | Feature | Status | Eff. | Pri. | Feas. | Dep. | Done when | Files |
|---|---|---|---|---|---|---|---|---|
| FM-1 | Estimated 6-DOF aero, Goman-Khrabrov stall and post-stall, vortex lift | done | – | – | – | – | – | `Aero.cpp`, `Data.h` |
| FM-2 | NDI fly-by-wire, NORM / OVERRIDE / DIRECT, AoA and g limiter, override paddle | done | – | – | – | – | – | `FCS.cpp`, `Systems/fcs_panel.lua` |
| FM-3 | **TVC switch reaches the DLL** through an inverted-sense `FCS_TVC_OFF` (1 = TVC off); `fcs_panel.lua` writes it in place of `FCS_TVC_ENABLE` | built-untested (2026-12-11) | S | P2 | High | T-4 | [off] T-4 green with no parameters set; an fmsim case with `FCS_TVC_OFF` = 1 shows zero nozzle deflection. [DCS] args 91-94 stay at 0 with the switch off | `Cockpit/Scripts/Systems/fcs_panel.lua`, `SU57_EFM/src/EFM.cpp` |
| FM-4 | **Export pedal and trim** (`FM_PEDAL`, `FM_TRIM_P/R/Y`). Absorbs the controls-indicator rudder bar (old IN-5), pedals animated in the cockpit (old CP-6) and a trim readout on the FLT page | built-untested (2026-12-11) | S | P1 | High | T-4 | [DCS] the RCtrl+Enter indicator shows the rudder bar; the pedals move; FLT page trim follows the trim keys | `EFM.cpp` `exportParams`, `ControlsIndicator/ControlsIndicator_page.lua`, `MFI/MFI_pages.lua`, `tools/cockpit/build_cockpit.py`, `mainpanel_init.lua` |
| FM-5 | **Surface damage affects handling**: cells 37/38 (flaperons), 51/52 (stabilators), 39/40 (fins) reduce control power | built-untested (2026-12-11) | S | P2 | High | – | [off] an fmsim case with cell 51 at 0 shows reduced pitch authority. [DCS] a hit on the stabilator gives a visible trim change | `EFM.cpp` `applyDamage`, `Aero.cpp`, `Aero.h` |
| FM-6 | **Mission-editor failures**: a `Failures` table (engine L/R, gen L/R, hydraulics, FCS to DIRECT, gear jam, pitot) plus `ed_fm_on_planned_failure` | built-untested (2026-12-11) | M | P2 | High (A-4E-C `Scooter.cpp:1110`) | AV-8 | [DCS] each failure set in the ME at minute 1 triggers its caution and effect | `SU57.lua` (`Failures`), `EFM.cpp`, `Engine.h`, `Systems/electric_system.lua`, `Systems/warning_system.lua` |
| FM-7 | **Autopilot**: attitude hold, altitude hold, "return to level". Disengages on stick input. **Ships key-only first** (bindings), the panel comes with CP-7 | built-untested (2026-12-11) | M | P2 | High | – | [off] fmsim holds altitude ±15 m for 60 s at M0.8. [DCS] it engages, holds, and drops out when the stick is moved | `FCS.h/.cpp`, `EFM.cpp`, new `Systems/autopilot.lua`, `devices.lua`, `device_init.lua`, `command_defs.lua`, `common_bindings.lua` |
| FM-8 | Two hydraulic systems (per engine), gear on the emergency system, actuator-rate loss | built-untested 0.7.0 | M | P3 | High | – | – | `EFM.cpp`, `FCS.cpp`, `Systems/warning_system.lua`, `MFI/MFI_pages.lua` |
| FM-9a | **Test the existing refuelling hookup**: the FM already returns `1` for `CAN_ACCEPT_FUEL_FROM_TANKER`; the A-4E-C returns `1000.0` (meaning unknown, perhaps a rate). Needs a tanker Instant Action mission | done (user, in DCS) | S | P1 | Med | ME-3 | [DCS] from pre-contact the tanker accepts contact and `FM_FUEL` rises; if not, retry with `1000.0` | `SU57_EFM/src/EFM.cpp` (only if the return value must change) |
| FM-9b | Probe switch: arg 22 driven by the switch (now forced to 0 in `lights.lua`), and refuelling gated on the probe being out. Key-only first; the cockpit switch comes with CP-7 | built-untested 0.7.0 | S | P2 | High | FM-9a | [DCS] no fuel transfer with the probe stowed; the probe animates | `Systems/lights.lua` or new `Systems/refuel.lua`, `EFM.cpp`, `command_defs.lua`, `clickabledata.lua` |
| FM-9c | Probe geometry on arg 22 (old EX-6; none in `build_exterior.py` today) | built-untested 0.7.0 | S | P2 | High | – | [off] a preview render shows the probe out at arg 22 = 1 | `tools/exterior/geometry.py`, `build_exterior.py` |
| FM-10 | Re-tune against published figures as they appear | todo (ongoing) | M | P3 | Med | T-4 | – | `Data.h`, `docs/DESIGN_REPORT.md` §6 |
| FM-11 | Real Su-57 aero and engine data **(wishlist)** | blocked | – | – | Not public | – | – | – |
| FM-12 | **Drag chute**: drag in the FM, a model arg, a key and switch, deploy and jettison, a sound | built-untested (2026-12-11) | M | P3 | High | SN-3 (switch later via CP-7) | – | `EFM.cpp`, `Data.h` (`dCD_chute`), `tools/exterior/build_exterior.py`, `command_defs.lua`, `common_bindings.lua`, `tools/sounds/make_sounds.py` |
| FM-13 | **Ejection seat and canopy**: `crew_members` uses `ejection_seat_name = 0` / `drop_canopy_name = 0` (`SU57.lua:135`). The earlier `db_units:34` assert happened with `pilot_name` missing **and** seat 17 / canopy 41 together (`SU57.lua:132-134`); seat 17 (the A-4E-C's, `A-4E-C.lua:667`) on its own was never tested | todo | S | P2 | Med | – | [DCS] one-variable tests, each with the current `pilot_name`, one per start: (1) seat 17, canopy 0; (2) canopy 41, seat 0. Each loads without an assert, and Eject (LCtrl+E ×3) shows the part separating | `SU57.lua` |
| FM-14 | **Autopilot: follow the route** (heading and altitude to the next waypoint) | built-untested 0.13.0 | M | P2 | High | FM-7, AV-4 | [off] fmsim flies a three-point route within 500 m of each point | `FCS.h/.cpp`, `EFM.cpp`, `Systems/nav.lua` |
| FM-15 | **Auto-throttle** (holds the set speed) | built-untested 0.13.0 | S | P2 | High | FM-7 | [off] fmsim holds speed within 10 km/h in level flight and in a 2 g turn | `Engine.*`, `EFM.cpp`, `command_defs.lua` |
| FM-16 | **Automatic landing approach** on the ILS | built-untested 0.13.0 | M | P3 | Med | FM-14, FM-15, AV-6 | – | `FCS.h/.cpp`, `EFM.cpp` |

## 2. Engines and fuel

| ID | Feature | Status | Eff. | Pri. | Feas. | Dep. | Done when | Files |
|---|---|---|---|---|---|---|---|---|
| EN-1 | AL-41F1: APU air start, spool, afterburner, EGT, nozzle, 3D TVC, windmill; DCS afterburner effect | done (AB effect: user, chat 2026-12-11) | – | – | – | – | – | `Engine.cpp`, `Systems/engine_apu.lua` |
| EN-2 | Five-tank CG-keeping feed, low-fuel signal, refuel add | done | – | – | – | – | – | `Fuel.h` |
| EN-3 | **Fuel pump and engine master switches act on the engines**, through inverted-sense `ENG_FUEL_CUT_L/R` (1 = pump or master OFF; `engine_apu.lua` computes it). Unset reads 0 = fuel on, so the `birth_place` race in `engine_apu.lua:19-22` cannot flame out a hot or air start | built-untested (2026-12-11) | S | P1 | High | T-4, EN-8 | [off] **T-4 green with no parameters set**; an fmsim run with `ENG_FUEL_CUT_L` = 1 flames out the left engine only. [DCS] hot ramp, air start and cold start all run; master OFF flames out that engine only | `EFM.cpp`, `Engine.cpp`, `Systems/engine_apu.lua` |
| EN-4 | **Bingo fuel**, one item: setting on the UFCP plus an ME default (part of ME-5); BINGO caution on the HUD, MFI and master caution (absorbs old AV-10 bingo field) | built-untested (2026-12-11) | S | P2 | High | ME-5 | [DCS] with the ME bingo at 3000 kg, BINGO shows when `FM_FUEL` passes 3000 | `Systems/warning_system.lua`, `MFI/MFI_pages.lua`, `HUD/HUD_page.lua`, `UFCP/UFCP_page.lua` |
| EN-5 | Engine fire from damage cells 17/18 or a failure, plus fire handles. Today's FIRE lamp (`EGT > 1050`) never lights | built-untested 0.7.0 | M | P3 | High | CP-7 | – | `Engine.h/.cpp`, `EFM.cpp`, `Systems/warning_system.lua` |
| EN-6 | Per-engine feed and crossfeed | built-untested 0.7.0 | M | P3 | High | – | – | `Fuel.h`, `EFM.cpp`, `MFI/MFI_pages.lua` |
| EN-7 | Fuel dump **(wishlist)** | built-untested 0.7.0 | S | P3 | High | – | – | `Fuel.h`, `EFM.cpp` |
| EN-8 | **Autostart / autostop keep the switches in sync**. FM autostart exists (cmd 309, RShift+Home), but the Lua switches stay OFF. Required before EN-3: inverted sense removes the start-up race, but after a cold-start autostart Lua would still see pump and master OFF and set `ENG_FUEL_CUT` = 1. Either Lua sequences the start, or the FM publishes `FM_AUTOSTART` and Lua sets the switches (`avAutostartDevice` is a candidate after AV-11) | built-untested (2026-12-11) | S | P1 | High | – | [DCS] after RShift+Home from cold, battery, APU, pump and master switches show ON and the engines stay lit; RShift+End returns them to OFF | `Systems/engine_apu.lua`, `Systems/electric_system.lua`, `EFM.cpp` |

## 3. Avionics and displays (MFI, UFCP, navigation, comms)

| ID | Feature | Status | Eff. | Pri. | Feas. | Dep. | Done when | Files |
|---|---|---|---|---|---|---|---|---|
| AV-1 | MFI pages ENG / FLT / STRS, radio footer | done | – | – | – | – | – | `MFI/MFI_pages.lua`, `Systems/mfi_common.lua` |
| AV-2 | MFI EW page (threat ring, lock / launch, CM counts) | built-untested | – | P1 test | – | – | [DCS] round 1, see EW-1 | `MFI/MFI_pages.lua`, `Systems/rwr.lua` |
| AV-3 | Radio presets (20 ME channels), КАН knob, live UFCP | done (knob → UFCP: user, chat 2026-12-11) | – | – | – | – | – | `Systems/radio_ctrl.lua`, `UFCP/` |
| AV-4 | **Waypoint navigation**: NAV device from `get_mission_route()` and `getSelfCoordinates()`; MFI NAV page (steerpoint, bearing, range, time to go); step keys; UFCP readout; HUD steerpoint cue (old HUD-7). Past the last waypoint it wraps to waypoint 1 (or "home" = the departure airfield). `mfi_common.lua:18` changes from `% 4` to the page count | built-untested (2026-12-11) | M | P1 | High (A-4E-C `Nav/nav.lua`) | T-3 | [off] a standalone pure-Lua unit test of the bearing / range / wrap function (no DCS stubs; runs with the T-3 Lua) on a fake route. [DCS] Free Flight mission: the HUD cue points at waypoint 1 and the range falls as you fly to it | new `Systems/nav.lua`, `devices.lua`, `device_init.lua`, `command_defs.lua`, `common_bindings.lua`, `MFI/MFI_pages.lua`, `Systems/mfi_common.lua`, `UFCP/UFCP_page.lua`, `HUD/HUD_page.lua` |
| AV-5 | **Radar altitude**: `Terrain.GetHeight` under own position (ignores buildings and sea state), or `avA_RV_Altimeter` if AV-11 shows it usable. HUD "R" altitude below 1500 m; low-altitude warning | built-untested (2026-12-11), low-altitude warning built 0.4.0 | S | P2 | High | – | [DCS] over the sea at 100 m QNH the HUD shows ≈ R100 | `Systems/hud.lua` or `Systems/nav.lua`, `HUD/HUD_page.lua`, `Systems/warning_system.lua` |
| AV-6 | **ILS** via `avILS` (A-4E-C `Systems/ils.lua`), deviation bars on the HUD and FLT page | built-untested (2026-12-11) | M | P2 | Med | – | [DCS] Landing mission: the bars centre on the Krymsk 04 approach | `devices.lua`, `device_init.lua`, new `Systems/ils.lua`, `HUD/HUD_page.lua`, `command_defs.lua` |
| AV-7 | TACAN / beacons from `get_terrain_related_data("beacons")` | built-untested 0.7.0 | M | P3 | High | AV-4 | – | new `Systems/tacan.lua`, `MFI/MFI_pages.lua` |
| AV-8 | **Caution list page** (text list of the active cautions) | built-untested (2026-12-11) | S | P2 | High | T-7 | [off] T-7 harness lists the injected cautions. [DCS] switching gen L off with the engine running lists GEN L | `Systems/warning_system.lua`, `MFI/MFI_pages.lua` |
| AV-9 | Clickable MFI bezel buttons (direct page select) | built-untested 0.7.0 | S | P3 | High | CP-7 | – | `clickabledata.lua`, `Systems/mfi_common.lua`, `command_defs.lua` |
| AV-10 | Clock and stopwatch on the UFCP; INS alignment timer (NAV invalid until aligned on a cold start) | built-untested 0.7.0 | S | P3 | High | AV-4 | – | `UFCP/UFCP_page.lua`, `Systems/nav.lua` |
| AV-11 | **Device introspection** (research): log the methods of the candidate classes in hard limit 1 (`avSimpleRadar`, `avMLWS`, `avR73seeker`, `avIRSensor`, `avPadlock`, `avMissionTargetManager`, `avA_RV_Altimeter`, `avTransponder`, `avAutostartDevice`, `avDispenseProgram`) to `dcs.log`, in the A-4E-C `dump_device.lua` style. Behind a dev flag, so a crash on a class costs one start | built-untested (2026-12-11) | S | P1 | High (only logs) | T-3 | [DCS] round 1: `analyze.py` prints one method list per class, or the error for each class | new `Cockpit/Scripts/Systems/dump_device.lua`, `device_init.lua` (flag), `SU57_EFM/tools/dcs_autotest/analyze.py` |
| AV-12 | Radar (N036) and IRST: target list, lock, cueing | radar built-untested 0.5.0 (on `avSimpleRadar`, the Su-35S mod's pattern; see docs/RADAR.md); IRST built-untested 0.10.0 | L | P1 test | Med | – | [DCS] round 5 | `Systems/radar.lua`, `Systems/radar_n036.lua`, `MFI/MFI_pages.lua`, `HUD/HUD_page.lua` |
| AV-13 | Datalink picture **(wishlist)** | built-untested 0.10.0 (`Native.cpp`, `Systems/sensors.lua`) | L | P3 | Low | AV-12 | – | – |
| AV-14 | **SA / map MFI page**: own ship at the centre, route lines, bullseye, RWR bearing lines, airfields from `Terrain.getRunwayList`; range scale keys | built-untested 0.4.0 / 0.5.0 (tactical page) | M | P2 | High | AV-4 | [DCS] airfields and the route sit at the right bearings, checked against the F10 map | `MFI/MFI_pages.lua`, `Systems/nav.lua`, `Systems/mfi_common.lua` |
| AV-15 | IFF / transponder (`avTransponder`, research) | closed: `avTransponder` in `CockpitBase.dll` has no commands and no readable state, and DCS identifies aircraft by coalition. The radar's L-band IFF covers it | S | P3 | Low | AV-11 | – | `devices.lua`, `device_init.lua` |
| AV-16 | Oxygen / OBOGS. The FM returns a constant `ED_FM_OXYGEN_SUPPLY` **(wishlist)** | built-untested 0.7.0 | S | P3 | High | – | – | `EFM.cpp`, `Systems/warning_system.lua` |
| AV-17 | **Attack several targets at once** (published: 16 of 60 tracked). DCS's simple radar holds one track; check how the F-22 mod guides several missiles | todo (research) | L | P2 | Low | AV-12 | [DCS] two R-77M launched at two targets each hit their own | `Systems/radar.lua`, `SU57_EFM/src/Native.cpp` |
| AV-18 | **Targeting pod** (101KS-N): camera page, laser, target point for W-10. The pod was still in development in 2018, current status unclear | todo (research) | L | P3 | Low | W-10 | – | `MFI/MFI_pages.lua`, `tools/exterior/*` |
| AV-19 | **Thermal camera for low flight and landing** (101KS-P) as an MFI page. Research whether a mod cockpit can show a second camera view | todo (research) | M | P3 | Low | – | – | `MFI/MFI_pages.lua` |
| AV-20 | **S-70 Okhotnik teaming**: still being developed in reality too **Now:** unarmed AI scout with own model, orders in the radio menu. | built-untested 0.15.0 | L | P3 | Low | AV-13 | [off] `tools/check/s70_test.py`. [DCS] it follows the orders and reports contacts | `S70.lua`, `Missions/Scripts/s70_wingman.lua`, `tools/drone/*` |
| CM-1 | **Test the default radio menu** (no `comm.lua`): wingman, ATC, AWACS, tanker, ground crew (rearm, refuel, ground power) | todo | S | P1 | Med | – | [DCS] round 1: each menu entry answers; ground crew rearms through the ME payloads | – |
| CM-2 | Custom `comm.lua` (as the A-4E-C passes to `make_flyable`), only if CM-1 shows gaps | todo, only if CM-1 shows gaps | M | P3 | High | CM-1 | – | new `SU57/comm.lua`, `entry.lua` |

## 4. HUD (`HUD/HUD_page.lua`, `Systems/hud.lua`)

| ID | Feature | Status | Eff. | Pri. | Feas. | Dep. | Done when | Files |
|---|---|---|---|---|---|---|---|---|
| HUD-1 | Speed, altitude, Mach, G, AoA, VVI, heading, conformal horizon line (rotates and moves on `FM_ROLL` / `FM_PITCH`, `HUD_page.lua:35-42`), warnings, LOCK / LAUNCH | done (RWR cues built-untested) | – | – | – | – | – | `HUD/HUD_page.lua`, `Systems/hud.lua` |
| HUD-2 | **Pitch ladder and flight-path marker**. The ladder reuses the horizon controllers. The FPM is offset by `FM_AOA` / `FM_BETA` and clamped to the HUD field | built-untested (2026-12-11) | S-M | P1 | High | – | [DCS] 5° rungs, conformal (rungs line up with the real horizon at ±10° pitch); the FPM sits on the runway aim point on approach and is clamped at the edge with a ghost marker | `HUD/HUD_page.lua`, `display_elements.lua` |
| HUD-3 | **Weapon status block**: mode, selected type and count, ARM / SAFE | built-untested (2026-12-11) | S | P1 | High | – | [DCS] switching mode, step and master arm updates the block at once | `HUD/HUD_page.lua`, `Systems/weapon_system.lua` |
| HUD-4 | **Gun sight**. First try the stock pipper from `WS_GUN_PIPER_ELEVATION/AZIMUTH` with `set_target_range()` (A-4E-C `weapon_system.lua:561-562`). Fallback: an own-ship lead-computing sight. Show the ammo count if the weapon system exposes it (AV-11) | built-untested (2026-12-11) | M | P1 | High | HUD-3 | [DCS] GUN mode: the pipper moves with g and rate; bullets pass through it at the set range (300-600 m) against a towed or static target | `HUD/HUD_page.lua`, `Systems/hud.lua`, `Systems/weapon_system.lua` |
| HUD-5 | Heading tape, speed and altitude scales | built-untested (2026-12-11), heading tape only | S | P2 | High | HUD-2 | [DCS] the tapes match the numeric readouts | `HUD/HUD_page.lua` |
| HUD-6 | Landing mode: AoA bracket with the gear down, auto-declutter, ILS bars | built-untested (2026-12-11) | S | P2 | High | AV-6 | [DCS] with the gear down the bracket centres at the approach AoA (estimate, from `Data.h`) | `HUD/HUD_page.lua`, `Systems/hud.lua` |
| HUD-8 | **CCIP bomb pipper** (own-ship ballistics plus `Terrain.GetHeight`) | built-untested 0.6.0 (no wind correction) | M | P2 | High | W-2 | [DCS] FAB-500 from a 30° dive at 3 km lands within 30 m of the pipper | `Systems/hud.lua`, `HUD/HUD_page.lua` |
| HUD-9a | **IR missile seeker cue**: R-73 seeker circle and lock from `WS_IR_MISSILE_*` (`avSimpleWeaponSystem`) | built-untested (2026-12-11) | M | P1 | Med (needs one test that stock R-73 drives them on our device) | – (sibling of W-7: same params, built together) | [DCS] round 2: in AA mode with an R-73 selected the circle follows `SEEKER_DESIRED`; it jumps to the target and `LOCK` = 1 behind an F-15 | `HUD/HUD_page.lua`, `Systems/weapon_system.lua` |
| HUD-9b | Radar missile launch zone and target box | built-untested 0.5.0 | – | – | Needs AV-12 | AV-12 | – | – |
| HUD-10 | Helmet-mounted cueing **(wishlist)** | built-untested 0.4.0 (HMD) | – | – | Needs AV-12 / W-7 | – | – | – |
| HUD-11 | **Automatic bomb release** (CCRP): mark the target, hold the release button, the computer drops at the right moment | built-untested 0.14.0 | M | P2 | High | HUD-8 | [off] the release point matches the ballistics test. [DCS] a FAB-500 from level flight at 3 km lands within 50 m of the mark | `Systems/hud.lua`, `Systems/ballistics.lua`, `Systems/weapon_system.lua`, `HUD/HUD_page.lua` |

*(HUD-7 is folded into AV-4.)*

## 5. Weapons and stores

| ID | Feature | Status | Eff. | Pri. | Feas. | Dep. | Done when | Files |
|---|---|---|---|---|---|---|---|---|
| W-1 | AA stand-ins (stock R-77, R-73), 12 stations, bay-door sequencing, store drag, **4** ME payloads | built-untested (door animation, release from the bays) | – | P1 test | – | – | [DCS] round 1: an R-77 from bay 5 opens the main doors, launches about 0.9 s later, and the doors close 2 s after | `SU57.lua`, `UnitPayloads/Su-57.lua`, `Systems/weapon_system.lua` |
| W-2 | **AG stand-ins: stock bombs by pylon-store CLSID**. CLSIDs are read from the stock payload file `<DCS>/MissionEditor/data/scripts/UnitPayloads/Su-34.lua` *(path to verify; `SU57.lua`'s comment says the R-77 / R-73 CLSIDs came from the Su-34 / MiG-29 payloads in this install)*. Add strike payloads (task IDs) and remove the dead `{X-31*}` / `{X-29L}` keys in `KIND` | built-untested 0.6.0 (FAB-500 / FAB-250; guided weapons still open) | M | P2 | Med | ME-10 | [DCS] DCS starts without a `db_units` assert; the strike payload shows in the ME; bombs release from the main bays | `SU57.lua`, `UnitPayloads/Su-57.lua`, `Systems/weapon_system.lua`, `tools/kneeboard/make_kneeboard.py` |
| W-3 | Master-arm ground interlock | built-untested (2026-12-11) | S | P2 | High | T-7 | [off] T-7 harness: release with WOW does nothing | `Systems/weapon_system.lua` |
| W-4 | Selective jettison and a per-station inventory on STRS | built-untested 0.6.0 | S | P3 | High | – | – | `Systems/weapon_system.lua`, `MFI/MFI_pages.lua` |
| W-5 | Custom weapons step 1 (research): one custom **bomb** in the A-4E-C pattern, loaded via `entry.lua` | built-untested 0.10.0 (own FAB-500) | M | P3 | Med | – | – | `tools/weapons/gen_lua.py`, `SU57/Weapons/SU57_Weapons.lua`, `entry.lua` |
| W-6 | Custom missiles (R-77M, R-74M2, R-37M, Kh-59MK2 …) | built-untested 0.10.0: R-77M, R-74M2, R-37M, Kh-58UShK; Kh-59/Kh-69 dropped | L | P3 | Low | W-5 | – | `tools/weapons/*` |
| W-7 | **IR seeker tone (R-73 growl)**: search tone and lock tone from `WS_IR_MISSILE_LOCK`, as the A-4E-C does (`weapon_system.lua:422-423`, `:1029-1036`). Not blocked | built-untested (2026-12-11) | M | P1 | Med (one test that the stock R-73 on our pylons drives the params) | T-3 | [DCS] round 2: tone with an R-73 selected and master arm on; the pitch rises on lock behind an F-15 | `Systems/weapon_system.lua`, `tools/sounds/make_sounds.py`, `sounds.lua`, `sounds_init.lua` |
| W-8 | External fuel tanks **(wishlist)** | built-untested 0.10.0 (PTB-2000; fmsim test) | M | P3 | Med | – | – | `EFM.cpp`, `Fuel.h`, `SU57.lua` |
| W-9 | Gun ammo count on STRS / HUD and a gun-port cover animation | built-untested 0.7.0 (gun count; no gun-port cover) | S | P3 | Med | AV-11 | – | `Systems/weapon_system.lua`, `tools/exterior/build_exterior.py` |
| W-10 | **How the player aims guided air-to-ground weapons** (research): how stock and open-source mods pass a target point, laser spot, TV picture or radar lock to a weapon from a mod cockpit. First places to look: the F-22 and Su-35S mods, stock definitions. Decides which of W-11 to W-20 work for the player and which only for the AI **Now:** anti-radiation missiles aim themselves and radar-guided anti-ship missiles take the radar lock. TV, laser and satellite weapons need a target point the simple cockpit weapon system cannot pass on. | partly answered | M | P1 | Low | – | [off] a written answer per guidance type (coordinates, TV, laser, radar) with the pattern it comes from. [DCS] one stock guided weapon hits an aimed target | `docs/`, `Systems/weapon_system.lua` |
| W-11 | **Stock guided bombs**: KAB-500Kr (TV, on DCS's AI Su-34) and KAB-500S (satellite, `KABs.lua`) as KAB-500 stand-ins **Now:** for AI pilots only (W-10). | built-untested 0.14.0 | M | P2 | Med | W-10 | [DCS] DCS starts without a `db_units` assert; a KAB-500 released from a main bay hits the aimed target | `SU57.lua`, `UnitPayloads/Su-57.lua`, `Systems/weapon_system.lua` |
| W-12 | **Kh-31A / Kh-31P** (anti-ship / anti-radar), stock pylon stores from the Su-34 payload file, wing stations. Brings back the anti-ship task **Now:** Kh-31P aims itself; Kh-31A needs a ship locked on the radar. | built-untested 0.14.0 | M | P2 | Med | W-10 | [DCS] a Kh-31A hits a ship and a Kh-31P hits a switched-on radar | `SU57.lua`, `UnitPayloads/Su-57.lua`, `Systems/weapon_system.lua` |
| W-13 | **Kh-29T / Kh-29L** (TV / laser), stock stores, as Kh-38M stand-ins until W-15 **Now:** for AI pilots only (W-10). | built-untested 0.14.0 | M | P2 | Med | W-10 | [DCS] a Kh-29T locks and hits a vehicle from a wing station | `SU57.lua`, `UnitPayloads/Su-57.lua`, `Systems/weapon_system.lua` |
| W-14 | **Kh-58UShK in the main bays**, 4 in all. Today: 2, wings only. Check that the folded-fin missile fits the bay model **Now:** bays 4.32 m long; closed doors clear the missile by at least 0.13 m. | built-untested 0.14.0 | S | P2 | Med | W-6 | [off] the missile fits inside the closed bay in a preview render. [DCS] it leaves the bay without touching the doors | `tools/weapons/*`, `SU57/Weapons/SU57_Weapons.lua`, `SU57.lua` |
| W-15 | **Kh-38M** (own model; the export jet has the Kh-38MLE), 4 carried | todo | L | P2 | Low | W-10, W-13 | [DCS] it hits an aimed vehicle from a bay station | `tools/weapons/*`, `SU57/Weapons/SU57_Weapons.lua` |
| W-16 | **Kh-69** stealth cruise missile (own model), up to 4 in the main bays. Left out in 0.10.0 because it needs target coordinates from the launch system | todo | L | P2 | Low | W-10 | [DCS] it flies to a map point and hits within 20 m | `tools/weapons/*`, `SU57/Weapons/SU57_Weapons.lua` |
| W-17 | **Kh-35U** anti-ship missile (own model), 2 carried | todo | L | P3 | Low | W-10, W-12 | – | `tools/weapons/*`, `SU57/Weapons/SU57_Weapons.lua` |
| W-18 | **KAB-250** (export: KAB-250LG-E, laser) and **UPAB-1500B** glide bomb (own models) | todo | L | P3 | Low | W-10, W-11 | – | `tools/weapons/*`, `SU57/Weapons/SU57_Weapons.lua` |
| W-19 | **"Drill"** 500 kg cluster bomb with self-guided anti-tank submunitions. A stock RBK-500 could stand in **Now:** stock RBK-500 as stand-in; unguided bomblets. | built-untested 0.14.0 | M | P3 | Med | W-2 | – | `tools/weapons/*`, `SU57/Weapons/SU57_Weapons.lua`, `SU57.lua`, `UnitPayloads/Su-57.lua`, `Systems/weapon_system.lua` |
| W-20 | **S-71K Kovyor** and **Grom-E1** **(wishlist)**: too little reliable public data today; sources disagree on the S-71K's warhead and range | todo | L | P3 | Low | W-16 | – | `tools/weapons/*`, `SU57/Weapons/SU57_Weapons.lua` |

## 6. EW and defensive systems

| ID | Feature | Status | Eff. | Pri. | Feas. | Dep. | Done when | Files |
|---|---|---|---|---|---|---|---|---|
| EW-1 | RWR (`avSimpleRWR`, 4 antennas), threat symbols, HUD cues | built-untested | – | P1 test | – | – | [DCS] round 1: an SA-6 site gives a symbol at the right bearing (see EW-3) | `Systems/rwr.lua` |
| EW-2 | CM programs OFF / MAN / AUTO, AUTO on a launch, ME option | built-untested | – | P1 test | – | – | [DCS] round 1: with AUTO, a SAM launch dispenses 4 chaff salvos without input | `Systems/weapon_system.lua` |
| EW-3 | Verify the RWR azimuth sign (*(verify)* in `rwr.lua`) with a SAM left of the runway | todo | S | P1 | High | – | [DCS] round 1: the SAM placed left of the runway heading shows on the left of the ring | `SU57_EFM/tools/dcs_autotest/make_mission.py` or `tools/missions/make_quickstart.py`, `Systems/rwr.lua` |
| EW-4 | **RWR audio**: new-contact, lock and launch tones (A-4E-C `rwr.lua` / `sound_params.lua` pattern). Absorbs old SN-2 | built-untested (2026-12-11) | M | P1 | High | T-3 | [DCS] round 2: search ping on a new contact, steady tone on lock, fast warble on launch | `tools/sounds/make_sounds.py`, `Sounds/sdef/**`, `sounds.lua`, `sounds_init.lua`, `Systems/rwr.lua` |
| EW-5 | EW control panel: RWR power and volume, CM program select | built-untested 0.7.0 | S | P3 | High | CP-7 | – | `clickabledata.lua`, `command_defs.lua`, `Systems/rwr.lua`, `Systems/weapon_system.lua` |
| EW-6 | CM program contents as ME options: salvo count `comboList` values 1/2/4/8, interval 0.25/0.5/1.0 s, chaff:flare ratio 1:1 / 2:1 / 1:2 | built-untested 0.4.0 (Options > Special instead of ME options) | S | P3 | High | ME-5 | – | `SU57.lua`, `Systems/weapon_system.lua` |
| EW-7 | **ECM toggle** through `set_ECM_status(true/false)` on the weapon / CM device (A-4E-C `countermeasures.lua:461-464`), a key and a switch, an ECM lamp. Key-only first; the switch comes with CP-7. Uses the `Sorbciya` declared in `Countermeasures`. Absorbs old EW-9 (jamming) | built-untested (2026-12-11) | S | P2 | High | – | [DCS] with ECM on, an AI F-15's R-77 shots are delayed or burn-through is shorter (Tacview comparison of two runs) | `Systems/weapon_system.lua`, `command_defs.lua`, `common_bindings.lua`, `HUD/HUD_page.lua` |
| EW-8 | Missile approach warning (UV/IR) | built-untested 0.10.0 | M | P2 if unblocked | Low | AV-11 | – | `Systems/rwr.lua` or new `Systems/mlws.lua`, `MFI/MFI_pages.lua` |
| EW-10 | **Laser turrets against heat-seeking missiles** (101KS-O): one behind the canopy, one under the cockpit. Research whether a mod can affect an incoming missile's seeker; the turret models are possible either way | todo (research) | L | P3 | Low | EW-8 | – | `tools/exterior/*`, `SU57_EFM/src/Native.cpp` |
| EW-11 | **L402 jammer modes**: more than today's on/off (EW-7), including the wing L-band arrays' jamming role. DCS's jammer may offer nothing beyond on/off **Now:** automatic mode. DCS offers no jamming techniques beyond on and off. | built-untested 0.14.0 | M | P3 | Low | EW-7 | – | `Systems/weapon_system.lua`, `MFI/MFI_pages.lua` |
| EW-12 | **Disposable jammers** from the tail dispensers. No known DCS pattern for a fighter's jammer decoy | todo (research) | M | P3 | Low | EW-2 | – | `SU57.lua`, `Systems/weapon_system.lua` |

## 7. Cockpit 3D and interaction (`tools/cockpit`)

| ID | Feature | Status | Eff. | Pri. | Feas. | Dep. | Done when | Files |
|---|---|---|---|---|---|---|---|---|
| CP-1 | Procedural cockpit, 2 MFIs, UFCP, **35** clickables, switch sounds | done | – | – | – | – | – | `tools/cockpit/*`, `clickabledata.lua` |
| CP-2 | Panel backlighting (arg 300, glow maps) | done (user, chat 2026-12-11) | – | – | – | – | – | `Systems/lights.lua`, `tools/cockpit/make_textures.py` |
| CP-3 | Cockpit near clip (`Z_test`) | built-untested | – | P1 test | – | – | [DCS] round 1: leaning towards the canopy does not clip the glass or the frame | `mainpanel_init.lua` |
| CP-4 | **Flood / console lights**: an EDM light source or emissive flood on a new arg, driven by a knob | built-untested 0.7.0 | M | P2 | Med (light export via the EDM add-on) | CP-7 | [DCS] at night with the panel lights off, the flood knob lights the consoles evenly; no light leaks outside the canopy | `tools/cockpit/build_cockpit.py`, `layout.py`, `Systems/lights.lua` |
| CP-5 | Normal maps for the cockpit panels | built-untested 0.7.0 | M | P3 | High | – | – | `tools/cockpit/make_textures.py`, `build_cockpit.py`, `tools/common/blender_edm.py` |
| CP-7 | **Cockpit-switch geometry batch**: one `layout.py` pass, one texture and EDM rebuild, one test. **Built only once its consumers exist** (round 4), so no switch is dead. Until then the features are key-only. Switches: AP panel (FM-7), probe (FM-9b), drag chute (FM-12), ECM (EW-7), NAV step (AV-4), bingo knob (EN-4); the P3 panels (fire handles EN-5, EW panel EW-5, bezel AV-9, flood CP-4) join only if they are built by then | built-untested 0.7.0 | M | P2 | High | FM-7, FM-9b, EW-7, AV-4 (the consumers present at build time) | [off] the T-6 arg check passes; preview renders show the panels. [DCS] every new clickable has a hint and moves | `tools/cockpit/layout.py`, `make_textures.py`, `build_cockpit.py`, `clickabledata.lua`, `command_defs.lua` |
| CP-8 | Canopy mirrors via `mirrors_data` (A-4E-C `mainpanel_init.lua:24`) | built-untested 0.7.0 | M | P3 | Med | – | – | `mainpanel_init.lua`, `tools/cockpit/build_cockpit.py` |
| CP-9 | Artist-quality 1:1 cockpit **(wishlist)** | blocked | L | – | Beyond procedural | – | – | – |

*(CP-6 is folded into FM-4.)*

## 8. Exterior and visual (`tools/exterior`, `tools/menu_art`)

| ID | Feature | Status | Eff. | Pri. | Feas. | Dep. | Done when | Files |
|---|---|---|---|---|---|---|---|---|
| EX-1 | Traced procedural exterior, collision, lights | done | – | – | – | – | – | `tools/exterior/*` |
| EX-1b | Four liveries | done (user, chat 2026-12-11) | – | – | – | – | – | `tools/exterior/make_textures.py` |
| EX-2 | Weapon-bay and gear doors, bay liners | built-untested | – | P1 test | – | – | [DCS] round 1: gear cycle and bay release (W-1) show the doors | `build_exterior.py` |
| EX-3 | LODs | built-untested | – | P1 test | – | – | [DCS] round 1: F2 view zoomed out, the model switches without popping holes | `build_exterior.py`, `Shapes/Su-57.lods` |
| EX-4 | Module tile, menu and loading art | built-untested | – | P1 test | – | – | [DCS] round 1: visible in the module list and on the loading screen | `tools/menu_art/*` |
| EX-5 | **Encyclopedia / ME picture**: `Encyclopedia/Plane/Su-57.png` and `.txt` already exist. Point `SU57.lua:40` `Picture` at our image (the expected format and lookup path need checking: stock entries name a PNG on the texture path) | built-untested 0.7.0 | S | P2 | Med | – | [DCS] the ME unit panel shows the Su-57 picture, not the Su-27 | `SU57.lua`, `entry.lua` (texture path), `tools/menu_art/make_menu_art.py` |
| EX-7 | Simple procedural damage states on the `Damage` args | built-untested 0.7.0 | M | P3 | Med | – | – | `build_exterior.py`, `tools/exterior/make_textures.py` |
| EX-8 | Open bays as real cavities | built-untested (2026-12-11) | M | P3 | Med | – | – | `geometry.py`, `build_exterior.py` |
| EX-9 | Extra liveries (T-50 prototype, aggressor), bort numbers | built-untested 0.7.0 | S | P3 | Med | – | – | `tools/exterior/make_textures.py`, `Liveries/Su-57/*/description.lua` |
| EX-10 | Artist-quality exterior and damage **(wishlist)** | blocked | L | – | – | – | – | – |

*(EX-6 is folded into FM-9c.)*

## 9. Sound (`tools/sounds/make_sounds.py`)

| ID | Feature | Status | Eff. | Pri. | Feas. | Dep. | Done when | Files |
|---|---|---|---|---|---|---|---|---|
| SN-1 | Synthesised engine layers and switch clicks | done (user, chat 2026-12-11) | – | – | – | – | – | `tools/sounds/make_sounds.py`, `Sounds/**` |
| SN-3 | **Mechanism sounds**: gear, bay doors, canopy, airbrake, drag chute | built-untested 0.6.0 (`Systems/mech_sounds.lua`) | S | P2 | High | – | [DCS] each is audible in the cockpit and stops when the motion stops | `make_sounds.py`, `sounds.lua`, `sounds_init.lua`, `Systems/gear_system.lua`, `Systems/weapon_system.lua` |
| SN-4 | **Warning tones** (master caution, stall, limiter, bingo); voice messages from licence-clean TTS **(voice is wishlist)** | built-untested (2026-12-11), tones only | M | P2 (tones) | High (tones) | – | [DCS] the tone sounds once per new caution and is silenced by master-caution reset | `make_sounds.py`, `Systems/warning_system.lua`, `Systems/hud.lua` |
| SN-5 | Wind, buffet and gear rumble | built-untested 0.7.0 | M | P3 | Med | – | – | `make_sounds.py`, `Sounds/Sounders/Aircraft/Planes/SU57.lua` |
| SN-6 | Recorded sound pack **(wishlist)** | blocked | – | – | Licensing | – | – | – |
| SN-7 | Store release and separation thump, bay-door open while firing | built-untested 0.6.0 | S | P3 | High | SN-3 | – | `make_sounds.py`, `Systems/weapon_system.lua` |

*(SN-2 is folded into EW-4.)*

## 10. Mission editor, AI and multiplayer

| ID | Feature | Status | Eff. | Pri. | Feas. | Dep. | Done when | Files |
|---|---|---|---|---|---|---|---|---|
| ME-1 | 7 Instant Action missions (Caucasus) | done | – | – | – | – | – | `tools/missions/make_quickstart.py` |
| ME-2 | ME options: CM AUTO, panel lights, radio channel | built-untested | – | P1 test | – | – | [DCS] round 1: each option changes the cockpit state at spawn | `SU57.lua` `AddPropAircraft`, device `post_initialize` log lines behind a dev flag, `SU57_EFM/tools/dcs_autotest/analyze.py` |
| ME-3 | **Prepared test and IA missions** (generated, no hand ME editing): (1) **options preset**, a ramp start with all ME-2 options set to non-default values; (2) **tanker**, starting in pre-contact 50 m behind an IL-78 / KC-135MPRS at 6 km (for FM-9a and CM-1); (3) **SAM lane**, an SA-6 left of the runway heading plus a launch-capable site (EW-1/2/3); (4) **bay release**, a drone target (MQ-1 / target) at 15 km for an R-77 shot (W-1); (5) **AI Su-57 vs AI F-15C** for IN-9 and ME-4; later night landing and strike (after W-2). Optional: Instant Action on a second map | built-untested (2026-12-11) | S | P1 | High | – | [off] the generator writes the `.miz` files; the diff is clean. [DCS] they load and start | `tools/missions/make_quickstart.py`, `SU57_EFM/tools/dcs_autotest/make_mission.py` |
| ME-4 | AI `SFM_Data` checked against the fmsim figures with an AI-vs-AI mission | built-untested 0.10.0: `tools/check/ai_sfm_test.py` compares both offline; Tacview check open | S | P2 | Med | T-4 | [DCS] an AI Su-57 reaches within 10 % of the EFM top speed and turn rate in Tacview | `SU57.lua` `SFM_Data`, `dcs_autotest/make_mission.py` |
| ME-5 | **ME start options**, one item: TVC on at start, HUD declutter, bingo default (EN-4), CM program contents (EW-6) | built-untested (2026-12-11), CM program options (EW-6) open | S | P2 | High | – | [DCS] each option is visible in the cockpit at spawn | `SU57.lua`, `Systems/*.lua` |
| ME-6 | Extra countries (CJTF Red, aggressor) | built-untested 0.7.0 | S | P3 | High | – | – | `SU57.lua` `Countries` |
| ME-7 | **Multiplayer `net_animation`** (not built: `SU57.lua` has only `lights_data`). Our args number 32 (0.17.0), the A-4E-C's noted limit. Drop AB args 28/29 (no mesh flame) to get 31: 0, 2, 3, 5, 11-18, 21, 22, 26, 27, 38, 89-94, 190-195, 200, 208. The light args (190-195, 200, 208) are already replicated by `lights_data`, so they are spare budget (the A-4E-C lists both; harmless). Reserve one slot for the FM-12 drag-chute arg by dropping one light arg if needed | built-untested (2026-12-11) | S | P1 | Med (needs **two clients or a server** to verify) | – | [DCS] a second client sees the gear, doors, surfaces, nozzles, canopy and lights move on the user's jet | `SU57.lua` |
| ME-8 | Training missions in the DCS structure `Missions/EN/Training/lessons.lua` (A-4E-C) with triggers and messages: start-up, landing, BFM | built-untested 0.7.0 | M | P3 | High | ME-3 | – | `tools/missions/make_quickstart.py` (or a new `make_training.py`), `entry.lua` `Missions` |
| ME-9 | Campaign **(wishlist)** | built-untested 0.10.0: "Black Sea Shield", 5 missions | L | P3 | High | – | – | – |
| ME-10 | **Tasks match payloads**: `SU57.lua:234` lists SEAD, CAS, GroundAttack, PinpointStrike, AntishipStrike, but all 4 payloads are CAP. Trim `Tasks` to CAP / Escort / FighterSweep / Intercept now; re-add strike tasks with W-2 payloads. This breaks user missions that already have Su-57 groups on CAS / SEAD tasks, which is acceptable at version 0.x; say so in the CHANGELOG | built-untested (2026-12-11) | S | P1 | High | – | [DCS] the ME task list shows only tasks with a matching payload | `SU57.lua`, `UnitPayloads/Su-57.lua` |
| ME-11 | AI bay doors (research): AI flies the SFM and nothing drives args 26/27, so AI launches from closed bays. The A-4E-C's `externalanimations.lua` is a cockpit device (player only). Look for an SFM or weapon-launch hook | built-untested 0.10.0 (`AiDoors.cpp`) | S | P3 | Low | AV-11 | – | `SU57.lua` |

## 11. Input, controls and VR

| ID | Feature | Status | Eff. | Pri. | Feas. | Dep. | Done when | Files |
|---|---|---|---|---|---|---|---|---|
| IN-1 | Keyboard, joystick and mouse profiles (46 cockpit-device bindings) | done | – | – | – | – | – | `Input/Su-57/**` |
| IN-2 | Radio channel keys RCtrl+H / RShift+H | built-untested | – | P1 test | – | – | [DCS] round 1: the channel steps on the UFCP and the knob turns | `common_bindings.lua` |
| IN-3 | VR hand grips | built-untested | – | P1 test | – | – | [DCS] round 1 (VR user): the hands grip the stick and throttle | `VR_config.lua` |
| IN-4 | Controls indicator (RCtrl+Enter) | built-untested | – | P1 test | – | – | [DCS] round 1: stick and throttle positions follow the inputs | `ControlsIndicator/*` |
| IN-6 | **Bindings for clickables that have none**: TVC enable, formation, panel and anti-collision lights, HUD brightness (keys and axis), parking brake, emergency gear, warning test, canopy switch | built-untested (2026-12-11) | S | P1 | High | T-6 | [off] T-6 check: every `command_defs` command used by a clickable has a binding. [DCS] each appears under Adjust Controls | `common_bindings.lua` |
| IN-7 | Toe-brake axes: verify IDs 2112/2113. Fallback: our own device-command axes, as the A-4E-C does (`Input/joystick/default.lua:706-708`) | superseded by our own brake axes (AC-1), built-untested 0.7.0 | S | P1 | Med → High with the fallback | – | [DCS] round 1: each toe brake axis brakes its own wheel | `SU57_EFM/src/Inputs.h`, `common_bindings.lua`, `command_defs.lua`, `Systems/gear_system.lua` |
| IN-8 | Special-options page (A-4E-C `Options/`) | built-untested 0.4.0 | M | P3 | Med | – | – | new `SU57/Options/*`, `entry.lua` |
| IN-9 | Sensors declaration (`Sensors` in `SU57.lua`: N-011M, OLS-27, Abstract RWR) works for AI and feeds the RWR | built-untested | – | P1 test | – | – | [DCS] round 1: no sensor errors in `dcs.log`; an AI Su-57 detects and engages | `SU57.lua` |

*(IN-5 is folded into FM-4.)*

### 11a. Accessibility

| ID | Feature | Status | Eff. | Pri. | Feas. | Dep. | Done when | Files |
|---|---|---|---|---|---|---|---|---|
| AC-1 | **Single-axis differential brake, dual-axis rudder, throttle slew** (A-4E-C `Input/joystick/default.lua:700-709`) | built-untested 0.7.0 | S | P2 | High | IN-7 | [DCS] each axis works alone, with no other axis bound | `common_bindings.lua`, `command_defs.lua`, `EFM.cpp` (or a Lua forwarder), `Systems/gear_system.lua` |
| AC-2 | Gamepad modifiers (A-4E-C `Input/joystick/default.lua:677-680`) and per-device joystick diffs | not needed: any pad button can be a modifier in DCS's own Controls > Modifiers | S | P3 | High | – | – | `Input/Su-57/joystick/*` |
| AC-3 | Metric / imperial HUD and MFI option (knots, feet) | built-untested 0.7.0 | S | P3 | High | IN-8 or ME-5 | – | `HUD/HUD_page.lua`, `MFI/MFI_pages.lua`, `Systems/hud.lua` |
| AC-4 | Colour-blind-safe threat palette on the EW page (shape plus colour, not colour only) | built-untested 0.7.0 | S | P3 | High | – | – | `MFI/MFI_pages.lua`, `materials.lua` |
| AC-5 | RU / EN localisation of hints, binding names, kneeboard | built-untested 0.7.0 (bindings and hints; kneeboard English only) | M | P3 | Med | – | – | `clickabledata.lua`, `common_bindings.lua`, `tools/kneeboard/make_kneeboard.py` |

## 12. Documentation, kneeboard and test tooling

| ID | Feature | Status | Eff. | Pri. | Feas. | Dep. | Done when | Files |
|---|---|---|---|---|---|---|---|---|
| T-1 | fmsim offline harness and plots | done | – | – | – | – | – | `SU57_EFM/tools/fmsim/*` |
| T-2 | dcs_autotest | done | – | – | – | – | – | `SU57_EFM/tools/dcs_autotest/*` |
| KB-1 | Kneeboard, 4 pages (start-up, limits, keys, HUD) | done (user, chat 2026-12-11) | – | – | – | – | – | `tools/kneeboard/make_kneeboard.py` |
| KB-2 | **Dynamic route card**: waypoints, headings, distances from `get_mission_route()` (A-4E-C `KNEEBOARD/pages/11.lua`) | built-untested 0.6.0 (page 8) | S | P2 | High | – | [DCS] the page lists the mission's waypoints | `tools/kneeboard/make_kneeboard.py`, `Cockpit/Scripts/KNEEBOARD/pages/5.lua` |
| T-3 | **Lua check gate**: `luac -p` (Lua 5.1) or luacheck over `SU57/**/*.lua` with a DCS-globals whitelist | done (offline, 2026-12-11) | S | P1 | High | – | [off] passes on the current tree; an injected typo in `rwr.lua` fails it | new `tools/check/lua_check.py`, `.luacheckrc`, `tools/requirements.txt` |
| T-4 | **fmsim regression gate**, values taken literally from DESIGN_REPORT §6. **Step 0:** rebuild and rerun fmsim (`sh SU57_EFM/tools/fmsim/build.sh`); `out/summary.txt` is 0 bytes today and must be non-empty and match §6 before the gate is trusted. Checks (fmsim case → reference, tolerance): stall table clean NORM n=1 → 199 km/h @ 26°, clean OVERRIDE n=1 → 188 km/h (§6 :134, ±3 %); `top_mil_11km` → M1.31 (:144, ±0.03); `top_ab_11km` → M2.13 (:145, ±0.03); `top_ab_sl` → M1.25 (:146, ±0.03); `roll_600` → 235°/s (:147, ±5 %); `pull_800_normal` → peak nz 9.5 ±0.3, i.e. overshoot of the 9 g limit ≤ 6 % (:148); `pull_400_normal` → 27° AoA (:149, ±1.5°); `pull_400_override` → 73° AoA (:150, ±4°) | done (offline, 2026-12-11) | S | P1 | High | – | [off] step 0 gives a non-empty summary that matches §6; the gate passes on the current source with **no Lua parameters set**; a 10 % CD0 change fails it | new `SU57_EFM/tools/fmsim/check.py`, `SU57_EFM/tools/fmsim/out/summary.txt`, `README.md` |
| T-5 | **Test checklist per round** (see "Test rounds") | built-untested (2026-12-11) | S | P1 | High | T-3, ME-3 | [off] README "What is still open" matches this file's statuses after each round; every line names: the mission to load (file name), the exact keys or clicks, the expected result, and what to send back (screenshot, `dcs.log`, Tacview file, or the `analyze.py` output). The page opens with "how to report a bug": where `Saved Games\DCS\Logs\dcs.log` is, zip and send it, and the DCS version | new `docs/TEST_CHECKLIST.md` |
| T-6 | Arg and command consistency check (round 2 prep, before IN-6) (`layout.py` ↔ `clickabledata.lua` ↔ `set_arg` ↔ `mainpanel_init.lua`; `command_defs` ↔ `common_bindings`) | done (offline, 2026-12-11) | S | P2 | High | – | [off] passes; reports the stale "34 clickables" header | new `tools/check/args.py` |
| T-7 | Offline cockpit-Lua harness (stubs for `get_param_handle`, `GetSelf`, `dispatch_action`, the weapon system). Scheduled in round 3 prep, before AV-8 and W-3 | done 0.6.0 (`tools/check/cockpit_test.py`, `pages_test.py`) | M | P2 | High | T-3 | [off] runs the bay sequencing, the CM program and a fake RWR contact with the expected parameter traces | new `tools/luasim/` |
| T-8 | dcs_autotest scenarios: cold start, gear cycle, bay cycle, release, RWR contact; telemetry assertions | todo: scenarios have to be tuned in running DCS | M | P2 | Med | – | [DCS] one autotest run reports PASS or FAIL per scenario | `make_mission.py`, `SU57_autotest_hook.lua`, `analyze.py` |
| T-9 | CI: MinGW DLL build, T-3, T-4, generator determinism (`git diff --exit-code`) | built 0.7.0, first run happens on the next push | M | P2 | High | T-3, T-4 | [off] a green run on `main` | new `.github/workflows/ci.yml` |
| T-10 | Pilot manual | done 0.7.0 | M | P3 | High | – | – | new `SU57/Docs/Manual.md` |

## 13. Packaging and release

| ID | Feature | Status | Eff. | Pri. | Feas. | Dep. | Done when | Files |
|---|---|---|---|---|---|---|---|---|
| PK-1 | **Release script**: zip without the `Source` folders, `.blend` files or previews; version from `entry.lua`; a size report; a file-hash list for integrity checks (A-4E-C `generate_hashes.py` / `check_hashes.py`) | done (2026-12-11) | S | P2 | High | PK-3 | [off] the zip installs by unzip-to-`Mods\aircraft`; the hash check passes on the unzipped copy | new `tools/release/make_release.py`, `tools/release/check_hashes.py`, `README.md` |
| PK-2 | `CHANGELOG.md` and a version policy (`entry.lua` `version = "0.2.0"`) | done (2026-12-11) | S | P2 | High | – | [off] every release has an entry | new `CHANGELOG.md`, `SU57/entry.lua` |
| PK-3 | **Licence and credits audit** before any public share: CC BY-SA attribution for the 3-view, ED headers, MIT template, no A-4E-C assets in `SU57/` | done (2026-12-11), repeat before a public share | S | P1 | High | – | [off] a grep shows no A-4E-C files in `SU57/`; `CREDITS.md` names every source | `SU57/Docs/CREDITS.md`, `LICENSE`, `README.md` |
| PK-4 | Mod-manager-friendly layout (OvGME / JSGME) | done (offline, 0.7.0) | S | P3 | High | PK-1 | – | `tools/release/make_release.py` |
| PK-5 | Texture size budget and an optional 2048 build | done (offline, 0.7.0) | S | P3 | High | – | – | `tools/exterior/make_textures.py` |

## 14. A-4E-C features considered and left out

| A-4E-C feature | Decision |
|---|---|
| ImGui debug overlay (`Cockpit/Scripts/ImGui.lua`, `LuaImGui/`) | Out of scope. Offline harnesses (T-4, T-7) and `dcs.log` cover debugging without DCS-side UI. |
| EFM data-bus device (`EFM_Data_Bus.lua`) | Covered: our EFM and Lua share cockpit parameters (`Params.h`) directly. |
| `Config/config.lua` (user config file) | Covered by IN-8 (options page) if needed. |
| Analog gauges (ADI etc.) | Out of scope: the Su-57 cockpit is glass. |

---

## Test rounds (the user runs DCS; the developer never launches it)

"Automated" means **the user runs** `SU57_EFM/tools/dcs_autotest/run_autotest.ps1` and sends back the
`analyze.py` output. Every check names a prepared mission from ME-3 or the autotest; no hand editing in the ME.

| Round | Prepared offline first | Checked in DCS | Time |
|---|---|---|---|
| **1a: load and look** (one DCS start) | T-3, T-4 (step 0 included), AV-11 dump device (dev flag), ME-7 `net_animation`, ME-10 Tasks trim, ME-3 mission (1) options preset, T-5 checklist | **Automated (user runs the autotest):** the AV-11 dump read-out; a `dcs.log` check for sensor, `db_units` and Lua errors (IN-9 load part); ME-2 options read back (each device logs the option values it read at `post_initialize`, behind the dev flag). **By eye, in the options-preset mission:** EX-4 menu art, EX-3 LODs (F2 zoom out), CP-3 near clip, IN-4 controls indicator (RCtrl+Enter), IN-2 radio keys (RCtrl+H / RShift+H), EX-2 gear doors (gear cycle on a hot air start), ME-2 options visible in the cockpit | ~20 min |
| **1b: scenarios** | ME-3 missions (2) tanker, (3) SAM lane, (4) bay release, (5) AI vs AI | EW-1 / EW-2 / EW-3 / AV-2 (SAM lane: symbol side, LOCK / LAUNCH, CM AUTO); W-1 / EX-2 bay release against the drone; FM-9a tanker hookup from pre-contact, with CM-1 radio menu in the same mission (tanker, AWACS, ATC, wingman); IN-9 / ME-4 AI Su-57 engages (Tacview) | ~40 min |
| **1c: optional** (only with the hardware) | – | IN-3 VR grips (VR headset), IN-7 toe brakes (pedals), ME-7 multiplayer (second client or server) | as available |
| **2** | T-6 (before IN-6); EN-8 + EN-3 + FM-3 + FM-4 (one DLL build, T-4 green with no parameters set); IN-6; HUD-2, HUD-3, HUD-4; W-7 + HUD-9a; EW-4. Missions: Cold Start and Runway Takeoff IA (starts), Free Flight (HUD), BFM vs F-15C (gun, R-73 tone and seeker), SAM lane (RWR tones) | Autostart; cold, hot and air starts; switch effects; HUD ladder, FPM, weapon block, gun pipper; R-73 tone and circle; RWR tones | 1 session |
| **3** | T-7 (before AV-8, W-3); AV-4 NAV + AV-14 SA page (pure-Lua unit test first); W-2 bombs + strike tasks + strike mission; HUD-8 CCIP; FM-6 failures + AV-8 with a failures mission (ME failures preset at minute 1); FM-13 seat test (two starts) | Navigation to waypoints (Free Flight route), bomb loads and CCIP accuracy (strike mission), failures, ejection | 1 session |
| **4** | CP-7 switch batch, together with its consumers: FM-7 autopilot, FM-9b probe, EW-7 ECM, EN-4 bingo, which ship key-only in round 3 or later | New switches have hints and act; the autopilot, probe and ECM work from the switches | 1 session |

Anything AV-11 unblocks (radar, MAW, altimeter, transponder) is planned after round 1a, once the dump is read.

## Next: what the real Su-57 has and the mod does not (added 2026-12-25)

From a comparison of published Su-57 weapons and systems with the mod. The full weapon list is not public and sources
disagree on some loads. Items that are already built but untested stay in `docs/TEST_CHECKLIST.md`; rounds 10 and 12
come first, because the new weapons use the same launch code.

1. Test 0.13.0 to 0.15.0 (rounds 13 to 15).
2. Open: player aiming of TV, laser and satellite weapons (rest of W-10), own models W-15 to W-18, AV-17 several targets at
   once, EW-10 laser turrets, EW-12 disposable jammers, AV-18 targeting pod, AV-19 thermal camera.
3. Later: W-20 S-71K and Grom-E1.

Sources: [export weapon list, Asian Defence Journal](https://adj.com.my/2026/08/04/rosoboronexport-present-latest-missile-for-su-57e/),
[Wikipedia, Sukhoi Su-57](https://en.wikipedia.org/wiki/Sukhoi_Su-57),
[Dubai Air Show 2025, The News Mill](https://thenewsmill.com/2025/11/russia-displays-su-57e-aerobatics-introduces-new-defence-systems-at-dubai-air-show-2025/) (Grom-E1),
[Butowski 2018](https://www.scribd.com/document/401327736/Su-57-Piotr-Butowski) (101KS-N status).

## Next 10 (2026-12-11 list, all built)

1. **T-3 Lua check gate.**
2. **T-4 fmsim regression gate**, starting with step 0: rebuild and rerun fmsim to refill the empty
   `summary.txt`.
3. **AV-11 device dump, ME-7 `net_animation`, ME-10 Tasks trim.**
4. **ME-3 prepared missions and the T-5 checklist, then test rounds 1a and 1b** (1c when the hardware is
   available).
5. **EFM wiring pass with inverted-sense parameters:** EN-8 autostart sync, EN-3 `ENG_FUEL_CUT_L/R`, FM-3
   `FCS_TVC_OFF`, FM-4 pedal and trim export. Plus T-6, then IN-6 bindings.
6. **HUD-2 Pitch ladder and FPM.**
7. **HUD-3 Weapon status and HUD-4 gun pipper** (the stock `WS_GUN_PIPER_*` first).
8. **W-7 R-73 seeker tone and HUD-9a seeker cue** (siblings).
9. **EW-4 RWR audio.** Round 2 tests items 5-9.
10. **AV-4 Waypoint navigation**, with its pure-Lua bearing / range unit test.

Next in line (round 3): AV-14 SA page, T-7 harness, W-2 bombs, HUD-8 CCIP, FM-6 failures and AV-8 caution list,
FM-13 ejection seat, then PK-1 and PK-2. Round 4: CP-7 with its consumers. **PK-3 (licence audit) must be done
before any public share**, whatever the order above.

---

## Critic responses (round 1)

I verified each claim in the files before applying it.

**Accepted as stated**

- **Facts:**
  - 35 clickables (37 `elements["PNT…"]` lines, 2 of which only patch `.sound` / `.arg_lim`).
  - 4 payloads.
  - No `net_animation` in `SU57.lua`.
  - The Encyclopedia PNG and TXT exist.
  - The `WS_IR_MISSILE_*` and `WS_GUN_PIPER_*` parameters, `set_ECM_status`, `ed_fm_on_planned_failure`
    and `return 1000.0` all exist in the A-4E-C at the cited lines.
  - The candidate classes are listed in A-4E-C `dump_device.lua` at the cited lines.
  - The `Tasks` / payload mismatch, `mfi_common.lua:18 % 4`, the horizon on `FM_ROLL` / `FM_PITCH`, and
    `Missions/EN/Training/lessons.lua` and `comm.lua` in the A-4E-C are all real.
- **Status corrections:** sounds, liveries, kneeboard and panel backlighting are now `done`. Backlighting was
  in the original "confirmed" list, and I had wrongly left it built-untested.
- **Structure:** merges, splits, the Dep. and Done-when columns, the test rounds and the next-10 reorder are
  applied.

**Accepted with changes**

- **M5 autostart:** autostart is *not* missing. The FM implements it (`EFM.cpp` `EnginesOn` → `s.autostart`,
  bound to RShift+Home; the critic's LWin+Home is not our binding). The real gap is that the cockpit switches
  do not follow. That gap becomes **EN-8**, and it matters more than the critic said: once EN-3 makes the DLL
  read the switches, an unsynced autostart would flame the engines out. EN-8 is therefore ordered before EN-3.
- **ME-7 arg list:** the critic's list (gear, surfaces, 26/27, nozzles, 22, 38, lights) comes to 33 args.
  The A-4E-C comment says the limit is 32, so AB args 28/29 are dropped; they drive no mesh.
- **W9 / EW-8:** listing a class in `dump_device.lua` only shows that the class exists, not that a mod can
  create it with useful arguments. That was the state before 0.10.0, which builds both from the DLL.
- **W-2 stock file:** named as `MissionEditor/data/scripts/UnitPayloads/Su-34.lua`, marked *(path to
  verify)*. I cannot see the user's DCS install, and the repo only records that the CLSIDs came "from the
  Su-34 / MiG-29 in this DCS install".
- **W-7 / HUD-9a priority:** P1, but feasibility stays **Med** until one round-2 test shows the stock R-73 on
  our pylons drives the parameters. The A-4E-C uses AIM-9s, and its `weapon_system.lua` is a much larger
  device.
- **EW-7 ECM:** feasibility High for the toggle itself. Whether it changes AI behaviour against an EFM mod is
  unproven, so the done-when uses a Tacview comparison.

**Not adopted**

- **M7 INS alignment, OBOGS, anti-skid / NWS mode:**
  - INS alignment is folded into AV-10 as P3.
  - OBOGS is wishlist (AV-16).
  - An anti-skid / NWS mode switch adds nothing yet: anti-skid is always on (`ED_FM_ANTI_SKID_ENABLE` returns
    1), and NWS authority already blends with speed (`steerAngle`).
- **P2 "push down PK-1":** done. **PK-3 stays P1** but is gated on "before any public share" rather than given
  a next-10 slot.

## Critic responses (round 2)

I verified each claim before applying it.

**Accepted as stated**

- **T-4 (findings 1 and 3):** DESIGN_REPORT §6 records 9.5 g with 5 % overshoot (:148), so my 9.0 ±0.2 would
  have failed today's code. All values are now taken literally from §6, each with its fmsim case name from
  `sim.cpp:249-256`. `out/summary.txt` is indeed 0 bytes, so step 0 (rebuild and rerun) is added.
- **Inverted-sense parameters (finding 2):** `Param::get()` returns 0 for an unset parameter (`Params.h:9`
  offline, `:22` in DCS), and fmsim writes only `FCS_MODE`. "Unset counts as ON" was impossible as written.
- **Citations (findings 5 and 6):**
  - The A-4E-C `:82-83` bindings are throttle-rate keys; the gamepad modifiers are at `:677-680`. Fixed.
  - The `SU57.lua:132-134` comment ties the old assert to the missing `pilot_name` together with seat 17 /
    canopy 41. FM-13 now uses one-variable tests.
- **Dependencies (findings 7 and 8):**
  - T-6 is scheduled in round 2 prep, and T-7 in round 3 prep.
  - AV-4's offline check is now a standalone Lua unit test.
  - CP-7 is decoupled: features ship key-only, and the switch batch is built in round 4 with its consumers.
  - HUD-9a is a sibling of W-7.
- **Round 1 (finding 10):** split into 1a load-and-look, 1b scenarios and 1c optional hardware, with prepared
  missions and the automation phrased as "the user runs the autotest".
- **Smaller findings:**
  - ME-7 notes that the light args are already covered by `lights_data` and reserves a chute slot.
  - The T-5 lines list mission, keys, expected result and what to send back, plus a bug-report note.
  - ME-10 states that breaking existing CAS / SEAD missions is acceptable at 0.x.
  - A second-map Instant Action is optional in ME-3.
- **Statuses (finding 4):** done statuses cite *user, chat 2026-12-11*, and a note says README lags.

**Partly accepted**

- **Finding 2, "this also removes the EN-8 race":** it removes the *start-up* race only. After a cold-start
  autostart the Lua switches are still OFF, so Lua would write `ENG_FUEL_CUT` = 1 and stop the engines that
  autostart just lit. EN-8 therefore stays a dependency of EN-3. I chose inverted sense over a `LUA_READY`
  handshake: it needs no extra state, and fmsim stays correct without any Lua.
- **ME-2 read-back:** the autotest hook runs in the GUI environment, not in the cockpit Lua. So the read-back
  works by having each device log the option values it read at `post_initialize`, behind the dev flag, and
  `analyze.py` reading `dcs.log`.

## Build notes 2026-12-11 (0.3.0, "implement the rest")

- **FM-7** lives in `EFM.cpp` `autopilot()`, which feeds a load-factor and roll-rate command to the FCS, so all
  FCS limits still apply. The cockpit side is `Systems/flight_aids.lua` (device 17, `FLIGHT_AIDS`), not a separate
  `autopilot.lua`. The same device handles the drag chute, radar altitude and bingo. Keys follow the DCS Su-27:
  A, H, Backspace, LAlt+0.
- **FM-5**: the FCS gets the remaining control power and feeds forward the rolling moment from a one-sided
  stabilator or flaperon loss. fmsim: 9.6 g and 0.2 deg/s roll with the left stabilator gone.
- **FM-6** ids: ENG_L, ENG_R, GEN_L, GEN_R, HYD, FCS, GEAR, PITOT. Each is exported as `FM_FAIL_*` and shown on the
  CAUT page.
- **AV-5** uses the FM's own height above terrain and objects (`ed_fm_set_surface`), exported as `FM_AGL`.
- **AV-6** reads the map's `Beacons.lua` (localizer and glideslope records) instead of `avILS`. The localizer is
  picked automatically with the gear down; no frequency tuning. Pure maths in `nav_math.lua`, tested in
  `nav_test.py` against Batumi RWY 13.
- **HUD-5** heading tape clips to its own stencil window (a second mask level). Speed and altitude tapes are still
  open.
- **T-7** (offline cockpit harness) is still open. W-3 and AV-8 were built without it, and need the DCS test.
- **Su-35 reference**: examined 2026-12-11, see the next section.

## Su-35S community mod (Codename Flanker, v2.0.37b): what it shows us (2026-12-11)

Downloaded with the user's go-ahead (Google Drive mirror 3 of the forum post, 2.1 GB) and kept outside the repo.
It has no licence, so it is a **pattern reference only**: no files, code, sounds or textures are copied.
- **Architecture:** it builds on the Flaming Cliffs Su-33 (`Config.lua`: `old = 4`, `is_FC3 = true`). The radar,
  weapons and much of the avionics come from FC3, so DCS needs the Su-33 installed. It adds its own flight-model DLL
  (`SU35FM.dll`, closed) and about 330 plain Lua cockpit scripts. The aircraft definition, pylons, sensors and
  autopilot are compiled Lua bytecode, so their numbers can't be read.
- **ILS:** its `Nav/ils.lua` treats the beacon `direction` as the bearing from the localizer out to the aircraft
  on the approach. That matches our `NAV.ils` convention (AV-6), an independent cross-check.
- **RWR:** the same four 45 / 135 deg antennas as ours. The MFD symbol rotates by minus the azimuth, but the
  rotation sign is itself unverified, so EW-3 still needs the DCS test.
- **Features it has that we didn't: all built in 0.4.0 (built-untested, see CHANGELOG.md), in our own form:**
  - a mod options page (`Options/options.dlg`, DCS Options > Special): cockpit language, ECM type and
    countermeasure programs. For us that would be EW-6 and ME-5 on an options page instead of the ME;
  - voice warnings in Russian and English (stall, g / AoA limit, fire, bingo, fuel 1500 / 600, gear, canopy,
    drag chute, hydraulics or FCS failure). SN-4's voice part (wishlist) would need our own licence-clean
    recordings;
  - engine windmilling after a flameout (their 2.0.35);
  - ejection on a long press (2.0.37);
  - text messages on system failures (2.0.30): we could print FM-6 failures with `print_message_to_user`;
  - an HMD, a map page and training missions.

  Our versions differ in places:
  - the map is our own vector situation map, not ED's A-10C chart tiles, which the Su-35S uses;
  - voice: our own phrases from a speech synthesiser (`tools/sounds/make_voice.py`). Release needs the eSpeak NG
    build; the Windows-voice build is for local testing only;
  - options page: no cockpit-language switch, because our cockpit has one language.
- **Already adopted:** a repaired jet gets a packed drag chute (their 2.0.35 fix; `ed_fm_repair`).
