"""Unit test for SU57/Cockpit/Scripts/Systems/ballistics.lua (CCIP, roadmap HUD-8). No DCS.

The references are ED's own characteristic times (fall time from 2000 m, released level at 40 m/s) for three stock
bombs with different drag, from the weapon files in DCS's CoreMods.

    python tools/check/ballistics_test.py          # exit 0 = pass
"""
import math
import sys
from pathlib import Path
from lupa import LuaRuntime

SRC = Path(__file__).resolve().parents[2] / "SU57" / "Cockpit" / "Scripts" / "Systems" / "ballistics.lua"
L = LuaRuntime()
L.execute(SRC.read_text(encoding="utf-8"))
B = L.globals().BALL
flat = L.eval("function() return 0 end")
slope = L.eval("function(x, z) return x * 0.1 end")

fails = 0
def check(name, got, want, tol):
    global fails
    ok = abs(got - want) <= tol
    fails += not ok
    print(f"{'ok  ' if ok else 'FAIL'}  {name}: {got:.3f} (want {want} +-{tol})")

vacuum = L.eval("{ mass = 1e9, caliber = 0.1, cx = 0.29 }")
x, y, z, t = B.impact(vacuum, 0, 2000, 0, 200, 0, 0, flat, 0.2, 90)
check("vacuum fall time", t, math.sqrt(2 * 2000 / 9.80665), 0.02)
check("vacuum range", x, 200 * math.sqrt(2 * 2000 / 9.80665), 4)
for name, m, d, cx, want in (("Mk-82", 228, 0.273, 0.14, 20.32), ("FAB-250M-62", 227, 0.300, 0.168, 20.38),
                             ("SC 250", 250, 0.368, 0.236, 20.6)):
    b = L.eval(f"{{ mass = {m}, caliber = {d}, cx = {cx} }}")
    check(f"{name} characteristic time", B.impact(b, 0, 2000, 0, 40, 0, 0, flat, 0.2, 90)[3], want, 0.05)
a = B.impact(B.BOMBS.FAB500, 0, 2000, 0, 180, -100, 0, flat, 0.2, 90)
b = B.impact(B.BOMBS.FAB500, 0, 2000, 0, 180, -100, 0, flat, 0.01, 90)
check("step 0.2 s against 0.01 s, range", a[0], b[0], 3)
x, y, z, t = B.impact(B.BOMBS.FAB500, 0, 2000, 0, 180, 0, 60, slope, 0.2, 90)
check("sloping ground: impact on the surface", y, x * 0.1, 1)
check("no impact inside the time limit", B.impact(B.BOMBS.FAB500, 0, 9000, 0, 200, 100, 0, flat, 0.2, 5) is None, 1, 0)

deg = lambda r: [math.degrees(v) for v in r]
az, el = deg(B.to_body(1000, 0, 0, 0, 0, 0)); check("dead ahead az", az, 0, 1e-6); check("dead ahead el", el, 0, 1e-6)
az, el = deg(B.to_body(0, 0, 1000, 60, 0, 0)); check("east target on heading 60: az", az, 30, 1e-6)
az, el = deg(B.to_body(1000, -1000, 0, 0, -30, 0)); check("45 deg down in a 30 deg dive: el", el, -15, 1e-6)
az, el = deg(B.to_body(1000, -100, 0, 0, 0, 90)); check("right bank 90: ground target appears right", az, 5.711, 0.01)
check("right bank 90: el", el, 0, 1e-6)
# automatic release (HUD-11)
a, r, t = B.ccrp(5000, 300, 3000, 0, 200, 0); check("release point: to go", a, 2000, 1e-6); check("release point: mark right of track", r, 300, 1e-6); check("release point: seconds", t, 10, 1e-6)
a, r, t = B.ccrp(0, 5000, 100, 0, 0, 200); check("flying east, mark north of the track is left: sign", r, 100, 1e-6)
for h, p, ro in ((30, -20, 40), (200, 15, -70), (330, -5, 0)):
    az, el = B.to_body(*B.from_body(0.2, -0.3, h, p, ro), h, p, ro); check(f"line of sight there and back, heading {h}", abs(az - 0.2) + abs(el + 0.3), 0, 1e-9)
x, y, z = B.sight(0, 1000, 0, math.cos(math.radians(30)), -0.5, 0, flat); check("sight line 30 deg down from 1000 m", x, 1732.05, 0.5)
check("sight line above the horizon: nothing", B.sight(0, 1000, 0, 1, 0.01, 0, flat) is None, 1, 0)
print("ballistics test:", "PASS" if not fails else f"{fails} FAILED")
sys.exit(bool(fails))
