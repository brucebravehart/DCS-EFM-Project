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
print("nav test:", "PASS" if not fails else f"FAIL ({fails})")
sys.exit(1 if fails else 0)
