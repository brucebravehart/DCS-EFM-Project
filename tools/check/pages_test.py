"""Loads the HUD, MFI, HMD, UFCP and kneeboard page scripts with stubbed DCS globals (roadmap T-7) and checks that
element names are unique, parents exist before their children, and fonts / materials are defined.
Needs the DCS install for _Common/Cockpit/elements_defs.lua: set DCS_INSTALL if it is not D:/Eagle Dynamics/DCS World.

    python tools/check/pages_test.py          # exit 0 = pass
"""
import os
import re
import sys
from pathlib import Path
from lupa import LuaRuntime

SCRIPTS = Path(__file__).resolve().parents[2] / "SU57" / "Cockpit" / "Scripts"
COMMON = Path(os.environ.get("DCS_INSTALL", "D:/Eagle Dynamics/DCS World")) / "Scripts" / "Aircrafts" / "_Common" / "Cockpit"
STUB = """package.preload['i_18n'] = function() return { translate = function(s) return s end } end
elems = {}; FOV = 1
function CreateElement(t) return { _type = t } end
function Add(e) elems[#elems + 1] = e end
function SetScale() end
function SetCustomScale() end
function add_picture() end
function get_mission_route() return { { x = 0, y = 0, alt = 10, speed = 0 }, { x = 9000, y = 9000, alt = 3000, speed = 200 } } end
local real = dofile
function dofile(p) if p:find("KNEEBOARD/indicator/definitions.lua", 1, true) then return end return real(p) end"""


def load(page, side=None):
    lua = LuaRuntime(); lua.execute(STUB)
    g = lua.globals()
    g.LockOn_Options = lua.table_from({"common_script_path": COMMON.as_posix() + "/", "script_path": SCRIPTS.as_posix() + "/"})
    if side: g.SIDE = side
    lua.execute(f"dofile([[{(SCRIPTS / page).as_posix()}]])")
    return list(g.elems.values())


def main():
    if not (COMMON / "elements_defs.lua").exists():
        sys.exit(f"pages test: DCS not found at {COMMON} (set DCS_INSTALL)")
    defined = set(re.findall(r'(?:materials|fonts|textures)\["(\w+)"\]', (SCRIPTS / "materials.lua").read_text(encoding="utf-8")))
    pages = [("HUD/HUD_page.lua", None), ("MFI/MFI_pages.lua", "L"), ("MFI/MFI_pages.lua", "R"), ("HMD/HMD_page.lua", None),
             ("UFCP/UFCP_page.lua", None), ("RCD/RCD_page.lua", None)]
    pages += [(p.relative_to(SCRIPTS).as_posix(), None) for p in sorted((SCRIPTS / "KNEEBOARD" / "pages").glob("*.lua"))]
    errs = 0
    for page, side in pages:
        seen, bad = set(), []
        els = load(page, side)
        for e in els:
            if e.name in seen: bad.append(f"duplicate name {e.name}")
            if e.parent_element and e.parent_element not in seen: bad.append(f"{e.name}: parent {e.parent_element} missing")
            if e.material and e.material not in defined: bad.append(f"{e.name}: material {e.material} not in materials.lua")
            seen.add(e.name)
        errs += len(bad)
        print(f"{'ok  ' if not bad else 'FAIL'}  {page}{' ' + side if side else ''}: {len(els)} elements")
        for b in bad[:10]: print("      ", b)
    print("pages test:", "PASS" if not errs else f"{errs} errors")
    sys.exit(bool(errs))


if __name__ == "__main__":
    main()
