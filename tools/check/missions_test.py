"""Checks every generated mission offline: the .miz parses, its triggers compile, and the cockpit parameters, message texts and
highlighted controls they name exist. Usage: python tools/check/missions_test.py   (needs lupa)"""
import glob, os, re, sys, zipfile
from lupa import LuaRuntime
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import paths

S = os.path.join(paths.MOD, "Cockpit", "Scripts")
read = lambda f: open(f, encoding="utf-8").read()
controls = read(os.path.join(S, "clickabledata.lua"))
source = read(os.path.join(paths.ROOT, "SU57_EFM", "src", "EFM.cpp")) + "".join(map(read, glob.glob(os.path.join(S, "Systems", "*.lua"))))
bad = []
for folder, index, var in ((paths.QUICKSTART, "quickstart.lua", "planes"), (paths.TRAINING, "lessons.lua", "lessons")):
    L = LuaRuntime(); L.execute("_ = function(s) return s end"); L.execute(read(os.path.join(folder, index)))
    listed = {e.file for e in L.globals()[var].values()}
    if listed != {n for n in os.listdir(folder) if n.endswith(".miz")}: bad.append(f"{index} does not match the files")
    for name in sorted(listed):
        z = zipfile.ZipFile(os.path.join(folder, name)); L = LuaRuntime()
        for part in ("mission", "options", "warehouses", "l10n/DEFAULT/dictionary"): L.execute(z.read(part).decode("utf-8"))
        g = L.globals(); t = g.mission.trig; n = len(t.actions)
        if not n == len(t.conditions) == len(t.func) == len(g.mission.trigrules): bad.append(f"{name}: trigger tables differ in length")
        for i in range(1, n + 1):
            for code in (t.conditions[i], t.actions[i], t.func[i]):
                if not L.eval("function(s) return (loadstring or load)(s) ~= nil end")(code): bad.append(f"{name} step {i}: {code}")
            bad += [f"{name} step {i}: no control {e}" for e in re.findall(r'"(PNT_\d+)"', t.actions[i]) if e not in controls]
            bad += [f"{name} step {i}: no parameter {p}" for p in re.findall(r'param_in_range\("(\w+)"', t.conditions[i]) if f'"{p}"' not in source]
            bad += [f"{name} step {i}: no text {k}" for k in re.findall(r"DictKey_\w+", t.actions[i]) if not g.dictionary[k]]
        print("ok   ", name, f"({n} steps)" if n else "")
for b in bad: print("FAIL ", b)
print("missions test:", "FAIL" if bad else "PASS"); sys.exit(1 if bad else 0)
