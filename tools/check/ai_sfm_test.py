"""Compares the AI flight model (SFM_Data in SU57.lua, used only by AI aircraft) with the EFM the player flies (roadmap ME-4).

    python tools/check/ai_sfm_test.py          (after SU57_EFM/tools/fmsim/check.py, which writes the EFM figures)
SFM as the DCS community documents it: drag coefficient Cx0 + B Cy^2 + B4 Cy^4, lift slope Cya per degree up to Cymax, thrust table
at sea level (N, both engines) less dpdh per km of altitude. DCS does not publish the exact altitude law, so the figures
up at altitude get a wider tolerance. The final word is an AI Su-57 in Tacview (docs/TEST_CHECKLIST.md)."""
import math, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
S, M, G = 78.8, 25000.0, 9.80665
src = (ROOT / "SU57" / "SU57.lua").read_text(encoding="utf-8"); src = src[src.index("SFM_Data"):]
rows = [[float(x) for x in r.split(",")] for r in re.findall(r"^\s*\{([\d.,\s]+)\},\s*$", src[:src.index("Damage = {")], re.M)]
AERO, ENG = [r for r in rows if len(r) == 8], [r for r in rows if len(r) == 3]
DPDH = {k: float(re.search(rf"dpdh_{k}\s*=\s*([\d.]+)", src)[1]) for k in "mf"}


def table(t, m, c):
    m = min(max(m, t[0][0]), t[-1][0])
    for a, b in zip(t, t[1:]):
        if m <= b[0]: return a[c] + (b[c] - a[c]) * (m - a[0]) / (b[0] - a[0])


def isa(h):
    if h < 11000: T = 288.15 - 0.0065 * h; p = 101325 * (T / 288.15) ** 5.2559
    else: T = 216.65; p = 22632 * math.exp(-(h - 11000) / 6341.6)
    return p, math.sqrt(1.4 * 287.05 * T)


def excess(m, h, n, ab=True):
    """Thrust minus drag (N) in a steady level turn at load factor n."""
    p, _ = isa(h); q = 0.7 * p * m * m; cy = n * M * G / (q * S)
    if cy > table(AERO, m, 7): return -1e9
    thrust = max(0, table(ENG, m, 2 if ab else 1) - DPDH["f" if ab else "m"] * h / 1000)
    return thrust - q * S * (table(AERO, m, 1) + table(AERO, m, 3) * cy ** 2 + table(AERO, m, 4) * cy ** 4)


def top(h, ab): return max((m / 100 for m in range(50, 251) if excess(m / 100, h, 1, ab) > 0), default=0)
def turn(v, h): return max((n / 50 for n in range(50, 451) if excess(v / 3.6 / isa(h)[1], h, n / 50) > 0), default=0)


fm = (ROOT / "SU57_EFM/tools/fmsim/out/summary.txt").read_text(encoding="utf-8")
def efm(rx): return float(re.search(rx, fm)[1])
CASES = [("top Mach, afterburner, sea level", top(200, True), efm(r"MAX AB\s+SL\s+: ([\d.]+)"), .10),
         ("top Mach, afterburner, 11 km", top(11000, True), efm(r"MAX AB 11 km : ([\d.]+)"), .10),
         ("top Mach, dry, 11 km", top(11000, False), efm(r"MIL,\s+11 km : ([\d.]+)"), .15)]
for v, h in ((700, 200), (900, 200), (700, 5000), (900, 5000), (1100, 5000)):
    CASES.append((f"sustained turn {v} km/h {h} m (g)", turn(v, h), abs(efm(rf"Sustained turn {v} km/h {h} m: (-?[\d.]+)")), .10 if h < 1000 else .15))
bad = 0
for name, ai, me, tol in CASES:
    ok = abs(ai / me - 1) <= tol; bad += not ok
    print(f"{'ok  ' if ok else 'FAIL'}  {name}: AI {ai:.2f}, EFM {me:.2f} ({100 * (ai / me - 1):+.0f} %, limit {100 * tol:.0f} %)")
print("AI flight model:", "PASS" if not bad else f"{bad} FAILED"); sys.exit(bool(bad))
