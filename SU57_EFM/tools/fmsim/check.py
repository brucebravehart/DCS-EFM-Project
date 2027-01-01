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
    ("AL-51F1: faster without afterburner",     r"AL-51F1: Max Mach, MIL, 11 km ([\d.]+)", 1.52, 0.08, ""),
    ("AL-51F1: dry thrust 108 / 93",            r"AL-51F1: .* ratio ([\d.]+)", 1.161, 0.01, ""),
    ("LEVCONs split in a high-alpha roll",      r"LEVCON split in a high-alpha right roll: ([\d.]+)", 0.4, 0.15, ""),
    ("LEVCONs raised on the take-off run",      r"Take-off run, stick back: LEVCON args (-?[\d.]+)", -0.25, 0.01, ""),
    ("Rear bay opens alone: front shut",        r"Rear bay only: args 26 ([\d.]+)", 0, 0.01, ""),
    ("Rear bay opens alone: rear open",         r"Rear bay only: .* 338 ([\d.]+)", 1, 0.01, ""),
    ("IRST ball turned away when off",          r"Rear bay only: .* IRST parked ([\d.]+)", 1, 0.01, ""),
    ("Gun port opens",                          r"Rear bay only: .* gun port ([\d.]+)", 1, 0.01, ""),
    ("Hands-off air start holds wings level",  r"Hands-off NORMAL, clean .*max bank +([\d.]+)", 0, 1.0, "deg"),
    ("Respawn after damage flies level",       r"Respawn after wing \+ fin damage, hands-off 30 s: max bank ([\d.]+)", 0, 1.0, "deg"),
    # autopilot (FM-7), surface damage (FM-5), failures (FM-6), drag chute (FM-12)
    ("AP altitude hold, 60 s at M0.8",          r"AP altitude hold M0\.8 6 km, 60 s: max altitude error ([\d.]+)", 0, 15, "m"),
    ("AP altitude hold stays engaged",          r"AP altitude hold M0\.8 6 km, 60 s: .* mode (\d)", 2, 0, ""),
    ("AP drops out on stick input",             r"AP stick input disengages: mode (\d)", 0, 0, ""),
    ("AP return to level: wings level",         r"AP return to level from 120 deg bank: end bank (-?[\d.]+)", 0, 2.0, "deg"),
    ("AP return to level: then holds altitude", r"AP return to level .* then altitude error ([\d.]+)", 0, 15, "m"),
    ("AP route: all three points",               r"AP route: points reached (\d)", 3, 0, ""),
    ("AP route: passes within 500 m",           r"AP route: .* largest miss (\d+)", 0, 500, "m"),
    ("AP route: altitude at the points",        r"AP route: .* altitude error (\d+)", 0, 40, "m"),
    ("AP route end: altitude hold",             r"AP route end: mode (\d)", 2, 0, ""),
    ("AP approach: hands over at 60 m",         r"AP approach: ends at (\d+)", 60, 5, "m"),
    ("AP approach: on the centre line",         r"AP approach: .* centre line (-?[\d.]+)", 0, 10, "m"),
    ("AP approach: on the glide path",          r"AP approach: .* glide path (-?[\d.]+)", 0, 8, "m"),
    ("AP approach: speed held",                 r"AP approach: .* speed error (-?[\d.]+)", 0, 10, "km/h"),
    ("Auto-throttle: level flight",             r"Auto-throttle: level error ([\d.]+)", 0, 10, "km/h"),
    ("Auto-throttle: 2 g turn",                 r"Auto-throttle: .* 2 g turn ([\d.]+)", 0, 10, "km/h"),
    ("Auto-throttle: the turn is 2 g",          r"Auto-throttle: .* load ([\d.]+)", 2, 0.2, "g"),
    ("Auto-throttle: attitude hold was on",     r"Auto-throttle: .* load [\d.]+ g  mode (\d)", 1, 0, ""),
    ("Auto-throttle: was on",                   r"Auto-throttle lever: before (\d)", 1, 0, ""),
    ("Auto-throttle: lever ends it",            r"Auto-throttle lever: .* moving it (\d)", 0, 0, ""),
    ("Stabilator shot off: still 9 g",          r"Left stabilator shot off, full pull 800 km/h: nz ([\d.]+)", 9.0, 1.0, "g"),
    ("Stabilator shot off: no roll-off",        r"Left stabilator shot off, .* max roll rate ([\d.]+)", 0, 10, "deg/s"),
    ("Failure ENG_L: left thrust gone",         r"Failure ENG_L, 6 s: thrust L (-?\d+) N", 0, 2000, "N"),
    ("Drag chute slows the jet",                r"Drag chute at 250 km/h: speed lost in 2 s ([\d.]+)", 3.6, 1.0, "m/s"),
    ("Drag chute tears off at 400 km/h",        r"Drag chute at 400 km/h: state (\d)", 2, 0, ""),
    ("Windmill N2 at 6 km M0.8",                r"Windmill both engines out, 6 km M0.8, 40 s: N2 (\d+)", 20, 4, "%"),
    ("Windmill keeps some hydraulics",          r"Windmill both engines out, .* hydraulics ([\d.]+)", 0.35, 0.01, ""),
    ("Windmill air start low and fast",         r"Windmill air start .* left engine state (\d)", 3, 0, ""),
    ("Cockpit heading = compass heading", r"Heading 087 in the cockpit: ([\d.]+)", 87, 0.5, "deg"),
    ("Axis pitch", r"Axes: pitch (-?[\d.]+)", 0.4, 0.01, ""),
    ("Axis roll", r"Axes: .* roll (-?[\d.]+)", -0.3, 0.01, ""),
    ("Axis yaw", r"Axes: .* yaw (-?[\d.]+)", 0.2, 0.01, ""),
    ("Split rudder axes", r"Split rudder .* yaw (-?[\d.]+)", 1, 0.01, ""),
    ("Toe brake left", r"Toe brake left: L ([\d.]+)", 1, 0.01, ""),
    ("Toe brake left: right free", r"Toe brake left: .* R ([\d.]+)", 0, 0.01, ""),
    ("Fire put out with the handle", r"Fire L, handle .* after (\d)", 0, 0, ""),
    ("Fire handle stops the engine", r"Fire L, handle .* thrust L (-?\d+)", 0, 2000, "N"),
    ("One engine: hydraulics reduced", r"Fire L, handle .* hydraulics ([\d.]+)", 0.7, 0.11, ""),
    ("Ignored fire kills the engine", r"Fire L ignored, 45 s: thrust L (-?\d+)", 0, 2000, "N"),
    ("Fuel dump 25 kg/s", r"Fuel dump 20 s from 4000 kg: (\d+)", 3470, 60, "kg"),
    ("Fuel dump stops at 2500 kg", r"Fuel dump closes itself: (\d+)", 2430, 80, "kg"),
    ("Drop tanks: mass reported", r"Drop tanks: mass reported (\d+)", 3400, 1, "kg"),
    ("Drop tanks: at the pylons", r"at the pylons (\d+)", 3400, 1, "kg"),
    ("Drop tanks burn first", r"Drop tanks after 20 s: internal (\d+)", 5000, 1, "kg"),
    ("Drop tank burn is reported", r"burnt minus reported (-?[\d.]+)", 0, 0.1, "kg"),
    ("Jettisoned tank takes its fuel", r"Left tank jettisoned: share left ([\d.]+)", 0.5, 0.01, ""),
    ("Tanker fills inside and tank", r"Refuelled: (\d+)", 12000, 1, "kg"),
    ("Gear jam holds", r"Gear jam: lever ([\d.]+)", 0, 0.01, ""),
    ("Emergency gear comes down", r"Gear jam: .* emergency ([\d.]+)", 1, 0.01, ""),
    ("No hydraulics", r"Both hydraulic .* rate ([\d.]+)", 0, 0, ""),
    ("Probe in: no fuel", r"Probe: accepts fuel stowed (\d)", 0, 0, ""),
    ("Probe out: fuel", r"Probe: .* out (\d)", 1, 0, ""),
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
