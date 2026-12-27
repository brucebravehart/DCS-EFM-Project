"""Lessons 4 to 14 of the Training menu: one system of the Su-57 each, step by step. make_quickstart.py calls build().
Every message waits until the pilot has really done the step before it (cockpit parameters, switch positions, kills).
Key names come from the keyboard profile, so the texts follow when a default key changes."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # tools/
from manual.make_manual import bindings

KEYS = {n: k for rows in bindings().values() for k, n in rows}
SHOW = {"Back": "Backspace", "Num+": "Num +", "Num-": "Num -"}
def K(name): return "[" + SHOW.get(KEYS[name], KEYS[name]) + "]"          # unknown command or no default key: KeyError

ENGINES, FLIGHT, STORES, EW, NAVI, CAUTIONS, TACTICAL, RADAR = range(8)  # MFI_L_PAGE / MFI_R_PAGE
R77M, R74M2, KH58 = "{SU57_R77M}", "{SU57_R74M2}", "{SU57_KH58USHK}"
SEA = (-20000.0, 215000.0)                                               # over the water west of Anapa
is_ = lambda name, v: ("param", name, v - .1, v + .1)
over = lambda name, v: ("param", name, v, 1e6)
under = lambda name, v: ("param", name, -1e6, v)
DONE = "\n\nLesson complete."


def build(q):
    """q = the make_quickstart module (Mission and the map facts)."""
    M, P = q.Mission, q.Mission.point

    m = M("Lesson 4 - Take-off", "Lights, runway take-off with afterburner, gear up and the first climb. Krymsk runway 04.", "CAP")
    m.player("runway", payload=q.LOAD_CLEAN, fuel=6000)
    m.step(f"You are on runway 04 with both engines running. First the lights.\n\nNavigation lights: {K('Navigation Lights On/Off')}.", ("wait", 4), show=300, light=125)
    m.step(f"Landing light: press {K('Gear Light: Off / Taxi / Landing')} twice (taxi, then landing).", ("arg", 125, .5, 1), show=300, light=127)
    m.step(f"Hold the wheel brakes ({K('Wheel Brakes')}) and move the throttle to full power. Past 80 % of its travel the afterburner lights.",
           ("arg", 127, .9, 1.1), show=120)
    m.step("Afterburners are lit. Release the brakes and keep the jet straight with the rudder. At 270 km/h raise the nose gently.",
           over("FM_AB_L", .3), show=60)
    m.step(f"Airborne. Gear up: {K('Landing Gear Up/Down')}. The flaps look after themselves.", ("param", "FM_WOW", -.1, .5), over("FM_ALT", 45), show=60)
    m.step("Gear is up. Leave afterburner (throttle below 80 %) to save fuel: it burns about five times as much.", under("FM_GEAR", .05), show=60)
    m.step("Climb to 1500 m at about 700 km/h. The green marker on the HUD shows where the jet is really going.", under("FM_AB_L", .05), show=120)
    m.step(f"1500 m. Lights off: {K('Navigation Lights On/Off')} and {K('Gear Light: Off / Taxi / Landing')}. To fly a landing, take Lesson 2." + DONE,
           over("FM_ALT", 1500), show=60)
    m.save("Su-57 Lesson 04 Takeoff.miz", q.RWY04_MID, q.TRAINING)

    rt = [P(-20000, 255000, 5000, 220.0), P(5000, 235000, 5000, 220.0), P(20000, 270000, 5000, 220.0)]
    m = M("Lesson 5 - Displays and HUD", "The two displays and their eight pages, the map, the HUD and the helmet display.", "CAP")
    m.player("air", payload=q.LOAD_BAYS, fuel=6000, x=-20000, y=300000, alt=5000, hdg=math.radians(270), speed_kmh=800, route=rt)
    m.step(f"The autopilot can fly while you look around: {K('Autopilot - Altitude Hold On/Off')} holds the altitude.", ("wait", 4), show=300)
    m.step("The two displays have the same eight pages. LAlt + a number picks the page on the left display, RAlt + a number on the right one. "
           f"You can also click the page names.\n\nEngines on the left display: {K('MFI Left: Engines Page')}.", is_("FM_AP_MODE", 2), show=300)
    m.step(f"Engines: RPM, temperature, fuel flow and the tanks.\n\nNow stores: {K('MFI Left: Stores Page')}.", is_("MFI_L_PAGE", ENGINES), show=300)
    m.step(f"Stores: what hangs in which bay, gun rounds and countermeasures.\n\nNavigation: {K('MFI Left: Navigation Page')}.", is_("MFI_L_PAGE", STORES), show=300)
    m.step(f"Navigation: steerpoint, distance, time and the nearest radio beacon.\n\nThe tactical map: {K('MFI Left: Tactical Page')}.", is_("MFI_L_PAGE", NAVI), show=300)
    m.step(f"The map shows your route, radar contacts, friends from the data link and threats. Change its range with {K('MFI Map Range Step')}.\n\n"
           f"Then the electronic warfare page on the right display: {K('MFI Right: EW Page')}.", is_("MFI_L_PAGE", TACTICAL), show=300)
    m.step(f"Here you see radars that look at you and missiles that come at you.\n\nThe HUD can drop everything but the basics: {K('HUD Declutter')}.", is_("MFI_R_PAGE", EW), show=300)
    m.step(f"Decluttered. Press {K('HUD Declutter')} again to bring it back.", is_("HUD_DECLUTTER", 1), show=300)
    m.step(f"HUD brightness: {K('HUD Brightness: Low / Medium / Max')}. Helmet display: {K('Helmet Display On/Off')}; it shows speed, altitude and the target when you "
           f"look away from the HUD.\n\nPut the flight page back on the right display: {K('MFI Right: Flight Page')}.", is_("HUD_DECLUTTER", 0), show=300)
    m.step("You know your way around." + DONE, is_("MFI_R_PAGE", FLIGHT), show=60)
    m.save("Su-57 Lesson 05 Displays.miz", (-5000, 265000), q.TRAINING)

    x, y = SEA
    m = M("Lesson 6 - Radar and R-77M", "Find, lock and shoot a transport 45 km away with the radar and a radar-guided missile from the bay.", "CAP")
    m.player("air", payload={4: R74M2, 9: R74M2, 5: R77M, 6: R77M, 7: R77M, 8: R77M}, fuel=6000, x=x, y=y, alt=6000, hdg=0.0, speed_kmh=850)
    g = m.air("blue", "Target", "C-130", "Transport", x + 45000, y + 1500, 6000, 0.0, 480, fuel=15000, skill="Average", leg_m=200000)
    m.step(f"An unarmed transport flies 45 km ahead, away from you.\n\nRadar page on the left display: {K('MFI Left: Radar Page')}.", ("wait", 4), show=300)
    m.step(f"Your position is at the bottom, distance goes upwards. The radar has three states: off, standby, on. In the air it starts ON; if the page says "
           f"otherwise, press {K('Radar Off / Standby / On')}.", is_("MFI_L_PAGE", RADAR), show=120)
    m.step(f"The radar is transmitting. The number in the corner is the range of the picture. Set it to 160 km: {K('Radar Range Increase')}.", ("wait", 12), is_("RDR_POWER", 2), show=300)
    m.step(f"The target is much closer than that. Back to 80 km: {K('Radar Range Decrease')}.", is_("RDR_RANGE_KM", 160), show=300)
    m.step(f"Now track-while-scan: {K('Radar Mode: Search / TWS / Ground')}. Contacts get a line for their speed and direction.", is_("RDR_RANGE_KM", 80), show=300)
    m.step(f"The transport should be a symbol near the middle. Put the cursor on it with {K('Radar Cursor Up (far)')} {K('Radar Cursor Down (near)')} "
           f"{K('Radar Cursor Left')} {K('Radar Cursor Right')} (or the mini-stick) and press {K('Radar Lock / Unlock (target under cursor)')}. "
           f"{K('Radar Lock Next Target')} takes the nearest target without the cursor.", is_("RDR_MODE", 2), over("RDR_COUNT", .5), show=600)
    m.step(f"Locked. The HUD shows a box around the target and a distance scale.\n\nAir-to-air mode {K('Weapon Mode AA')}, master arm on: {K('Master Arm On/Off')}.",
           is_("RDR_LOCK", 1), show=300, light=135)
    m.step(f"Choose the R-77M: press {K('Weapon Station Step')} until the HUD shows it.", is_("LAMP_MASTER_ARM", 1), show=300)
    m.step("Fly towards the target. The two marks on the HUD scale are the longest shot and the shot it cannot outrun. When the HUD shows the launch cue "
           f"(SHOOT, in Russian ПР), press {K('Weapon Release')}.", is_("HUD_WPN_TYPE", 7), show=600)
    m.step("The bay opens, the missile drops, then its motor lights. Keep the target locked: the missile needs your radar until it is close.", over("SND_RELEASE", .5), show=60)
    m.step("Target destroyed. Shorter shots hit more often; a fighter that turns away halves the range." + DONE, ("dead", g), show=60)
    m.save("Su-57 Lesson 06 Radar.miz", (x + 20000, y), q.TRAINING)

    m = M("Lesson 7 - Autopilot and navigation", "Altitude hold, attitude hold, return to level, steerpoints and radio beacons.", "CAP")
    rt = [P(-30000, 260000, 6000, 220.0), P(0, 240000, 6000, 220.0), P(15000, 275000, 6000, 220.0)]
    m.player("air", payload=q.LOAD_CLEAN, fuel=6000, x=-30000, y=300000, alt=6000, hdg=math.radians(270), speed_kmh=800, route=rt)
    m.step(f"Fly level and press {K('Autopilot - Altitude Hold On/Off')}: altitude hold.", ("wait", 4), show=300)
    m.step(f"AP ALT is on the HUD. The autopilot keeps this altitude. Switched on in a turn, it keeps the turn too.\n\nSwitch it off: {K('Autopilot - Disengage')}. "
           "A firm pull on the stick does the same.", is_("FM_AP_MODE", 2), show=300)
    m.step(f"Now climb at about 10 degrees and press {K('Autopilot - Attitude Hold On/Off')}: attitude hold keeps the climb and the bank.", is_("FM_AP_MODE", 0), show=300)
    m.step(f"AP ATT. Now the button for when you have lost the horizon: {K('Autopilot - Return to Level Flight')} rolls level, stops the climb and holds the altitude.",
           is_("FM_AP_MODE", 1), show=300)
    m.step(f"The jet is level and altitude hold is on.\n\nNavigation page on the left display: {K('MFI Left: Navigation Page')}.", is_("FM_AP_MODE", 2), show=300)
    m.step(f"The page shows the steerpoint and how to get there; the HUD has the course too. Next steerpoint: {K('Steerpoint Next')}.", is_("MFI_L_PAGE", NAVI), show=300)
    m.step(f"The page also shows the nearest radio beacon. Step to the next one with {K('Radio Beacon Next (farther)')}.\n\nThe map has your route as well: "
           f"{K('MFI Left: Tactical Page')}.", over("NAV_WP", 1.5), show=300)
    m.step("Follow the route if you like, or land at Krymsk." + DONE, is_("MFI_L_PAGE", TACTICAL), show=60)
    m.save("Su-57 Lesson 07 Autopilot and Navigation.miz", (-10000, 270000), q.TRAINING)

    tx, ty = 12000.0, 300000.0
    m = M("Lesson 8 - Bombing", "Dive bombing with the computed impact point: four FAB-500 from the main bays on parked trucks.", "Ground Attack")
    g = m.ground("blue", "Trucks", [("Ural-375", 40 * (i // 5) - 20, 40 * (i % 5) - 80) for i in range(10)], tx, ty)
    m.player("air", payload=q.LOAD_STRIKE, fuel=5000, x=tx - 20000, y=ty, alt=3500, hdg=0.0, speed_kmh=700, route=[P(tx, ty, 3500, 195.0), P(tx + 20000, ty, 3500, 195.0)])
    m.step(f"Ten trucks are parked 20 km ahead, at the steerpoint.\n\nAir-to-ground mode: {K('Weapon Mode AG')}.", ("wait", 4), show=300)
    m.step(f"The HUD shows FAB-500 and how many you have. Master arm on: {K('Master Arm On/Off')}.", is_("WPN_MODE", 1), show=300, light=135)
    m.step("Stay at 3500 m until the trucks are about 3 km ahead, then roll over and dive at about 45 degrees, throttle back.", is_("LAMP_MASTER_ARM", 1), show=300)
    m.step("The cross in the circle is where the bomb would land if you released it now. Two bars over it mean the point is still below the HUD.\n\n"
           f"Bring the cross onto the trucks, wings level, and press {K('Weapon Release')}. Release above 1000 m, then pull out.", is_("HUD_CCIP_VIS", 1), under("FM_ALT", 3200), show=300)
    m.step("Bomb away. Pull out and climb. The doors close by themselves. You have three more: come round again and drop until all trucks are gone. "
           "The pipper knows nothing about wind.", over("SND_RELEASE", .5), show=60)
    m.step("All trucks destroyed. Excellent." + DONE, ("dead", g), show=60)
    m.save("Su-57 Lesson 08 Bombing.miz", (tx - 8000, ty), q.TRAINING)

    sx, sy = 20000.0, 255000.0
    m = M("Lesson 9 - Anti-radar missile", "Kh-58UShK against the radar of an SA-6 battery, fired from outside its reach.", "SEAD")
    g = m.ground("blue", "SA-6", [("Kub 1S91 str", 0, 0)], sx, sy)
    m.ground("blue", "Launchers", [("Kub 2P25 ln", 150, 0), ("Kub 2P25 ln", -150, 0)], sx, sy)
    m.player("air", payload={3: KH58, 10: KH58, 4: R74M2, 9: R74M2}, fuel=6000, x=sx - 65000, y=sy, alt=8000, hdg=0.0, speed_kmh=850, route=[P(sx, sy, 8000, 236.0)])
    m.step(f"An SA-6 battery stands 65 km ahead, at the steerpoint. It reaches about 25 km; your Kh-58UShK reaches much farther.\n\nElectronic warfare page: {K('MFI Right: EW Page')}.",
           ("wait", 4), show=300)
    m.step("Keep flying towards the steerpoint until the radar appears on the page.", is_("MFI_R_PAGE", EW), show=300)
    m.step(f"There it is. The missile homes on its radar beam, so the radar has to be on when you fire.\n\nAir-to-ground mode {K('Weapon Mode AG')}, master arm "
           f"{K('Master Arm On/Off')}.", over("RWR_COUNT", .5), show=300, light=135)
    m.step(f"The HUD must show the Kh-58; {K('Weapon Station Step')} changes the weapon.", is_("WPN_MODE", 1), is_("LAMP_MASTER_ARM", 1), show=300)
    m.step(f"Point the nose at the steerpoint, about 40 to 50 km away, and press {K('Weapon Release')}. Then turn away.", is_("HUD_WPN_TYPE", 10), show=300)
    m.step("Missile away. Turn away now: do not go closer than 30 km to the battery. If this one misses, you have a second.", over("SND_RELEASE", .5), show=60)
    m.step("The radar is destroyed. Without it the launchers are blind." + DONE, ("dead", g), show=60)
    m.save("Su-57 Lesson 09 Anti-radar.miz", (sx - 30000, sy), q.TRAINING)

    m = M("Lesson 10 - Defence", "Radar warning, missile warning, countermeasures and the jammer against a real SA-6 battery.", "CAP")
    m.ground("blue", "SA-6", [("Kub 1S91 str", 0, 0), ("Kub 2P25 ln", 150, 0)], sx, sy)
    m.player("air", payload=q.LOAD_CLEAN, fuel=6000, x=sx - 45000, y=sy, alt=6000, hdg=0.0, speed_kmh=900)
    m.step(f"An SA-6 battery 45 km ahead will shoot at you. Get ready first.\n\nElectronic warfare page: {K('MFI Right: EW Page')}.", ("wait", 4), show=300)
    m.step(f"Countermeasures switch: press {K('Countermeasures Mode: Off / Manual / Auto')} until it is on AUTO. Then chaff and flares leave by themselves when a missile comes.",
           is_("MFI_R_PAGE", EW), show=300, light=139)
    m.step(f"By hand it works too: {K('Countermeasures Program Dispense')} runs a program, {K('Countermeasures Program Select')} picks another, "
           f"{K('Dispense Chaff')} drops one chaff, {K('Dispense Flare')} one flare.\n\nJammer on: {K('ECM On/Off')}.", is_("CM_MODE", 2), show=300)
    m.step("Keep flying towards the battery and watch the page. A letter is a radar that sees you.", is_("ECM_ON", 1), show=300)
    m.step("A radar is looking at you. A red ring means it has locked you; a double red ring means a missile is in the air.", over("RWR_COUNT", .5), show=120)
    m.step("MISSILE LAUNCH! Turn until the missile is at your 3 or 9 o'clock, dive and keep turning hard. The countermeasures do the rest.\n\nThe HUD shows its clock position, "
           "the red arrowhead on the page moves inwards as it comes closer.", is_("RWR_LAUNCH_RAW", 1), show=60)
    m.step("You are still alive. Turn away from the battery, descend and leave its range (25 km).", ("wait", 40), is_("RWR_LAUNCH_RAW", 0), show=120)
    m.step("Its radar has lost you. Chaff works against radar missiles, flares against heat-seeking ones; both work far better while you turn." + DONE,
           under("RWR_COUNT", .5), show=60)
    m.save("Su-57 Lesson 10 Defence.miz", (sx - 20000, sy), q.TRAINING)

    m = M("Lesson 11 - Data link and IRST", "Attack without your own radar: targets from an A-50 and the infrared sensor, then a heat-seeking missile.", "CAP")
    awacs = {1: {"number": 1, "auto": True, "id": "AWACS", "enabled": True, "params": {}}}
    m.air("red", "A-50", "A-50", "AWACS", x - 60000, y + 30000, 9000, 0.0, 600, fuel=70000, tasks=awacs, leg_m=250000)
    g = m.air("blue", "Target", "C-130", "Transport", x + 30000, y, 5000, 0.0, 450, fuel=15000, skill="Average", leg_m=200000)
    m.player("air", payload={4: R74M2, 9: R74M2}, fuel=6000, x=x, y=y, alt=5000, hdg=0.0, speed_kmh=850)
    m.step(f"A radar shows everyone where you are. So switch it to standby or off: {K('Radar Off / Standby / On')}.", ("wait", 4), show=300)
    m.step(f"You are silent now. A friendly A-50 watches the area and sends its picture over the data link.\n\nTactical page: {K('MFI Left: Tactical Page')}.",
           under("RDR_POWER", 1.5), show=300)
    m.step(f"The outlined symbols come from the data link. {K('Data Link: Send + Receive / Receive / Off')} steps through send and receive, receive only, and off. Set RECEIVE only: "
           "then you do not transmit at all.\n\n(If the page says N/A, your DCS version does not support it. Press the key once anyway to go on.)",
           ("wait", 15), is_("MFI_L_PAGE", TACTICAL), show=300)
    m.step(f"Receive only. The infrared sensor (IRST) sees the heat of engines and also sends nothing. It is on from the start; {K('IRST On/Off')} switches it. Its dashed lines on the map show a "
           "direction, not a distance.\n\nFly north until you are closer than 10 km to the target.", is_("NAT_DL", 1), show=300)
    m.step(f"Meanwhile: air-to-air mode {K('Weapon Mode AA')}, master arm {K('Master Arm On/Off')}.", ("wait", 15), show=300, light=135)
    m.step(f"R-74M2 ready. Put the target into the seeker circle on the HUD. A steady tone means the missile sees it: press {K('Weapon Release')} inside about 8 km.",
           is_("LAMP_MASTER_ARM", 1), show=600)
    m.step("Target destroyed, and it never had a radar warning." + DONE, ("dead", g), show=60)
    m.save("Su-57 Lesson 11 Data Link and IRST.miz", (x + 10000, y), q.TRAINING)

    m = M("Lesson 12 - Thrust vectoring", "The three flight control modes, high angle of attack and recovery. 8000 m, clean jet.", "CAP")
    m.player("air", payload=q.LOAD_CLEAN, fuel=4000, x=x, y=y, alt=8000, hdg=0.0, speed_kmh=750)
    m.step("In the NORM mode the computer protects you: 9 g and 26 degrees angle of attack at most.\n\nSlow down below 450 km/h and pull the stick fully back. The jet will not stall.",
           ("wait", 4), show=300)
    m.step(f"More than 18 degrees, and still under control. That is the limiter. Lower the nose.\n\nNow switch the limiter off: {K('FCS Mode Cycle')} until the flight page on the right display shows OVERRIDE.",
           over("FM_AOA", 18), show=300)
    m.step("OVERRIDE: up to 70 degrees, held by the thrust vectoring nozzles. Stay above 4000 m.\n\nFly level at about 400 km/h, full afterburner, and pull hard: the Cobra.",
           is_("FM_FCS_MODE", 1), show=300)
    m.step("More than 45 degrees! The nose points at the sky while the jet flies on. Push the stick forward to come back, keep the power on.", over("FM_AOA", 45), show=60)
    m.step(f"Back in normal flight. The same without thrust vectoring: switch it off with {K('Thrust Vectoring On/Off')}.", ("wait", 5), ("param", "FM_AOA", -5, 15), show=300, light=117)
    m.step(f"Feel how lazy the nose is at low speed now. Switch it on again: {K('Thrust Vectoring On/Off')}.", ("arg", 117, -.1, .5), show=300, light=117)
    m.step(f"Back to NORM: {K('FCS Reset')}. High angles of attack cost all your speed. Use them for one shot, never as a habit.", ("arg", 117, .5, 1.1), show=300)
    m.step("NORM. The limiter protects you again." + DONE, is_("FM_FCS_MODE", 0), show=60)
    m.save("Su-57 Lesson 12 Thrust Vectoring.miz", (x + 10000, y), q.TRAINING)

    hdg, kx, ky, alt = math.radians(90), -30000.0, 255000.0, 6000.0
    m = M("Lesson 13 - Air refuelling", "Probe out, contact with an IL-78M and 300 kg of fuel. The hardest lesson: take your time.", "CAP")
    tanker = {1: {"number": 1, "auto": True, "id": "Tanker", "enabled": True, "params": {}}}
    m.air("red", "Tanker", "IL-78M", "Refueling", kx, ky, alt, hdg, 500, fuel=90000, tasks=tanker, leg_m=250000)
    m.player("air", payload=q.LOAD_CLEAN, fuel=2500, x=kx - 300, y=ky - 400, alt=alt - 30, hdg=hdg, speed_kmh=510)
    m.step(f"The IL-78M tanker is ahead of you at 500 km/h. Probe out: {K('Refuelling Probe In/Out')}. It takes 4 seconds.", ("wait", 4), show=300, light=131)
    m.step("Probe is out. Call the tanker: radio menu (\\), Tanker, Intent to refuel. Fly behind the right wing hose, 30 m back, and match its speed first.", over("FM_PROBE", .95), show=300)
    m.step("Then move in at walking speed, 3 to 5 km/h faster. Look at the tanker, not at the basket; make tiny corrections and wait. Say Ready pre-contact on the radio when you are steady.\n\n"
           "This lesson ends when you have taken 300 kg.", ("wait", 30), show=300)
    m.step(f"Fuel is flowing and you have your 300 kg. Drop back slowly, straight behind the hose, then probe in: {K('Refuelling Probe In/Out')}.", over("FM_FUEL", 2800), show=300, light=131)
    m.step("Well flown." + DONE, under("FM_PROBE", .05), show=60)
    m.save("Su-57 Lesson 13 Refuelling.miz", (kx, ky), q.TRAINING)

    x1, y1 = q.RWY04_THR[0] - 55000 * math.cos(q.RWY04_HDG), q.RWY04_THR[1] - 55000 * math.sin(q.RWY04_HDG)
    m = M("Lesson 14 - Emergencies", "An engine fails, then the hydraulics. Bring the jet home to Krymsk on what is left.", "CAP")
    m.player("air", payload=q.LOAD_CLEAN, fuel=3000, x=x1, y=y1, alt=4000, hdg=q.RWY04_HDG, speed_kmh=650,
             route=[P(q.RWY04_MID[0], q.RWY04_MID[1], q.KRYMSK_ELEV, 75.0, "Land", "Landing", airdrome=q.KRYMSK)])
    m.fail("ENG_L", 1); m.fail("HYD", 3)
    m.step(f"You are 55 km from Krymsk, flying home. Something will break in the next minutes. Look at the cautions page: {K('MFI Right: Cautions Page')}.", ("wait", 4), show=120)
    m.step(f"The left engine has failed and this one will not start again. More power on the right one, hold the nose straight with a little rudder.\n\nSilence the warning: {K('Master Caution Reset')}. "
           f"Stop the dead engine: {K('Left Engine Stop')}.", is_("FM_FAIL_ENG_L", 1), show=120)
    m.step("One engine is plenty for level flight. Its generator feeds everything. Keep going towards Krymsk and slow to 450 km/h.", ("wait", 20), show=60)
    m.step(f"Hydraulic system 1 has failed. The controls answer more slowly and the gear lever hardly works.\n\nUse the emergency bottle: {K('Emergency Gear Extension PULL')} (below 450 km/h).",
           is_("FM_FAIL_HYD", 1), show=300, light=123)
    m.step("Gear is down and locked. Fly a long, flat approach at 290 km/h. Move the throttle gently: every change turns the nose.", over("FM_GEAR", .95), show=120)
    m.step(f"You are down. Drag chute: {K('Drag Chute - Release / Jettison')}, then brakes.\n\nIf it ever gets worse than this: hold {K('Eject (hold)')} for one second to eject." + DONE,
           is_("FM_WOW", 1), show=60)
    m.save("Su-57 Lesson 14 Emergencies.miz", q.RWY04_MID, q.TRAINING)
