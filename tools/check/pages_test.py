"""Loads the HUD, MFI, HMD, UFCP and kneeboard page scripts with stubbed DCS globals (roadmap T-7) and checks that
element names are unique, parents exist before their children, and fonts / materials are defined.
Needs the DCS install for _Common/Cockpit/elements_defs.lua: set DCS_INSTALL if it is not D:/Eagle Dynamics/DCS World.

    python tools/check/pages_test.py          # exit 0 = pass
"""
import cmath
import math
import os
import re
import sys
from pathlib import Path
from lupa import LuaRuntime

SCRIPTS = Path(__file__).resolve().parents[2] / "SU57" / "Cockpit" / "Scripts"
COMMON = Path(os.environ.get("DCS_INSTALL", "D:/Eagle Dynamics/DCS World")) / "Scripts" / "Aircrafts" / "_Common" / "Cockpit"
STUB = """package.preload['i_18n'] = function() return { translate = function(s) return s end } end
elems = {}; FOV = 1
-- As strict as DCS: what a script writes to an element cannot be read back as the same table (0.18.0 failed on that).
local store = setmetatable({}, { __mode = "k" })
local WRITE_ONLY = { element_params = true, controllers = true, vertices = true, indices = true, init_pos = true, stringdefs = true, formats = true }
function CreateElement(t)
	local raw, e = { _type = t }, {}
	store[e] = raw
	return setmetatable(e, { __newindex = raw, __index = function(_, k) if WRITE_ONLY[k] then error("page script reads back element." .. k .. ": DCS does not return the table") end return raw[k] end })
end
function Add(e) elems[#elems + 1] = store[e] end
function SetScale() end
function SetCustomScale() end
function add_picture() end
function get_mission_route() return { { x = 0, y = 0, alt = 10, speed = 0 }, { x = 9000, y = 9000, alt = 3000, speed = 200 } } end
local real = dofile
function dofile(p) if p:find("KNEEBOARD/indicator/definitions.lua", 1, true) then return end return real(p) end"""


def load(page, side=None, drawn=False):
    lua = LuaRuntime(); lua.execute(STUB)
    g = lua.globals()
    g.LockOn_Options = lua.table_from({"common_script_path": COMMON.as_posix() + "/", "script_path": SCRIPTS.as_posix() + "/"})
    if side: g.SIDE = side
    lua.execute(f"dofile([[{(SCRIPTS / page).as_posix()}]])")
    els = list(g.elems.values())
    return draw_order(els) if drawn else els


def draw_order(els):
    """DCS draws a node, then everything below it, then the next node of the same parent."""
    kids = {}; out = []
    for e in els: kids.setdefault(e.parent_element, []).append(e)
    def walk(p):
        for e in kids.get(p, ()): out.append(e); walk(e.name)
    walk(None); return out


def covered(els):
    """Elements made after an opaque picture or fill that lies over them, but drawn before it: DCS hides them."""
    by = {e.name: e for e in els}; made = {e.name: i for i, e in enumerate(els)}; order = draw_order(els); boxes = []
    def origin(e):
        x = y = 0
        while e:
            if e.init_pos: x += e.init_pos[1]; y += e.init_pos[2]
            e = by.get(e.parent_element)
        return x, y
    def shown(e):                                              # parameter -> range in which the element is visible
        r = {}
        while e:
            pr = list(e.element_params.values()) if e.element_params else []
            for c in (e.controllers.values() if e.controllers else []):
                if c[1] == "parameter_in_range": k = pr[c[2]]; a, b = r.get(k, (-1e9, 1e9)); r[k] = (max(a, c[3]), min(b, c[4]))
            e = by.get(e.parent_element)
        return r
    together = lambda a, b: all(max(a[k][0], b[k][0]) < min(a[k][1], b[k][1]) for k in a.keys() & b.keys())
    out = []
    for e in reversed(order):                                  # from the top down
        if e._type == "ceSimple" or e.isvisible is False: continue
        x, y = origin(e); v = [(q[1] + x, q[2] + y) for q in e.vertices.values()] if e.vertices else [(x, y)]
        x0, x1, y0, y1 = min(a for a, _ in v), max(a for a, _ in v), min(b for _, b in v), max(b for _, b in v); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        out += [f"{e.name} is covered by {n}" for n, a0, a1, b0, b1 in boxes if made[n] < made[e.name] and a0 <= cx <= a1 and b0 <= cy <= b1 and together(shown(e), shown(by[n]))][:1]
        if e._type == "ceTexPoly" or e.primitivetype == "triangles": boxes.append((e.name, x0, x1, y0, y1))
    return out


def transform(els, name, params):
    """Points of an element in the units of the move controllers, as DCS places it (rules read from CockpitBase.dll): a positive
    rotate_using_parameter turns counter-clockwise, and a move goes along the axes as turned so far."""
    by = {e.name: e for e in els}; chain = []; e = by[name]
    while e: chain.append(e); e = by.get(e.parent_element)
    pos, ang = 0j, 0.0
    for q in reversed(chain):
        pr = [params.get(v, 0) for v in q.element_params.values()] if q.element_params else []
        if q.init_pos: pos += complex(q.init_pos[1], q.init_pos[2]) * cmath.rect(1, ang)
        for c in (q.controllers.values() if q.controllers else []):
            c = list(c.values()); v = pr[c[1]] * c[2] if len(c) > 2 and c[0] != "parameter_in_range" else 0
            if c[0] == "rotate_using_parameter": ang += v
            elif c[0] == "move_left_right_using_parameter": pos += v * cmath.rect(1, ang)
            elif c[0] == "move_up_down_using_parameter": pos += 1j * v * cmath.rect(1, ang)
    return lambda x, y: pos + complex(x, y) * cmath.rect(1, ang)


def attitude_checks():
    """Horizon, ball, dials and compass against what a pilot must see."""
    bad = []; ok = lambda n, c: None if c else bad.append(n); hud, mfi = load("HUD/HUD_page.lua"), load("MFI/MFI_pages.lua", "R"); d = math.radians
    for roll, pitch in ((0, 0), (0, 10), (30, 0), (30, 10), (-60, -5), (150, 5)):
        # the true horizon in a view that is banked right by roll and raised by pitch: turned left by roll, pitch below the axis
        turn = cmath.rect(1, d(roll)); want = -1j * d(pitch) * turn; T = transform(hud, "hud_horizon", {"FM_ROLL": roll, "FM_PITCH": pitch})
        ok(f"HUD horizon at roll {roll} pitch {pitch}", abs(T(0, 0) - want) < 1e-6 and abs(T(1, 0) - T(0, 0) - turn) < 1e-6)
        T = transform(hud, "hud_ladder", {"FM_ROLL": roll, "FM_PITCH": pitch}); ok(f"HUD ladder at roll {roll} pitch {pitch}", abs(T(0, d(pitch))) < 1e-6)
        B = transform(mfi, "R_adi_ball", {"FM_ROLL": roll, "FM_PITCH": pitch}); g = 0.0117 * 0.105; c = transform(mfi, "R_adi", {})(0, 0)
        ok(f"attitude ball at roll {roll} pitch {pitch}", abs(B(0, pitch * g) - c) < 1e-6 and abs(B(1, 0) - B(0, 0) - turn) < 1e-6)
    def bearing(name, params, x=0, y=1): T = transform(mfi, name, params); return math.degrees(cmath.phase((T(x, y) - T(0, 0)) / 1j)) * -1 % 360      # clockwise from up
    ok("compass: heading 90 puts east on top", abs(bearing("R_crose_c1", {"FM_HEADING": 90}, 1, 0) % 360) < 1e-6)
    ok("steering needle right for a target to the right", abs(bearing("R_crose_n", {"NAV_REL": 40}) - 40) < 1e-6)
    for n, p, v0, v1, sweep in (("d_ias", "NDL_IAS", 200, 1000, 270 / 1600), ("d_ias_kt", "NDL_IAS_KT", 100, 500, 270 / 900), ("d_n2L", "NDL_RPM_L", 20, 90, 270 / 110), ("egtR", "NDL_EGT_R", 300, 900, 270 / 1200), ("d_alt", "DISP_ALT", 100, 400, .36)):
        ok(f"needle {n} turns clockwise by its scale", abs((bearing(f"R_{n}_n", {p: v1}) - bearing(f"R_{n}_n", {p: v0})) % 360 - (v1 - v0) * sweep) < 1e-4)
    for n, els in (("HUD", hud),):
        free = [e.name for e in els if e._type != "ceSimple" and e.isvisible is not False and not any(c[1] == "opacity_using_parameter" for c in (e.controllers.values() if e.controllers else []))]
        ok(f"{n}: symbols the brightness knob does not dim: {free[:4]}", not free)
    for p, s in (("MFI/MFI_pages.lua", "L"), ("MFI/MFI_pages.lua", "R"), ("UFCP/UFCP_page.lua", None), ("RCD/RCD_page.lua", None)):
        e = load(p, s, True)[-1]; ok(f"{p}: the dimming sheet is drawn last", e.element_params and e.element_params[1] == "MFI_DIM")
    for b in bad: print("FAIL ", b)
    print("ok    attitude, needles, brightness" if not bad else ""); return len(bad)


def main():
    if not (COMMON / "elements_defs.lua").exists():
        sys.exit(f"pages test: DCS not found at {COMMON} (set DCS_INSTALL)")
    defined = set(re.findall(r'(?:materials|fonts|textures)\["(\w+)"\]', (SCRIPTS / "materials.lua").read_text(encoding="utf-8")))
    pages = [("HUD/HUD_page.lua", None), ("MFI/MFI_pages.lua", "L"), ("MFI/MFI_pages.lua", "R"), ("HMD/HMD_page.lua", None),
             ("UFCP/UFCP_page.lua", None), ("RCD/RCD_page.lua", None)]
    pages += [(p.relative_to(SCRIPTS).as_posix(), None) for p in sorted((SCRIPTS / "KNEEBOARD" / "pages").glob("*.lua"))]
    errs = attitude_checks()
    for page, side in pages:
        seen, bad = set(), []
        els = load(page, side)
        for e in els:
            if e.name in seen: bad.append(f"duplicate name {e.name}")
            if e.parent_element and e.parent_element not in seen: bad.append(f"{e.name}: parent {e.parent_element} missing")
            if e.material and e.material not in defined: bad.append(f"{e.name}: material {e.material} not in materials.lua")
            seen.add(e.name)
        bad += covered(els)
        cut = set()                                              # stencil: a mask must be drawn before what it clips
        for e in draw_order(els):
            if e.h_clip_relation == 2: cut.add(e.level)
            elif e.h_clip_relation == 1 and e.level not in cut: bad.append(f"{e.name}: drawn before its mask (level {e.level})")
        errs += len(bad)
        print(f"{'ok  ' if not bad else 'FAIL'}  {page}{' ' + side if side else ''}: {len(els)} elements")
        for b in bad[:10]: print("      ", b)
    print("pages test:", "PASS" if not errs else f"{errs} errors")
    sys.exit(bool(errs))


if __name__ == "__main__":
    main()
