"""Generate SU57/Weapons/SU57_Weapons.lua: the Su-57's own missiles and bomb.

    python tools/weapons/flyout.py      # range model -> weapons.json (only after changing a missile)
    python tools/weapons/gen_lua.py     # about 5 s (launch tables on all but two cores)

DCS's db_scan stops the game at start-up when a declaration lacks a table its scheme needs, so every block here is
complete: the KEYS follow the stock declaration of the same scheme (tools/check/weapons_test.py compares them with the
installed game), the VALUES are ours, from flyout.py's missile data or the estimates below.
    R-77M, R-37M   scheme aa_missile_amraam2 (active radar), structure as the stock AIM-120
    R-74M2         no scheme: the older ModelData missile with an IR seeker, structure as the stock AIM-9X
    Kh-58UShK      scheme anti_rad_missile, structure as the stock LD-10: its seeker finds radars by itself
    FAB-500 M-62   scheme bomb_common_v2, with the drag the CCIP pipper computes with (Systems/ballistics.lua)
The Kh-58UShK has a second pylon store with folded fins for the main bays.
Not made: Kh-38M, Kh-69, Kh-35U, KAB-250, UPAB-1500B. The cockpit's weapon system (avSimpleWeaponSystem) has no command that
passes a target point on; stock weapons stand in for them (SU57.lua, SU57_STRIKE).
"""
import json, math, os, sys
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
from common import paths      # noqa: E402
import flyout as F            # noqa: E402
from missile_shapes import DESIGNS   # noqa: E402

G = 9.80665
MACH = [0.2 * i for i in range(26)]                  # table_scale 0.2


class Sym(str):
    """A Lua expression written as it is."""


def lua(v, ind=1):
    t = "\t" * ind
    if isinstance(v, Sym): return str(v)
    if isinstance(v, bool): return "true" if v else "false"
    if isinstance(v, str): return '"' + v + '"'
    if isinstance(v, (int, float)): return f"{v:.6g}" if isinstance(v, float) else str(v)
    if isinstance(v, (list, tuple)):
        if any(isinstance(e, (dict, list, tuple)) for e in v): return "{ " + ", ".join(lua(e, ind + 1) for e in v) + " }"
        return "{ " + ", ".join(lua(e, ind) for e in v) + " }"
    return "{\n" + "".join(f"{t}\t{k} = {lua(e, ind + 1)},\n" for k, e in v.items()) + t + "}"


def tr(s): return Sym(f'_("{s}")')
def ws(*a): return [Sym(x) for x in a]


def rng(args):
    """Best launch range (m), all speeds as Mach. args: weapon, launch height, launch Mach, target height, target Mach."""
    w, h, m, ht, mt = args
    vmin = 200 if w["kind"] == "ag" else 280 + max(0, -mt) * 200
    return F.max_range(w, h, m, ht, mt, vmin, dt=0.05)[0]


def curve(sub, peak, sup, m_peak=1.2):
    """Transonic rise from sub to peak at m_peak, then a 1/M fall towards sup at Mach 5."""
    out = []
    for m in MACH:
        if m <= 0.8: v = sub
        elif m <= m_peak:
            x = (m - 0.8) / (m_peak - 0.8); v = sub + (peak - sub) * x * x * (3 - 2 * x)
        else:
            x = (1 / m_peak - 1 / m) / (1 / m_peak - 1 / 5.0); v = peak + (sup - peak) * x
        out.append(round(v, 5))
    return out


def fm(w, tail_first=0):
    """Aerodynamic tables on the body cross-section, per degree; drag as in flyout.py."""
    s, cla = math.pi * w["d"] ** 2 / 4, w["cla"] / 57.3
    cy = curve(0.80 * cla, 1.15 * cla, 0.95 * cla, 1.6)
    margin = curve(3.4, 3.0, 0.7)                    # static margin, calibers
    mz = [round(-c * k, 4) for c, k in zip(cy, margin)]
    k1 = curve(0.0105 * cla, 0.0115 * cla, 0.0030 * cla)
    k2 = [round(-k * 1.05, 5) for k in k1]
    damp = [-v for v in curve(15.5, 18.5, 9.5)]
    trim = curve(23.0, 25.0, 38.0)
    i = 0.75 * w["m"] * w["L"] ** 2 / 12
    return dict(
        mass=w["m"], caliber=w["d"], wind_sigma=0.0, wind_time=0.0, tail_first=tail_first, fins_part_val=0,
        rotated_fins_inp=0, delta_max=Sym("math.rad(20)"), draw_fins_conv=[Sym("math.rad(90)"), 1, 1],
        L=w["d"], S=round(s, 5), Ix=round(w["m"] * w["d"] ** 2 / 5, 3), Iy=round(i, 1), Iz=round(i, 1),
        Mxd=Sym("0.1 * 57.3"), Mxw=-15.8, table_scale=0.2, table_degree_values=1,
        Cx0=[round(F.interp(m, F.M_TAB, F.CD_OFF), 4) for m in MACH],
        CxB=[round(F.interp(m, F.M_TAB, F.BASE), 4) for m in MACH],
        K1=k1, K2=k2, Cya=cy, Cza=cy, Mya=mz, Mza=mz, Myw=damp, Mzw=damp, A1trim=trim, A2trim=trim,
        model_roll=Sym("math.rad(45)"), fins_stall=1)


def motor(w, stage, smoke):
    p, t, isp = w["stages"][stage][:3]
    return dict(impulse=isp, fuel_mass=p, work_time=t, nozzle_position=[[round(-w["L"] / 2, 2), 0, 0]],
                nozzle_orientationXYZ=[[0.0, 0.0, 0.0]], nozzle_exit_area=round(0.42 * math.pi * w["d"] ** 2 / 4, 5),
                tail_width=round(2 * w["d"], 2), smoke_color=[0.8, 0.8, 0.8], smoke_transparency=smoke,
                custom_smoke_dissipation_factor=0.2, smoke_opacity_type=1)


def warhead(kg, cal):
    return dict(mass=kg, caliber=round(cal * 1000), expl_mass=round(0.45 * kg, 1), piercing_mass=round(0.1 * kg, 1),
                obj_factors=[1.0, 1.0], other_factors=[1.0, 1.0, 1.0], concrete_factors=[1.0, 1.0, 1.0],
                concrete_obj_factor=0.0, cumulative_factor=0.0, cumulative_thickness=0.0)


def model_data(w, D, aero, zone):
    """The 58 numbers of the ModelData missile. aero: area, 6 drag, 3 lift, alpha max, gas-rudder alpha.
    zone: head-on and tail-on ranges at 5, 10 and 1 km."""
    st = w["stages"]; ff = [s[0] / s[1] for s in st]; th = [s[0] / s[1] * s[2] * G for s in st]
    b = [st[0][1], st[1][1] if len(st) > 1 else 0.0]
    ff2, th2 = (ff[1], th[1]) if len(st) > 1 else (0.0, 0.0)
    loft = D.get("loft", 0)
    data = [58, *aero,
            -1.0, -1.0, b[0], b[1], 0.0, 0.0, 1.0e9,
            0.0, 0.0, ff[0], ff2, 0.0, 0.0, 0.0,
            0.0, 0.0, th[0], th2, 0.0, 0.0, 0.0,
            1.0e9, float(w["life"]), 0, D["ctrl_delay"],
            *((D["loft_on"], D["loft_off"], math.sin(math.radians(loft))) if loft else (1.0e9, 1.0e9, 0.0)),
            30.0, 0.0, *D["filter"], *D["dlz_rates"], *[round(z, -2) for z in zone], D["dlz_back"], 0.45, -0.012, 0.5]
    assert len(data) == 59, len(data)                # the count itself and 58 numbers
    return [float(f"{v:.6g}") if isinstance(v, float) else v for v in data]


# ------------------------------------------------------------------------------------------------ the weapons
AA = {
    "R77M": dict(user="R-77M", long="R-77M - Active Radar AAM", short="R-77M", shape="su57_r77m", warhead=22, fuze=12,
                 gimbal=60, track=32, rmin=700, hmax=25000, mach=4.5, seeker=28000, ccm=0.12, loft=30, loft_on=25000.0,
                 loft_off=15000.0, ctrl_delay=1.0, filter=[1.2, 1.0, 2.0], dlz_rates=[22.0, -24.0, -3.0], dlz_back=4000.0, dv0=400),
    "R37M": dict(user="R-37M", long="R-37M - Active Radar AAM, very long range", short="R-37M", shape="su57_r37m", warhead=60, fuze=17,
                 gimbal=50, track=20, rmin=2500, hmax=30000, mach=6.0, seeker=40000, ccm=0.15, loft=35, loft_on=40000.0,
                 loft_off=25000.0, ctrl_delay=1.5, filter=[1.2, 1.0, 1.6], dlz_rates=[30.0, -30.0, -4.0], dlz_back=8000.0, dv0=480),
}


def tail(shape):
    """Where the motor flame starts: the nozzle of our own model."""
    d = DESIGNS[shape[5:]]; return dict(X_back=round(d["prof"][0][0], 3), Y_back=-d["drop"])


def shape_table(name, file, user):
    return [dict(name=name, file=file, life=1, fire=[0, 1], username=user, index=Sym("WSTYPE_PLACEHOLDER"))]


def active(key, w, zone):
    D = AA[key]; s = math.pi * w["d"] ** 2 / 4; wst = ws("wsType_Weapon", "wsType_Missile", "wsType_AA_Missile", "WSTYPE_PLACEHOLDER")
    # loop gains scale with the moment and lift per kg against a 160 kg / 0.18 m missile
    k_rot = (s * w["d"] / (0.75 * w["m"] * w["L"] ** 2 / 12)) / 3.4e-5
    t1 = w["stages"][0][1]
    life = float(w["life"])
    return dict(
        category=Sym("CAT_AIR_TO_AIR"), name="SU57_" + key, displayName=tr(D["long"]), user_name=tr(D["user"]),
        display_name_short=D["short"], scheme="aa_missile_amraam2", class_name="wAmmunitionSelfHoming", model=D["shape"],
        wsTypeOfWeapon=wst, shape_table_data=shape_table("SU57_" + key, D["shape"], D["user"]),
        mass=w["m"], Escort=0, Head_Type=2, sigma=[5, 5, 5], M=w["m"], H_max=float(D["hmax"]), H_min=1.0, Diam=w["d"] * 1000,
        Cx_pil=2.5, D_max=round(zone[4], -2), D_min=float(D["rmin"]), Head_Form=1, Life_Time=life, Nr_max=w["gmax"],
        v_min=140.0, v_mid=round(D["mach"] * 175.0), Mach_max=D["mach"], t_b=0.5, t_acc=t1, t_marsh=w["stages"][1][1],
        Range_max=round(zone[2], -2), H_min_t=1.0, Fi_start=0.88, Fi_rak=3.14152, Fi_excort=round(math.radians(D["gimbal"]), 3),
        Fi_search=round(math.radians(D["gimbal"]), 3), OmViz_max=round(math.radians(D["track"]), 3), exhaust=[0.8, 0.8, 0.8, 0.05],
        **tail(D["shape"]), Z_back=0.0, Reflection=0.08, KillDistance=float(D["fuze"]), SeekerGen=4,
        ccm_k0=D["ccm"], loft=1, hoj=1, loft_factor=4.0, PN_gain=4, supersonic_A_coef_skew=0.1,
        nozzle_exit_area=round(0.42 * s, 4),
        ModelData=model_data(w, D, [round(16 * s, 2), 0.028, 0.058, 0.01, -0.24, 0.08, 0.7, 1.4, 0.65, 1.2, 0.45, 0.0], zone),
        controller=dict(boost_start=0.5, march_start=round(0.5 + t1 + (2.0 if key == "R77M" else 0.1), 1)),
        boost=motor(w, 0, 0.1), march=motor(w, 1, 0.1), fm=fm(w),
        sensor=dict(delay=1.5, op_time=life, FOV=Sym("math.rad(15)"), max_w_LOS=Sym(f"math.rad({D['track']})"), sens_near_dist=100,
                    sens_far_dist=D["seeker"], ccm_k0=D["ccm"], aim_sigma=4.0, height_error_k=22, height_error_max_vel=55,
                    height_error_max_h=300, hoj=1),
        gimbal=dict(delay=0, op_time=life, pitch_max=Sym(f"math.rad({D['gimbal']})"), yaw_max=Sym(f"math.rad({D['gimbal']})"),
                    max_tracking_rate=Sym(f"math.rad({D['track']})"), tracking_gain=45),
        autopilot=dict(delay=0.3, cmd_delay=1.0, op_time=life, Tf=0.1, Knav=4.0, Kd=round(150 / k_rot), Ka=round(18 / k_rot, 1),
                       T1=300.0, Tc=0.05, Kx=0.1, Krx=2.0, gload_limit=float(w["gmax"]), fins_limit=Sym("math.rad(20)"),
                       fins_limit_x=Sym("math.rad(5)"), null_roll=Sym("math.rad(45)"),
                       accel_coeffs=[0, 9.0, -0.95, -0.24, 20.0, round(s * 0.85 * 0.0090, 8)],
                       loft_active=1, loft_factor=4.0, loft_sin=Sym(f"math.sin(math.rad({D['loft']}))"),
                       loft_off_range=round(D["loft_off"]), dV0=D["dv0"]),
        actuator=dict(Tf=0.005, D=250.0, T1=0.002, T2=0.006, max_omega=Sym("math.rad(400)"), max_delta=Sym("math.rad(20)"),
                      fin_stall=1, sim_count=4),
        proximity_fuze=dict(radius=float(D["fuze"]), arm_delay=1.8),
        warhead=warhead(D["warhead"], w["d"]), warhead_air=warhead(D["warhead"], w["d"]))


def infrared(w, zone):
    D = dict(ctrl_delay=0.35, filter=[2.4, 1.0, 1.0], dlz_rates=[10.0, -14.0, -2.2], dlz_back=2200.0)
    s = math.pi * w["d"] ** 2 / 4
    return dict(
        category=Sym("CAT_AIR_TO_AIR"), name="SU57_R74M2", displayName=tr("R-74M2 - IR AAM"), user_name=tr("R-74M2"),
        display_name_short="R-74M2", model="su57_r74m2",
        wsTypeOfWeapon=ws("wsType_Weapon", "wsType_Missile", "wsType_AA_Missile", "WSTYPE_PLACEHOLDER"),
        mass=w["m"], Escort=0, Head_Type=1, sigma=[3, 3, 3], M=w["m"], H_max=20000.0, H_min=-1, Diam=w["d"] * 1000, Cx_pil=2.2,
        D_max=round(zone[4], -2), D_min=300.0, Head_Form=0, Life_Time=float(w["life"]), Nr_max=w["gmax"], v_min=140.0, v_mid=420.0,
        Mach_max=2.8, t_b=0.0, t_acc=w["stages"][0][1], t_marsh=0.0, Range_max=round(zone[2], -2), H_min_t=1.0,
        Fi_start=1.31, Fi_rak=3.14152, Fi_excort=1.31, Fi_search=0.09, OmViz_max=1.05, warhead=warhead(8.0, w["d"]),
        exhaust=[0.7, 0.7, 0.7, 0.1], smoke_opacity_type=1, **tail("su57_r74m2"), Z_back=0.0, Reflection=0.04,
        KillDistance=6.0, SeekerGen=4, SeekerSensivityDistance=24000, ccm_k0=0.2, SeekerCooled=True, PN_gain=5,
        shape_table_data=shape_table("SU57_R74M2", "su57_r74m2", "R-74M2"), supersonic_A_coef_skew=0.3,
        nozzle_exit_area=round(0.42 * s, 4),
        ModelData=model_data(w, D, [0.42, 0.036, 0.07, 0.02, 0.045, 1.2, 1.0, 1.25, 0.8, 1.0, 0.55, 1.1], zone))


ALTS, SPEEDS = [100, 500, 1000, 2000, 4000, 6000, 8000, 10000, 12000, 15000], [150, 200, 250, 300, 350, 400]


def antirad(w, grid):
    s = math.pi * w["d"] ** 2 / 4; life = float(w["life"])
    table = lambda f: [len(ALTS), len(SPEEDS), *SPEEDS, *[v for i, a in enumerate(ALTS) for v in (a, *[f(i, j) for j in range(len(SPEEDS))])]]
    far = table(lambda i, j: int(round(0.9 * grid[i][j], -2)))                   # 10 % in hand
    near = table(lambda i, j: int(6000 + 0.25 * ALTS[i] + 6 * SPEEDS[j]))        # time to turn and arm
    return dict(
        category=Sym("CAT_MISSILES"), name="SU57_KH58USHK", model="su57_kh58ushk", user_name=tr("Kh-58UShK"), display_name=tr("Kh-58UShK"),
        displayName=tr("Kh-58UShK - Anti-Radiation Missile"), display_name_short="Kh-58",
        wsTypeOfWeapon=ws("wsType_Weapon", "wsType_Missile", "wsType_AS_Missile", "WSTYPE_PLACEHOLDER"), mass=w["m"],
        Escort=0, Head_Type=3, sigma=[10, 10, 10], M=w["m"], H_max=20000.0, H_min=-1.0, Diam=w["d"] * 1000, Cx_pil=2.6,
        D_max=round(0.9 * grid[7][3], -2), D_min=8000.0, Head_Form=1, Life_Time=life, Nr_max=w["gmax"], v_min=170.0, v_mid=700.0,
        Mach_max=3.6, t_b=0.0, t_acc=w["stages"][0][1], t_marsh=w["stages"][1][1], Range_max=round(max(map(max, grid)), -2),
        H_min_t=0.0, Fi_start=0.5236, Fi_rak=3.14152, Fi_excort=1.05, Fi_search=99.9, OmViz_max=99.9, exhaust=[0.9, 0.9, 0.9, 0.3],
        **tail("su57_kh58ushk"), Z_back=0.0, Reflection=0.12, KillDistance=9.0, nozzle_exit_area=round(0.42 * s, 4),
        SeekerGen=3, shape_table_data=shape_table("SU57_KH58USHK", "su57_kh58ushk", "Kh-58UShK"),
        warhead=warhead(149, w["d"]), warhead_air=warhead(149, w["d"]), LaunchDistData=far, MinLaunchDistData=near,
        class_name="wAmmunitionAntiRad", scheme="anti_rad_missile",
        controller=dict(boost_start=0.6, march_start=round(0.6 + w["stages"][0][1], 1)),
        boost=motor(w, 0, 0.5), march=motor(w, 1, 0.5), fm=fm(w, tail_first=1),
        proximity_fuze=dict(radius=9, arm_delay=3.0),
        seeker=dict(delay=2.4, op_time=life, FOV=Sym("math.rad(120)"), max_w_LOS=Sym("math.rad(20)"), sens_near_dist=100,
                    sens_far_dist=80000, keep_aim_time=5, pos_memory_time=200, err_correct_time=2.0, calc_aim_dist=250000,
                    blind_rad_val=0.1, aim_y_offset=0.8, aim_sigma=3, ang_err_val=Sym("math.rad(0.008)"), abs_err_val=1,
                    lock_manual_target_types_only=0, guide_to_last_pos=True),
        autopilot=dict(delay=1.2, x_channel_delay=1.0, op_time=life, Kconv=3.0, Knv=0.0025, Kd=0.45, Ki=0.01, Kout=1.0, Kx=0.04,
                       Krx=2.0, fins_limit=Sym("math.rad(20)"), fins_limit_x=Sym("math.rad(5)"), Areq_limit=float(w["gmax"]),
                       bang_bang=0, max_signal_Fi=Sym("math.rad(12)"), rotate_fins_output=0, alg=0, PN_dist_data=[20000, 1, 6000, 1],
                       null_roll=Sym("math.rad(45)"), min_a_conv_approach_vel=100, K_heading_hor=0.5, K_heading_ver=0.3, K_loft=12,
                       loft_active_by_default=0, loft_min_trig_ang=Sym("math.rad(5)"), loft_trig_ang=Sym("math.rad(15)"),
                       loft_trig_max_alt=3000, loft_trig_change_min_dist=30000, loft_trig_change_max_dist=60000,
                       loft_min_dist=10000, loft_min_add_pitch=Sym("math.rad(10)"), loft_add_pitch=Sym("math.rad(18)"),
                       min_horiz_time=3.0, max_pitch_cmd=Sym("math.rad(40)")),
        conv=dict(seeker_add_pitch=Sym("math.rad(-15)")))


def bomb():
    m, cal, L = 506, 0.40, 2.43                       # Systems/ballistics.lua FAB500: same mass, caliber and drag
    return dict(
        category=Sym("CAT_BOMBS"), name="SU57_FAB500", user_name=tr("FAB-500 M-62 (Su-57)"),
        displayName=tr("FAB-500 M-62 (Su-57) - 500 kg GP Bomb"), display_name_short="FAB-500",
        wsTypeOfWeapon=ws("wsType_Weapon", "wsType_Bomb", "wsType_Bomb_A", "WSTYPE_PLACEHOLDER"), scheme="bomb_common_v2",
        model="su57_fab500", fuzePresetName="FAB", type=1, mass=m, hMin=500, hMax=12000, Cx=0.0010, VyHold=-50, Ag=-5, Reflection=0.03,
        fm=dict(mass=m, caliber=cal, cx_coeff=[1, 0.39, 0.8, 0.168, 1.31], L=L, I=round(m * L * L / 12, 1), Ma=0.16, Mw=2.3,
                wind_sigma=20),
        TDD=dict(tdd_position=[1.2, 0, 0]), warhead=warhead(300, cal) | dict(expl_mass=213),
        shape_table_data=shape_table("SU57_FAB500", "su57_fab500", "FAB-500 M-62 (Su-57)"), targeting_data=dict(char_time=20.4))


def loadout(key, clsid_cat, W, pic, cx=0.0007):
    return dict(category=Sym(clsid_cat), CLSID="{SU57_" + key + "}", Picture=pic, displayName=W["displayName"],
                attribute=Sym(f"SU57_W.{key}.wsTypeOfWeapon"), Cx_pil=cx, Count=1, Weight=W["mass"],
                Elements=[dict(ShapeName=W["model"])])


def main():
    J = json.load(open(os.path.join(HERE, "weapons.json")))
    # launch zones for the aiming data: both aircraft at 900 km/h, head-on and tail chase, at 5, 10 and 1 km
    jobs = [(k, (J[k], h, 250 / F.isa(h)[1], h, s * 250 / F.isa(h)[1])) for k in ("R77M", "R74M2", "R37M")
            for h in (5000, 10000, 1000) for s in (1, -1)]
    ag = [(J["KH58USHK"], a, v / F.isa(a)[1], 0, 0.0) for a in ALTS for v in SPEEDS]
    with ProcessPoolExecutor(max(1, (os.cpu_count() or 4) - 2)) as ex:
        res = list(ex.map(rng, [j[1] for j in jobs] + ag))
    zone = {}
    for (k, _), r in zip(jobs, res): zone.setdefault(k, []).append(r)
    g = res[len(jobs):]; grid = [g[i * len(SPEEDS):(i + 1) * len(SPEEDS)] for i in range(len(ALTS))]
    for k, z in zone.items(): print(k, "km, head / tail at 5, 10, 1 km:", [round(r / 1000, 1) for r in z])
    print("Kh-58UShK km at 250 m/s:", [round(r[2] / 1000) for r in grid])

    W = {"R77M": active("R77M", J["R77M"], zone["R77M"]), "R74M2": infrared(J["R74M2"], zone["R74M2"]),
         "R37M": active("R37M", J["R37M"], zone["R37M"]), "KH58USHK": antirad(J["KH58USHK"], grid), "FAB500": bomb()}
    pics = {"R77M": ("CAT_AIR_TO_AIR", "r77.png"), "R74M2": ("CAT_AIR_TO_AIR", "r73.png"), "R37M": ("CAT_AIR_TO_AIR", "r33.png"),
            "KH58USHK": ("CAT_MISSILES", "kh58U.png"), "FAB500": ("CAT_BOMBS", "fab500.png")}
    out = ["-- GENERATED by tools/weapons/gen_lua.py - edit the generator, not this file.",
           "-- The Su-57's own weapons, with their own models (tools/weapons/build_missiles.py). Loaded by entry.lua when features.lua has custom_missiles = true.",
           "SU57_W = {}"]
    for k, w in W.items():
        out.append(f"\nSU57_W.{k} = {lua(w, 0)}\ndeclare_weapon(SU57_W.{k})")
        out.append(f"declare_loadout({lua(loadout(k, *pics[k][:1], w, pics[k][1]), 0)})")
        if k == "KH58USHK":
            bay = loadout(k, *pics[k][:1], w, pics[k][1]); bay.update(CLSID="{SU57_KH58USHK_BAY}", Elements=[dict(ShapeName="su57_kh58ushk_f")])
            out.append(f"declare_loadout({lua(bay, 0)})")
    with open(os.path.join(paths.WEAPONS, "SU57_Weapons.lua"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out) + "\n")
    print("wrote SU57/Weapons/SU57_Weapons.lua")


if __name__ == "__main__":
    main()
