# Su-57 pilot manual

For the Su-57 community mod. Speeds are indicated airspeed, altitudes above sea level. The numbers come from public
sources and estimates: this describes the mod, not the real aircraft.

## 1. First flight

1. Check the axes in Controls > Su-57 > Axis Commands (section 2). Pitch, roll, rudder and thrust must move the right way.
2. Open Instant Action > Su-57 and choose **Free Flight** to get a feel for the jet, then **Takeoff** and **Landing**.
3. Open Training > Su-57. **Lesson 01** starts the engines one switch at a time; lessons 02 to 14 teach one subject each and
   can be flown in any order.
4. Fly **Cold Start** when you want to do it all alone. `RShift+Home` starts both engines for you if you do not.

Help in the cockpit:

- Hold the mouse over a switch: the label gives its name and its positions.
- The kneeboard has the checklists, keys, HUD symbols, ranges and your route.
- When you press something that cannot work now, a line of text says why, for example that the master arm is off.
- The top right corner of the right display suggests the next action.

| Instant Action | To practise |
|---|---|
| Cold Start, Ready on the Ramp | engine start, taxi |
| Takeoff, Free Flight, Landing | the basics |
| Night ILS Landing, Short Landing | instruments, drag chute |
| Navigation Flight | steerpoints, autopilot |
| Dogfight vs F-15C, BVR vs 2x F-15C | missiles, radar, gun |
| Bombing Range, SEAD vs SA-6 | bombs, anti-radar missiles |
| Air Refuelling | probe and drogue |
| Emergency Return | failures |
| S-70 Wingman | orders to the drone |

### Options

Options > Special > Su-57. A change counts from the next mission start.

| Option | What it does | At first |
|---|---|---|
| Cockpit language | labels on the HUD, displays and helmet display: Russian, English, or the avionics language of the Gameplay tab | as set in DCS |
| Units | metric or imperial speed, height and distance; fuel stays in kg | metric |
| Map range at start | the ring on the map page is half this range | 40 km |
| Helmet display on at start | speed, height and target when you look away from the HUD | on |
| Automatic display pages | the right display changes page with the phase of flight | on |
| Cockpit hints | says why a control did nothing | on |
| Pilot assistant | suggests the next action on the right display | on |
| Voice warnings | spoken warnings: stall, g limit, fire, fuel and others | on |
| Failure messages | a text when a system fails | on |
| Eject key hold time | how long to hold the key | 1 s |
| Countermeasures: program 1 | salvos, interval and mix | 2 salvos |

The switches in the cockpit keep their Russian names, as in the real jet. The mouse labels are in the language of DCS.

## 2. Controls

Pitch, roll and rudder axes are assigned automatically for the sticks DCS knows. The thrust axis is assigned only when DCS
knows your throttle; otherwise bind **Thrust (both)** in Controls > Su-57 > Axis Commands.

| Axis | Use |
|---|---|
| Pitch, Roll, Rudder | flight controls |
| Thrust (both), Left, Right | throttles; afterburner past 80 % |
| Wheel Brake Left, Right | toe brakes |
| Wheel Brakes (both, one axis), Differential | brakes for a single lever or rocker |
| Rudder Left / Right (half axis) | two triggers or pedals as the rudder |
| Throttle Slew | spring-centred stick moves the throttle |
| Radar Cursor Horizontal, Vertical | mini-stick moves the radar cursor |
| HUD Brightness, Display Brightness, Panel Lighting | a spare dial |

Buttons are set up for the T.16000M, TWCS Throttle, HOTAS Warthog and T.Flight Hotas X (section 13). On any other stick the
trigger releases weapons. What you change in the Controls screen always wins.

If an old profile still has empty axes or buttons, use *Reset category to default* in the Controls screen.

## 3. Engine start

Quick way: `RShift+Home`. By hand:

1. Battery (АКК) on, generators on.
2. Fuel pumps (НАСОС Л, НАСОС П) and engine masters (ДВ Л, ДВ П) on.
3. APU (ВСУ) on; wait until it is running.
4. Throttles at idle. Start button right (ЗАП П); wait for about 66 % rpm. Then left (ЗАП Л).
5. APU off, canopy closed, parking brake off.

After a cold start the inertial system needs 90 seconds standing still. The navigation page shows the progress. Moving
the jet starts the alignment again, and until it is done there is no steering to waypoints.

Satellites keep the position exact. `` RAlt+` `` switches that off: the page shows NO SATELLITE, and the position drifts by
1.85 km per hour until you switch it on again.

## 4. Flight

| | |
|---|---|
| Rotate | about 270 km/h |
| Approach | about 280 km/h, 13 degrees angle of attack (bracket on the HUD) |
| Touchdown | about 260 km/h |
| Drag chute | below 330 km/h; above that it tears off |
| Maximum | Mach 1.25 at sea level, Mach 2.13 at 11 km |

Flight control modes (`LAlt+M`):

- **NORM**: limits load to +9 / -3 g and angle of attack to 26 degrees (20 with the gear down).
- **OVERRIDE**: angle of attack to 70 degrees with thrust vectoring, for post-stall manoeuvres.
- **DIRECT**: damping only, no limits. Also the fallback when the computer fails.

Autopilot: attitude hold `A`, altitude hold `H`, return to level `Backspace`, off `LAlt+0` or a firm stick input.

- **Route** (`RCtrl+A`, `AP RTE`): flies to the selected steerpoint at its planned altitude and goes on to the next one by
  itself. After the last one it holds altitude. It banks up to 45 degrees and climbs when it is less than 150 m above the ground,
  but it does not look ahead for mountains: check the planned altitudes.
- **ILS approach** (`RAlt+A`, `AP ILS`): lower the gear first and fly roughly towards the runway until the ILS marks show on the
  HUD. It turns onto the runway line, waits level for the glide path and follows it down. At 60 m above the ground it switches
  off with a warning tone. **You land the jet yourself.**
- **Auto-throttle** (`RCtrl+T`, `AT` and the speed on the HUD): holds the present speed, `RAlt+T` / `RShift+T` change it by
  10 km/h. It never uses the afterburner. Moving a throttle lever or `LAlt+0` switches it off, then the levers count again.

## 5. Fuel

- Internal fuel is 10,300 kg. The engine page shows each tank.
- **Crossfeed** (КОЛЬЦ) feeds both engines when one pump has failed.
- **Dump** (СЛИВ, `LAlt+R`) throws fuel overboard down to a reserve. It works only in flight and needs electrical power.
- **Bingo** (ОСТАТ knob) sets the fuel level for the warning.
- **Drop tanks** (PTB-2000, wing stations 2 and 11) empty first. The engine page shows what is left in them.
- **Refuelling**: extend the probe (`LCtrl+R`, about 4 seconds) before contact. The tanker gives no fuel with the probe in.

## 6. Displays and HUD

The two displays have eight pages: radar, tactical, engines, flight, stores, EW, navigation and cautions. Click the key on the
bezel next to a page name to open it, or the middle bottom key to step through. `LAlt+1` to `LAlt+8` open a page on the left
display, `RAlt+1` to `RAlt+8` on the right one.

The HUD shows speed on the left, altitude on the right and the heading on top. Below the speed are Mach number, g and angle of
attack; below the altitude the climb rate in m/s and the weapon with ARM or SAFE. The circle with wings shows where the jet
is going: on landing, put it on the start of the runway.

The tactical page puts everything on one map: radar contacts (filled symbols), data-link tracks from friendly aircraft
(outlined), radar warnings, IRST bearings (dashed lines, no range) and your route. `LCtrl+D` steps the data link through
send and receive, receive only, and off. `LCtrl+O` switches the IRST. **N/A** means that DCS has a version these
sensors were not made for.

The navigation page also shows the nearest radio beacon within line of sight; step with the beacon key bindings.

## 7. Radar and missiles

1. Radar on with `I` (twice from off). `LShift+I` changes the mode, `=` and `-` the range.
2. Move the cursor (`;` `.` `,` `/`) over a contact and lock with `Enter`, or take the next target with `J`.
3. Master arm on (`LShift+A`), air-to-air mode (`1`), choose the missile with `D`.
4. When the HUD shows **ПР** (in range), press `Space`. The bay opens, the missile drops and then lights.
5. Hold the lock until the missile is close (about 15 km).

| Missile | Use | Longest range, head-on at 10 km | Where |
|---|---|---|---|
| R-77 / R-77M | radar-guided | R-77M: about 155 km | main bays, wings |
| R-37M | radar-guided, against large or distant aircraft | about 285 km | wings |
| R-73 / R-74M2 | heat-seeking, close in | R-74M2: about 40 km | side bays, wings |
| Kh-58UShK | against radars on the ground | about 150 km | main bays (fins folded), wings |
| Kh-31P | against radars on the ground | DCS weapon | wings |
| Kh-31A / Kh-35 | against ships: radar in ground mode, lock the ship first | DCS weapons | wings |

Real shots are shorter: a target that turns away halves the range or worse. Missiles under the wings show on enemy radar.

An R-73 or R-74M2 needs no radar lock: put the target in the seeker circle and wait for the steady tone.

### S-70 Okhotnik wingman

An unarmed AI drone that looks ahead while you stay back with the radar off. Fly the mission "S-70 Wingman", or place an S-70 on
your side in the editor and run `Missions/Scripts/s70_wingman.lua` with the trigger action DO SCRIPT FILE.

Orders are in the radio menu (`\`), F10 Other, S-70 Okhotnik:

- Join me: it flies on your right. Its top speed is about 1000 km/h.
- Scout 30 or 60 km ahead: it circles there. Hold here stops it where it is.
- Go to my map marker: put a mark label with the text `S70` on the F10 map first.
- Report contacts: a list with bearing and distance from you, and marks on the F10 map. New contacts it calls by itself.
- Return to base. Settings: radar on or off, calls on or off.

## 8. Bombs and gun

- Bombs: mode AG (`7`), dive at about 45 degrees and 900 km/h from 3,500 m, put the pipper on the target, press `Space`,
  hold the dive until the bomb is gone. The pipper does not allow for wind. Release above 1,000 m.
- Automatic release, also from level flight: point the small HUD cross at the target and press `V`, or press `LShift+V` to
  mark the steerpoint. A diamond shows the mark. Hold `Space` and steer until the vertical line is in the middle. **TR** counts
  down; the bay opens and the bomb drops by itself. Let go of `Space` to stop. `LCtrl+V` clears the mark.
- If two bars stand above the bomb cross, the real point is below the edge of the HUD: dive steeper.
- RBK-500 cluster bomb: aim it like a FAB-500.
- Loadouts named "AI pilots only" (KAB, Kh-29, Kh-59M) cannot be aimed from this cockpit; the D key skips them.
- Gun: mode GUN (`C`), then `Space`; or `LAlt+Space` in any mode. 150 rounds last six seconds. The stores page counts them.

## 9. Defence

The EW page shows radars that see you. A letter gives the type, a single red ring means locked, a double red ring
means a missile launch. The countermeasure switch (ЛТЦ) has OFF, MAN and AUTO; four programs are selected with ПРОГР.
The missile warning sees the rocket motor of any missile, including heat-seeking ones that give no radar warning. The HUD
shows **MISSILE** (РАКЕТА) and its clock position, you hear a rising tone, and the EW page shows a red arrowhead that moves
inwards as the time runs out. In AUTO, chaff and flares leave about 12 seconds before impact. A missile whose motor has
burnt out is harder to see, so do not rely on it alone.

The jet carries 21 chaff and 21 flares, so do not waste them. `Q` runs the selected program, `Insert` drops chaff, `Delete`
flares, `E` toggles the jammer. `LShift+E` sets it to automatic: silent until a radar locks you or a missile is coming, off again 10 seconds after.

The pilot assistant writes one suggestion at the top right of the right display: BREAK LEFT or BREAK RIGHT (so that the missile
comes from the side), DISPENSERS ON, JAMMER ON, GEAR DOWN, CLOSE IN, LAUNCH, RETURN TO BASE and so on. It never does anything
by itself. Options > Special > Su-57 switches it off.

IFF (`O`) colours contacts red or green. The L-band search (`LShift+O`) puts rough amber rings marked L on the tactical page for
aircraft beside the nose radar's sector.

## 10. Emergencies

| Problem | Do this |
|---|---|
| Engine fire | Throttle idle, pull that engine's fire handle (ЛЕВ or ПРАВ under ПОЖАРОТУШЕНИЕ). It cuts the fuel and fires the extinguisher, once per engine. Left alone, the fire destroys the engine in about 40 seconds. |
| Engine failure | Restart with the start button, with the APU or the other engine running. |
| Hydraulic system 1 failed | Controls are slower and the gear lever does not work: use emergency gear extension (АВАР ШАС). |
| Hydraulic system 2 failed | Controls are slower. |
| Oxygen caution | The generator stopped; the bottle lasts 10 minutes. Descend. |
| Computer failed | Mode DIRECT: fly gently, no limits protect you. |
| Nothing works | Hold `LCtrl+E` for one second to eject. |

## 11. If something does not work

| What you see | Reason and remedy |
|---|---|
| An axis jumps or moves the wrong way | Another device may be bound to the same axis. Look in Controls > Su-57 > Axis Commands. |
| Engines do not start | Look at the line of text: it names what is missing. |
| Weapon does not leave | The text names the reason, for example master arm or the wrong mode. |
| No steering to the steerpoint | The inertial system was still aligning. Stand still for 90 seconds. |
| Displays are dark or too bright | `RShift+=` and `RShift+-` change the brightness, `RCtrl+RShift+M` switches day and night. |
| N/A on the data link or infrared row | These sensors were made for another DCS version. All the rest works. |
| Labels are in the wrong language | Options > Special > Su-57 > Cockpit language, then start the mission again. |
| The Su-57 is missing from the menus | The folder must be `Saved Games/DCS/Mods/aircraft/SU57` with `entry.lua` directly inside it. |

## 12. Default keys

### Flight Control

| Key | Action |
|---|---|
| `Down` | Aircraft Pitch Up |
| `Up` | Aircraft Pitch Down |
| `Left` | Aircraft Bank Left |
| `Right` | Aircraft Bank Right |
| `Z` | Aircraft Rudder Left |
| `X` | Aircraft Rudder Right |
| `RCtrl+;` | Trim: Nose Up |
| `RCtrl+.` | Trim: Nose Down |
| `RCtrl+,` | Trim: Left Wing Down |
| `RCtrl+/` | Trim: Right Wing Down |
| `RCtrl+Z` | Trim: Rudder Left |
| `RCtrl+X` | Trim: Rudder Right |
| `LCtrl+T` | Trim Reset |
| `A` | Autopilot - Attitude Hold On/Off |
| `H` | Autopilot - Altitude Hold On/Off |
| `Backspace` | Autopilot - Return to Level Flight |
| `LAlt+0` | Autopilot - Disengage |
| `RCtrl+A` | Autopilot - Follow Route On/Off |
| `RAlt+A` | Autopilot - ILS Approach On/Off |
| `RCtrl+T` | Auto-Throttle On/Off (present speed) |
| `RAlt+T` | Auto-Throttle Speed +10 km/h |
| `RShift+T` | Auto-Throttle Speed -10 km/h |

### Engines

| Key | Action |
|---|---|
| `Num+` | Throttle Up |
| `Num-` | Throttle Down |
| `RAlt+PageUp` | Throttle Left Up |
| `RAlt+PageDown` | Throttle Left Down |
| `RShift+PageUp` | Throttle Right Up |
| `RShift+PageDown` | Throttle Right Down |
| `RShift+Home` | Autostart (both engines) |
| `RShift+End` | Engines Stop |
| `RAlt+End` | Left Engine Stop |
| `RCtrl+End` | Right Engine Stop |
| `RAlt+Home` | Engine Start Button L |
| `RCtrl+Home` | Engine Start Button R |
| `RShift+A` | APU On/Off |
| `RShift+F` | Fuel Pumps On/Off (both) |
| `RCtrl+F` | Engine Masters On/Off (both) |
| `LCtrl+X` | Fuel Crossfeed On/Off |

### Systems

| Key | Action |
|---|---|
| `G` | Landing Gear Up/Down |
| `LCtrl+G` | Landing Gear Up |
| `LShift+G` | Landing Gear Down |
| `W` | Wheel Brakes |
| `B` | Airbrake |
| `LShift+B` | Airbrake ON |
| `LCtrl+B` | Airbrake OFF |
| `F` | Flaps (landing) toggle |
| `LShift+F` | Flaps Down |
| `LCtrl+F` | Flaps Up |
| `LCtrl+C` | Canopy Open/Close |
| `LAlt+G` | Emergency Gear Extension PULL |
| `RCtrl+H` | Radio Channel Up |
| `LAlt+T` | Stopwatch Start / Stop / Reset |
| `RShift+H` | Radio Channel Down |
| `` LCtrl+` `` | Steerpoint Next |
| `` LShift+` `` | Steerpoint Previous |
| `P` | Drag Chute - Release / Jettison |
| `RShift+B` | Bingo Fuel +500 kg |
| `RCtrl+B` | Bingo Fuel -500 kg |
| `LCtrl+E` | Eject (hold) |
| `RShift+L` | Battery On/Off |
| `RShift+G` | Generators On/Off (both) |
| `RShift+W` | Parking Brake On/Off |
| `RCtrl+L` | Navigation Lights On/Off |
| `LCtrl+L` | Anti-Collision Lights On/Off |
| `RAlt+L` | Gear Light: Off / Taxi / Landing |
| `L` | Panel Lighting: Off / Dim / Bright |
| `LShift+L` | Flood Light: Off / Dim / Bright |
| `LShift+K` | Formation Lights: Off / Dim / Bright |
| `LCtrl+R` | Refuelling Probe In/Out |
| `LAlt+R` | Fuel Dump On/Off |
| `` RCtrl+` `` | Radio Beacon Next (farther) |
| `` RShift+` `` | Radio Beacon Previous (nearer) |
| `` RAlt+` `` | Satellite Navigation On/Off |

### FCS

| Key | Action |
|---|---|
| `LAlt+M` | FCS Mode Cycle |
| `LAlt+A` | AoA Limiter Override Paddle (hold) |
| `LShift+R` | FCS Reset |
| `LShift+T` | Thrust Vectoring On/Off |

### Weapons

| Key | Action |
|---|---|
| `Space` | Weapon Release |
| `LAlt+Space` | Gun Trigger |
| `LShift+A` | Master Arm ON |
| `LShift+S` | Master Arm SAFE |
| `1` | Weapon Mode AA |
| `7` | Weapon Mode AG |
| `C` | Weapon Mode GUN |
| `D` | Weapon Station Step |
| `LCtrl+W` | Emergency Jettison (wing stores) |
| `LShift+W` | Selective Jettison (selected store) |
| `LCtrl+LAlt+B` | Weapon Bays Open/Close (all) |
| `RAlt+B` | Main Weapon Bays Open/Close |
| `LCtrl+LShift+B` | Side Weapon Bays Open/Close |
| `Insert` | Dispense Chaff |
| `Delete` | Dispense Flare |
| `Q` | Countermeasures Program Dispense |
| `LCtrl+A` | Master Arm On/Off |
| `LShift+Q` | Countermeasures Mode: Off / Manual / Auto |
| `RShift+R` | RWR Power On/Off |
| `RAlt+R` | RWR Volume: Off / Medium / Loud |
| `E` | ECM On/Off |
| `LShift+E` | ECM Automatic Mode On/Off |
| `V` | Mark Target under the HUD Cross |
| `LShift+V` | Mark Steerpoint as Target |
| `LCtrl+V` | Clear Target Mark |
| `LCtrl+Q` | Countermeasures Program Select |

### Displays

| Key | Action |
|---|---|
| `LShift+M` | MFI Left: Next Page |
| `RShift+M` | MFI Right: Next Page |
| `LShift+H` | HUD Declutter |
| `RCtrl+Enter` | Controls Indicator On/Off |
| `RCtrl+N` | Warning Lamp Test (hold) |
| `LAlt+H` | Helmet Display On/Off |
| `RCtrl+=` | MFI Map Range Step |
| `RShift+=` | Display Brightness Up |
| `RShift+-` | Display Brightness Down |
| `RCtrl+RShift+M` | Display Brightness: Day / Night |
| `RCtrl+RShift+H` | HUD Brightness: Low / Medium / Max |
| `RShift+N` | Master Caution Reset |
| `LAlt+1` | MFI Left: Engines Page |
| `LAlt+2` | MFI Left: Flight Page |
| `LAlt+3` | MFI Left: Stores Page |
| `LAlt+4` | MFI Left: EW Page |
| `LAlt+5` | MFI Left: Navigation Page |
| `LAlt+6` | MFI Left: Cautions Page |
| `LAlt+7` | MFI Left: Tactical Page |
| `LAlt+8` | MFI Left: Radar Page |
| `RAlt+1` | MFI Right: Engines Page |
| `RAlt+2` | MFI Right: Flight Page |
| `RAlt+3` | MFI Right: Stores Page |
| `RAlt+4` | MFI Right: EW Page |
| `RAlt+5` | MFI Right: Navigation Page |
| `RAlt+6` | MFI Right: Cautions Page |
| `RAlt+7` | MFI Right: Tactical Page |
| `RAlt+8` | MFI Right: Radar Page |
| `M` | Toggle Mirrors |

### Radar

| Key | Action |
|---|---|
| `LCtrl+D` | Data Link: Send + Receive / Receive / Off |
| `LCtrl+O` | IRST On/Off |
| `I` | Radar Off / Standby / On |
| `LShift+I` | Radar Mode: Search / TWS / Ground |
| `LCtrl+I` | Radar Arrays: Nose / Nose + Cheek |
| `LShift+O` | Radar L-band Search On/Off |
| `O` | IFF Interrogator On/Off |
| `Enter` | Radar Lock / Unlock (target under cursor) |
| `J` | Radar Lock Next Target |
| `=` | Radar Range Increase |
| `-` | Radar Range Decrease |
| `;` | Radar Cursor Up (far) |
| `.` | Radar Cursor Down (near) |
| `,` | Radar Cursor Left |
| `/` | Radar Cursor Right |

## 13. Stick and throttle layouts

### Joystick - HOTAS Warthog

| Control | Action |
|---|---|
| Button 1 | Weapon Release |
| Button 2 | Gun Trigger |
| Button 3 | Autopilot - Disengage |
| Button 4 | Wheel Brakes |
| Button 5 | Weapon Station Step |
| Button 7 | Radar Lock / Unlock (target under cursor) |
| Button 8 | Radar Range Decrease |
| Button 9 | Radar Lock Next Target |
| Button 10 | Radar Range Increase |
| Button 11 | Weapon Mode AA |
| Button 12 | Weapon Mode GUN |
| Button 13 | Weapon Mode AG |
| Button 14 | HUD Declutter |
| Button 15 | Countermeasures Program Dispense |
| Button 16 | Countermeasures Mode: Off / Manual / Auto |
| Button 17 | Countermeasures Program Select |
| Button 18 | ECM On/Off |
| Button 19 | Helmet Display On/Off |
| Hat D | Trim: Nose Up |
| Hat L | Trim: Left Wing Down |
| Hat R | Trim: Right Wing Down |
| Hat U | Trim: Nose Down |

### T.16000M

| Control | Action |
|---|---|
| Button 1 | Weapon Release |
| Button 2 | Weapon Station Step |
| Button 3 | Gun Trigger |
| Button 4 | Autopilot - Disengage |
| Button 5 | Weapon Mode AA |
| Button 6 | Weapon Mode GUN |
| Button 7 | Weapon Mode AG |
| Button 8 | Autopilot - Altitude Hold On/Off |
| Button 9 | Autopilot - Attitude Hold On/Off |
| Button 10 | Master Arm On/Off |
| Button 11 | Steerpoint Next |
| Button 12 | Radar Off / Standby / On |
| Button 13 | Data Link: Send + Receive / Receive / Off |
| Button 14 | Flaps (landing) toggle |
| Button 15 | IRST On/Off |
| Button 16 | Steerpoint Previous |
| Hat D | Trim: Nose Up |
| Hat L | Trim: Left Wing Down |
| Hat R | Trim: Right Wing Down |
| Hat U | Trim: Nose Down |

### T.Flight Hotas X

| Control | Action |
|---|---|
| Button 1 | Weapon Release |
| Button 2 | Gun Trigger |
| Button 3 | Weapon Station Step |
| Button 4 | Autopilot - Disengage |
| Button 5 | Airbrake |
| Button 6 | Flaps (landing) toggle |
| Button 7 | Landing Gear Up/Down |
| Button 8 | Countermeasures Program Dispense |
| Button 9 | Radar Lock / Unlock (target under cursor) |
| Button 10 | Radar Lock Next Target |
| Button 11 | Weapon Mode AA |
| Button 12 | Weapon Mode AG |
| Hat D | Trim: Nose Up |
| Hat L | Trim: Left Wing Down |
| Hat R | Trim: Right Wing Down |
| Hat U | Trim: Nose Down |

### TWCS Throttle

| Control | Action |
|---|---|
| Button 1 | Communication menu |
| Button 2 | Radar Lock Next Target |
| Button 3 | Master Caution Reset |
| Button 4 | Radar Range Increase |
| Button 5 | Radar Range Decrease |
| Button 6 | Radar Lock / Unlock (target under cursor) |
| Button 7 | Radar Mode: Search / TWS / Ground |
| Button 8 | Landing Gear Up/Down |
| Button 9 | Wheel Brakes |
| Button 10 | Airbrake |
| Button 11 | Countermeasures Program Dispense |
| Button 12 | Dispense Flare |
| Button 13 | ECM On/Off |
| Button 14 | Dispense Chaff |
| Axis RZ | Wheel Brakes Differential (centre = none) |
| Axis X | Radar Cursor Horizontal |
| Axis Y | Radar Cursor Vertical |
| Axis SLIDER1 | Zoom View |

### Throttle - HOTAS Warthog

| Control | Action |
|---|---|
| Button 1 | Radar Lock / Unlock (target under cursor) |
| Button 3 | Radar Off / Standby / On |
| Button 4 | Radar Mode: Search / TWS / Ground |
| Button 5 | IRST On/Off |
| Button 6 | Radar Arrays: Nose / Nose + Cheek |
| Button 7 | Radar Lock Next Target |
| Button 8 | Communication menu |
| Button 9 | Airbrake OFF |
| Button 10 | Airbrake ON |
| Button 11 | Dispense Flare |
| Button 12 | Dispense Chaff |
| Button 13 | Panel Lighting: Off / Dim / Bright |
| Button 14 | Navigation Lights On/Off |
| Button 15 | Weapon Station Step |
| Button 18 | Left Engine Stop |
| Button 19 | Right Engine Stop |
| Button 20 | APU On/Off |
| Button 21 | Landing Gear Up/Down |
| Button 22 | Flaps Up |
| Button 23 | Flaps Down |
| Button 26 | Master Caution Reset |
| Button 31 | Engine Start Button L |
| Button 32 | Engine Start Button R |
| Axis X | Radar Cursor Horizontal |
| Axis Y | Radar Cursor Vertical |
| Axis SLIDER1 | Zoom View |
