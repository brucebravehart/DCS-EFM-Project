"""Offline check of the weapon declarations, pylons and payloads.

A declaration without a table its scheme needs stops DCS at start-up (utils.lua:4, "bad argument #1 to 'pairs'"), so:
1. Every field and sub-table (with its type) of the stock weapon of the same scheme must exist in ours, and tables of
   numbers must have the same length. Reads the installed game; skipped, with a note, where DCS is not installed.
2. SU57.lua loads with every feature on and with every feature off; each pylon store is declared, and each payload of
   the first case fits its pylon.
3. Values: masses, motor times and launch tables make sense together.
4. Models: the shapes, their distance lists and textures are in the mod; the wing pylons follow their stores.

    python tools/check/weapons_test.py          # exit 0 = pass
"""
import os, re, sys
from pathlib import Path
import lupa
from lupa import LuaRuntime

ROOT = Path(__file__).resolve().parents[2]
MOD = ROOT / "SU57"
DCS = Path(os.environ.get("DCS_DIR", "D:/Eagle Dynamics/DCS World"))
WP = DCS / "CoreMods/aircraft/AircraftWeaponPack"
fails = 0

STUB = r'''
DECL, LOAD, CRAFT = {}, {}, {}
_ = function(s) return s end
function declare_weapon(t) DECL[t.name or #DECL + 1] = t end
function declare_loadout(t) LOAD[t.CLSID or #LOAD + 1] = t end
function add_aircraft(t) CRAFT[#CRAFT + 1] = t end
function pylon(n, ty, x, y, z, params, launchers) return { n = n, ty = ty, x = x, y = y, z = z, params = params, launchers = launchers } end
function predefined_warhead(n) return { mass = 1, expl_mass = 1, caliber = 1 } end
function aircraft_task(n) return { n = n } end
local sym = {}
setmetatable(_G, { __index = function(_, k)
	if sym[k] then return sym[k] end
	local v = setmetatable({ __sym = k }, { __call = function() return { __call = k } end, __concat = function() return "x" end,
		__add = function(a) return a end, __sub = function(a) return a end, __mul = function(a) return a end,
		__div = function(a) return a end, __unm = function(a) return a end })
	sym[k] = v
	return v
end })
'''


def check(name, ok, info=""):
    global fails
    fails += not ok
    print(f"{'ok  ' if ok else 'FAIL'}  {name}{'  ' + info if info else ''}")


def runtime(files, features=None, tolerant=False):
    rt = LuaRuntime()
    rt.execute(STUB)
    if features is not None:
        rt.execute("SU57_FEATURES = {" + ",".join(f"{k}={'true' if v else 'false'}" for k, v in features.items()) + "}")
    rt.globals().current_mod_path = str(MOD).replace("\\", "/")
    for f in files:
        try: rt.execute(f.read_text(encoding="utf-8", errors="replace"))
        except lupa.LuaError:
            if not tolerant: raise                   # a stock file may use game tables the stub lacks, after our reference
    return rt.globals()


def compare(ours, stock, path, out, skip):
    for k, v in stock.items():
        p = f"{path}.{k}" if path else str(k)
        o = ours[k]
        if p in skip: continue
        if o is None: out.append(f"missing {p}"); continue
        tv, to = lupa.lua_type(v), lupa.lua_type(o)
        if tv != to: out.append(f"{p} is {to or type(o).__name__}, stock {tv or type(v).__name__}"); continue
        if tv == "table":
            if v["__sym"] is not None or v["__call"] is not None: continue
            if len(v) and lupa.lua_type(v[1]) is None and not isinstance(v[1], str):
                if len(o) != len(v): out.append(f"{p} has {len(o)} numbers, stock {len(v)}")
            else: compare(o, v, p, out, skip)


def structure():
    if not WP.exists():
        print(f"note  no DCS at {DCS}: comparison with the stock weapons skipped"); return
    ours = runtime([MOD / "Weapons/SU57_Weapons.lua"])["DECL"]
    # fields that carry no structure: another class of stock weapon, or a value DCS fills in
    cases = [("SU57_R77M", WP / "aim120_family.lua", "AIM_120C", {"wsTypeOfWeapon.4"}),
             ("SU57_R37M", WP / "aim120_family.lua", "AIM_120C", set()),
             ("SU57_R74M2", WP / "aim9_family.lua", "AIM_9X", {"x_wing_anim"}),                 # wing animation of the AIM-9X
             ("SU57_KH58USHK", DCS / "CoreMods/aircraft/ChinaAssetPack/Entries/Loadouts/mils_ld10.lua", "LD-10",
              {"LaunchDistData", "MinLaunchDistData",                    # own table size, checked in values()
               "RminData", "RmaxData", "LoftData",                       # aiming polynomials of the JF-17's own avionics
               "fm.Myw", "fm.Mzw", "fm.A1trim", "fm.A2trim"}),           # shortened in the LD-10, full tables in ours
             ("SU57_FAB500", WP / "common_bombs.lua", "FAB-250-M62", set())]
    for name, file, ref, skip in cases:
        stock = runtime([file], tolerant=True)["DECL"][ref]
        out = []
        if ours[name] is None or stock is None: check(f"{name} like {ref}", False, "not declared"); continue
        compare(ours[name], stock, "", out, skip)
        check(f"{name} has every field of the stock {ref}", not out, "; ".join(out[:8]))


def pylons():
    names = ["custom_missiles", "strike_weapons", "drop_tanks", "ai_bay_doors", "missile_warning", "datalink", "irst"]
    stock = {"{B4C01D60-A8A3-4237-BD72-CA7655BC0FE9}", "{FBC29BFE-3D24-4C64-B81D-941239D12249}", "{37DCC01E-9E02-432F-B61D-10C166CA2798}",
             "{3C612111-C7AD-476E-8A8E-2485812F4E5C}", "{16602053-4A12-40A2-B214-AB60D481B20E}"}
    strike = set(runtime([MOD / "Weapons/SU57_Weapons.lua", MOD / "SU57.lua"], {})["SU57_STRIKE"].values())
    if DCS.exists():                                 # each one is used by a stock aircraft or declared in the weapon pack
        used = "".join(p.read_text(encoding="utf-8", errors="replace") for p in [*(DCS / "MissionEditor/data/scripts/UnitPayloads").glob("Su-*.lua"), WP / "KABs.lua"])
        check("strike stores are pylon stores of stock aircraft", all(c in used for c in strike), str([c for c in strike if c not in used] or f"{len(strike)}"))
    stock |= strike
    fit = {}
    for state in (True, False):
        g = runtime([MOD / "Weapons/SU57_Weapons.lua", MOD / "SU57.lua"], {n: state for n in names})
        ac = g["CRAFT"][1]
        own = set(g["LOAD"].keys()) if state else set()
        fit[state] = {p["n"]: {e["CLSID"] for e in p["launchers"].values()} for p in ac["Pylons"].values()}
        bad = {c for s in fit[state].values() for c in s} - stock - own
        check(f"features {'on' if state else 'off'}: 12 pylons, every store declared", len(fit[state]) == 12 and not bad, str(bad or ""))
    rt = LuaRuntime(); pay = rt.execute((MOD / "UnitPayloads/Su-57.lua").read_text(encoding="utf-8"))
    for i, p in pay["payloads"].items():
        bad = [(e["num"], e["CLSID"]) for e in p["pylons"].values() if e["CLSID"] not in fit[True][e["num"]]]
        check(f"payload {i} \"{p['name']}\"", not bad, str(bad or ""))


def values():
    d = runtime([MOD / "Weapons/SU57_Weapons.lua"])["DECL"]
    for n in ("SU57_R77M", "SU57_R37M", "SU57_KH58USHK"):
        w = d[n]; fuel = w["boost"]["fuel_mass"] + w["march"]["fuel_mass"]
        check(f"{n} motor", 0.2 < fuel / w["mass"] < 0.55 and w["controller"]["march_start"] >= w["controller"]["boost_start"] + w["boost"]["work_time"],
              f"fuel {100 * fuel / w['mass']:.0f} % of the mass")
        check(f"{n} aero tables", all(len(w["fm"][k]) == 26 for k in ("Cx0", "CxB", "K1", "K2", "Cya", "Mza", "Mzw", "A1trim")))
    for n in ("SU57_R77M", "SU57_R37M", "SU57_R74M2"):
        m = d[n]["ModelData"]; check(f"{n} ModelData", len(m) == 59 and m[1] == 58, f"{len(m)} numbers")
    far, near = d["SU57_KH58USHK"]["LaunchDistData"], d["SU57_KH58USHK"]["MinLaunchDistData"]
    r, c = far[1], far[2]; size = 2 + c + r * (c + 1)
    check("Kh-58UShK launch tables", len(far) == size == len(near), f"{r} x {c}")
    zone = [(far[i], near[i]) for i in range(3 + c, size + 1) if (i - 3 - c) % (c + 1)]
    check("Kh-58UShK maximum beyond minimum everywhere", all(a > b for a, b in zone))


def models():
    """Our own shapes: model, distance list and every texture they name are in the mod."""
    d = runtime([MOD / "Weapons/SU57_Weapons.lua"])["DECL"]; tex = {p.name.lower() for f in ("Textures", "Cockpit/Textures", "Liveries/Su-57/default") for p in (MOD / f).iterdir()}
    stems = {Path(t).stem for t in tex}
    for f in sorted({w["model"] for w in d.values()} | {"su57_kh58ushk_f"}):
        ok = all((MOD / "Shapes" / n).exists() for n in (f + ".edm", f + "_lod1.edm", f + ".lods")); check(f"model {f}", ok)
        if ok: raw = (MOD / "Shapes" / (f + ".edm")).read_bytes(); check(f"textures of {f}", all(f"{f.removesuffix('_f')}_{k}".lower().encode() in raw and f"{f.removesuffix('_f')}_{k}".lower() in stems for k in ("diff", "nrm", "RoughMet")))
    named = {m.decode().lower() for m in re.findall(rb"su57_[A-Za-z0-9_]+?(?:_diff|_nrm|_roughmet)(?![A-Za-z0-9_])", (MOD / "Shapes/Su-57.edm").read_bytes())}
    check("textures of Su-57.edm", not named - stems, str(sorted(named - stems) or f"{len(named)} sheets"))
    g = runtime([MOD / "Weapons/SU57_Weapons.lua", MOD / "SU57.lua"], {"custom_missiles": True}); wing = [p for p in g["CRAFT"][1]["Pylons"].values() if p["n"] <= 3 or p["n"] >= 10]
    check("wing pylons show with a store", all(p["params"]["arg"] == 307 + p["n"] and p["params"]["arg_value"] == 0 and all(e["arg_value"] == 1 for e in p["launchers"].values()) for p in wing))


def stations():
    """Model and SU57.lua agree on the hanging points; pylons start behind the leading edge; bay missiles stay inside the doors."""
    import ast
    src = (MOD.parent / "tools/exterior/build_exterior.py").read_text(encoding="utf-8"); val = lambda a, b: eval(src[src.index(a) + len(a):src.index(b, src.index(a))], {})
    conn = val("for n, xyz in enumerate(", ", 1)}"); length = val("WING_PYLONS = ", "\n"); doors = {d[0]: d for d in ast.literal_eval(src[src.index("DOORS = ") + 8:src.index("DOOR_GAP")].strip())}
    ac = runtime([MOD / "Weapons/SU57_Weapons.lua", MOD / "SU57.lua"], {"custom_missiles": True})["CRAFT"][1]; P = {p["n"]: p for p in ac["Pylons"].values()}
    check("hanging points equal in the model and SU57.lua", all(abs(a - b) < 1e-6 for n, p in P.items() for a, b in zip(conn[n - 1], (p["x"], p["y"], p["z"]))))
    edge = {1.28: 0.85, 3.9: -0.84, 5.0: -2.08}      # wing leading edge; lower intake lip under the engine
    for n in (1, 2, 3, 10, 11, 12): x = P[n]["x"] + length[n][0] / 2; check(f"pylon {n} starts behind the leading edge", x < edge[abs(P[n]["z"])] - .1, f"{x:.2f}")
    nose = {"{FBC29BFE-3D24-4C64-B81D-941239D12249}": (1.88, -1.00), "{SU57_R74M2}": (1.47, -1.47), "{B4C01D60-A8A3-4237-BD72-CA7655BC0FE9}": (2.43, -1.17), "{SU57_R77M}": (1.87, -1.87)}      # measured model ends
    for n, d in ((4, "Door_SideBay_L"), (9, "Door_SideBay_R"), (5, "Door_MainBay_FL"), (6, "Door_MainBay_RL")):
        for e in P[n]["launchers"].values():
            if e["CLSID"] in nose:
                dx = P[n]["x"] + (e["attach_point_position"][1] if e["attach_point_position"] else 0); a, b = nose[e["CLSID"]]; check(f"station {n}: {e['CLSID'][1:9]} between the door ends", dx + a < doors[d][3] and dx + b > doors[d][4] - .02, f"{dx + b:.2f} .. {dx + a:.2f}")
    a = ac["encyclopediaAnimation"]["args"]; check("bays open in the loadout preview", (a[26], a[338], a[27]) == (1, 1, 1))


def flame():
    """The afterburner textures named in SU57.lua exist in the layout DCS's effect expects."""
    g = runtime([MOD / "Weapons/SU57_Weapons.lua", MOD / "SU57.lua"], {"custom_missiles": True})
    for i, n in g["CRAFT"][1]["engines_nozzles"].items():
        for suf, size, mips in (("", (512, 64), 8), ("_circle", (32, 64), 5)):
            p = MOD / "Textures" / f"{n['afterburner_effect_texture']}{suf}.dds"; h = p.read_bytes()[:128] if p.exists() else bytes(128)
            got = (int.from_bytes(h[16:20], "little"), int.from_bytes(h[12:16], "little")), int.from_bytes(h[28:32], "little"), h[84:88]
            check(f"nozzle {i} flame{suf}", got == (size, mips, b"DXT5"), str(got))


structure(); pylons(); values(); models(); stations(); flame()
print("PASS" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
