"""Flight-model regression gate (roadmap T-4).

Rebuilds and runs the offline harness (sim.cpp, MSYS2 UCRT64 g++), then compares out/summary.txt against the
verified values in docs/DESIGN_REPORT.md section 6. Exit code 0 = pass, 1 = fail.

    python SU57_EFM/tools/fmsim/check.py            # build + run + check
    python SU57_EFM/tools/fmsim/check.py --no-build # check the existing summary only
"""
import os, re, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent.parent / "src"
GXX_DIRS = [r"C:\msys64\ucrt64\bin", r"C:\msys64\mingw64\bin"]

# (label, regex on summary.txt, reference, tolerance, unit) - references: DESIGN_REPORT.md section 6
CHECKS = [
    ("1 g stall NORMAL (turn_n1.0_normal)",    r"^1\.0 \|\s+(\d+) km/h",                       199,  199 * 0.03, "km/h"),
    ("1 g break OVERRIDE (turn_n1.0_override)", r"^1\.0 \|[^|]+\|\s+(\d+) km/h",               188,  188 * 0.03, "km/h"),
    ("Mach MIL 11 km (top_mil_11km)",          r"Max Mach, MIL,\s+11 km : ([\d.]+)",           1.31, 0.03, ""),
    ("Mach MAX AB 11 km (top_ab_11km)",        r"Max Mach, MAX AB 11 km : ([\d.]+)",           2.13, 0.03, ""),
    ("Mach MAX AB SL (top_ab_sl)",             r"Max Mach, MAX AB\s+SL\s+: ([\d.]+)",          1.25, 0.03, ""),
    ("Roll rate 600 km/h (roll_600)",          r"Roll rate 600 km/h 3 km: (\d+)",              235,  235 * 0.05, "deg/s"),
    ("Peak g 800 km/h (pull_800_normal)",      r"Full pull 800 km/h NORMAL : nz ([\d.]+)",     9.5,  0.3, "g"),
    ("AoA limit 400 km/h (pull_400_normal)",   r"Full pull 400 km/h NORMAL : nz [\d.]+\s+alpha ([\d.]+)",   27.0, 1.5, "deg"),
    ("Post-stall AoA (pull_400_override)",     r"Full pull 400 km/h OVERRIDE: nz [\d.]+\s+alpha ([\d.]+)",  73.0, 4.0, "deg"),
    # cockpit switches (inverted-sense parameters, roadmap EN-3 / FM-3)
    ("Fuel cut L: left thrust gone",           r"Fuel cut L, 6 s: thrust L (-?\d+) N",                         0, 2000, "N"),
    ("Fuel cut L: right still at power",       r"Fuel cut L, 6 s: thrust L -?\d+ N\s+R (\d+) N",             60000, 40000, "N"),
    ("TVC off: nozzles stay neutral",          r"TVC off, full pull 400 km/h OVERRIDE: max nozzle ([\d.]+)", 0, 0.1, "deg"),
    ("Hands-off air start holds wings level",  r"Hands-off NORMAL, clean .*max bank +([\d.]+)", 0, 1.0, "deg"),
    ("Respawn after damage flies level",       r"Respawn after wing \+ fin damage, hands-off 30 s: max bank ([\d.]+)", 0, 1.0, "deg"),
]


def build_and_run():
    env = dict(os.environ)
    env["PATH"] = os.pathsep.join(GXX_DIRS + [env.get("PATH", "")])
    gxx = shutil.which("g++", path=env["PATH"])
    if not gxx:
        sys.exit("g++ not found (install MSYS2 UCRT64 gcc)")
    exe = HERE / "fmsim.exe"
    srcs = ["sim.cpp"] + [str(SRC / f) for f in ("Aero.cpp", "Engine.cpp", "FCS.cpp", "EFM.cpp")]
    subprocess.run([gxx, "-std=c++17", "-O2", "-static", "-DSU57_OFFLINE", "-o", str(exe)] + srcs,
                   cwd=HERE, env=env, check=True)
    (HERE / "out").mkdir(exist_ok=True)
    subprocess.run([str(exe)], cwd=HERE, env=env, check=True, stdout=subprocess.DEVNULL)


def main():
    if "--no-build" not in sys.argv:
        build_and_run()
    summary = HERE / "out" / "summary.txt"
    text = summary.read_text(encoding="utf-8") if summary.exists() else ""
    if not text.strip():
        print("FAIL: out/summary.txt is empty (the harness crashed or did not run)")
        return 1
    fails = 0
    for label, rx, ref, tol, unit in CHECKS:
        m = re.search(rx, text, re.M)
        if not m:
            print(f"FAIL  {label}: not found in summary"); fails += 1; continue
        v = float(m.group(1)); ok = abs(v - ref) <= tol
        fails += not ok
        print(f"{'ok  ' if ok else 'FAIL'}  {label}: {v:g} {unit} (ref {ref:g} +/- {tol:.3g})")
    print("fmsim gate:", "PASS" if not fails else f"FAIL ({fails})")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
