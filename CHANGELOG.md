# Changelog

Version policy (roadmap PK-2): `SU57/entry.lua` `version` is the mod version.
- **Minor** (0.x.0): one test round's batch of features (a new block below).
- **Patch** (0.x.y): fixes from a test report with no new features.
- 1.0.0 once the P1 roadmap items are tested in DCS and the licence audit (PK-3) is done.
Release zips come from `tools/release/make_release.py` (`dist/SU57-<version>.zip`).
"Built-untested" means the code is in and the offline checks pass, but it has not been flown in DCS yet.

## 0.15.0 (2026-12-25, built-untested)

- S-70 Okhotnik: an unarmed AI wingman that scouts for you, with its own 3D model and textures. AI only; place it in the mission
  editor (Russia and the CJTF countries) or fly the new Instant Action mission "S-70 Wingman".
- Orders in the radio menu (F10 Other, S-70 Okhotnik): join, scout 30 or 60 km ahead, hold, go to a map marker, report contacts,
  return to base, radar on / off. It calls new contacts by itself and marks them on the F10 map when you ask for a report.
- For your own missions: Missions/Scripts/s70_wingman.lua with the trigger action DO SCRIPT FILE.
- Switch: s70_wingman in features.lua.

## 0.14.0 (2026-12-25, built-untested)

- Automatic bomb release: mark a target under the HUD cross (V) or at the steerpoint (LShift+V), hold Space, fly the line; the
  computer opens the bay and drops. LCtrl+V clears the mark. Works from level flight.
- Four Kh-58UShK with folded fins fit inside the main bays. The bays and their doors are 0.4 m longer for it.
- Jammer: automatic mode (LShift+E). It is silent until a radar locks the jet or a missile is on its way.
- DCS's own strike weapons on the Su-57: Kh-31P and RBK-500 for you, Kh-31A and Kh-35 with a ship locked on the radar;
  KAB-500 / KAB-1500, Kh-29 and Kh-59M for AI pilots only, because the cockpit cannot aim them.
  New payloads and the anti-ship and pinpoint strike tasks. Switch: strike_weapons in features.lua.

## 0.13.0 (2026-12-25, built-untested)

- Autopilot follows the route (RCtrl+A): steerpoint after steerpoint at the planned altitudes, then altitude hold.
- Automatic ILS approach (RAlt+A, gear down): onto the runway line and down the glide path to 60 m, then the pilot lands.
- Auto-throttle (RCtrl+T, speed with RAlt+T / RShift+T): holds the speed with dry thrust; moving a lever ends it.

## 0.12.0 (2026-12-25, built-untested)

- Engines you can see: from the front the inlet guide vanes, nose cone and fan at the end of the intake duct, from the back the
  turbine, exhaust cone and flame holders in the jet pipe. Fan and turbine turn with the engine (args 324 / 325; AI jets keep
  them still). The inside of the nozzle glows orange in afterburner.
- Own afterburner flame: a see-through violet plume with bright shock diamonds instead of DCS's orange default.
- Default controls: ready-made layouts for the T.16000M, TWCS Throttle, HOTAS Warthog and T.Flight Hotas X; the trigger releases
  weapons on every stick; toe brakes on the pedals DCS knows; new axes for the radar cursor, HUD brightness and panel lights.
- Keyboard: one key for every cockpit switch (battery, APU, pumps, masters, lights, parking brake, display pages ...), chosen after
  the stock modules. Changed: left throttle is RAlt+PageUp / PageDown and right throttle RShift+PageUp / PageDown, navigation
  lights RCtrl+L, gear light RAlt+L.
- Eleven new training lessons (4 to 14), one system each, that wait for you to do every step.
- Fixed: the nacelle end caps hid the inside of the nozzles.

## 0.11.0 (2026-12-25, built-untested)

Looks only; flight model and systems are unchanged. DCS starting with the own missiles (checklist 10-1) is confirmed.

- Own 3D models and textures for the R-77M, R-74M2, R-37M, Kh-58UShK and FAB-500 M-62, instead of DCS's stock shapes: own fin
  shapes, folding joints, seeker heads, stencils, screws and wear, with a lighter model for distance.
- Wing pylons with ejector shoe and sway braces. They show only on stations that carry something.
- Exterior skin: deeper panel joints and relief (normal map), satin paint that reflects differently from panel to panel, and
  shadowing in corners, ducts and under edges computed from the model. Gear, bays and small parts have textures instead of
  flat colours.
- New pilot: helmet with visor, mask and hose, flight suit with folds, vest, harness, gloves. From outside you now see the
  real cockpit (panels, displays, seat, controls) instead of a few boxes.
- Loading screen, menu background, briefing picture, logo and tiles redone in the layout of the stock modules.

## 0.10.0 (2026-12-25, built-untested)

Every block below can be switched off on its own in `SU57/features.lua`, to find out which one causes a problem.

Weapons
- Own missiles: R-77M, R-74M2, R-37M, Kh-58UShK, with payloads for them. They keep DCS's stock 3D shapes.
- PTB-2000 drop tanks on wing stations 3 and 10. The engines burn them first; the tanker fills them; their fuel goes with
  them when they are dropped. The engine page shows what is left in them.

Sensors (these use DCS's own program code and only run on the DCS version they were checked for: 2.9.34.31370)
- Missile approach warning: sees the motor of any missile, also heat-seeking ones that give no radar warning. MISSILE with
  the clock position on the HUD and helmet, red arrowheads on the EW page, its own tone, and flares and chaff in CM AUTO
  when impact is less than 12 s away.
- Data link: tracks from friendly AWACS and fighters on the tactical page (LCtrl+D: send and receive / receive / off).
- IRST: heat bearings without range as strobes on the tactical page and crosses on the HUD (LCtrl+O on/off).

Missions and AI
- Campaign "Black Sea Shield": five missions from Krymsk.
- AI Su-57s open their weapon bays when they launch.
- The AI flight model was compared with the player's; its supercruise was 17 % too fast and is now within 7 %.

Cockpit
- More detail on the throttle, the stick and the consoles (trigger, seams, screws, scale marks, handles).

## 0.9.0 (2026-12-25, built-untested)

- Cockpit model rebuilt against two photos of the real cockpit: panels, consoles, glareshield, HUD frame, up-front unit,
  stick, throttle, K-36 seat with ejection handles, canopy bow. Painted Russian legends, wear, normal maps, baked shading.
- Displays redrawn after a night photo: ring plot, attitude ball, round dials with red arcs, engine and aircraft block.
  White, green, yellow, cyan and red instead of one green. Free additions follow the style of the Su-35S.
- New: the portrait display on the right console works (systems check page).
- The left display starts on the tactical page (was: engines).
- **Changed:** switches and display keys have new places. The pilot's head and the HUD are 9 cm higher.
- Known differences from the photos: see `docs/DESIGN_REPORT.md`, section 9.

## 0.8.0 (2026-12-24, built-untested)

- Exterior model and paint reworked against photos: canopy, intakes, tail, engines, gear, "054" digital camouflage.
- New moving leading-edge flaps. They use the LEVCON arguments 13 / 14, so they droop together.
- **Changed:** landing gear moved to the positions measured on photos (wheelbase 5.99 m, track 5.14 m). The simulation
  gives a nose-wheel lift at 171-173 km/h (was 166-167) and lift-off at 214-225 km/h (was 189-198).
- Known differences from the photos: main gear doors are shorter, the legs do not extend in flight, gear and engine
  detail is simpler, and the canopy glass looks darker in the offline renders.

## 0.7.0 (2026-12-12, built-untested)

Controls
- Pitch, roll and rudder axes are bound by default for the sticks DCS knows, and thrust for known throttles. Before, the
  axes existed but had no default, so only the arrow keys worked.
- New axes: each wheel brake, both brakes, differential brake, two half rudder axes, throttle slew (AC-1).
- Russian names for key bindings and cockpit hints when DCS runs in Russian (AC-5).

Systems
- Two hydraulic systems, emergency gear, engine fire with fire handles and extinguishers, crossfeed, fuel dump, oxygen
  supply (FM-8, EN-5, EN-6, EN-7, AV-16). New failures in the mission editor: hydraulic system 2, fire left, fire right.
- **Changed:** the tanker gives fuel only with the refuelling probe out (LCtrl+R) (FM-9b).
- **Changed:** after a cold start, navigation needs 90 s of alignment on the ground (AV-10).
- Radio beacons on the navigation page, gun round count, four countermeasure programs, RWR power and volume.
- Option for knots, feet and nautical miles (Options > Special > Su-57).

Cockpit
- 33 new clickable controls, page keys on the display bezels, three mirrors (M), a flood light, normal maps.
- The display page names moved to line up with their keys.

Aircraft and missions
- Refuelling probe, damage marks on 20 parts, liveries T-50 prototype and aggressor, own picture in the mission editor.
- The tail stars were upside down; fixed.
- Countries added: Algeria, CJTF Red, CJTF Blue, USAF Aggressors.
- Sounds for airflow, buffet and ground roll.
- Training menu: engine start, landing, dogfight basics, with step-by-step messages.

Project
- Pilot manual (`SU57/Docs/Manual.md`), CI workflow, `missions_test.py`, release zips with 2048 textures (`--2k`) and for
  OvGME / JSGME (`--ovgme`).

## 0.6.0 (2026-12-12, built-untested)

- Bombs (W-2): FAB-500 M62 and FAB-250 in the main bays and on the inner and middle wing pylons, three strike
  payloads, and the CAS / Ground Attack / Runway Attack tasks.
- CCIP bomb pipper on the HUD (HUD-8), with ground distance and fall time. It allows for drag, terrain height and the
  time the bay doors need; it does not allow for wind. Drag is checked against ED's fall times for three stock bombs.
- R-77 on wing pylons is now pushed off by its ejector, as on the stock Su-34 and J-11A.
- Selective jettison of the selected store (LShift+W) and store types per station on the stores page (W-4).
- Clock and stopwatch (LAlt+T) on the NAV page and the up-front panel (AV-10; INS alignment not done).
- Kneeboard: bombing page and a route card filled in from the mission (KB-2).
- Cockpit sounds for gear, bay doors, canopy, airbrake, store release and drag chute (SN-3, SN-7).
- New Instant Action mission: Training - Bombing.
- Fixed: the weapon mode and the ARM / SAFE text overlapped on the stores page.
- New offline checks: `tools/check/cockpit_test.py`, `pages_test.py`, `ballistics_test.py` (T-7).

## 0.5.0 (2026-12-12, built-untested)

See docs/RADAR.md for the sources and the limits of DCS.

- N036 radar:
  - modes: search, track-while-scan, ground;
  - arrays: nose only (+-60 deg) or nose plus cheek arrays (+-120 deg);
  - L-band IFF; cursor lock (Enter) and next-target lock (J); range 10 ... 320 km;
  - R-77 / R-73 launch zone; R-73 seeker slaved to the radar lock.

  Built on DCS's simple radar, so a radar missile fired while locked is guided to the target. Keys are on
  kneeboard page 6.
- HUD:
  - target box (with a cross when the target is off the HUD);
  - range scale with Rmax, no-escape range and Rmin marks, target range and closure;
  - "ПР" (launch authorised);
  - РЛС / ЗАХВ (radar on / locked).

  Helmet display: lock, range and "ПР".
- Main-bay missiles are ejected: stations 5-8 are now ejector stations (as stock DCS does for the F-14 and
  F/A-18C fuselage stations). The missile drops clear before its motor lights. Side bays and wing pylons stay
  rails.
- MFI rework in the Su-35S / Su-57 MFI-35 style:
  - black screen, page keys along the top and bottom edges with the selected page boxed, a flight-data strip;
  - new radar page (B-scope);
  - the map page is now the tactical (data-link) page: route, airfields, radar tracks with IFF, RWR emitters.
- MFIs follow a Su-57 cockpit photo (supplied 2026-12-12): green monochrome screens. The tactical page is a
  ring-and-spoke plot (four range rings, spokes every 30 deg). The flight page (ПОЛЕТ) is round instruments:
  - attitude ball, clipped to its circle by a stencil mask;
  - N2 L / N2 R / g dials;
  - airspeed and altimeter dials;
  - a side view of the jet that pitches with the aircraft;
  - FCS and configuration state along the bottom.
- Russian cockpit labels by default; Options > Special > Su-57 > Cockpit language = English switches them.
- Data link: DCS gives a mod no way to receive other units' tracks, so the tactical page fuses only our own
  sensors (see docs/RADAR.md).

## 0.4.0 (2026-12-11, built-untested)

Ideas taken from the Su-35S community mod (pattern reference only, nothing copied; see
docs/FEATURE_ROADMAP.md).

Flight model
- Engine windmilling (EN-6): a stopped engine turns in the airflow (N2 about 18 % at 6 km and M0.8). This gives
  the hydraulics reduced rate (FM_HYD 0.35) above about M0.45. Above about M0.8 the windmill alone is enough for
  an air start. fmsim: air start at 1.5 km and M0.85 without the APU; the engine runs at 79 % N2.

Cockpit and systems
- Options > Special > Su-57 (PK-6), built by `tools/options/make_options.py`:
  - voice warnings, failure messages and the helmet display at start, each on or off;
  - eject hold time;
  - manual countermeasure program: salvos, interval and chaff / flare mix (EW-6);
  - map range at start.
- Voice warnings (SN-4), 19 phrases, one at a time in priority order:
  - pull up, fire, missile launch, angle of attack, over-G;
  - engine, FCS, hydraulic and generator failure;
  - maximum speed, altitude, gear;
  - fuel 1500 / 600, bingo, autopilot off, chute.

  Built by `tools/sounds/make_voice.py`. **The files in this build use the Windows Zira voice, which is for local
  testing only.** Release zips leave them out until they are rebuilt with eSpeak NG.
- Failure text messages: "Su-57: LEFT ENGINE FAILURE" and so on, when a mission-editor failure fires.
- Ejection on a long press (LCtrl+E, hold 1 s). The stock "Eject (3 times)" binding is removed.
- Helmet-mounted display (AV-15), LAlt+H:
  - aiming cross, speed, altitude, heading, G, AoA, Mach;
  - weapon, LOCK / LAUNCH, warnings, autopilot mode.

  It hides while you look through the HUD when head tracking or VR is in use.
- MFI MAP page (AV-14, 7th page): heading-up situation map showing the route, the active steerpoint (large
  circle), the nearest airfields and north. Range 20 / 40 / 80 / 160 km ("MFI Map Range Step" key).
- HUD "ALTITUDE" low-altitude cue: below 50 m radar altitude with the gear up, or a pull-up condition.
- Training missions in Instant Action: Autopilot and Navigation, ILS Approach, Emergencies (engine and hydraulic
  failure), Drag Chute Landing.

## 0.3.0 (2026-12-11, built-untested)

Flight model (`SU57_EFM.dll`)
- Autopilot (FM-7): attitude hold (A), altitude hold (H), return to level flight (Backspace), off (LAlt+0).
  Drops out on stick input, on the ground or in DIRECT. fmsim: altitude within 0.8 m over 60 s at M0.8;
  level from 120 deg bank.
- Surface damage (FM-5): flaperons (cells 37/38), fins (39/40) and stabilators (51/52) lose authority when hit;
  the FCS trims out the resulting roll. fmsim: 9.6 g with one stabilator gone, no roll-off.
- Mission-editor failures (FM-6): engines, generators, hydraulics (half actuator rate), FCS (DIRECT), gear jam,
  air data (IAS frozen).
- Drag chute (FM-12, P): release, then jettison on the second press; torn off above ~330 km/h. New model part on
  arg 35 (also sent in multiplayer).
- Thrust vectoring now takes 30 % of the pitch and yaw demand, so the nozzles move in normal flight.

Cockpit and systems
- HUD: heading tape (HUD-5), landing AoA bracket with the gear down (HUD-6), ILS localizer and glideslope bars
  from the map's ILS beacons (AV-6), radar altitude "R" below 1500 m (AV-5), autopilot mode, ECM, BINGO,
  "SAFE GND". The pitch ladder and horizon are conformal, smooth, and clipped to the combiner. Flight-path
  marker and gun pipper fixed (the move-controller unit mismatch).
- MFI caution page (AV-8, 6th page): every caution and warning, amber or red; a "CAUT" flag on every page.
- Warning tones (SN-4): continuous tone for warnings until Master Caution reset; a chime for each new caution;
  a tone on autopilot disconnect.
- Bingo fuel (EN-4): mission-editor value, +/-500 kg bindings, BINGO caution.
- ECM on/off (EW-7, E) through the jet's Sorbciya.
- Master-arm ground interlock (W-3): no release, gun or jettison with weight on wheels.
- Gun fires with Space in GUN mode.
- Mission-editor start options (ME-5): TVC off, HUD declutter, bingo.

Exterior
- Weapon bays are real cavities (EX-8). The missiles now sit inside the open bays, and the side bays are in
  wing-root fairings.

Packaging
- `CHANGELOG.md`, release script with a size report and hash list, `tools/release/check_hashes.py`, credits audit.

## 0.2.0 (2026-12-04)

- Refactored EFM (Aero / Engine / FCS split), higher-poly exterior with liveries, cockpit with HUD, two MFIs,
  up-front panel, radios, RWR, countermeasures, internal bays with R-77 / R-73, waypoint navigation, sounds,
  kneeboard, quick-start missions.

## 0.1.0 (2026-11-23)

- First version flying in DCS: EFM on the Basic EFM Template, placeholder model.
