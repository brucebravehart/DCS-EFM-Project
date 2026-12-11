"""Summarises an autotest run: Su-57 related dcs.log lines, hook log, and telemetry checks.
usage: python analyze.py <autotest_dir> <dcs.log>
"""
import csv, re, sys, os

d, logpath = sys.argv[1], sys.argv[2]

print("=== result ===")
rp = os.path.join(d, "result.txt")
print(open(rp).read().strip() if os.path.exists(rp) else "NO RESULT (DCS did not finish the test)")

print("\n=== hook.log ===")
hp = os.path.join(d, "hook.log")
print(open(hp, encoding="utf-8", errors="replace").read().strip() if os.path.exists(hp) else "(none - hook never ran)")

print("\n=== dcs.log: Su-57 / errors worth reading ===")
pat = re.compile(r"su-?57|SU57_EFM|Mods[/\\]aircraft[/\\]SU57|stack traceback|attempt to|\.lua\W{0,2}:\d+:|db_scan|ALERT|EXCEPTION|crash|Lua error|access violation", re.I)
noise = re.compile(r"negative (drag|weight) of payload|already declared|Precompiled effect|AJS37|HB_|CHAP_|SouthAtlantic", re.I)
lines = open(logpath, encoding="utf-8", errors="replace").read().splitlines() if os.path.exists(logpath) else []
hits = [l for l in lines if pat.search(l) and not noise.search(l)]
for l in hits[:120]:
    print(l[:400])
if not hits:
    print("(none)")
if lines:
    print("last log line:", lines[-1][:300])

print("\n=== developer lines (dev_flags.lua): device dump (AV-11) and ME option read-back (ME-2) ===")
dumps = {}
for l in lines:
    m = re.search(r"SU57_DUMP (\S+) (.*)", l)
    if m:
        dumps.setdefault(m.group(1), []).append(m.group(2).strip())
for cls, items in sorted(dumps.items()):
    methods = sorted(i.split()[0] for i in items if " function" in i)
    other = [i for i in items if " function" not in i]
    print(f"{cls}: {len(methods)} methods: {', '.join(methods) if methods else '-'}")
    for i in other:
        if "done" in i or "error" in i:
            print(f"    {i}")
devlines = [l[l.index("SU57_DEV "):] for l in lines if "SU57_DEV " in l]
for l in devlines:
    print(l[:300])
if not dumps and not devlines:
    print("(none - dev_flags.lua switches off?)")

print("\n=== telemetry ===")
tp = os.path.join(d, "telemetry.csv")
if not os.path.exists(tp):
    print("(no telemetry - flight never started)")
    sys.exit(0)
rows = [{k: float(v) if v not in ("", None) else float("nan") for k, v in r.items()} for r in csv.DictReader(open(tp))]
if not rows:
    print("(empty)"); sys.exit(0)

def window(a, b):
    return [r for r in rows if a <= r["t"] < b]

def rng(rs, k):
    v = [r[k] for r in rs]
    return (min(v), max(v)) if v else (float("nan"), float("nan"))

print(f"samples {len(rows)}, flight time {rows[-1]['t']:.1f} s")
phases = [("hands-off 0-15s", 0, 15), ("half pull 15-20s", 15, 20), ("release 20-25s", 20, 25),
          ("roll R 25-27s", 25, 27), ("roll L 27-29s", 27, 29), ("neutral 29-35s", 29, 35),
          ("full AB 35-50s", 35, 50), ("full pull 50-55s", 50, 55), ("recover 55-62s", 55, 62), ("low power 62-75s", 62, 75)]
for name, a, b in phases:
    rs = window(a, b)
    if not rs:
        continue
    f = lambda k: "%7.1f..%-7.1f" % rng(rs, k)
    print(f"{name:18s} g {f('g_y')} aoa {f('aoa_deg')} pitch {f('pitch_deg')} bank {f('bank_deg')} ias {f('ias_kmh')} alt {f('alt_m')} rpm {f('rpm_l')}")

# automatic verdicts
issues = []
h = window(2, 15)
if h:
    if max(abs(r["bank_deg"]) for r in h) > 20: issues.append("hands-off: bank drifted >20 deg (lateral instability)")
    if max(abs(r["g_y"] - 1) for r in h) > 0.6: issues.append("hands-off: g varied >0.6 (pitch instability)")
    if rng(h, "pitch_deg")[1] - rng(h, "pitch_deg")[0] > 25: issues.append("hands-off: pitch swung >25 deg")
p = window(16, 20)
if p and max(r["g_y"] for r in p) < 1.8: issues.append("half pull: g never exceeded 1.8 (pitch command sign or authority wrong?)")
if p and min(r["g_y"] for r in p) < -0.5: issues.append("half pull produced negative g -> pitch axis inverted")
rr = window(25.5, 27)
if rr:
    # sum the sample-to-sample change (bank wraps at +-180 deg, and a full-stick roll passes 180 in < 2 s)
    dbank = sum((b["bank_deg"] - a["bank_deg"] + 540) % 360 - 180 for a, b in zip(rr, rr[1:]))
    rate = dbank / max(rr[-1]["t"] - rr[0]["t"], 0.1)
    print(f"right roll: {dbank:.0f} deg in {rr[-1]['t'] - rr[0]['t']:.1f} s (~{rate:.0f} deg/s)")
    if dbank < 20: issues.append(f"right roll: bank changed {dbank:.0f} deg (roll sign/authority wrong?)")
fp = window(50, 55)
if fp and max(r["g_y"] for r in fp) > 10.5: issues.append("full pull exceeded 10.5 g (g limiter not holding)")
if any(r["alt_m"] < 200 for r in rows): issues.append("altitude below 200 m - aircraft likely crashed")
if any(abs(r["aoa_deg"]) > 35 for r in window(0, 50)): issues.append("AoA exceeded 35 deg in NORM (limiter not holding / departure)")
print("\nVERDICT:", "OK - no automatic issues" if not issues else "")
for i in issues:
    print(" -", i)
