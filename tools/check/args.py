"""Arg and command consistency check (roadmap T-6). Runs without DCS.

- every clickable in clickabledata.lua has a switch in tools/cockpit/layout.py (same arg) and vice versa
- every device command used by a clickable has at least one key binding in Input/Su-57/common_bindings.lua
- every device command in command_defs.lua is used somewhere (clickable, binding or Lua device)
- the clickable count in the clickabledata.lua header comment is right

    python tools/check/args.py          # exit 0 = pass
"""
import re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
S = ROOT / "SU57" / "Cockpit" / "Scripts"


def main():
    errs, warns = [], []
    click = (S / "clickabledata.lua").read_text(encoding="utf-8")
    binds = (ROOT / "SU57" / "Input" / "Su-57" / "common_bindings.lua").read_text(encoding="utf-8")
    cmds = re.findall(r"^\s*(\w+)\s*=\s*counter\(\)|(\w+)\s*=\s*counter\(\)", (S / "command_defs.lua").read_text(encoding="utf-8"), re.M)
    cmds = sorted({a or b for a, b in cmds})

    pnts = dict(re.findall(r'elements\["PNT_(\d+)"\]\s*=\s*\w+\(_\("[^"]+"\),\s*D\.\w+,\s*C\.(\w+)', click))
    from cockpit import layout
    lay = {a0 + i for side, a0 in layout.MFD_PAGE_ARG0.items() for i in range(len(layout.MFD_PAGE_KEYS[side]))}
    lay |= set(layout.SWITCHES) | set(layout.MFD_PAGE_BTN.values()) | {layout.MASTER_CAUTION_BTN, layout.MFD_BRIGHT_KNOB}
    for a in sorted(set(map(int, pnts)) - lay):
        errs.append(f"clickable PNT_{a} has no switch in layout.py")
    for a in sorted(lay - set(map(int, pnts))):
        errs.append(f"layout.py switch {a} has no clickable")

    m = re.search(r"(\d+)\s+clickables", click.splitlines()[0])
    if m and int(m.group(1)) != len(pnts):
        errs.append(f"clickabledata.lua header says {m.group(1)} clickables, there are {len(pnts)}")

    bound = set(re.findall(r"C\.(\w+)", binds))
    bound |= {"RadioChanKnob", "NavKnob", "BingoKnob"}   # knobs whose keys are RadioChanUp/Down, NavNext/Prev, BingoUp/Down
    for a, c in sorted(pnts.items(), key=lambda x: int(x[0])):
        if c not in bound:
            errs.append(f"command {c} (clickable PNT_{a}) has no key binding")

    lua = "\n".join(p.read_text(encoding="utf-8") for p in (S / "Systems").glob("*.lua"))
    for c in cmds:
        if c not in pnts.values() and c not in bound and not re.search(r"\b" + c + r"\b", lua):
            warns.append(f"command {c} is defined but never used")

    for w in warns: print("warn:", w)
    for e in errs: print(e)
    print(f"args check: {len(pnts)} clickables, {len(cmds)} commands, " + ("PASS" if not errs else f"FAIL ({len(errs)})"))
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
