# Su-57 test checklist

This is the list of things to check in DCS. The roadmap item IDs (in brackets) point to
[FEATURE_ROADMAP.md](FEATURE_ROADMAP.md). The missions are in **Instant Action → Su-57**. Those named
"Test" (Options Preset, Bay Release, AI vs AI) are in `docs/test_missions/`: open them in the mission editor. Tick a line when it works; when it doesn't, note what you saw.

## How to report a problem

For each failed line, send:
- the line's ID (for example **1a-4**)
- what you saw, and a screenshot if it's visual
- `dcs.log` from `%USERPROFILE%\Saved Games\DCS\Logs\dcs.log`

DCS overwrites `dcs.log` on the next start, so copy it before you start DCS again. For flight or weapon problems, a
Tacview file helps too.

---

## Round 1a: load and look (one DCS start, about 20 minutes)

**Before you start (optional, for the device research):** open
`Saved Games\DCS\Mods\aircraft\SU57\Cockpit\Scripts\dev_flags.lua`. Set `SU57_DEV_DUMP = true` and
`SU57_DEV_LOG = true`. If DCS then crashes when the mission starts, one of the listed classes is to blame. Remove
the last class from `SU57_DEV_DUMP_CLASSES` and try again. Set both back to `false` afterwards.

| ID | Mission | Do this | Expected | Send back |
|---|---|---|---|---|
| 1a-1 | – | Start DCS and look at the module list and the loading screen [EX-4] | Su-57 tile and loading picture, not a stock jet | screenshot if wrong |
| 1a-2 | Test – Options Preset | Look at the up-front display (the screen under the HUD) [ME-2] | `КАН 05` and `255.500` | screenshot |
| 1a-3 | Test – Options Preset | Look at the panels (it is dusk) [ME-2] | Panel legends glow without touching the lighting knob | – |
| 1a-4 | Test – Options Preset | Open the MFI EW page [ME-2, EW-2] | Countermeasures program shows **AUTO** | screenshot |
| 1a-5 | Test – Options Preset | RCtrl+H twice, then RShift+H once [IN-2] | Channel 06, 07, then 06; the КАН knob turns with it | – |
| 1a-6 | Test – Options Preset | RCtrl+Enter, then move the stick and throttle [IN-4] | The controls indicator follows | – |
| 1a-7 | Test – Options Preset | Lean the head towards the canopy and the side panels [CP-3] | The canopy glass and frame are not cut away close to the eye | screenshot if wrong |
| 1a-8 | Runway Takeoff | Take off, raise the gear (G), F2 external view, lower the gear again [EX-2] | Gear doors open and close with the gear | – |
| 1a-9 | Runway Takeoff | F2 view, zoom out slowly with the mouse wheel to a few km [EX-3] | The model switches detail without holes or pop-in | – |
| 1a-10 | Runway Takeoff | Look at the HUD in flight [HUD-1] | Speed, altitude, Mach, G, AoA, heading and horizon line read sensibly | – |
| 1a-11 | – | After quitting: if you turned the dev flags on, send `dcs.log` [AV-11, ME-2, IN-9] | Lines starting `SU57_DUMP` and `SU57_DEV` | `dcs.log` |

**Optional: automatic run.** In PowerShell, run
`powershell -File SU57_EFM\tools\dcs_autotest\run_autotest.ps1`. It starts DCS, flies a scripted test, closes
DCS and prints a summary. That summary includes the `SU57_DUMP` / `SU57_DEV` lines when the dev flags are on.
Send the printed summary.

## Round 1b: scenarios (about 40 minutes)

| ID | Mission | Do this | Expected | Send back |
|---|---|---|---|---|
| 1b-1 | SEAD vs SA-6 | Fly north towards the SAMs; open the MFI EW page [EW-1, IN-9] | Threat symbols appear ahead; turning left moves them to the right | screenshot of the EW page |
| 1b-2 | SEAD vs SA-6 | Keep flying until they launch [EW-2] | Countermeasures dispense by themselves (AUTO is preset) | Tacview if no chaff |
| 1b-3 | Test – Bay Release | Select an R-77, lock the drone, fire; watch in F2 [W-1, EX-2] | Bay door opens, missile drops and flies, door closes | screenshot or Tacview |
| 1b-4 | Air Refuelling | Radio menu (`\`), ask the tanker for fuel, move forward into contact [FM-9a, CM-1] | Tanker accepts contact; `ТОПЛ` (fuel) on the up-front display rises | what the tanker said, `dcs.log` |
| 1b-5 | Air Refuelling | Try the radio menu items: wingman (none here), ATC, tanker [CM-1] | Menu opens; tanker replies | screenshot of the menu |
| 1b-6 | Test – AI vs AI | Watch with F2 / F6 / F10 [IN-9, ME-4] | The AI Su-57 finds the F-15, fires (bays open), and DCS stays stable | `dcs.log`, Tacview |

## Round 1c: optional (only with the hardware)

| ID | Needs | Do this | Expected |
|---|---|---|---|
| 1c-1 | VR headset | Reach for the stick and throttle [IN-3] | The VR hands grip them |
| 1c-2 | Toe-brake pedals | Bind the pedals' brake axes; taxi and press each [IN-7] | Each pedal brakes its own wheel |
| 1c-3 | Second PC or a server | Fly together; watch the other jet [ME-7] | Its gear, doors, nozzles, canopy and lights move |

---

## Round 2: switches, HUD, weapons, tones, navigation (one session, about 45 minutes)

| ID | Mission | Do this | Expected | Send back |
|---|---|---|---|---|
| 2-1 | Cold Start | Battery, APU, pumps and masters ON, start both engines [EN-3] | Engines start as before | – |
| 2-2 | Cold Start | With both running, set Fuel Pump L OFF, then ON and restart L [EN-3] | Left engine winds down; right keeps running | – |
| 2-3 | Cold Start (fresh) | RShift+Home, wait; then RShift+End [EN-8] | Battery, pumps and masters flip ON and both engines stay lit; after RShift+End pumps and masters go OFF | screenshot if a switch stays OFF |
| 2-4 | Ready on the Ramp | APU switch ON, then OFF [EN-8] | APU spools down when switched off (it used to stay on) | – |
| 2-5 | Free Flight | MFI FLT page; TVC switch OFF; pull hard at 400 km/h [FM-3] | "TVC OFF" on the page; nozzles stay straight in the F2 view | – |
| 2-6 | Free Flight | RCtrl+Enter; press Z / X and trim keys; look at the pedals [FM-4] | Rudder bar moves; pedals move; FLT page TRIM values change | – |
| 2-7 | Free Flight | Climb and dive; roll [HUD-2] | Pitch rungs every 5°, dashed below the horizon, they line up with the real horizon; numbers read correctly | screenshot |
| 2-8 | Landing | Look at the flight-path marker on final [HUD-2] | Circle with wings sits on the runway aim point; at high AoA it stops at the edge with an X | screenshot |
| 2-9 | BFM vs F-15C | Master arm ON (LShift+A), AA mode (1) [HUD-3, W-7, HUD-9a] | HUD lower right: "R-73 2 ARM"; seeker growl in the headset; circle on the HUD | – |
| 2-10 | BFM vs F-15C | Point the nose at the F-15 [W-7, HUD-9a] | Tone rises to the lock tone; small circle appears; the circle sits on the F-15 (if it is mirrored left/right, tell me) | screenshot |
| 2-11 | BFM vs F-15C | GUN mode (C), track the F-15 and fire [HUD-4] | A ring with a dot moves with your turn (DCS pipper). If it sits fixed below the nose, DCS gave no pipper (fallback) | screenshot |
| 2-12 | SEAD vs SA-6 | Fly towards the SAMs [EW-4] | Two pings per new emitter; pulsed tone when locked; fast warble on launch | – |
| 2-13 | Free Flight | MFI page key until NAV; turn the ТЧК knob (left knob under the HUD) [AV-4] | Steerpoint, bearing, range, time and turn change; the tick under the HUD heading points the way; the up-front display shows НАВ ТЧК and range | screenshot |
| 2-14 | any | Look for new bindings in Options → Controls → Su-57: fuel pumps, gear lever, parking brake, lights, TVC, HUD brightness, warning test, steerpoint [IN-6] | Each listed | – |

## Results 2026-12-11 (first pass)

Passed: round 1a and 1b except the two lines below; 2-1 to 2-3, 2-5, 2-6. Not run: round 1c, 2-8 to 2-14.

| ID | Report | Finding | Status |
|---|---|---|---|
| 1a-6 | Controls indicator bound twice | DCS's common keyboard file binds RCtrl+Enter to its own "Show controls indicator"; the Su-57 binds the same key to its indicator | Fixed: the stock entry is dropped from the Su-57 keyboard profile (`Input/Su-57/common_bindings.lua`) |
| 2-4 | APU shows 1 % | The ENG page printed the FM's 0..1 value as a whole number, so full RPM read "1" | Fixed: page shows `APU_PCT` (0-100) |
| – | Radio line over the MFI page labels (screenshot) | Leftover from before the up-front display showed the radio | Fixed: removed from the MFIs |
| 1b-3, 2-7 | Jet rolls / turns by itself after an air start | Track: no input, AoA 0 → 18°, sideslip −4°, roll left up to 50°/s, crash at 41 s, on the 10th spawn of a DCS session. Trace on a fresh DCS start (2-R): level for 20 s. Cause: the DLL stays loaded between missions, DCS does not call `ed_fm_repair` on a respawn, and our `ed_fm_release` only reset the controls, so damage from earlier flights (wings, fins, engines), the last FCS surface positions and the strut compressions carried over. Wing damage alone reproduces the left roll offline. | Fixed: full reset on release (as the A-4E-C) and a damage / state reset at every spawn; fmsim gate checks a respawn after damage |
| 2-R trace | DCS mass 18.6 t with 5.2 t of fuel | DCS does not count the internal fuel; the FM only reported fuel burnt, so the jet flew ~5 t light | Fixed: the fuel loaded is reported to DCS as a mass change (as the A-4E-C) |

### 2-R2: re-check (5 minutes)

1. In one DCS session, fly **BFM vs F-15C** until the jet is hit or crashes.
2. Then start **Su-57 Caucasus Free Flight** and keep hands off for 20 seconds: it must stay level.
3. Tell me when done: I read `Saved Games\DCS\Logs\su57_fm_trace.csv` (mass should now be about 23.8 t) and the track.
4. Then continue round 2 from 2-7.

Result: the jet no longer turns by itself. The trace showed 23.3 t (fuel now counted). The slow right roll after 15 s in that flight was battle damage: `debrief.log` has an AIM-9M hit at 14.6 s, and the FCS trims the damaged wing from that moment.

## Results 2026-12-11 (second pass)

| ID | Report | Finding | Status |
|---|---|---|---|
| 2-7, 2-8, 2-11, 1b-3 | Ladder off the horizon and jumping; no FPM; no gun pipper; seeker circle vanishes on lock | One cause for all four. The HUD draws in milliradians, but DCS's move controllers work in base units (radians). So the ladder moved 17 rad per degree of pitch, and every symbol moved by a non-zero value (FPM, pipper, locked seeker circle) was thrown off the glass. Symbols at 0 (seeker before lock) looked fine. | Fixed: moves use radians (`display_elements.lua` moving_group, `HUD_page.lua`) |
| 2-7 | Ladder "steps" | Rungs popped in and out at ±7° from the current pitch | Fixed: the ladder is clipped to the glass with a stencil mask (as the F/A-18C / A-4E-C), so rungs slide off the edge smoothly |
| 2-11 | Space does not fire the gun | Weapon release did nothing in GUN mode | Fixed: Space in GUN mode with master arm ON pulls DCS's gun trigger (commands 84/85, as the A-4E-C); LAlt+Space still works in any mode |
| 2-5 | Nozzles never move with TVC ON | The FCS gave the nozzles only what the tail surfaces could not do, so in normal flight they stayed at 0° (trace: 0.0° the whole flight), and on the ground they were held below 50 m/s | Fixed: nozzles fly 30 % of the pitch / yaw demand and follow stick and pedals on the ground; fmsim gate still passes |
| 1b-3 | Bay missiles outside the doors / too big | The model is real size (20.1 m), but the main bays were 2.4 m long (an R-77 is 3.6 m), flat panels on the skin with no cavity, and the stations sat at the skin | Fixed: two tandem main bays 3.9 m long with real cavities, side bays in wing-root fairings (3.1 m), stations recessed inside; doors closed = nothing shows (checked in a Blender render with missile-sized proxies) |

### 2-R3: re-check (10 minutes)

1. **Free Flight**: climb, dive and roll. The ladder should move smoothly, stay on the glass and line up with the real horizon. **If it tilts the wrong way when you roll, tell me** (one sign to flip). FPM below the waterline by the AoA.
2. **Landing**: FPM on the aim point.
3. **BFM vs F-15C**: R-73 lock (circle stays and sits on the F-15); GUN mode (C), master arm ON, Space fires **in the air**, pipper visible. (From 0.3.0 the weapons are safe with weight on wheels: the HUD shows SAFE GND.)
4. F2 view: nozzles move with the stick, TVC ON, on the ground and in flight; bay doors open with the missiles inside. **If a missile pokes through a closed door, tell me which station.**

## Round 3: 0.3.0 flight aids, failures, landing (one session, about 40 minutes)

The new keys are on kneeboard page 5. Default keys: A, H, Backspace, LAlt+0 (autopilot), P (chute), E (ECM).
If a key does nothing, check Options > Controls > Su-57 for a clash with a key you set yourself.

| # | Mission | Do | Pass when |
|---|---|---|---|
| 3-1 | Free Flight | At about 6000 m and 900 km/h, level, press **H** | "AP ALT" on the HUD; altitude stays within about 15 m for a minute. Move the stick: AP drops out with a three-beep tone, "AP OFF" amber on the CAUT page for 5 s |
| 3-2 | Free Flight | Bank 30 deg, press **A**; then roll inverted (about 120 deg) and press **Backspace** | A: holds the bank and pitch. Backspace: rolls upright, levels off, then "AP ALT" |
| 3-3 | Free Flight | Look at the HUD top and the lower right | Heading tape slides smoothly, numbers in tens (09 = 090), clipped at its ends; "R" radar altitude appears below 1500 m above the ground |
| 3-4 | Landing (Batumi or any ILS runway) | Gear down on approach | AoA bracket left of the FPM (FPM centred at about 13 deg AoA); ILS bars and "ILS" with range in km; bars centre when on the localizer and the 3 deg glide path. **If the bars move the wrong way, tell me which one** |
| 3-5 | Landing | After touchdown below 300 km/h press **P**, press again when slow | Chute appears behind the tail and slows the jet; the second press drops it. A chute released above 330 km/h tears off at once |
| 3-6 | Free Flight with failures (ME: Failures tab, set ENG_L, HYD, GEN_L at minute 1) | Fly 2 minutes | Master caution, warning tone (red ENGINE L FAIL on the CAUT page) until Master Caution is pressed; HYDRAULICS and GENERATOR L amber; left engine winds down |
| 3-7 | Free Flight (ME: Additional Properties, Bingo fuel 5000 kg) | Burn fuel below 5000 kg | "BINGO" on the HUD, BINGO FUEL on the CAUT page, one chime |
| 3-8 | Any, on the ground | Master arm ON, Space | Nothing fires; HUD "SAFE GND". In the air it fires |
| 3-9 | BFM | Press **E** | "ECM" on the HUD and "ECM ON" on the CAUT page. Note if the F-15's missiles behave differently (Tacview) |
| 3-10 | BFM | Get a stabilator shot (or note any hit) | The jet stays controllable; CAUT page / damage behaves sensibly. Report what you see |
| 3-11 | ME start options | Additional Properties: TVC OFF, HUD declutter | At spawn the TVC switch is off and the HUD is decluttered |

## Round 21: 0.21.0 menus, options, hints, manual (one session, about 30 minutes)

| ID | Where | Do this | Expected |
|---|---|---|---|
| 21-1 | Main menu | Look at the Su-57 picture, the loading screen and the encyclopedia entry | The current model in all of them |
| 21-2 | Options > Special > Su-57 | Look at the page, change each option once, restart the mission | Two columns, nothing overlaps or is cut off; the change works |
| 21-3 | Options > Gameplay | Set Avionics Language to English, leave Cockpit language "As set in DCS" | HUD, displays and compass letters are English; back to native: Russian |
| 21-4 | Any mission | Hold the mouse over switches on both consoles | Name and positions, for example "…, ON/OFF" |
| 21-5 | Ready on the Ramp | Press `Space` | "Weapons are locked while the jet is on the ground" |
| 21-6 | Cold Start | Press the right start button (`RCtrl+Home`) with everything off | A line that names what is missing |
| 21-7 | Options > Special > Su-57 | Switch off hints, assistant and automatic pages | No lines, no suggestions, the right display keeps its page |
| 21-8 | Instant Action, Training | Read the lists, start each new name once | Clear names, lessons 01 to 14 in order |
| 21-9 | Kneeboard | Go through all pages | 11 pages, readable; the last one is your route |
| 21-10 | Mission editor | Look at the loadouts and the aircraft options | Names say what is carried and where; AI-only ones say so |
| 21-11 | DCS in Russian (if you use it) | Controls, options, hints, tooltips | Russian text |

## Round 20: 0.20.0 corrected exterior, swing-out side launcher (about 10 minutes)

| ID | Do this | Pass when |
|---|---|---|
| 20-1 | Load R-73 or R-74M2 in the side bays, open them with LCtrl+LShift+B, look from the front below (F2) | The door swings down at the inner edge, then the rail swings the missile out. The missile stays on its rail |
| 20-2 | Fire a side bay missile, watch from outside | It starts from the swung-out rail and not from inside the closed fairing; it does not hit the door |
| 20-3 | Release a store from the rear main bay | It leaves the bay without touching the airframe |
| 20-4 | Gear up and down on F2 | Wheels and legs pass the doors, nothing sticks out with the gear up |
| 20-5 | Move stick, pedals and flaps on the ground (F2) | Every surface turns on its own hinge line, no gaps or overlaps with the wing |
| 20-6 | Full afterburner on F2 | Flame starts at the nozzle exit |
| 20-7 | Compare the default and the pixel grey livery from below | Bare metal cowls on the default, painted cowls on the pixel grey jet |
| 20-8 | Fly by at some distance (LOD change) | The shape does not jump |
| 20-9 | Look into the intakes on the ground, then above Mach 2 (F2) | Ramps lie flat on the ground and hang down at Mach 2, nothing pokes through the walls |
| 20-10 | Load R-77M on stations 3 and 10, drop tanks on 2 and 11, taxi, take off, fire and jettison | Nothing touches the ground, the gear doors or the bay doors; the tanks' fuel is used first |
| 20-11 | Full stick and pedal on the ground, look at the nozzles from behind | They swing behind the fixed collar without gaps and without touching the tail |
| 20-12 | RAlt+` in flight, wait ten minutes, look at the NAV page; press it again | NO SATELLITE shows and the steerpoint is off by about 0.3 km; the error is gone seconds after switching on |
| 20-13 | Position lights at night | Red and green sit on the wing's leading edge, white on the left fin |

## Round 19: 0.19.0 pylons, bays, flame, cockpit from outside (about 10 minutes)

| ID | Do this | Pass when |
|---|---|---|
| 19-1 | Mission Editor, loadout screen, turn the model around | Weapon bays are open. The front of every wing pylon is behind the leading edge |
| 19-2 | Load R-73 in the side bays and R-77 in the main bays, start a flight, look from below (F2) | Doors are closed and no missile sticks out |
| 19-3 | LCtrl+LAlt+B, then RAlt+B, LCtrl+LShift+B and the switch ОТСЕКИ on the left forward panel | Bays open and stay open, HUD shows BAY OPEN, the same key closes them |
| 19-4 | Open the main bays by hand, release a store | It leaves at once and the doors stay open |
| 19-5 | Full afterburner on F2, pull hard and roll | One flame per engine, it swings with the nozzle, slightly see-through |
| 19-6 | Full afterburner at night, and an AI Su-57 with afterburner | Flame is visible on both, not too bright |
| 19-7 | Look through the HUD against bright sky and against ground | Glass has no strong colour, symbols are easy to read |
| 19-8 | F2, zoom to the cockpit from the front and the side | No hole ahead of the panel, dark parts look black or dark grey |

## Round 18: 0.18.0 horizon, heading, display brightness (about 10 minutes)

| ID | Do this | Pass when |
|---|---|---|
| 18-1 | Free Flight, look ahead, bank right 30 deg, then left, then pull up 10 deg while banked | The HUD horizon line and ladder lie on the real horizon all the time. The ball on the FLT page tilts the same way |
| 18-2 | Compare the HUD heading with the F10 map, turn right | Heading matches the map (magnetic / true may differ a few degrees) and the number grows in a right turn |
| 18-3 | FLT page: add power, speed up, climb | All needles turn clockwise and agree with the numbers. Knots option: the speed dial goes to 9 (900 kt) |
| 18-4 | TAC and NAV page with a steerpoint | Steerpoint, contacts and the course needle point to the right side. Autopilot route mode flies to it |
| 18-5 | Night mission | Displays start dim, the background is black and does not glow |
| 18-6 | RShift+= / RShift+-, RCtrl+RShift+M, and the right small knob at the lower centre of the display | All displays get brighter and darker evenly; the knob turns |
| 18-8 | Look at both display halves and the panel under the HUD | Every key and value has its label; the TAC page shows rings, own aircraft and route |
| 18-9 | Look ahead without head tracking, press LAlt+H twice | No helmet text over the panel; the key shows and hides it |
| 18-10 | Mirrors off in the graphics options | Black mirrors, no coloured noise. With mirrors on they show the view behind |
| 18-7 | HUD brightness knob or RCtrl+RShift+H | The HUD gets dimmer in steps instead of only switching off |

## Round 17: 0.17.0 playlist features (about 25 minutes)

| ID | Do this | Pass when |
|---|---|---|
| 17-1 | Start DCS | It starts. If it stops with an error, send `dcs.log` |
| 17-2 | Runway Takeoff, F2 from the side, pull back at about 150 km/h | The LEVCONs lift their front edge a little, then droop once the nose is up. The jet lifts off as easily as before |
| 17-3 | 400 km/h, pull hard and roll left and right, F2 from the front | The two LEVCONs move differently. The jet rolls cleanly and does not depart |
| 17-4 | Mission editor, Additional Properties, Engines = AL-51F1; fly at 11 km, full throttle without afterburner | "AL-51F1" on the ENG page; the jet settles near Mach 1.5 (1.3 with the AL-41F1) |
| 17-5 | Bay Release or a payload with bombs in all main bays, F2 from below, drop four | Only the front or only the rear doors open each time. STRS page shows FRONT and REAR |
| 17-6 | Switch the IRST off and on, F2 at the nose | The ball in front of the canopy turns its painted back forward, and back again |
| 17-7 | Fire the gun, F2 at the right LEVCON root | The cover turns away and shows the muzzle, and closes a second later. The muzzle flash sits there |
| 17-8 | Rearm window and EW page | 21 chaff and 21 flares, bars full. Dropping flares: they leave from the tail, two upwards, one downwards in turn |
| 17-9 | SAM Lane with CM on AUTO | Short programs, 3 chaff and 1 flare for each launch warning |
| 17-10 | BVR: lock, get locked, land | Top right of the right display: CLOSE IN, LAUNCH, BREAK LEFT / RIGHT, GEAR DOWN, DRAG CHUTE at sensible moments. Note any bad advice |
| 17-11 | Radar page: O, LShift+O; tactical page with a contact beyond 60 degrees to the side | O turns all marks amber. With L-band on an amber ring marked L appears at about the right place |

## Round 16: 0.16.0 nozzles and displays (about 15 minutes)

| ID | Do this | Pass when |
|---|---|---|
| 16-1 | Engines running on the ground, F2 from behind, move stick and pedals | Both nozzles follow the stick up and down, work against each other in roll, and swing with the pedals |
| 16-2 | Fly, F2: pull hard, roll, then very slow with high nose | The nozzles move visibly each time, most at low speed. The jet flies steadily, without shaking |
| 16-3 | Displays: go through all 8 pages on both sides (LAlt / RAlt + 1 to 8) | All text is there in the new typeface, nothing overlaps or is missing, the panels and pictures look clean. If letters are missing set mfi_font = false in features.lua and tell me |
| 16-4 | ENG or FLT page while moving the stick | The green rings move the same way as the nozzles outside |
| 16-5 | Cold start, take off, master arm on, off | The right display goes from engines to flight to stores and back. A page key you press stays until the next change |
| 16-6 | Get locked and shot at; fail a hydraulic system in the mission editor | A red or amber message appears at the top of every page. The right display changes to EW at the launch |
| 16-7 | Frame rate with both displays in view | Not noticeably lower than in 0.15.0 |

## Round 15: 0.15.0 S-70 wingman (about 15 minutes)

| ID | Do this | Pass when |
|---|---|---|
| 15-1 | Start DCS | It starts. If it stops with an error, set `s70_wingman = false` in `features.lua` and send `dcs.log` |
| 15-2 | Instant Action "S-70 Wingman", look right, then F2 to the S-70 | A grey flying wing with textures flies steadily; gear up, no missing-texture colours |
| 15-3 | Radio menu, F10 Other, S-70 Okhotnik, "Scout 30 km ahead" | It answers, flies ahead and circles there |
| 15-4 | Wait 2 to 3 minutes, then "Report contacts" | It calls new contacts by itself; the report lists them and marks them on the F10 map at the right place |
| 15-5 | F10 map: mark label with the text `S70`, then "Go to my map marker" | It flies there |
| 15-6 | "Join me" below 900 km/h | It comes back and flies to your right |
| 15-7 | Data link page while it scouts | Note whether its contacts also show on the data link (not known yet) |
| 15-8 | "Return to base", F2 | It lands at an airfield with the wheels on the ground, not in it |

## Round 14: 0.14.0 bombs, bays, jammer, strike weapons (about 40 minutes)

| ID | Do this | Pass when |
|---|---|---|
| 14-1 | Start DCS | It starts. If it stops with an error, set `strike_weapons = false` in `features.lua` and send `dcs.log` |
| 14-2 | Payload "Strike internal", steerpoint on a target, 3,000 m level, `7`, master arm, `LShift+V`, hold `Space` | Diamond on the target; steer until the vertical line is centred; the bay opens about 4 s before and one bomb hits within 50 m |
| 14-3 | Point the small HUD cross at a building, `V` | The diamond stays on that building; `LCtrl+V` removes it |
| 14-4 | As 14-2, but let go of `Space` before the drop | Nothing falls and the doors close |
| 14-5 | Payload "SEAD internal", external view, bays open, then launch at an active radar | Four missiles with folded fins, nothing through walls or doors; each drops clear before the motor lights |
| 14-6 | `LShift+E`, then let a SAM lock you | HUD `ECM AUTO`; the jammer comes on with the lock and goes off about 10 s after it |
| 14-7 | "Anti-ship: Kh-31A", radar in ground mode, lock a ship, launch | Hits the ship. Without a lock nothing leaves |
| 14-8 | "SEAD: Kh-31P", launch at an active radar | Hits the radar |
| 14-9 | "Cluster: RBK-500", dive with the pipper on vehicles | Bomblets cover the point |
| 14-10 | Editor: AI Su-57 with an "AI only" payload and an attack task | It attacks and hits |

## Round 13: 0.13.0 autopilot (about 20 minutes)

| ID | Do this | Pass when |
|---|---|---|
| 13-1 | Free flight with a route, `RCtrl+A` | HUD shows `AP RTE`; the jet turns to the steerpoint, climbs or descends to its altitude, then goes on to the next one |
| 13-2 | Let it pass the last steerpoint | Changes to `AP ALT`, wings level. It must not descend towards the landing airfield |
| 13-3 | `RCtrl+T`, then `RAlt+T` and `RShift+T` | HUD shows `AT` and the speed; the jet follows within about 10 km/h |
| 13-4 | Move a throttle lever | `AT` goes out and the engines follow the lever |
| 13-5 | About 20 km from a runway with ILS at 600 to 900 m, gear down, `RAlt+A` | `AP ILS`; turns onto the runway line, descends on the glide path, hands over at 60 m with a tone |

## Round 12: 0.12.0 engines, flame, controls, lessons (about 30 minutes)

First: Options > Controls > Su-57, each of your devices: *Reset category to default*. This removes your own changes there, and
without it DCS may keep the old layout.

| ID | Do this | Pass when |
|---|---|---|
| 12-1 | F2, look into the intake from the front, engines running and stopped | You see vanes, nose cone and fan blades, neither black nor glowing. The fan turns with the engine and stops with it |
| 12-2 | F2, look into the nozzle from behind, no afterburner | Turbine, cone and two rings are visible, no panel across the pipe |
| 12-3 | Full afterburner, day and night, from behind and from the side | (new flame in 0.15.1) White at the nozzle, then a lavender plume you can see through a little, soft bands, a long fading tail and no separate discs. The inside of the nozzle glows white-violet. Tell me if it is too weak, too strong, too long or too short |
| 12-4 | Controls screen, T.16000M and TWCS | Buttons and axes are filled as in section 11 of the manual, nothing red or marked with a warning |
| 12-5 | Fly with them: trigger, hat trim, mini-stick, paddles | Trigger fires, the hat trims, the mini-stick moves the radar cursor in the right direction, the paddles brake one wheel each |
| 12-6 | Keyboard: RShift+L, RShift+A, L, RCtrl+L, LAlt+1 to 8 | Battery, APU, panel light, navigation lights and display pages follow; the switches in the cockpit move |
| 12-7 | Training menu, lessons 4 to 14 | Each step appears when you did the one before. Tell me the lesson and the last text if one gets stuck |

## Round 11: 0.11.0 looks (about 10 minutes)

A screenshot of each step helps most. Compare in daylight and with a low sun, where relief and reflections show best.

| ID | Do this | Pass when |
|---|---|---|
| 11-1 | Mission editor, Su-57 payloads: put each own weapon on the wing | Each has its own new shape and stencils, hangs right under a pylon, no white or pink surfaces. An empty station has no pylon |
| 11-2 | F2 in flight, fire or drop everything from the wing | The weapon leaves the pylon cleanly. Tell me whether the empty pylon stays or disappears |
| 11-3 | F2, orbit the jet with the sun low | Panel joints and rivets have depth, the paint has a soft sheen that moves over the skin. Tell me if it is too shiny or still too flat |
| 11-4 | F2, zoom in on the canopy | Pilot, seat, displays and glare shield are there and nothing pokes through the glass |
| 11-5 | F1 cockpit view | No second cockpit or pilot in the view, nothing flickers |
| 11-6 | Bays open (F2) | Missiles sit inside, nothing passes through the doors when they are closed |
| 11-7 | Main menu with the Su-57 selected, start a mission | New background, loading picture, logo and red tile |
| 11-8 | Compare frames per second with 0.10.0, also with several Su-57 | No clear drop |

## Round 10: 0.10.0 missiles, sensors, tanks, campaign (about 60 minutes)

This round contains the riskiest parts of the mod, so test **one feature at a time**. The switches are in
`Saved Games\DCS\Mods\aircraft\SU57\features.lua`. First set all six to `false`, start DCS and see that the jet still flies.
Then set one more to `true` for each start, in the order of the table. If DCS crashes or stops loading, set the last one
back to `false` and send `dcs.log` (copy it before the next start).

New keys: LCtrl+D data link mode, LCtrl+O IRST on / off.

| ID | Switch | Do this | Pass when |
|---|---|---|---|
| 10-0 | all `false` | Start DCS, Free Flight | Everything as in 0.9.0. The tactical page shows no DATALINK or IRST state |
| 10-1 (**passed**) | `custom_missiles` | Start DCS, open the mission editor, Su-57 payloads | DCS starts. The list has R-77M, R-74M2, R-37M, Kh-58UShK. **This is the step most likely to stop DCS while loading** |
| 10-2 | " | Give the jet R-77M in the BVR mission, lock, fire | It drops, lights, flies to the target. Tell me the range at launch and whether it hits |
| 10-3 | " | R-74M2 against the BFM F-15C; Kh-58UShK in SEAD vs SA-6 | Seeker tone and hit; the Kh-58UShK needs an emitting radar on the EW page |
| 10-4 | `drop_tanks` | Two PTB-2000 on stations 3 and 10, fly, look at the engine page | DROP TANKS counts down first and the inner tanks stay full. Drop them: the total falls, the jet does not roll or jump |
| 10-5 | `ai_bay_doors` | Test - AI vs AI, F2 on the AI Su-57 | Its bays open for each launch and close about 2 s later |
| 10-6 | `missile_warning` | SAM Lane, and BFM (heat-seeking AIM-9: no radar warning) | MISSILE with the right clock position, tone, red arrowhead on the EW page. In CM AUTO flares and chaff leave late, not at launch |
| 10-7 | " | Fire your own missile | **No** warning for it |
| 10-8 | `datalink` | A mission with a friendly A-50 and enemies beyond your radar | Outlined symbols on the tactical page at the right place (compare with F10). LCtrl+D: ON, OFF, RCV |
| 10-9 | `irst` | BVR mission, radar off | Dashed amber lines towards the F-15s and crosses on the HUD that sit on them. If a cross is off, tell me by how much |
| 10-10 | all `true` | Campaign menu: Su-57 - Black Sea Shield, mission 1 | Listed and it starts. After the drone is down: message "Task done", and quitting gives 100 and opens mission 2 |
| 10-11 | " | Test - AI vs AI in Tacview | AI top speed and turn rate look like yours (roadmap ME-4) |
| 10-12 | " | Look at throttle, stick and consoles | Nothing floats, flickers or blocks a switch |

If the pages show N/A for data link, IRST or missile warning, DCS has been updated: tell me the version number.

## Round 9: 0.9.0 cockpit and displays (about 20 minutes)

| # | Mission | Do | Pass when |
|---|---|---|---|
| 9-1 | Free Flight | Start, look straight ahead | The HUD symbols sit in the HUD glass, the horizon line lies on the real horizon, and the head is not in the canopy. **If not, send a screenshot** |
| 9-2 | Free Flight | Look at the big display | The two halves meet without a gap. Dials, rings and attitude ball are drawn. **Pink or white squares mean a picture did not load: send dcs.log** |
| 9-3 | Free Flight | Bank and pitch, also inverted | The ball follows the horizon and stays inside its circle; the needles match the numbers |
| 9-4 | Ready on the Ramp | Click every page key below the display | The label above the key lights up and the page opens |
| 9-5 | Ready on the Ramp | Click all switches, left to right | Each moves, and its hint box sits on the switch |
| 9-6 | Any | Look at the up-front and right-console displays | Text is inside its boxes, nothing overlaps |
| 9-7 | Any, at night | Panel lights (ПОДСВ), flood light (ЗАЛИВ) | Legends glow amber and are readable; screens are not too bright |
| 9-8 | Any | Look at the mirrors, press M | They show the view behind and switch off |
| 9-9 | Any | Compare frames per second with 0.8.0 | No clear drop |

## Round 8: 0.8.0 exterior model and gear (about 15 minutes)

| # | Mission | Do | Pass when |
|---|---|---|---|
| 8-1 | Ready on the Ramp | F2 view | The jet stands level on its wheels: not sunk in, not floating, no bouncing |
| 8-2 | Ready on the Ramp | Taxi, brake, take off | Steers and brakes normally; the nose lifts at about 170 km/h. **Tell me if it tips or will not rotate** |
| 8-3 | Free Flight | F2 view, pull to high angle of attack; gear down and up | Leading-edge flaps and LEVCONs droop; the wheels fold away with nothing sticking out |
| 8-4 | Any | Look around the cockpit and at the canopy from outside | Frame lines up inside and outside; the glass is clear enough |

## Round 7: 0.7.0 axes, systems, cockpit, probe, lessons (one session, about 45 minutes)

**Results of the 0.6.0 flight (2026-12-12, from dcs.log and the track):** DCS starts, the bombs load and release (6-1 passed).
Three FAB-500 released with no hit recorded, so 6-3 is still open. The gun destroyed a truck.

| # | Mission | Do | Pass when |
|---|---|---|---|
| 7-1 | – | Start DCS | Starts normally, Su-57 is listed. **If not, send dcs.log** |
| 7-2 | Free Flight | Controls > Su-57 > Axis Commands; then move the stick | Pitch, Roll and Rudder show JOY_Y, JOY_X, JOY_RZ, and the jet follows the stick in the right direction |
| 7-3 | – | Bind Thrust (both) to the throttle slider if it is empty | Throttle follows; afterburner near the end. Tell me if it is reversed |
| 7-4 | Cold Start | Training > Su-57 > Lesson 1 | Each message appears after the previous switch; the next control is outlined |
| 7-5 | Cold Start | Navigation page after power-on | Alignment counts up to 100 % in 90 s, then steering appears |
| 7-6 | Ready on the Ramp | Click the keys beside the page names on both displays | Each opens its page; names line up with keys |
| 7-7 | Ready on the Ramp | Look around; M; flood knob (ЗАЛИВ) at dusk | Mirrors show the view behind and switch off; the light stays inside the cockpit; labels are readable |
| 7-8 | Air Refuelling | Contact with the probe in, then LCtrl+R | No fuel with the probe in; fuel with it out; F2 view shows the probe |
| 7-9 | Mission editor | Set failure "Left engine fire", fly | Warning; pulling the ЛЕВ fire handle stops the engine and the fire |
| 7-10 | Free Flight | LAlt+R; crossfeed with one pump off | Fuel falls by about 25 kg/s; both engines keep running |
| 7-11 | Free Flight | Fire the gun for 2 s; stores page | Count falls from 150 to about 100 |
| 7-12 | BFM | Take some hits, F2 view | Dark damage marks on the hit parts |
| 7-13 | Mission editor | Choose the new liveries; unit picture | T-50 prototype and Aggressor show; the picture is the Su-57 |
| 7-14 | Any | Fast, slow at high angle of attack, take-off roll | Wind, buffet and wheel sounds. Tell me if any is too loud |
| 7-15 | Training - Bombing | Drop one bomb on the pipper | **Tell me short, long, left or right, and how far** (6-3) |

## Round 6: 0.6.0 bombs, sounds, kneeboard (one session, about 25 minutes)

| # | Mission | Do | Pass when |
|---|---|---|---|
| 6-1 | Mission editor | Start DCS, open the payload list of a Su-57 | DCS starts normally and "Strike internal", "Strike heavy" and "CAS" are listed. **If DCS stops with a database error or the Su-57 is missing, send me dcs.log** |
| 6-2 | Training - Bombing | 7 (AG), LShift+A (arm), dive 45 deg at about 900 km/h | HUD shows ФАБ-500 and a cross in a circle, which rises into view below about 1600 m |
| 6-3 | Training - Bombing | Pipper on a truck, wings level, Space, then pull out | Doors open, the bomb drops, and it lands on the pipper. **Tell me if it lands short, long or to the side, and roughly how far** |
| 6-4 | Training - Bombing | MFI page ВООР; D to step; LShift+W | Store types over the station numbers; only the selected bomb is dropped |
| 6-5 | Any air start | Gear, airbrake, canopy (on the ground), one release | Each has a sound that stops when the movement stops; a thump on release. **Tell me if any is too loud or missing** |
| 6-6 | Training - Autopilot | Kneeboard (RShift+K), last page | Route card: one line per waypoint, text inside the columns |
| 6-7 | Any | LAlt+T three times; MFI page НАВ | Stopwatch starts, stops, resets; the clock shows mission time |

## Round 5: 0.5.0 radar, bay ejection, displays (one session, about 30 minutes)

Radar keys are on kneeboard page 6:

| Key | Action |
|---|---|
| I | Radar power |
| Enter | Lock |
| ; , . / | Cursor |
| = / - | Range |
| LCtrl+I | Arrays |
| LShift+I | Mode |
| O / LShift+O | IFF |
| J | Next target |

| # | Mission | Do | Pass when |
|---|---|---|---|
| 5-0 | Free Flight | MFI page key to ПОЛЕТ; roll right 30 deg, pull up 10 deg | Green round instruments. The ball's ground half stays **inside its circle** (if green floods the whole screen, tell me). The ball tilts the right way (right bank: horizon rises on the right), the speed and altimeter needles turn clockwise as speed and height increase, and the side-view jet noses up |
| 5-1 | Any, cold start | Look at the MFIs, then switch Options > Special > Su-57 > Cockpit language to English and restart | Green screens on black; page names along the top and bottom edges (РЛС ТАКТ ВООР РЭБ / ДВИГ ПОЛЕТ НАВ ОТК), the current one boxed; the V / H / M / T strip at the top. **Cyrillic shows as letters, not boxes.** English: all labels in English |
| 5-2 | BVR vs 2x F-15C | Radar on (I), MFI page key to РЛС | Two red triangles (hostile) on the scope at about 60 km after setting range 80 (=). LShift+I: СНП shows velocity vectors and altitudes. **If no contacts ever appear, send me dcs.log** |
| 5-3 | BVR | LCtrl+I (cheek arrays), turn 90 deg away from the bandits | Contacts stay on the scope out to 120 deg off the nose (wide grid with dashed lines at 60 deg) |
| 5-4 | BVR | Cursor on a bandit (; , . /), Enter | Circle on the contact, data block (D H V Vc A), ЗАХВ on the HUD, square over the bandit on the HUD, range scale on the right. **Tell me if the HUD square sits on the target or is off by some angle** |
| 5-5 | BVR | Wait for ПР, fire an R-77 (Space), watch it in F6 | Bays open, the missile **drops out of the bay, then lights its motor**, and guides to the locked F-15 |
| 5-6 | BVR | Enter again (unlock), then J | Enter drops the lock; J locks the nearest / next one. **If Enter does not unlock, tell me** |
| 5-7 | Any with friendlies (AI vs AI) | Radar on, look at the AI Su-57 | Friendly shows green. LShift+O (L-band off): contacts amber; O: colours return for 8 s |
| 5-8 | BVR | MFI page key to ТАКТ | Radar tracks (same colours) and RWR letters on their bearings, with the route and airfields |

## Round 4: 0.4.0 options, voice, helmet display, map, training (one session, about 40 minutes)

New keys:

| Key | Action |
|---|---|
| LCtrl+E (hold) | Eject |
| LAlt+H | Helmet display on / off |
| (none by default) | MFI Map Range Step: bind it in Controls |

| # | Where | Do | Pass when |
|---|---|---|---|
| 4-1 | Main menu, Options > Special | Open the Su-57 page | 8 options with captions and help lines, nothing overlapping. Change "CM program: salvos" to 4 and press OK. **If the page is missing or blank, send me dcs.log** |
| 4-2 | Free Flight | CM switch to MAN, then the dispense button (or bind "Countermeasures Program Dispense") | 4 salvos, 0.25 s apart, each 1 chaff + 2 flares (the 4-1 setting); the counts on the EW page drop by 4 / 8 |
| 4-3 | Training - Emergencies | Fly 4 minutes | Top-right text "Su-57: LEFT ENGINE FAILURE", then the hydraulic one. You hear "Left engine failure", then "Hydraulic failure". The left engine N2 settles near 15-20 % (windmill). Try an air start above M0.8 |
| 4-4 | Free Flight | Pull to the AoA limit; then dive at the ground with the gear up | You hear "Angle of attack, critical"; then "Pull up" and the HUD shows ALTITUDE |
| 4-5 | Free Flight | Hold LCtrl+E for half a second, release; then hold for 1 s | Release early: nothing happens. Hold 1 s: the seat fires |
| 4-6 | Free Flight | Look around (TrackIR / VR, or the mouse view) | Helmet symbology appears in front of you. With head tracking it disappears while looking through the HUD. **Report the size: too big or too small?** LAlt+H turns it off |
| 4-7 | Training - Autopilot | MFI page key to MAP (ТАКТ from 0.5.0) | Waypoints 1-4 as circles, the steerpoint as a large circle, airfields as squares, N at the north. The map rotates with heading. The range key steps 20/40/80/160 km |
| 4-8 | Training - ILS Approach / Drag Chute | Fly them | The briefings make sense and the start positions are on the approach |

## Offline checks (run on the PC, no DCS)

These run before each round, so a typo never wastes a DCS start.

```powershell
.venv\Scripts\python.exe tools\check\lua_check.py
```

```powershell
.venv\Scripts\python.exe SU57_EFM\tools\fmsim\check.py
```

```powershell
.venv\Scripts\python.exe tools\check\args.py
```

```powershell
.venv\Scripts\python.exe tools\check\nav_test.py
```

```powershell
.venv\Scripts\python.exe tools\check\ballistics_test.py
```

```powershell
.venv\Scripts\python.exe tools\check\cockpit_test.py
```

```powershell
.venv\Scripts\python.exe tools\check\pages_test.py
```

```powershell
.venv\Scripts\python.exe tools\check\missions_test.py
```

```powershell
.venv\Scripts\python.exe tools\check\weapons_test.py
```

```powershell
.venv\Scripts\python.exe tools\check\s70_test.py
```

```powershell
.venv\Scripts\python.exe tools\check\ai_sfm_test.py
```

```powershell
.venv\Scripts\python.exe tools\check\native_test.py
```

All must print `PASS`.
