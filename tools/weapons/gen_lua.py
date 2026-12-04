"""Generate SU57/Weapons/SU57_Weapons.lua from flyout results (weapons.json) + static AG data.
Run: python tools/weapons/flyout.py && python tools/weapons/gen_lua.py
NOTE: the generated file is currently NOT loaded by entry.lua (see the README, open items)."""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # tools/
from common import paths

G = 9.80665
J = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "weapons.json")))

def km(name, case): return J[name]["results"][case]["R"]

HI, LO, GND = "10 km M1.2 head-on M0.9", "1 km M0.8 head-on M0.8", "10 km M1.0 vs ground radar"

# Static descriptors. model = stock DCS shape used as stand-in until bespoke shapes exist.
DEF = {
 "R77M":  dict(user="R-77M (RVV-AE-PD)", model="R-77", cat="AA", head=2, warhead=22, fuze=12, fi=math.radians(60), omega=math.radians(35),
              nr=40, rmax=km("R77M", HI), rmin=600, hmax=25000, mach=4.5, desc="Active radar, dual-pulse motor, lofting"),
 "R74M2": dict(user="R-74M2", model="R-73", cat="AA", head=1, warhead=8, fuze=5, fi=math.radians(75), omega=math.radians(60),
              nr=60, rmax=km("R74M2", HI), rmin=300, hmax=20000, mach=2.8, desc="IIR, gas-dynamic + aero control, side-bay carriage"),
 "R37M":  dict(user="R-37M (RVV-BD)", model="R-33", cat="AA", head=2, warhead=60, fuze=17, fi=math.radians(50), omega=math.radians(20),
              nr=25, rmax=km("R37M", HI), rmin=2000, hmax=30000, mach=6.0, desc="Very long range active radar, external only"),
 "KH58USHK": dict(user="Kh-58UShK", model="X-58", cat="ASM", head=5, warhead=149, fuze=10, fi=math.radians(45), omega=math.radians(10),
              nr=12, rmax=km("KH58USHK", GND), rmin=10000, hmax=15000, mach=3.6, desc="Anti-radiation, wideband passive seeker"),
}
# Air-breathing / glide weapons: parameters from open sources (no motor flyout needed).
STATIC = {
 "KH59MK2": dict(user="Kh-59MK2", model="X-59M", cat="ASM", mass=770, dia=380, head=7, warhead=320, life=1500, rmax=290000, mach=0.85,
                 desc="Subsonic cruise missile, INS/GLONASS + EO terminal, fits main bay"),
 "KH69":    dict(user="Kh-69", model="X-59M", cat="ASM", mass=710, dia=380, head=7, warhead=310, life=1500, rmax=270000, mach=0.85,
                 desc="Stealthy cruise missile for internal carriage, INS/GLONASS + IIR"),
 "KAB500S": dict(user="KAB-500S-E", model="KAB_500S", cat="BOMB", mass=560, dia=400, warhead=195, rmax=9000, mach=0,
                 desc="GLONASS/INS guided bomb, all-weather"),
}

def missile_block(key, d):
    w = J[key]; st = w["stages"]
    t_acc = st[0][1]; t_marsh = sum(s[1] for s in st[1:])
    mass = w["m"]; prop = sum(s[0] for s in st)
    wst = "wsType_AA_Missile" if d["cat"] == "AA" else "wsType_AS_Missile"
    return f'''
-- {d["user"]}: {d["desc"]}.
-- Flyout model (tools/weapons/flyout.py): {', '.join(f"{c}: {r['R']/1000:.0f} km" for c, r in w["results"].items())}.
SU57_W.{key} = {{ clsid = "{{SU57_{key}}}" }}
declare_weapon({{
	category = CAT_MISSILES, name = "SU57_{key}", user_name = _("{d["user"]}"),
	wsTypeOfWeapon = {{ wsType_Weapon, wsType_Missile, {wst}, WSTYPE_PLACEHOLDER }},
	class_name = "wAmmunitionSelfHoming", scheme = "{"aa_missile_amraam" if d["head"] == 2 else ("aa_missile_ir" if d["head"] == 1 else "anti_radiation_missile")}",
	model = "{d["model"]}", mass = {mass}, M = {mass}, Diam = {w["d"]*1000:.0f}, L = {w["L"]},
	Escort = 0, Head_Type = {d["head"]}, -- 1 IR, 2 active radar, 5 passive radar (verify vs DCS db)
	sigma = {{5, 5, 5}}, H_max = {d["hmax"]}, H_min = 1, Cx_pil = 0.0008,
	D_max = {d["rmax"]:.0f}, D_min = {d["rmin"]}, Range_max = {d["rmax"]:.0f}, Life_Time = {w["life"]},
	Head_Form = 1, Nr_max = {d["nr"]}, v_min = 140, v_mid = {d["mach"]*290*0.6:.0f}, Mach_max = {d["mach"]},
	t_b = 0.0, t_acc = {t_acc}, t_marsh = {t_marsh}, H_min_t = 1,
	Fi_start = {d["fi"]:.3f}, Fi_rak = 3.14, Fi_excort = {d["fi"]:.3f}, Fi_search = 99.9, OmViz_max = {d["omega"]:.3f},
	KillDistance = {d["fuze"]}, loft = {1 if key in ("R77M", "R37M", "KH58USHK") else 0}, hoj = 1,
	-- physical data used by the flyout model (kept for reference/tuning)
	fm = {{ mass = {mass}, caliber = {w["d"]}, L = {w["L"]}, propellant = {prop}, total_impulse = {w["impulse"]:.0f},
	        dCydA = {{ {w["cla"]/57.3:.3f}, {w["cla"]/57.3*0.6:.3f} }}, maxAoa = {math.radians(w["amax"]):.3f}, Sw = {math.pi*w["d"]**2/4:.4f} }},
	warhead = {{ mass = {d["warhead"]}, expl_mass = {d["warhead"]*0.6:.1f}, other_factors = {{1, 1, 1}}, caliber = {w["d"]*1000:.0f}, piercing_mass = 0 }},
	shape_table_data = {{ {{ name = "SU57_{key}", file = "{d["model"]}", life = 1, fire = {{0, 1}}, username = "{d["user"]}", index = WSTYPE_PLACEHOLDER }} }},
}})'''

def static_block(key, d):
    if d["cat"] == "BOMB":
        return f'''
-- {d["user"]}: {d["desc"]}.
SU57_W.{key} = {{ clsid = "{{SU57_{key}}}" }}
declare_weapon({{
	category = CAT_BOMBS, name = "SU57_{key}", user_name = _("{d["user"]}"),
	wsTypeOfWeapon = {{ wsType_Weapon, wsType_Bomb, wsType_Bomb_Guided, WSTYPE_PLACEHOLDER }},
	type = 0, mass = {d["mass"]}, hMin = 500, hMax = 12000, Cx = 0.00065, VyHold = -100.0, Ag = -1.23,
	scheme = "bomb-common", class_name = "wAmmunition", model = "{d["model"]}",
	fm = {{ mass = {d["mass"]}, caliber = {d["dia"]/1000}, cx_coeff = {{1, 0.39, 0.38, 0.236, 1.31}}, L = 3.1, I = 400, Ma = 0.6, Mw = 1.4, wind_sigma = 5 }},
	warhead = {{ mass = {d["warhead"]}, expl_mass = {d["warhead"]}, other_factors = {{1, 1, 1}}, caliber = {d["dia"]}, piercing_mass = 0 }},
	shape_table_data = {{ {{ name = "SU57_{key}", file = "{d["model"]}", life = 1, fire = {{0, 1}}, username = "{d["user"]}", index = WSTYPE_PLACEHOLDER }} }},
}})'''
    L = {"KH59MK2": 5.7, "KH69": 4.2}.get(key, 4.5)   # body length, m (open sources)
    return f'''
-- {d["user"]}: {d["desc"]}. Turbojet sustainer: range from open sources ({d["rmax"]/1000:.0f} km).
SU57_W.{key} = {{ clsid = "{{SU57_{key}}}" }}
declare_weapon({{
	category = CAT_MISSILES, name = "SU57_{key}", user_name = _("{d["user"]}"),
	wsTypeOfWeapon = {{ wsType_Weapon, wsType_Missile, wsType_AS_Missile, WSTYPE_PLACEHOLDER }},
	class_name = "wAmmunitionSelfHoming", scheme = "cruise_missile", model = "{d["model"]}",
	mass = {d["mass"]}, M = {d["mass"]}, Diam = {d["dia"]}, Escort = 0, Head_Type = {d["head"]},
	sigma = {{10, 10, 10}}, H_max = 12000, H_min = 50, Cx_pil = 0.001, D_max = {d["rmax"]}, D_min = 10000,
	Range_max = {d["rmax"]}, Life_Time = {d["life"]}, Head_Form = 0, Nr_max = 6, v_min = 150, v_mid = 260, Mach_max = {d["mach"]},
	t_b = 1.0, t_acc = 3.0, t_marsh = {d["life"]-60}, H_min_t = 30, Fi_start = 0.5, Fi_rak = 3.14, Fi_excort = 0.5, Fi_search = 99.9, OmViz_max = 0.2,
	KillDistance = 5, add_attributes = {{ "Cruise missiles" }},
	-- fm is required by DCS's db_scan (missiles_table.lua) for every missile; omitting it stops DCS at startup.
	fm = {{ mass = {d["mass"]}, caliber = {d["dia"]/1000}, L = {L}, I = {d["mass"]*L*L/12:.0f}, Ma = 0.3, Mw = 1.1,
	        cx_coeff = {{1, 0.3, 0.65, 0.018, 1.6}}, wind_sigma = 0, wind_time = 0 }},
	warhead = {{ mass = {d["warhead"]}, expl_mass = {d["warhead"]*0.7:.0f}, other_factors = {{1, 1, 1}}, caliber = {d["dia"]}, piercing_mass = 0 }},
	shape_table_data = {{ {{ name = "SU57_{key}", file = "{d["model"]}", life = 1, fire = {{0, 1}}, username = "{d["user"]}", index = WSTYPE_PLACEHOLDER }} }},
}})'''

def loadout(key, d, mass):
    cat = {"AA": "CAT_AIR_TO_AIR", "ASM": "CAT_MISSILES", "BOMB": "CAT_BOMBS"}[d["cat"]]
    wst = {"AA": "wsType_AA_Missile", "ASM": "wsType_AS_Missile", "BOMB": "wsType_Bomb_Guided"}[d["cat"]]
    kind = "wsType_Bomb" if d["cat"] == "BOMB" else "wsType_Missile"
    return f'''declare_loadout({{
	category = {cat}, CLSID = SU57_W.{key}.clsid, displayName = _("{d["user"]}"),
	attribute = {{ wsType_Weapon, {kind}, {wst}, WSTYPE_PLACEHOLDER }}, wsTypeOfWeapon = {{ wsType_Weapon, {kind}, {wst}, WSTYPE_PLACEHOLDER }},
	Count = 1, Weight = {mass + 25}, Cx_pil = 0.0008, Picture = "su57_{key.lower()}.png",
	Elements = {{ {{ ShapeName = "{d["model"]}" }} }},
}})'''

parts = ["-- GENERATED by tools/weapons/gen_lua.py - edit the generator, not this file.",
         "-- Su-57 weapon set. Stock DCS shapes are used as visual stand-ins (model = ...).", "SU57_W = {}"]
for k, d in DEF.items():
    parts.append(missile_block(k, d)); parts.append(loadout(k, d, J[k]["m"]))
for k, d in STATIC.items():
    parts.append(static_block(k, d)); parts.append(loadout(k, d, d["mass"]))
open(os.path.join(paths.WEAPONS, "SU57_Weapons.lua"), "w").write("\n".join(parts) + "\n")
print("wrote SU57/Weapons/SU57_Weapons.lua")
