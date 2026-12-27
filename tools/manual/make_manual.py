"""Pilot manual (roadmap T-10): SU57/Docs/Manual.md = manual.md (text) + the key table read from the keyboard profile, so the
keys in the manual are always the ones the mod binds. Usage: python tools/manual/make_manual.py [--check]   (needs lupa)"""
import os, sys
from lupa import LuaRuntime
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import paths

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(paths.MOD, "Docs", "Manual.md")


def bindings():
    """{category: [(key, name)]} of the keyboard profile's Su-57 entries, loaded as DCS loads it."""
    lua = LuaRuntime()
    lua.execute("_ = function(s) return s end; iCommandToggleMirrors = 1625; external_profile = function() return { keyCommands = {}, axisCommands = {} } end")
    d = os.path.join(paths.MOD, "Input", "Su-57", "keyboard").replace("\\", "/") + "/"
    lua.globals().folder = d
    res = lua.execute(f"return dofile([[{d}default.lua]])")
    out = {}
    for c in res.keyCommands.values():
        if not c.combos: continue
        cb = c.combos[1]; mods = list(cb.reformers.values()) if cb.reformers else []
        cat = c.category if isinstance(c.category, str) else list(c.category.values())[0]
        out.setdefault(cat, []).append(("+".join(mods + [cb.key]), c.name))
    return out


def sticks():
    """Markdown tables of the ready-made stick and throttle layouts (Input/Su-57/stick_layouts.lua)."""
    lay = LuaRuntime().execute(open(os.path.join(paths.MOD, "Input", "Su-57", "stick_layouts.lua"), encoding="utf-8").read()); out = []
    num = lambda k: (not k.startswith("JOY_BTN"), "POV" in k, int("".join(c for c in k if c.isdigit()) or 0), k)
    show = lambda k: k.replace("JOY_BTN_POV1_", "Hat ").replace("JOY_BTN", "Button ").replace("JOY_", "Axis ")
    for dev in sorted(lay.keys()):
        rows = {k: v for part in (lay[dev]["keys"], lay[dev]["axes"]) for k, v in part.items() if v}
        out += [f"### {dev}", "", "| Control | Action |", "|---|---|"] + [f"| {show(k)} | {rows[k]} |" for k in sorted(rows, key=num)] + [""]
    return "\n".join(out).rstrip()


def text():
    tab = []
    for cat, rows in bindings().items():
        tab += [f"### {cat}", "", "| Key | Action |", "|---|---|"] + [f"| `{k}` | {n} |" for k, n in rows] + [""]
    return open(os.path.join(HERE, "manual.md"), encoding="utf-8").read().replace("<!-- KEYS -->", "\n".join(tab).rstrip()).replace("<!-- STICKS -->", sticks())


if __name__ == "__main__":
    t = text()
    if "--check" in sys.argv:
        ok = os.path.isfile(OUT) and open(OUT, encoding="utf-8").read() == t
        print("manual:", "PASS" if ok else "FAIL (run tools/manual/make_manual.py)"); sys.exit(not ok)
    open(OUT, "w", encoding="utf-8", newline="\n").write(t); print("wrote", OUT)
