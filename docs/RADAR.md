# Su-57 radar, data link and displays (0.5.0)

## What the real jet has (public sources)

| Part | What it is | Source |
|---|---|---|
| N036-1-01 | Nose X-band AESA, 1,514 T/R modules. Tracks 60 targets and engages 16 in the air, or 4 on the ground | Wikipedia "Byelka (radar)" |
| N036B-1-01 | Two side-looking X-band AESAs in the forward-fuselage cheeks, 404 T/R modules each. They widen the field of regard to the sides | Wikipedia "Byelka (radar)" |
| N036L-1-01 | Two L-band arrays in the wing leading edges: coarse early detection, also of stealthy aircraft (position good to kilometres, no missile guidance; how well it works is disputed) | Wikipedia; Key.aero; Britannica; Millennium 7 |
| N036Sh | IFF ("Pokosnik"), a system of its own with antennas in the LEVCONs. It can be pointed by the optical sensors while the radar is silent | Millennium 7 |
| 101KS "Atoll" | IRST (101KS-V), UV missile warning (101KS-U), DIRCM (101KS-O), targeting pod (101KS-N) | Wikipedia "Sukhoi Su-57" |
| L402 "Himalayas" | EW suite, using its own arrays and the N036 | Wikipedia "Sukhoi Su-57" |
| S-111 | Communications and encrypted data exchange with other aircraft and command posts | Wikipedia "Sukhoi Su-57" |
| Cockpit | Two 15" MFIs plus a small one, 30 x 22 deg HUD, ZSh-10B helmet with the NSTsI-50 display. Pilots who have seen it say it is "practically no different" from the Su-35S | Wikipedia; RG.ru / Fighterbomber |
| Weapon bays | Main bays use UVKU-50 ejection launchers (missiles are pushed out); side bays use VPU-50 rails | Wikipedia "Sukhoi Su-57" |

No public source gives scan angles, mode names or display colours. Where we needed those, we used conventions
from Russian fighters (Su-27 / Su-35 abbreviations) and said so in the code.

## What the mod does

**Radar (`Systems/radar_n036.lua` + `Systems/radar.lua`)**
- DCS's own simple radar (`avSimpleRadar`) does the detection and the single-target track. A radar missile fired
  while that track is held is guided by DCS. The Su-35S community mod's custom-radar option uses the same
  class; we use it as a pattern only.
- Modes:
  - search (ОБЗ);
  - track-while-scan (СНП), which adds velocity vectors, altitude and track numbers;
  - ground / sea (ЗМЛ), which scans 10 deg down and shows contacts below you.
- Arrays: nose only (+-60 deg), or nose plus cheek arrays (+-120 deg).
- IFF (O switches it): hostile red, friendly green; with it off every contact is amber (unknown).
- L-band search (LShift+O): with only the nose array searching, contacts out to the sides appear on the tactical page as
  amber rings marked L, rounded to 5 deg and 5 km. No height, no lock: turn towards them or switch the side arrays on.
- Lock: put the cursor on a contact and press Enter. J steps the lock to the next target.
- Launch zone: our estimate for the R-77 / R-73 against the locked target, shown on the HUD scale and as "ПР"
  (launch authorised).

**Limits of DCS (not fixable in a mod's Lua)**
- **One track at a time.** DCS's simple radar holds a single target track. The real jet engages 16 targets at
  once. You can fire, keep the lock until the missile goes active, then lock the next target.
- **Detection range follows DCS's radar model** (target RCS, aspect, clutter), the same for every radar in DCS.
  The L-band arrays cannot detect anything DCS's radar does not, so they give no extra range against stealthy aircraft.
- **Data link (0.10.0):** cockpit Lua cannot receive other units' tracks, but the flight-model DLL can use DCS's own
  network (`SU57_EFM/src/Native.cpp`, not an interface ED documents). The S-111 page (ТАКТ) shows those tracks as outlined
  symbols and does not repeat contacts our own radar already shows. It also fuses our own sensors:
  - radar tracks with IFF;
  - RWR emitters on their bearings;
  - the route and airfields.
  - IRST bearings (dashed amber lines; heat gives a direction but no range). A green or red ring at the end names the
    aircraft when a radar or data-link track lies on the same bearing; with the radar silent the data link alone does it.
- **Interface details marked "(verify)"** in `radar.lua` come from the Su-35S mod, not from ED documentation:
  - the parameter names and units;
  - the lock commands (509 / 510);
  - the unlock command (100).

  The DCS test confirms them.

**Bay launches:** the main-bay stations 5-8 are now ejector stations (pylon type 1, `eject_dir` straight down),
as stock DCS does for the F-14's Phoenix stations and the F/A-18C's fuselage AIM-7 / AIM-120 stations. The
missile drops clear of the bay before its motor lights. The side bays and wing pylons stay rails.

**Displays**
- A cockpit photo supplied by the user shows both large MFIs in green monochrome:
  - left: a ring-and-spoke plot;
  - right: round instruments (a large attitude ball, small dials below it, round dials to the right and a side
    view of the jet).

  The tactical and flight pages copy that arrangement.
- MFIs: black screen and page keys along the top and bottom edges, with the selected page boxed.
- A flight-data strip along the top.
- Red / green / amber for hostile / friendly / unknown and for cautions.
- Russian labels by default. Options > Special > Su-57 > Cockpit language switches all displays to English. The
  dictionary is in `Cockpit/Scripts/lang_ru.lua`.
- MFI pages: РЛС radar, ТАКТ tactical, ВООР stores, РЭБ EW, ДВИГ engines, ПОЛЕТ flight, НАВ navigation, ОТК
  cautions.
