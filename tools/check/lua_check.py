"""Lua check gate (roadmap T-3). Runs without DCS.

1. Syntax of every .lua / .sdef / .lods / description.lua under SU57/ (lupa; DCS uses Lua 5.1, lupa ships 5.4/5.5,
   so 5.2+-only constructs are flagged separately below).
2. Lua 5.2+ only syntax DCS would reject: goto / labels, integer division //, bitwise operators.
3. dofile / creator / indicator paths built from LockOn_Options.script_path point at existing files.
4. device_commands.X / devices.X (and the C. / D. aliases) name entries that exist in command_defs.lua / devices.lua.

    python tools/check/lua_check.py          # exit 0 = pass
"""
import re, sys
from pathlib import Path
from lupa import LuaRuntime

ROOT = Path(__file__).resolve().parents[2]
MOD = ROOT / "SU57"
SCRIPTS = MOD / "Cockpit" / "Scripts"

L = LuaRuntime()
syntax = L.eval("function(src, name) local f, e = load(src, name, 't'); return e end")
STRING = re.compile(r'--\[(=*)\[.*?\]\1\]|\[(=*)\[.*?\]\2\]|--[^\n]*|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'', re.S)
NEWER = [(re.compile(r"\bgoto\b|::\w+::"), "goto/label (Lua 5.2+)"),
         (re.compile(r"//"), "integer division // (Lua 5.3+)"),
         (re.compile(r"(?<![~<>=])(<<|>>)|[^~=]~(?!=)|(?<![.\w])&(?!&)"), "bitwise operator (Lua 5.3+)")]


def strip(src):
    """Blank out comments and strings, keeping line numbers."""
    return STRING.sub(lambda m: re.sub(r"[^\n]", " ", m.group(0)), src)


def table_keys(path, var, prelude=""):
    rt = LuaRuntime()
    rt.execute(prelude + path.read_text(encoding="utf-8"))
    t = rt.globals()[var]
    return {str(k) for k in t.keys()}


def main():
    errs = []
    files = [p for p in MOD.rglob("*") if p.suffix in (".lua", ".sdef", ".lods")]
    for p in files:
        src = p.read_text(encoding="utf-8", errors="replace")
        e = syntax(src, "@" + str(p.relative_to(ROOT)))
        if e:
            errs.append(f"syntax: {e}")
            continue
        code = strip(src)
        for rx, what in NEWER:
            for m in rx.finditer(code):
                ln = code.count("\n", 0, m.start()) + 1
                errs.append(f"{p.relative_to(ROOT)}:{ln}: {what}")

    # paths relative to the cockpit script folder
    path_rx = re.compile(r'(?:LockOn_Options\.script_path|\b[SR])\s*\.\.\s*"([^"]+\.lua)"')
    for p in SCRIPTS.rglob("*.lua"):
        src = p.read_text(encoding="utf-8", errors="replace")
        local_S = "Systems/" if re.search(r'local S\s*=\s*LockOn_Options\.script_path\s*\.\.\s*"Systems/"', src) else ""
        for m in path_rx.finditer(src):
            rel = m.group(1)
            prefix = local_S if m.group(0).lstrip().startswith("S") else ""
            target = SCRIPTS / (prefix + rel)
            if not target.exists():
                ln = src.count("\n", 0, m.start()) + 1
                errs.append(f"{p.relative_to(ROOT)}:{ln}: missing file {prefix + rel}")

    # command / device names
    cmds = table_keys(SCRIPTS / "command_defs.lua", "device_commands")
    devs = table_keys(SCRIPTS / "devices.lua", "devices")
    name_rx = re.compile(r"\b(device_commands|devices|C|D)\.([A-Za-z_]\w*)")
    users = list(SCRIPTS.rglob("*.lua")) + list((MOD / "Input").rglob("*.lua"))
    for p in users:
        if p.name in ("command_defs.lua", "devices.lua"):
            continue
        code = strip(p.read_text(encoding="utf-8", errors="replace"))
        amap = {}
        for lhs, rhs in re.findall(r"local[ \t]+([\w \t,]+?)[ \t]*=[ \t]*([\w \t,.]+)", code):   # local D, C = devices, device_commands
            for a_, t_ in zip([x.strip() for x in lhs.split(",")], [x.strip() for x in rhs.split(",")]):
                if a_ in ("C", "D") and t_ in ("device_commands", "devices"):
                    amap[a_] = t_
        for m in name_rx.finditer(code):
            tbl, key = m.group(1), m.group(2)
            tbl = amap.get(tbl, tbl)
            if tbl in ("C", "D"):
                continue                     # single-letter name that is not an alias in this file
            known = cmds if tbl == "device_commands" else devs
            if key not in known:
                ln = code.count("\n", 0, m.start()) + 1
                errs.append(f"{p.relative_to(ROOT)}:{ln}: unknown {tbl}.{key}")

    for e in errs:
        print(e)
    print(f"lua check: {len(files)} files, {len(cmds)} commands, {len(devs)} devices, "
          + ("PASS" if not errs else f"FAIL ({len(errs)})"))
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
