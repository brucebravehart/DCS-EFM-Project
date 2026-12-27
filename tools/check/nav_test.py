"""Unit test for the waypoint maths in SU57/Cockpit/Scripts/Systems/nav_math.lua (roadmap AV-4). No DCS.

    python tools/check/nav_test.py          # exit 0 = pass
"""
import sys
from pathlib import Path
from lupa import LuaRuntime

SRC = Path(__file__).resolve().parents[2] / "SU57" / "Cockpit" / "Scripts" / "Systems" / "nav_math.lua"
L = LuaRuntime()
L.execute(SRC.read_text(encoding="utf-8"))
N = L.globals().NAV

fails = 0
def check(name, got, want, tol=1e-6):
    global fails
    ok = abs(got - want) <= tol
    fails += not ok
    print(f"{'ok  ' if ok else 'FAIL'}  {name}: {got:.3f} (want {want})")

# coordinates: x north, z east
for (dn, de, brg) in ((1000, 0, 0), (0, 1000, 90), (-1000, 0, 180), (0, -1000, 270), (1000, 1000, 45)):
    b, r = N.bearing_range(0, 0, dn, de)
    check(f"bearing to ({dn},{de})", b, brg, 1e-6)
b, r = N.bearing_range(100, 200, 3100, 4200)
check("range 3-4-5", r, 5000, 1e-6)
check("relative 10 vs hdg 350 (right)", N.relative(10, 350), 20)
check("relative 350 vs hdg 10 (left)", N.relative(350, 10), -20)
check("relative behind", abs(N.relative(180, 0)), 180)
check("step past last wraps to 1", N.step(5, 5, 1), 1)
check("step back from 1 wraps to last", N.step(1, 5, -1), 5)
check("first steerpoint skips departure", N.first(4), 2)
check("first with a 1-point route", N.first(1), 1)
check("ete 60 km at 250 m/s", N.ete_min(60000, 250), 4.0)
check("ete when stopped", N.ete_min(60000, 0), 0)
# ILS (AV-6): Batumi RWY 13 localizer / glideslope from Mods/terrains/Caucasus/Beacons.lua
loc = L.table_from({"x": -356584.8, "y": 10.0, "z": 618472.4, "dir": -54.415, "freq": 110.3})
gs = L.table_from({"x": -355396.8, "y": 10.0, "z": 616600.5, "dir": -54.415, "freq": 110.3})
import math
def along(dist, side=0.0):          # point on the approach, dist m from the localizer, side m to the right of course
    a = math.radians(-54.415); r = math.radians(-54.415 - 90)
    return -356584.8 + dist * math.cos(a) + side * math.cos(r), 618472.4 + dist * math.sin(a) + side * math.sin(r)
n, e = along(12000)
r_gs = math.hypot(n - gs["x"], e - gs["z"])
d, g, rng, course = N.ils(n, 10 + r_gs * math.tan(math.radians(3)), e, 125.6, loc, gs)[:4]
check("ILS on course: localizer deviation", d, 0, 1e-3)
check("ILS on glide path: glideslope deviation", g, 0, 1e-3)
check("ILS course", course, 125.585, 1e-3)
n, e = along(12000, 300)                                     # right of course -> fly left
d, g, rng, course = N.ils(n, 800, e, 125.6, loc, gs)[:4]
check("ILS right of course: fly left (negative)", min(0, d), d)
check("ILS 300 m right at 12 km: deviation", d, -math.degrees(math.atan(300 / 12000)), 0.01)
check("ILS too high: glideslope above (positive)", max(0, g), g)
check("ILS behind / wrong heading: no signal", 1 if N.ils(n, 500, e, 305.6, loc, gs) is None else 0, 1)
b, bg = N.ils_select(n, 500, e, 125.6, L.table_from([loc]), L.table_from([gs]))
check("ILS select finds the localizer and its glideslope", 1 if (b is not None and bg is not None) else 0, 1)
# Map projection (AV-14): heading-up, ring 0.8 = range
x, y, inside, d = N.map_xy(0, 0, 10000, 0, 0, 20000, 0.8)
check("map: point 10 km ahead, heading north -> straight up", y, 0.4, 1e-9)
x, y, inside, d = N.map_xy(0, 0, 10000, 0, 90, 20000, 0.8)
check("map: point due north, heading east -> to the left", x, -0.4, 1e-9)
check("map: 30 km at 20 km range is outside", 1 if not N.map_xy(0, 0, 30000, 0, 0, 20000, 0.8)[2] else 0, 1)
rows = N.route_card(L.eval("{ { x = 0, y = 0, alt = 20, speed = 0 }, { x = 0, y = 30000, alt = 5000, speed = 250 }, { x = 30000, y = 30000 } }"))
row = lambda i: [rows[i][c] for c in range(1, 7)]
for name, got, want in (("departure", row(1), ["1", "-", "-", "20", "-", "-"]),
                        ("leg east 30 km at 900 km/h", row(2), ["2", "090", "30", "5000", "900", "02:00"]),
                        ("leg north, no alt / speed", row(3), ["3", "000", "30", "-", "-", "-"])):
    fails += got != want
    print(f"{'ok  ' if got == want else 'FAIL'}  route card, {name}: {got}")
# Autopilot guidance (FM-14, FM-16)
s = L.table()
check("waypoint 5 km ahead: not reached", 1 if N.reached(s, 5000, 250) else 0, 0)
check("waypoint 280 m ahead: reached", 1 if N.reached(L.table(), 280, 250) else 0, 1)
s = L.table(); N.reached(s, 900, 250)
check("flown past at 900 m: reached", 1 if N.reached(s, 1150, 250) else 0, 1)
s = L.table(); N.reached(s, 9000, 250)
check("turning back to a waypoint behind: not reached", 1 if N.reached(s, 9500, 250) else 0, 0)
r = L.eval("{ { alt = 20, type = 'TakeOffParking' }, { alt = 5000, type = 'Turning Point', alt_type = 'BARO' }, { alt = 300, alt_type = 'RADIO' }, { alt = 450, type = 'Land' } }")
check("route altitude", N.route_alt(r, 2), 5000)
check("route altitude: height above ground is not used", N.route_alt(r, 3), 5000)
check("route altitude: a landing point does not send the jet to the runway", N.route_alt(r, 4), 5000)
check("route altitude: none known", N.route_alt(r, 1), 0)
trk, vs = N.approach(0, 0, 12000, 125.6, 10000, 80)
check("approach on course: course", trk, 125.6, 1e-6)
check("approach on glide path: 3 deg descent at 80 m/s", vs, -80 * math.tan(math.radians(3)), 1e-6)
trk, vs = N.approach(-1, -1, 12000, 125.6, 10000, 80)
check("approach right of course: turns left", 1 if 95.6 <= trk < 125.6 else 0, 1)
check("approach below the glide path: level", vs, 0)
trk, vs = N.approach(2, None, 30000, 350, None, 80)
check("approach far left of course north-west: wraps", 1 if 0 <= trk <= 20 else 0, 1)
check("approach without glide path: level", vs, 0)
print("nav test:", "PASS" if not fails else f"FAIL ({fails})")
sys.exit(1 if fails else 0)
