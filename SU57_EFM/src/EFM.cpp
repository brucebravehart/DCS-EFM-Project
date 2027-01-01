// DCS External Flight Model entry points for the Su-57.
// All physics runs in the std aero frame (x fwd, y right, z down); this file converts to/from DCS.
#include <cstdio>
#include <cstdlib>
#include <string>
#include "Aero.h"
#include "Engine.h"
#include "FCS.h"
#include "Fuel.h"
#include "Params.h"
#include "Inputs.h"
#ifndef SU57_OFFLINE
#include "Native.h"
#endif
#include "../ed_api/FM/wHumanCustomPhysicsAPI.h"

#ifdef _WIN32
#define EFM_API extern "C" __declspec(dllexport)
#else
#define EFM_API extern "C" __attribute__((visibility("default")))
#endif

using namespace su57;

namespace {
inline Vec3 dcs2std(const Vec3& v) { return {v.x, v.z, -v.y}; }
inline Vec3 std2dcs(const Vec3& v) { return {v.x, -v.z, v.y}; }

struct Plane {
    Aero aero; Engine eng[2]; FCS fcs; Fuel fuel;
    // environment / state (std frame unless noted)
    double rho = RHO0, a_snd = 340, p_amb = 101325, T_amb = 288, alt = 0, agl = 1000;
    Vec3 wind_dcs, vel_body_dcs, wind_body_dcs;
    double p = 0, q = 0, r = 0, theta = 0, phi = 0, psi = 0, alpha = 0, beta = 0, V = 0, mach = 0, vvi = 0;
    double mass = data::m_nominal; Vec3 cg_dcs, inertia{45000, 260000, 290000};
    double nz = 1, ny = 0;
    // pilot inputs
    double stick_p = 0, stick_r = 0, pedal = 0, trim_p = 0, trim_r = 0, trim_y = 0, thr[2] = {0, 0};
    // stick = axis + keyboard: DCS keeps sending joystick axis values, so the keyboard must not be a
    // separate mode that an axis message switches off again (arrow keys did nothing with a stick plugged in).
    int disc_p = 0, disc_r = 0, disc_y = 0;
    double axis_p = 0, axis_r = 0, axis_y = 0, kbd_p = 0, kbd_r = 0, kbd_y = 0;
    // single-hand / split axes: both brakes, differential brake, half rudders, throttle slew rate
    double axis_bk = 0, axis_bd = 0, axis_yl = 0, axis_yr = 0, axis_thr = 0;
    // engine fire (EN-5), refuelling probe (FM-9b), two hydraulic systems (FM-8), OBOGS back-up bottle (AV-16)
    bool fire[2] = {false, false}, bottle[2] = {true, true}, gear_emerg = false, fail_hyd2 = false, dumping = false;
    double fire_t[2] = {0, 0}, burn[2] = {1, 1}, ext_t[2] = {0, 0}, probe = 0, ramp = 0, hyd1 = 0, hyd2 = 0, oxy_s = 600;
    double brake = 0, brakeL = 0, brakeR = 0;
    // systems
    bool gear_handle = true, flap_switch = false, airbrake_sw = false, canopy_open = false, wow = false;
    bool apu_on = false, autostart = false, immortal = false, unlimited_fuel = false, easy = false;
    double gear = 1, canopy = 0, bay_main = 0, bay_rear = 0, bay_side = 0, irst_park = 0, gun_door = 0, apu_rpm = 0, shake = 0;
    double integrity[111]; double wingL = 1, wingR = 1, tail = 1;
    FcsOutput fo; AeroOutput ao;
    double susp_comp[3] = {0, 0, 0};   // last strut compressions from ed_fm_suspension_feedback
    // Control-surface integrity (roadmap FM-5): flaperons 37/38, fins 39/40, stabilators 51/52.
    double kFL = 1, kFR = 1, kSL = 1, kSR = 1, kVL = 1, kVR = 1;
    // Mission-editor failures (roadmap FM-6, ed_fm_on_planned_failure). Cleared at every spawn and on repair.
    bool fail_eng[2] = {false, false}, fail_gen[2] = {false, false}, fail_hyd = false, fail_fcs = false;
    bool fail_gear = false, fail_pitot = false;
    double ias = 0, ias_frozen = 0;
    // Autopilot (roadmap FM-7): 0 off, 1 attitude hold, 2 altitude hold, 3 return to level.
    int ap_mode = 0; double ap_h = 0, ap_theta = 0, ap_phi = 0, ap_req_seen = 0;
    bool at_on = false; double at_req_seen = 0, at_i = 0, at_out = 0, at_v = 0, at_acc = 0, at_lever[2] = {0, 0};   // auto-throttle
    // Drag chute (roadmap FM-12): 0 stowed, 1 out, 2 jettisoned or torn off. chute_arg = how far it is open.
    int chute = 0; double chute_arg = 0;
    double fan[2] = {0, 0};                        // engine rotation for the 3D model, turns
    double hyd_avail = 1;   // hydraulic rate available from the pumps (1 normal, 0.35 windmilling only)
    Vec3 F_dcs, M_dcs;
    Plane() { for (double& v : integrity) v = 1; }
} P;

// Cockpit <-> FM parameters
Param p_fcs_mode("FCS_MODE"), p_apu_sw("APU_SWITCH"), p_start_L("ENG_START_L"), p_start_R("ENG_START_R"),
      p_bay_main_cmd("WPN_BAY_MAIN_CMD"), p_bay_side_cmd("WPN_BAY_SIDE_CMD"), p_bay_rear_cmd("WPN_BAY_REAR_CMD"),
      p_gun("WPN_GUN_DOOR"), p_irst("SENS_IRST"), p_al51("ENG_AL51"), p_store_cd("WPN_STORES_CD"),
      // Inverted sense (roadmap EN-3 / FM-3): 0 = normal, so an unset parameter (offline harness, first frame
      // before the cockpit Lua runs, hot / air starts) never cuts fuel or TVC. Systems/engine_apu.lua sets
      // ENG_FUEL_CUT_x = 1 when that engine's fuel pump or master is OFF; Systems/fcs_panel.lua sets
      // FCS_TVC_OFF = 1 when the TVC switch is OFF.
      p_cut_L("ENG_FUEL_CUT_L"), p_cut_R("ENG_FUEL_CUT_R"), p_tvc_off("FCS_TVC_OFF");
// FM -> cockpit: pilot inputs and trims for the controls indicator / MFI (roadmap FM-4), and the autostart
// state so the cockpit switches follow it (roadmap EN-8): 0 idle, 1 autostart running, 2 autostop (held 1 s).
// Autopilot request (Systems/autopilot.lua): AP_REQ_N counts key presses, AP_REQ_MODE is the mode asked for.
// Drag chute: CHUTE_CMD 1 = release, 2 = jettison.
Param p_nav_ok("AP_NAV_OK"), p_nav_trk("AP_NAV_TRK"), p_nav_alt("AP_NAV_ALT"), p_nav_vs("AP_NAV_VS"),   // Systems/nav.lua
      p_at_n("AT_REQ_N"), p_at_req("AT_REQ"), p_at_spd("AT_SPD"), x_at("FM_AT");                                  // auto-throttle
Param p_ap_n("AP_REQ_N"), p_ap_mode("AP_REQ_MODE"), p_chute("CHUTE_CMD");
Param x_ap("FM_AP_MODE"), x_chute("FM_CHUTE"), x_chute_arg("FM_CHUTE_ARG"),
      x_fail_engL("FM_FAIL_ENG_L"), x_fail_engR("FM_FAIL_ENG_R"), x_fail_genL("FM_FAIL_GEN_L"),
      x_fail_genR("FM_FAIL_GEN_R"), x_fail_hyd("FM_FAIL_HYD"), x_fail_fcs("FM_FAIL_FCS"),
      x_fail_gear("FM_FAIL_GEAR"), x_fail_pitot("FM_FAIL_PITOT"),
      x_agl("FM_AGL");   // height above terrain / objects (ed_fm_set_surface): radar altimeter (AV-5)
Param x_pedal("FM_PEDAL"), x_trimP("FM_TRIM_P"), x_trimR("FM_TRIM_R"), x_trimY("FM_TRIM_Y"), x_auto("FM_AUTO_SEQ");
Param x_fuel_ext("FM_FUEL_EXT"), p_tank_L("WPN_ST2_TYPE"), p_tank_R("WPN_ST11_TYPE"), x_ramp("FM_RAMP");   // 11 = drop tank on the pylon
// World state from ed_fm_set_current_state, for the sensors that need world directions (Native.cpp)
Vec3 w_pos, w_vel; double w_q[4] = {0, 0, 0, 1};
double autostop_t = 0;

// Jettisoned drop tanks take their fuel along. DCS does not tell the flight model, the cockpit does.
void dropTanks() {
    for (auto& e : P.fuel.drops()) {
        Fuel::Drop& d = e.second;
        bool there = (d.pos.z < 0 ? p_tank_L : p_tank_R).get() > 10.5;
        if (there) d.seen = true;
        else if (d.seen && d.kg > 0) P.fuel.setExternal(e.first, 0, d.pos);
    }
}
#ifndef SU57_OFFLINE
void updateNative() {
    native::Own o;
    o.pos = {w_pos.x, w_pos.y, w_pos.z}; o.vel = {w_vel.x, w_vel.y, w_vel.z};
    double x = w_q[0], y = w_q[1], z = w_q[2], w = w_q[3];
    o.body = {{1 - 2 * (y * y + z * z), 2 * (x * y + w * z), 2 * (x * z - w * y)},
              {2 * (x * y - w * z), 1 - 2 * (x * x + z * z), 2 * (y * z + w * x)},
              {2 * (x * z + w * y), 2 * (y * z - w * x), 1 - 2 * (x * x + y * y)}};
    native::update(o);
}
#endif

// Diagnostic trace (test reports 1b-3 / 2-7, 2026-12-11: hands-off air start rolls away in DCS, not in fmsim).
// The first 20 s after each spawn go to Saved Games\DCS\Logs\su57_fm_trace.csv: what DCS hands the FM (mass, CG,
// inertia, velocity, wind, rates, angles), the cockpit parameters it reads, and what the FCS and aero produce.
struct Trace {
    FILE* f = nullptr; double t = 0; int n = 0; const char* start = "none"; bool begun = false;
    void begin(const char* kind) {
        start = kind; t = 0; n = 0; begun = true;
#ifndef SU57_OFFLINE
        if (f) { fclose(f); f = nullptr; }
        const char* home = std::getenv("USERPROFILE");
        if (!home) return;
        std::string path = std::string(home) + "\\Saved Games\\DCS\\Logs\\su57_fm_trace.csv";
        f = std::fopen(path.c_str(), "w");
        if (f) std::fprintf(f, "# start=%s\nt,dt,mass,cgx,cgy,cgz,Ix,Iy,Iz,vx,vy,vz,wvx,wvy,wvz,V,alpha,beta,p,q,r,"
                               "psi,theta,phi,stick_p,stick_r,pedal,trim_r,mode,tvc_off,cutL,cutR,wow,hyd,gear,"
                               "thrL,thrR,dh,da,dr,tvc_p,tvc_d,Mx,My,Mz,Fx,Fy,Fz,nz,ny\n", kind);
#endif
    }
    void row(double dt, double mode, bool hyd) {
        if (!begun) begin("no start call");   // DCS called none of the start functions
        if (!f) return;
        t += dt;
        if (t > 20) { std::fclose(f); f = nullptr; return; }
        if (n++ % 3) return;                                   // ~55 Hz at DCS's 6 ms step
        const Plane& s = P; const FcsOutput& o = s.fo;
        std::fprintf(f, "%.3f,%.4f,%.0f,%.3f,%.3f,%.3f,%.0f,%.0f,%.0f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.3f,%.3f,"
                        "%.4f,%.4f,%.4f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.0f,%.0f,%.0f,%.0f,%d,%d,%.2f,%.0f,%.0f,"
                        "%.4f,%.4f,%.4f,%.4f,%.4f,%.0f,%.0f,%.0f,%.0f,%.0f,%.0f,%.3f,%.3f\n",
                     t, dt, s.mass, s.cg_dcs.x, s.cg_dcs.y, s.cg_dcs.z, s.inertia.x, s.inertia.y, s.inertia.z,
                     s.vel_body_dcs.x, s.vel_body_dcs.y, s.vel_body_dcs.z, s.wind_body_dcs.x, s.wind_body_dcs.y,
                     s.wind_body_dcs.z, s.V, deg(s.alpha), deg(s.beta), deg(s.p), deg(s.q), deg(s.r), deg(s.psi),
                     deg(s.theta), deg(s.phi), s.stick_p, s.stick_r, s.pedal, s.trim_r, mode, p_tvc_off.get(),
                     p_cut_L.get(), p_cut_R.get(), s.wow ? 1 : 0, hyd ? 1 : 0, s.gear, s.eng[0].thrust(),
                     s.eng[1].thrust(), deg(o.dh), deg(o.da), deg(o.dr), deg(o.tvc_pL), deg(0.5 * (o.tvc_pL - o.tvc_pR)),
                     s.M_dcs.x, s.M_dcs.y, s.M_dcs.z, s.F_dcs.x, s.F_dcs.y, s.F_dcs.z, s.nz, s.ny);
    }
} trace;
// Fire handles (1 = pulled: fuel shut off, bottle discharged), emergency gear, probe switch, fuel dump valve
Param p_fire_L("FIRE_HANDLE_L"), p_fire_R("FIRE_HANDLE_R"), p_gear_emerg("GEAR_EMERG_CMD"), p_probe("PROBE_CMD"),
      p_dump("FUEL_DUMP_CMD");
Param x_fireL("FM_FIRE_L"), x_fireR("FM_FIRE_R"), x_botL("FM_BOTTLE_L"), x_botR("FM_BOTTLE_R"), x_hyd1("FM_HYD1"),
      x_hyd2("FM_HYD2"), x_probe("FM_PROBE"), x_dump("FM_DUMPING"), x_oxy("FM_OXY_S"), x_emerg("FM_GEAR_EMERG"),
      x_fail_hyd2("FM_FAIL_HYD2");
Param x_ias("FM_IAS"), x_tas("FM_TAS"), x_mach("FM_MACH"), x_aoa("FM_AOA"), x_nz("FM_NZ"), x_alt("FM_ALT"),
      x_vvi("FM_VVI"), x_rpmL("FM_RPM_L"), x_rpmR("FM_RPM_R"), x_egtL("FM_EGT_L"), x_egtR("FM_EGT_R"),
      x_ffL("FM_FF_L"), x_ffR("FM_FF_R"), x_abL("FM_AB_L"), x_abR("FM_AB_R"), x_fuel("FM_FUEL"),
      x_gear("FM_GEAR"), x_flap("FM_FLAP"), x_stall("FM_STALL_WARN"), x_buffet("FM_BUFFET"),
      x_lim("FM_LIMITER"), x_alim("FM_ALPHA_LIM"), x_mode("FM_FCS_MODE"), x_hyd("FM_HYD"), x_apu("FM_APU_RPM"),
      x_engL("FM_ENG_STATE_L"), x_engR("FM_ENG_STATE_R"), x_wow("FM_WOW"), x_bayM("FM_BAY_MAIN"),
      x_bayS("FM_BAY_SIDE"), x_bayR("FM_BAY_REAR"), x_thr("FM_THROTTLE"), x_beta("FM_BETA"), x_sp("FM_STICK_PITCH"), x_sr("FM_STICK_ROLL"),
      x_hdg("FM_HEADING"), x_pitch("FM_PITCH"), x_roll("FM_ROLL");
// HUD flight-path marker and dial needles, written here so that they move every frame; the needles stop at the scale ends
Param x_fpmX("HUD_FPM_X"), x_fpmY("HUD_FPM_Y"), x_fpmG("HUD_FPM_GHOST"), x_nRpmL("NDL_RPM_L"), x_nRpmR("NDL_RPM_R"),
      x_nEgtL("NDL_EGT_L"), x_nEgtR("NDL_EGT_R"), x_nIas("NDL_IAS"), x_nKt("NDL_IAS_KT");
Param x_tank[data::n_tanks] = {Param("FM_FUEL_FWD"), Param("FM_FUEL_CENTER"), Param("FM_FUEL_AFT"),
                               Param("FM_FUEL_WING_L"), Param("FM_FUEL_WING_R")};

// Nose-wheel steering authority: 45 deg for taxiing up to 10 m/s, blending to 8 deg (takeoff / landing roll)
// at 25 m/s, instead of a jump at one speed. Signed: + = wheel front to the right (pedal convention).
double steerAngle(const Plane& s) {
    double lim = rad(45) + (rad(8) - rad(45)) * clamp((s.V - 10) / 15, 0, 1);
    return s.pedal * lim;
}

double casFromMach(double M, double p) {
    double qc = p * (std::pow(1 + 0.2 * M * M, 3.5) - 1);
    return 340.29 * std::sqrt(5 * (std::pow(qc / 101325 + 1, 2.0 / 7.0) - 1));
}

// Keyboard deflection: ramps while a key is held, re-centres when released.
void keyboard(double& k, int dir, double dt) {
    if (dir) k = clamp(k + dir * 1.5 * dt, -1, 1); else k = rateLimit(k, 0, 3.0, dt);
}

void exportParams() {
    P.ias = casFromMach(P.mach, P.p_amb) * 3.6;
    x_ias.set(P.fail_pitot ? P.ias_frozen : P.ias); x_tas.set(P.V * 3.6); x_mach.set(P.mach);
    x_aoa.set(deg(P.alpha)); x_beta.set(deg(P.beta)); x_nz.set(P.nz); x_alt.set(P.alt); x_vvi.set(P.vvi);
    x_rpmL.set(P.eng[0].n2() * 100); x_rpmR.set(P.eng[1].n2() * 100);
    x_egtL.set(P.eng[0].egt()); x_egtR.set(P.eng[1].egt());
    x_ffL.set(P.eng[0].fuelFlow() * 3600); x_ffR.set(P.eng[1].fuelFlow() * 3600);
    x_abL.set(P.eng[0].ab()); x_abR.set(P.eng[1].ab()); x_thr.set(0.5 * (P.thr[0] + P.thr[1]));
    x_fuel.set(P.fuel.total()); x_fuel_ext.set(P.fuel.external());
    for (int i = 0; i < data::n_tanks; ++i) x_tank[i].set(P.fuel.tank(i));
    x_gear.set(P.gear); x_flap.set(P.fo.flap); x_buffet.set(P.ao.buffet);
    x_stall.set(!P.wow && (P.alpha > P.fo.alpha_limit - rad(2) || P.ao.x_sep < 0.85) ? 1 : 0);
    x_lim.set(P.fo.limiter_active ? 1 : 0); x_alim.set(deg(P.fo.alpha_limit));
    x_hyd.set(P.hyd_avail);   // 1 pumps at idle or above, 0.35 windmilling only, 0 none
    x_apu.set(P.apu_rpm); x_engL.set(P.eng[0].state()); x_engR.set(P.eng[1].state());
    x_sp.set(P.stick_p); x_sr.set(P.stick_r);
    x_hdg.set(deg(P.psi)); x_pitch.set(deg(P.theta)); x_roll.set(deg(P.phi));
    // below the waterline by AoA, sideways by sideslip, in HUD units (1 = 130 mrad); held inside the combiner = ghost
    double fx = P.beta / 0.130, fy = -P.alpha / 0.130, cx = clamp(fx, -0.75, 0.75), cy = clamp(fy, -0.8, 0.6);
    x_fpmX.set(cx); x_fpmY.set(cy); x_fpmG.set(cx != fx || cy != fy ? 1 : 0);
    double ias = P.fail_pitot ? P.ias_frozen : P.ias;
    x_nRpmL.set(clamp(P.eng[0].n2() * 100, 0, 110)); x_nRpmR.set(clamp(P.eng[1].n2() * 100, 0, 110));
    x_nEgtL.set(clamp(P.eng[0].egt(), 0, 1200)); x_nEgtR.set(clamp(P.eng[1].egt(), 0, 1200));
    x_nIas.set(clamp(ias, 0, 1600)); x_nKt.set(clamp(ias * 0.539957, 0, 900));
    x_wow.set(P.wow ? 1 : 0); x_bayM.set(P.bay_main); x_bayS.set(P.bay_side); x_bayR.set(P.bay_rear);
    x_pedal.set(P.pedal); x_trimP.set(P.trim_p); x_trimR.set(P.trim_r); x_trimY.set(P.trim_y);
    x_auto.set(P.autostart ? 1 : (autostop_t > 0 ? 2 : 0));
    x_agl.set(P.agl); x_ap.set(P.ap_mode); x_at.set(P.at_on ? 1 : 0); x_chute.set(P.chute); x_chute_arg.set(P.chute_arg);
    x_fail_engL.set(P.fail_eng[0]); x_fail_engR.set(P.fail_eng[1]); x_fail_genL.set(P.fail_gen[0]);
    x_fail_genR.set(P.fail_gen[1]); x_fail_hyd.set(P.fail_hyd); x_fail_fcs.set(P.fail_fcs);
    x_fail_gear.set(P.fail_gear); x_fail_pitot.set(P.fail_pitot); x_fail_hyd2.set(P.fail_hyd2);
    x_fireL.set(P.fire[0]); x_fireR.set(P.fire[1]); x_botL.set(P.bottle[0]); x_botR.set(P.bottle[1]);
    x_hyd1.set(P.hyd1); x_hyd2.set(P.hyd2); x_probe.set(P.probe); x_ramp.set(P.ramp); x_dump.set(P.dumping); x_oxy.set(P.oxy_s);
    x_emerg.set(P.gear_emerg);
}

// Engine fire (roadmap EN-5): started by damage to the engine cell or by a mission-editor failure. Pulling the fire
// handle shuts the fuel off and discharges that engine's bottle; the fire is out 2 s later if fuel and bottle were
// both used. A fire left alone destroys the engine in about 40 s. Times are estimates.
void engineFire(Plane& s, int i, bool handle, double dt) {
    if (!s.fire[i]) return;
    if (handle && s.bottle[i]) { s.bottle[i] = false; s.ext_t[i] = 2.0; }
    if (s.ext_t[i] > 0) { s.ext_t[i] -= dt; if (s.ext_t[i] <= 0 && handle) { s.fire[i] = false; s.ext_t[i] = 0; return; } }
    s.fire_t[i] += dt;
    if (!s.immortal) s.burn[i] = clamp(1 - s.fire_t[i] / 40.0, 0, 1);
}

double wrapPi(double a) { while (a > PI) a -= 2 * PI; while (a < -PI) a += 2 * PI; return a; }

// Autopilot (roadmap FM-7). Engages on a request from the cockpit (AP_REQ_N changes), drops out on stick input,
// weight on wheels, DIRECT mode or an FCS failure. Attitude and altitude hold need less than 60 deg bank and
// 45 deg pitch; "level" works from any attitude: it rolls wings level, levels the flight path and then holds
// that altitude. Output: a load-factor and a roll-rate command for the FCS, which keeps all its limits.
void autopilot(Plane& s, int fcs_mode, FcsInput& fi) {
    double n = p_ap_n.get();
    bool attitude_ok = std::fabs(s.phi) < rad(60) && std::fabs(s.theta) < rad(45);
    if (n != s.ap_req_seen) {
        s.ap_req_seen = n;
        int m = (int)(p_ap_mode.get() + 0.5);
        if (m == 0 || s.wow || fcs_mode == 2) s.ap_mode = 0;
        else if (m >= 4 && (int)(p_nav_ok.get() + 0.5) != m - 3) {}               // no route / no ILS: no change
        else if (m == 3 || attitude_ok) {
            s.ap_mode = m; s.ap_h = s.alt; s.ap_theta = s.theta;
            s.ap_phi = std::fabs(s.phi) < rad(7) || m >= 3 ? 0 : s.phi;
        }
    }
    if (s.ap_mode == 0) return;
    bool stick = std::fabs(s.stick_p) > data::ap_stick_out || std::fabs(s.stick_r) > data::ap_stick_out;
    if (stick || s.wow || fcs_mode == 2 || (s.ap_mode != 3 && std::fabs(s.phi) > rad(75))) { s.ap_mode = 0; return; }
    // Route (4) and ILS approach (5): Systems/nav.lua gives the course over the ground and an altitude or a vertical
    // speed. When it has nothing left to follow, altitude hold with the wings level takes over.
    bool guided = s.ap_mode >= 4;
    if (guided && (int)(p_nav_ok.get() + 0.5) != s.ap_mode - 3) { s.ap_mode = 2; s.ap_h = s.alt; s.ap_phi = 0; guided = false; }
    if (s.ap_mode == 5 && s.agl < data::ap_decision_h) { s.ap_mode = 0; return; }
    if (guided) {
        double gs = std::hypot(w_vel.x, w_vel.z), track = std::atan2(w_vel.z, w_vel.x);
        double turn = data::ap_trk_gain * wrapPi(rad(p_nav_trk.get()) - track);
        double lim = rad(s.ap_mode == 4 ? data::ap_bank_route : data::ap_bank_appr);
        s.ap_phi = clamp(std::atan(gs * turn / G0), -lim, lim);
    }
    double V = std::max(s.V, 50.0), cphi = std::cos(s.phi), cth = std::cos(s.theta);
    double gamma = std::asin(clamp(s.vvi / V, -1, 1));
    double ephi = wrapPi(s.ap_phi - s.phi);
    fi.ap_p = clamp(1.2 * ephi, -rad(20), rad(20));
    double nz_base = cth * (cphi > 0.1 ? clamp(1.0 / cphi, 1.0, 2.0) : 1.0);
    double gamma_cmd;
    if (s.ap_mode == 1) {
        double q_des = clamp(0.8 * (s.ap_theta - s.theta), -rad(5), rad(5));
        fi.ap_nz = nz_base + V * q_des / G0;
    } else {
        double vs = s.ap_mode == 2 ? clamp(data::ap_alt_gain * (s.ap_h - s.alt), -data::ap_vs_max, data::ap_vs_max) : 0;
        if (s.ap_mode == 4) {
            double want = p_nav_alt.get();                               // 0: the waypoint has no usable altitude
            vs = clamp(data::ap_alt_gain * ((want > 0 ? want : s.ap_h) - s.alt), -data::ap_vs_route, data::ap_vs_route);
            if (s.agl < data::ap_min_agl) vs = std::max(vs, 10.0);
        } else if (s.ap_mode == 5) vs = clamp(p_nav_vs.get(), -10.0, 0.0);
        gamma_cmd = std::asin(clamp(vs / V, -0.5, 0.5));
        fi.ap_nz = nz_base + V / G0 * 1.0 * (gamma_cmd - gamma);
        if (s.ap_mode == 3) {
            if (std::fabs(s.phi) > rad(60)) fi.ap_nz = 0.8 * std::max(cphi, 0.0);      // roll upright first
            else if (std::fabs(s.phi) < rad(5) && std::fabs(s.vvi) < 2) { s.ap_mode = 2; s.ap_h = s.alt; }
        }
    }
    fi.ap = true;
}

// Auto-throttle (roadmap FM-15): holds the indicated speed AT_SPD (km/h) with dry thrust. The levers stay where they
// are; moving one, landing, or losing an engine or the air data ends it and the levers count again.
void autoThrottle(Plane& s, double dt) {
    double v = s.ias / 3.6;
    s.at_acc += ((v - s.at_v) / dt - s.at_acc) * std::min(1.0, dt / 0.5); s.at_v = v;
    double n = p_at_n.get();
    bool can = !s.wow && s.eng[0].running() && s.eng[1].running() && !s.fail_pitot;
    if (n != s.at_req_seen) {
        s.at_req_seen = n; bool want = p_at_req.get() > 0.5 && can;
        if (want && !s.at_on) { s.at_acc = 0; s.at_i = std::min(0.5 * (s.thr[0] + s.thr[1]), data::at_max); s.at_lever[0] = s.thr[0]; s.at_lever[1] = s.thr[1]; }
        s.at_on = want;
    }
    for (int i = 0; i < 2; ++i) if (std::fabs(s.thr[i] - s.at_lever[i]) > data::at_lever_out) s.at_on = false;
    if (!can) s.at_on = false;
    if (!s.at_on) return;
    double e = clamp(p_at_spd.get() / 3.6 - v, -20, 20), raw = s.at_i + data::at_kp * e - data::at_kd * s.at_acc;
    s.at_out = clamp(raw, 0.0, data::at_max);
    if ((raw < data::at_max || e < 0) && (raw > 0 || e > 0)) s.at_i = clamp(s.at_i + data::at_ki * e * dt, 0.0, data::at_max);
}
} // namespace

// ------------------------------------------------------------------ simulation
EFM_API void ed_fm_simulate(double dt) {
    Plane& s = P;
    keyboard(s.kbd_p, s.disc_p, dt); keyboard(s.kbd_r, s.disc_r, dt); keyboard(s.kbd_y, s.disc_y, dt);
    s.stick_p = clamp(s.axis_p + s.kbd_p, -1, 1);
    s.stick_r = clamp(s.axis_r + s.kbd_r, -1, 1);
    s.pedal   = clamp(s.axis_y + s.axis_yr - s.axis_yl + s.kbd_y, -1, 1);
    if (std::fabs(s.axis_thr) > 0.05) for (double& t : s.thr) t = clamp(t + s.axis_thr * 0.5 * dt, 0, 1);

    // Air data
    Vec3 air = dcs2std(s.vel_body_dcs - s.wind_body_dcs);
    s.V = air.norm();
    s.alpha = s.V > 1 ? std::atan2(air.z, air.x) : 0;
    s.beta = s.V > 1 ? std::asin(clamp(air.y / s.V, -1, 1)) : 0;
    s.mach = s.V / s.a_snd;
    double qbar = 0.5 * s.rho * s.V * s.V;

    // APU + engine start sequencing
    int mode = (int)p_fcs_mode.get();
    // APU follows its switch; autostart runs it on its own and lets it run down when both engines are lit.
    s.apu_on = p_apu_sw.get() > 0.5 || s.autostart;
    autostop_t = std::max(0.0, autostop_t - dt);
    if (s.autostart) {
        if (s.apu_rpm > 0.95 && s.eng[0].state() == Engine::OFF) s.eng[0].startCmd();
        if (s.eng[0].running() && s.eng[1].state() == Engine::OFF) s.eng[1].startCmd();
        if (s.eng[0].running() && s.eng[1].running()) { s.autostart = false; s.apu_on = p_apu_sw.get() > 0.5; }
    }
    if (p_start_L.get() > 0.5) s.eng[0].startCmd();
    if (p_start_R.get() > 0.5) s.eng[1].startCmd();
    s.apu_rpm = rateLimit(s.apu_rpm, s.apu_on ? 1.0 : 0.0, s.apu_on ? 0.08 : 0.15, dt);
    bool fuel_ok = s.fuel.total() > 1.0 || s.unlimited_fuel;
    autoThrottle(s, dt);
    double cut[2] = {p_cut_L.get(), p_cut_R.get()};
    for (int i = 0; i < 2; ++i) {
        bool air_src = s.apu_rpm > 0.9 || s.eng[1 - i].n2() > 0.6;
        // During autostart the cockpit switches are still being set (FM_AUTO_SEQ): ignore the cut until done.
        bool handle = (i ? p_fire_R : p_fire_L).get() > 0.5;
        bool cut_i = (cut[i] > 0.5 && !s.autostart) || handle;
        engineFire(s, i, handle, dt);
        s.eng[i].setAL51(p_al51.get() > 0.5);
        s.eng[i].update(dt, s.at_on ? s.at_out : s.thr[i], s.mach, s.alt, s.T_amb,
                        fuel_ok && !cut_i && !s.fail_eng[i] && s.burn[i] > 0.05, air_src);
    }
    // Hydraulic pressure: engine-driven pumps at idle or above (or the APU on the ground) give full rate; a
    // windmilling core (both engines out, N2 > 12 %) still turns the pumps for about a third of the rate.
    // Two systems (roadmap FM-8): 1 on the left engine's pump, 2 on the right's. Each actuator is fed by both, so
    // one system alone still flies the jet at 60 % of the rate. System 1 also moves the landing gear.
    auto pump = [&](int i) { double n = s.eng[i].n2();
        return (n > 0.45 || s.apu_rpm > 0.9) ? 1.0 : (n > 0.12 ? 0.35 : 0.0); };
    s.hyd1 = s.fail_hyd ? 0 : pump(0); s.hyd2 = s.fail_hyd2 ? 0 : pump(1);
    double hhi = std::max(s.hyd1, s.hyd2), hlo = std::min(s.hyd1, s.hyd2);
    s.hyd_avail = hhi >= 1 ? 0.6 + 0.4 * hlo : hhi;
    bool hyd = s.hyd_avail > 0;

    // Mechanisms
    // Emergency extension (air bottle, one shot): lowers the gear without hydraulics and past a jam; it cannot be
    // retracted afterwards until the jet is repaired.
    if (p_gear_emerg.get() > 0.5) s.gear_emerg = true;
    if (s.gear_emerg) s.gear = rateLimit(s.gear, 1.0, 1.0 / 10.0, dt);
    else if (!s.fail_gear) s.gear = rateLimit(s.gear, s.gear_handle ? 1.0 : 0.0, 1.0 / 7.0, dt * (s.hyd1 > 0 ? 1 : 0.15));
    s.probe = rateLimit(s.probe, p_probe.get() > 0.5 ? 1.0 : 0.0, 1.0 / 4.0, dt * (hyd ? 1 : 0.3));
    // Intake ramps (arg 341): up below Mach 1.2, fully down at Mach 2. Without hydraulics they stay where they are, and
    // an intake that does not fit the speed costs up to a quarter of the thrust.
    double ramp_cmd = smoothstep(1.2, 2.0, s.mach);
    if (hyd) s.ramp = rateLimit(s.ramp, ramp_cmd, 1.0 / 3.0, dt);
    for (Engine& g : s.eng) g.setInlet(1 - 0.25 * std::max(0.0, std::fabs(ramp_cmd - s.ramp) - 0.1));
    // Breathing oxygen: the generator runs on engine (or APU) bleed air; without it a 10-minute bottle takes over.
    bool obogs = s.eng[0].n2() > 0.5 || s.eng[1].n2() > 0.5 || s.apu_rpm > 0.9;
    if (!obogs && !s.wow) s.oxy_s = std::max(0.0, s.oxy_s - dt);
    // Drag chute: released by CHUTE_CMD 1, gone after jettison (2) or when torn off above chute_v_tear.
    int ccmd = (int)(p_chute.get() + 0.5);
    if (s.chute == 0 && ccmd == 1) s.chute = 1;
    if (s.chute == 1 && (ccmd == 2 || s.V > data::chute_v_tear)) s.chute = 2;
    s.chute_arg = s.chute == 1 ? rateLimit(s.chute_arg, 1.0, 1.0 / data::chute_open_s, dt) : 0.0;
    // Visible fan and turbine (args 324 / 325, one turn = 0..1). About 4 turns/s at full speed: at the real 180 the picture
    // rate would show a random blade position every frame.
    for (int i = 0; i < 2; ++i) s.fan[i] = std::fmod(s.fan[i] + 4.2 * std::max(0.0, s.eng[i].n2()) * dt, 1.0);
    s.canopy = rateLimit(s.canopy, s.canopy_open ? 1.0 : 0.0, 1.0 / 5.0, dt);
    s.bay_main = rateLimit(s.bay_main, p_bay_main_cmd.get() > 0.5 ? 1.0 : 0.0, 1.0 / 0.9, dt);
    s.bay_rear = rateLimit(s.bay_rear, p_bay_rear_cmd.get() > 0.5 ? 1.0 : 0.0, 1.0 / 0.9, dt);
    // The search-and-track ball turns its back to the front while it is off (SENS_IRST 1); the gun port opens with the gun.
    s.irst_park = rateLimit(s.irst_park, std::fabs(p_irst.get() - 1) < 0.5 ? 1.0 : 0.0, 1.0 / 1.5, dt);
    s.gun_door = rateLimit(s.gun_door, p_gun.get() > 0.5 ? 1.0 : 0.0, 1.0 / 0.25, dt);
    s.bay_side = rateLimit(s.bay_side, p_bay_side_cmd.get() > 0.5 ? 1.0 : 0.0, 1.0 / 0.6, dt);

    Vec3 cg = dcs2std(s.cg_dcs);
    AeroInput ai;
    ai.V = s.V; ai.rho = s.rho; ai.mach = s.mach; ai.alpha = s.alpha; ai.beta = s.beta;
    ai.p = s.p; ai.q = s.q; ai.r = s.r; ai.h_agl = s.agl; ai.cg = cg;
    ai.gear = s.gear; ai.bays = std::max(0.5 * (s.bay_main + s.bay_rear), 0.5 * s.bay_side); ai.store_cd = p_store_cd.get();
    ai.wingL = s.wingL; ai.wingR = s.wingR; ai.tail = s.tail;
    ai.flap = s.fo.flap; ai.levcon = s.fo.levcon; ai.dlev = 0.5 * (s.fo.levcon_L - s.fo.levcon_R); ai.airbrake = s.fo.airbrake;

    // Thrust (undeflected) for the free moment, then FCS.
    Vec3 nozL = dcs2std(data::nozzle_L), nozR = dcs2std(data::nozzle_R);
    Vec3 Mthr0 = cross(nozL - cg, Vec3(s.eng[0].thrust(), 0, 0)) + cross(nozR - cg, Vec3(s.eng[1].thrust(), 0, 0));
    AeroOutput a0 = s.aero.compute(ai, dt, false);

    FcsInput fi;
    fi.stick_pitch = s.stick_p; fi.stick_roll = s.stick_r; fi.pedals = s.pedal;
    fi.pitch_trim = s.trim_p; fi.roll_trim = s.trim_r; fi.yaw_trim = s.trim_y;
    fi.alpha = s.alpha; fi.beta = s.beta; fi.p = s.p; fi.q = s.q; fi.r = s.r; fi.nz = s.nz; fi.ny = s.ny;
    fi.V = s.V; fi.mach = s.mach; fi.qbar = qbar; fi.theta = s.theta; fi.phi = s.phi; fi.mass = s.mass; fi.alt = s.alt;
    fi.inertia = s.inertia; fi.cg = cg; fi.wow = s.wow; fi.gear_down = s.gear > 0.5; fi.flap_switch = s.flap_switch;
    fi.airbrake = s.airbrake_sw; fi.hydraulics = hyd; fi.mode = (FcsMode)clamp(mode, 0, 2);
    fi.tvc_enabled = p_tvc_off.get() < 0.5;
    fi.M_free = a0.M + Mthr0; fi.cp = s.aero.controlPower(ai);
    // Damaged surfaces (FM-5): the FCS knows the remaining authority, as a real NDI law with surface monitoring.
    double kS = 0.5 * (s.kSL + s.kSR), kF = 0.5 * (s.kFL + s.kFR), kV = 0.5 * (s.kVL + s.kVR);
    fi.roll_per_dh = fi.cp.L_dhd * 0.5 * (s.kSR - s.kSL);
    fi.roll_per_flap = fi.cp.L_da * 0.5 * (s.kFL - s.kFR);
    fi.cp.M_dh *= kS; fi.cp.L_dhd *= kS; fi.cp.L_da *= kF; fi.cp.N_da *= kF; fi.cp.N_dr *= kV; fi.cp.L_dr *= kV;
    fi.thrust_L = s.eng[0].thrust(); fi.thrust_R = s.eng[1].thrust();
    fi.hyd_rate = s.hyd_avail;
    if (s.fail_fcs) fi.mode = FcsMode::DIRECT;
    if (s.easy) fi.mode = FcsMode::NORMAL;
    autopilot(s, (int)fi.mode, fi);
    s.fo = s.fcs.update(fi, dt);

    // Effective deflections from the physical surfaces, each scaled by its integrity (FM-5): a shot-off stabilator
    // gives half the pitch power and a rolling moment from the other one.
    const FcsOutput& f = s.fo;
    ai.dh = 0.5 * (f.stab_L * s.kSL + f.stab_R * s.kSR); ai.dhd = 0.5 * (f.stab_R * s.kSR - f.stab_L * s.kSL);
    ai.da = 0.5 * (f.flaperon_L * s.kFL - f.flaperon_R * s.kFR); ai.dr = 0.5 * (f.fin_L * s.kVL + f.fin_R * s.kVR);
    ai.flap = s.fo.flap; ai.levcon = s.fo.levcon; ai.dlev = 0.5 * (s.fo.levcon_L - s.fo.levcon_R); ai.airbrake = s.fo.airbrake;
    s.ao = s.aero.compute(ai, dt, true);

    s.eng[0].tvc_pitch = s.fo.tvc_pL; s.eng[0].tvc_yaw = s.fo.tvc_yL;
    s.eng[1].tvc_pitch = s.fo.tvc_pR; s.eng[1].tvc_yaw = s.fo.tvc_yR;
    Vec3 F = s.ao.F, M = s.ao.M;
    Vec3 T0 = s.eng[0].thrustVector(), T1 = s.eng[1].thrustVector();
    F += T0 + T1;
    M += cross(nozL - cg, T0) + cross(nozR - cg, T1);
    if (s.chute == 1 && s.V > 1) {
        Vec3 Fc = air * (-qbar * data::chute_CdS * s.chute_arg / s.V);
        F += Fc; M += cross(dcs2std(data::chute_attach) - cg, Fc);
    }

    // Specific force -> load factors (used by FCS next frame). Gear forces are DCS-side, so this is air-only.
    s.nz = -F.z / (s.mass * G0);
    s.ny = F.y / (s.mass * G0);

    // Fuel
    // Fuel dump (roadmap EN-7): airborne only, 25 kg/s, stops by itself at 2500 kg.
    s.dumping = p_dump.get() > 0.5 && !s.wow && s.fuel.internal() > data::fuel_dump_floor;
    if (s.dumping) s.fuel.consume(std::min(data::fuel_dump_rate * dt, s.fuel.internal() - data::fuel_dump_floor));
    if (!s.unlimited_fuel) s.fuel.consume((s.eng[0].fuelFlow() + s.eng[1].fuelFlow() + 0.02 * s.apu_rpm) * dt);

    // Head shake: separation buffet, high-q, gear/bays in the stream.
    s.shake = 0.6 * s.ao.buffet + 0.15 * clamp(qbar / data::q_max, 0, 1) * (s.gear + std::max(s.bay_main, s.bay_rear))
            + (s.mach > 0.95 && s.mach < 1.05 ? 0.08 : 0);

    s.F_dcs = std2dcs(F);
    s.M_dcs = std2dcs(M);
    dropTanks();
    exportParams();
    trace.row(dt, (double)(int)fi.mode, hyd);
#ifndef SU57_OFFLINE
    updateNative();
#endif
}

EFM_API void ed_fm_add_local_force(double& x, double& y, double& z, double& px, double& py, double& pz) {
    x = P.F_dcs.x; y = P.F_dcs.y; z = P.F_dcs.z; px = P.cg_dcs.x; py = P.cg_dcs.y; pz = P.cg_dcs.z;
}
EFM_API void ed_fm_add_local_moment(double& x, double& y, double& z) { x = P.M_dcs.x; y = P.M_dcs.y; z = P.M_dcs.z; }
EFM_API void ed_fm_add_global_force(double& x, double& y, double& z, double& px, double& py, double& pz) { x = y = z = px = py = pz = 0; }
EFM_API void ed_fm_add_global_moment(double& x, double& y, double& z) { x = y = z = 0; }

// ------------------------------------------------------------------ state from DCS
EFM_API void ed_fm_set_atmosphere(double h, double t, double a, double ro, double p, double wx, double wy, double wz) {
    P.alt = h; P.T_amb = t; P.a_snd = a; P.rho = ro; P.p_amb = p; P.wind_dcs = {wx, wy, wz};
}
EFM_API void ed_fm_set_surface(double h, double h_obj, unsigned, double, double, double) {
    P.agl = P.alt - std::max(h, h_obj);
}
EFM_API void ed_fm_set_current_mass_state(double mass, double cx, double cy, double cz, double ix, double iy, double iz) {
    P.mass = mass; P.cg_dcs = {cx, cy, cz};
    P.inertia = {ix, iz, iy};                                   // DCS (roll, yaw, pitch) -> std (roll, pitch, yaw)
}
EFM_API void ed_fm_set_current_state(double, double, double, double vx, double vy, double vz, double px, double py, double pz,
                                     double, double, double, double, double, double, double qx, double qy, double qz, double qw) {
    P.vvi = vy;
    w_pos = {px, py, pz}; w_vel = {vx, vy, vz}; w_q[0] = qx; w_q[1] = qy; w_q[2] = qz; w_q[3] = qw;
}
EFM_API void ed_fm_set_current_state_body_axis(double, double, double, double vx, double vy, double vz,
                                               double wvx, double wvy, double wvz, double, double, double,
                                               double wx, double wy, double wz, double yaw, double pitch, double roll,
                                               double, double) {
    P.vel_body_dcs = {vx, vy, vz}; P.wind_body_dcs = {wvx, wvy, wvz};
    P.p = wx; P.q = wz; P.r = -wy;                              // DCS omega (roll, yaw-left, pitch) -> std
    P.psi = std::fmod(4 * 3.14159265358979323846 - yaw, 2 * 3.14159265358979323846);   // DCS yaw grows to the left; ours is the compass heading
    P.theta = pitch; P.phi = roll;
}
EFM_API void ed_fm_suspension_feedback(int idx, const ed_fm_suspension_info* info) {
    double* comp = P.susp_comp;
    if (idx >= 0 && idx < 3) comp[idx] = info->struct_compression;
    P.wow = comp[1] > 0.01 || comp[2] > 0.01;
}

// ------------------------------------------------------------------ input
EFM_API void ed_fm_set_command(int cmd, float value) {
    Plane& s = P;
    switch (cmd) {
    case JoystickPitch: s.axis_p = clamp(value, -1, 1); break;   // + = pull (as in the template)
    case JoystickRoll:  s.axis_r = clamp(value, -1, 1); break;
    case PedalYaw:      s.axis_y = clamp(value, -1, 1); break;
    case PitchUp: s.disc_p = 1; break;   case PitchDown: s.disc_p = -1; break;
    case PitchUpStop: case PitchDownStop: s.disc_p = 0; break;
    case RollRight: s.disc_r = 1; break; case RollLeft: s.disc_r = -1; break;
    case RollLeftStop: case RollRightStop: s.disc_r = 0; break;
    case RudderRight: s.disc_y = 1; break; case RudderLeft: s.disc_y = -1; break;
    case RudderLeftStop: case RudderRightStop: s.disc_y = 0; break;
    case TrimUp: s.trim_p = clamp(s.trim_p + 0.01, -0.5, 0.5); break;
    case TrimDown: s.trim_p = clamp(s.trim_p - 0.01, -0.5, 0.5); break;
    case TrimRight: s.trim_r = clamp(s.trim_r + 0.01, -1, 1); break;
    case TrimLeft: s.trim_r = clamp(s.trim_r - 0.01, -1, 1); break;
    case TrimRudderRight: s.trim_y = clamp(s.trim_y + 0.01, -1, 1); break;
    case TrimRudderLeft: s.trim_y = clamp(s.trim_y - 0.01, -1, 1); break;
    case TrimReset: s.trim_p = s.trim_r = s.trim_y = 0; break;
    // Throttle axis: -1 = full forward in DCS. Map to 0 (idle) .. 0.8 (MIL detent) .. 1 (full AB).
    case ThrottleAxis: s.thr[0] = s.thr[1] = clamp((1 - value) / 2, 0, 1); break;
    case ThrottleAxisLeft: s.thr[0] = clamp((1 - value) / 2, 0, 1); break;
    case ThrottleAxisRight: s.thr[1] = clamp((1 - value) / 2, 0, 1); break;
    case ThrottleUp: s.thr[0] = s.thr[1] = clamp(s.thr[0] + 0.02, 0, 1); break;
    case ThrottleDown: s.thr[0] = s.thr[1] = clamp(s.thr[0] - 0.02, 0, 1); break;
    case ThrottleLeftUp: s.thr[0] = clamp(s.thr[0] + 0.02, 0, 1); break;
    case ThrottleLeftDown: s.thr[0] = clamp(s.thr[0] - 0.02, 0, 1); break;
    case ThrottleRightUp: s.thr[1] = clamp(s.thr[1] + 0.02, 0, 1); break;
    case ThrottleRightDown: s.thr[1] = clamp(s.thr[1] - 0.02, 0, 1); break;
    case EnginesOn: s.autostart = true; break;
    case EnginesOff: s.eng[0].stopCmd(); s.eng[1].stopCmd(); s.autostart = false; autostop_t = 1.0; break;
    case LeftEngineOn: s.eng[0].startCmd(); break;   case RightEngineOn: s.eng[1].startCmd(); break;
    case LeftEngineOff: s.eng[0].stopCmd(); break;   case RightEngineOff: s.eng[1].stopCmd(); break;
    case GearToggle: s.gear_handle = !s.gear_handle; break;
    case GearUp: s.gear_handle = false; break;       case GearDown: s.gear_handle = true; break;
    case WheelBrakeOn: s.brake = 1; break;           case WheelBrakeOff: s.brake = 0; break;
    case WheelBrakeLeftAxis: s.brakeL = clamp((value + 1) / 2, 0, 1); break;
    case WheelBrakeRightAxis: s.brakeR = clamp((value + 1) / 2, 0, 1); break;
    case AxisBrakeBoth: s.axis_bk = clamp((value + 1) / 2, 0, 1); break;
    case AxisBrakeLeft: s.brakeL = clamp((value + 1) / 2, 0, 1); break;
    case AxisBrakeRight: s.brakeR = clamp((value + 1) / 2, 0, 1); break;
    case AxisBrakeDiff: s.axis_bd = clamp(value, -1, 1); break;
    case AxisRudderLeft: s.axis_yl = clamp((value + 1) / 2, 0, 1); break;
    case AxisRudderRight: s.axis_yr = clamp((value + 1) / 2, 0, 1); break;
    case AxisThrottleSlew: s.axis_thr = -clamp(value, -1, 1); break;      // forward (-1) = more, as the throttle axis
    case AirBrake: s.airbrake_sw = !s.airbrake_sw; break;
    case AirBrakeOn: s.airbrake_sw = true; break;    case AirBrakeOff: s.airbrake_sw = false; break;
    case FlapsToggle: s.flap_switch = !s.flap_switch; break;
    case FlapsDown: s.flap_switch = true; break;     case FlapsUp: s.flap_switch = false; break;
    case Canopy: s.canopy_open = !s.canopy_open; break;
    default: break;
    }
}

// ------------------------------------------------------------------ mass / fuel
EFM_API bool ed_fm_change_mass(double& dm, double& x, double& y, double& z, double& ix, double& iy, double& iz) {
    MassDelta d;
    if (!P.fuel.popDelta(d)) return false;
    dm = d.dm; x = d.pos.x; y = d.pos.y; z = d.pos.z; ix = iy = iz = 0;
    return true;
}
EFM_API void ed_fm_set_internal_fuel(double fuel) { P.fuel.setTotal(fuel); }
EFM_API double ed_fm_get_internal_fuel() { return P.fuel.internal(); }
EFM_API void ed_fm_refueling_add_fuel(double fuel) { P.fuel.refuel(fuel); }
EFM_API void ed_fm_set_external_fuel(int station, double fuel, double x, double y, double z) { P.fuel.setExternal(station, fuel, {x, y, z}); }
EFM_API double ed_fm_get_external_fuel() { return P.fuel.external(); }
EFM_API void ed_fm_unlimited_fuel(bool v) { P.unlimited_fuel = v; }
EFM_API void ed_fm_set_easy_flight(bool v) { P.easy = v; }
EFM_API void ed_fm_set_immortal(bool v) { P.immortal = v; }

// ------------------------------------------------------------------ draw args (see SU57/Docs/args.md)
EFM_API void ed_fm_set_draw_args_v2(float* a, size_t n) {
    if (n < 620) return;
    const Plane& s = P; const FcsOutput& f = s.fo;
    auto nrm = [](double v, double lim) { return (float)clamp(v / lim, -1, 1); };
    a[0] = a[3] = a[5] = (float)s.gear;
    a[2] = nrm(s.wow && s.gear > 0.9 ? steerAngle(s) : 0, rad(60));   // model: arg 1 = 60 deg (yaw_limit)
    a[11] = nrm(f.flaperon_L, rad(30)); a[12] = nrm(f.flaperon_R, rad(30));
    a[13] = (float)f.levcon_L; a[14] = (float)f.levcon_R;                 // -0.25 raised .. 1 drooped
    a[15] = nrm(f.stab_L, rad(20)); a[16] = nrm(f.stab_R, rad(20));
    a[17] = nrm(f.fin_L, rad(25)); a[18] = nrm(f.fin_R, rad(25));
    a[21] = (float)f.airbrake;
    a[22] = (float)s.probe;                                              // refuelling probe (FM-9c)
    a[26] = (float)s.bay_main; a[27] = (float)s.bay_side; a[338] = (float)s.bay_rear;
    a[339] = (float)s.irst_park; a[340] = (float)s.gun_door; a[341] = (float)s.ramp;
    a[28] = (float)s.eng[0].ab(); a[29] = (float)s.eng[1].ab();
    a[38] = (float)s.canopy;
    a[89] = (float)s.eng[0].nozzleArea(); a[90] = (float)s.eng[1].nozzleArea();
    a[91] = nrm(f.tvc_pL, data::tvc_max); a[92] = nrm(f.tvc_pR, data::tvc_max);
    a[93] = nrm(f.tvc_yL, data::tvc_max); a[94] = nrm(f.tvc_yR, data::tvc_max);
    a[324] = (float)s.fan[0]; a[325] = (float)s.fan[1];                  // fan and turbine, left / right
    a[337] = 1;                                                          // flown by this flight model (AiDoors.cpp)
    a[35] = (float)s.chute_arg;                                          // drag chute (FM-12)
}

EFM_API double ed_fm_get_param(unsigned idx) {
    const Plane& s = P;
    const unsigned blk = ED_FM_ENGINE_1_RPM - ED_FM_ENGINE_0_RPM;
    if (idx >= ED_FM_ENGINE_0_RPM && idx < ED_FM_END_ENGINE_BLOCK) {
        unsigned e = idx / blk, k = idx - e * blk + ED_FM_ENGINE_0_RPM;
        if (e == 0) {   // APU
            if (k == ED_FM_ENGINE_0_RPM || k == ED_FM_ENGINE_0_RELATED_RPM) return s.apu_rpm;
            return 0;
        }
        if (e > 2) return 0;
        const Engine& g = s.eng[e - 1];
        switch (k + blk) {   // map into ENGINE_1 block for the switch
        case ED_FM_ENGINE_1_RPM: case ED_FM_ENGINE_1_CORE_RPM: return g.n2() * 13000;
        case ED_FM_ENGINE_1_RELATED_RPM: case ED_FM_ENGINE_1_CORE_RELATED_RPM: return g.n2();
        case ED_FM_ENGINE_1_THRUST: case ED_FM_ENGINE_1_CORE_THRUST: return g.thrust();
        case ED_FM_ENGINE_1_RELATED_THRUST: case ED_FM_ENGINE_1_CORE_RELATED_THRUST: return g.thrust() / data::T_mil_sl;
        case ED_FM_ENGINE_1_TEMPERATURE: return g.egt();
        case ED_FM_ENGINE_1_FUEL_FLOW: return g.fuelFlow();
        case ED_FM_ENGINE_1_COMBUSTION: return g.running() ? 1.0 : (g.state() == Engine::LIGHTING ? 0.5 : 0.0);
        default: return 0;
        }
    }
    // DCS nose-wheel yaw is positive to the LEFT (rotation about DCS +y = up; ED template returns its
    // left-positive yaw input here), while pedal is positive right -> negate.
    double steer = -steerAngle(s);
    // Brake key + rudder brakes differentially, as in the Community A-4E-C and the FC3 aircraft, so the jet can
    // be turned on the ground from the keyboard. Toe-brake axes act directly.
    double bk = std::max(s.brake, s.axis_bk);
    double bkL = std::max(bk * clamp(1 - s.pedal, 0, 1), -s.axis_bd), bkR = std::max(bk * clamp(1 + s.pedal, 0, 1), s.axis_bd);
    switch (idx) {
    case ED_FM_SUSPENSION_0_WHEEL_YAW: return s.gear > 0.9 ? steer : 0;
    case ED_FM_SUSPENSION_0_RELATIVE_BRAKE_MOMENT: return 0;
    case ED_FM_SUSPENSION_1_RELATIVE_BRAKE_MOMENT: return std::max(bkL, s.brakeL);
    case ED_FM_SUSPENSION_2_RELATIVE_BRAKE_MOMENT: return std::max(bkR, s.brakeR);
    // The FM steers the nose wheel (WHEEL_YAW), so it must not caster freely: 0, as the A-4E-C returns while its
    // nose-wheel steering is engaged.
    case ED_FM_SUSPENSION_0_WHEEL_SELF_ATTITUDE: return 0;
    // Gear position AND the down / up locks, as in the Community A-4E-C (Scooter.cpp ed_fm_get_param). Without
    // DOWN_LOCK DCS reads 0 = "not locked down", the legs fold under load and the jet sinks through the ground.
    case ED_FM_SUSPENSION_0_GEAR_POST_STATE: case ED_FM_SUSPENSION_0_DOWN_LOCK: case ED_FM_SUSPENSION_0_UP_LOCK:
    case ED_FM_SUSPENSION_1_GEAR_POST_STATE: case ED_FM_SUSPENSION_1_DOWN_LOCK: case ED_FM_SUSPENSION_1_UP_LOCK:
    case ED_FM_SUSPENSION_2_GEAR_POST_STATE: case ED_FM_SUSPENSION_2_DOWN_LOCK: case ED_FM_SUSPENSION_2_UP_LOCK:
        return s.gear;
    case ED_FM_ANTI_SKID_ENABLE: return 1;
    case ED_FM_FUEL_INTERNAL_FUEL: return s.fuel.internal();
    case ED_FM_FUEL_TOTAL_FUEL: return s.fuel.total();
    case ED_FM_FUEL_LOW_SIGNAL: return s.fuel.total() < 1500 ? 1 : 0;
    case ED_FM_OXYGEN_SUPPLY: return s.oxy_s > 0 ? 101000 : 0;
    case ED_FM_FLOW_VELOCITY: return s.V;
    case ED_FM_CAN_ACCEPT_FUEL_FROM_TANKER: return s.probe > 0.95 ? 1 : 0;   // only with the probe out (FM-9b)
    case ED_FM_FC3_STICK_PITCH: return s.stick_p;
    case ED_FM_FC3_STICK_ROLL: return s.stick_r;
    case ED_FM_FC3_RUDDER_PEDALS: return s.pedal;
    case ED_FM_FC3_THROTTLE_LEFT: return s.thr[0];
    case ED_FM_FC3_THROTTLE_RIGHT: return s.thr[1];
    case ED_FM_FC3_GEAR_HANDLE_POS: return s.gear_handle ? 1 : 0;
    case ED_FM_FC3_FLAPS_HANDLE_POS: return s.flap_switch ? 1 : 0;
    case ED_FM_FC3_SPEED_BRAKE_HANDLE_POS: return s.airbrake_sw ? 1 : 0;
    default: return 0;
    }
}

// ------------------------------------------------------------------ lifecycle
static void applyDamage();
static void clearFailures() {
    P.fail_eng[0] = P.fail_eng[1] = P.fail_gen[0] = P.fail_gen[1] = false;
    P.fail_hyd = P.fail_hyd2 = P.fail_fcs = P.fail_gear = P.fail_pitot = P.gear_emerg = false;
    for (int i = 0; i < 2; ++i) { P.fire[i] = false; P.bottle[i] = true; P.fire_t[i] = P.ext_t[i] = 0; P.burn[i] = 1; }
    P.oxy_s = 600;
}
// Every spawn must start from a clean airframe. The DLL stays loaded between missions, and DCS does not call
// ed_fm_repair on a respawn, so damage from an earlier flight (wing / fin / engine integrity), the last FCS
// surface positions and the strut compressions carried over: test reports 1b-3 / 2-7 (2026-12-11), a hands-off
// air start that rolled away on the 10th spawn of a DCS session and flew normally on a fresh start.
static void resetSpawn() {
#ifndef SU57_OFFLINE
    native::release();
#endif
    for (double& v : P.integrity) v = 1;
    applyDamage();
    P.fo = FcsOutput{}; P.ao = AeroOutput{};
    for (double& c : P.susp_comp) c = 0;
    P.wow = false; P.nz = 1; P.ny = 0; autostop_t = 0;
    clearFailures();
    P.ap_mode = 0; P.ap_req_seen = p_ap_n.get(); P.at_on = false; P.at_req_seen = p_at_n.get(); P.at_acc = 0; P.chute = 0; P.chute_arg = 0;
}
static void resetCommon() {
    resetSpawn();
    P.aero.reset(); P.fcs.reset(); P.stick_p = P.stick_r = P.pedal = 0; P.axis_p = P.axis_r = P.axis_y = P.kbd_p = P.kbd_r = P.kbd_y = 0; P.disc_p = P.disc_r = P.disc_y = 0; P.axis_bk = P.axis_bd = P.axis_yl = P.axis_yr = P.axis_thr = P.brake = P.brakeL = P.brakeR = 0; P.probe = 0; P.dumping = false; P.trim_p = P.trim_r = P.trim_y = 0;
    P.autostart = false; P.apu_on = false; P.apu_rpm = 0;
}
EFM_API void ed_fm_cold_start() {
    trace.begin("cold"); resetCommon(); P.gear_handle = true; P.gear = 1; P.thr[0] = P.thr[1] = 0;
    P.eng[0].coldStart(); P.eng[1].coldStart(); P.canopy_open = true; P.canopy = 1;
}
EFM_API void ed_fm_hot_start() {
    trace.begin("hot"); resetCommon(); P.gear_handle = true; P.gear = 1; P.thr[0] = P.thr[1] = 0;
    P.eng[0].hotStart(data::n2_idle); P.eng[1].hotStart(data::n2_idle); P.canopy_open = false; P.canopy = 0;
}
EFM_API void ed_fm_hot_start_in_air() {
    trace.begin("air"); resetCommon(); P.gear_handle = false; P.gear = 0; P.thr[0] = P.thr[1] = 0.62;
    P.eng[0].hotStart(0.92); P.eng[1].hotStart(0.92); P.canopy_open = false; P.canopy = 0;
}
EFM_API void ed_fm_release() { P = Plane(); resetCommon(); if (trace.f) { std::fclose(trace.f); trace.f = nullptr; } trace.begun = false; }
EFM_API void ed_fm_configure(const char*) {}
EFM_API double ed_fm_get_shake_amplitude() { return P.shake; }
EFM_API bool ed_fm_enable_debug_info() { return false; }

// ------------------------------------------------------------------ damage (element ids: Scripts/Aircrafts/_Common/Damage.lua)
static void applyDamage() {
    const double* e = P.integrity;
    P.wingL = e[23] * e[29] * e[35];
    P.wingR = e[24] * e[30] * e[36];
    P.tail = std::sqrt(e[53] * e[54] * e[55] * e[56]);
    P.eng[0].setIntegrity(e[13] * e[17] * e[103]);
    P.eng[1].setIntegrity(e[14] * e[18] * e[104]);
    if (e[17] < 0.4 && P.burn[0] >= 1 && P.bottle[0]) P.fire[0] = true;
    if (e[18] < 0.4 && P.burn[1] >= 1 && P.bottle[1]) P.fire[1] = true;
    P.kFL = e[37]; P.kFR = e[38]; P.kVL = e[39]; P.kVR = e[40]; P.kSL = e[51]; P.kSR = e[52];
}
EFM_API void ed_fm_on_damage(int el, double k) {
    if (el < 0 || el >= 111 || P.immortal) return;
    P.integrity[el] = k; applyDamage();
}
EFM_API void ed_fm_repair() {
    for (double& v : P.integrity) v = 1;
    applyDamage(); clearFailures();
    P.chute = 0; P.chute_arg = 0;   // a repaired jet gets a packed chute (the Su-35S community mod fixed the same gap in 2.0.35)
}
// Mission-editor failures (SU57.lua Failures ids).
EFM_API void ed_fm_on_planned_failure(const char* id) {
    if (!id) return;
    std::string f(id);
    if (f == "ENG_L") P.fail_eng[0] = true;
    else if (f == "ENG_R") P.fail_eng[1] = true;
    else if (f == "GEN_L") P.fail_gen[0] = true;
    else if (f == "GEN_R") P.fail_gen[1] = true;
    else if (f == "HYD") P.fail_hyd = true;
    else if (f == "HYD2") P.fail_hyd2 = true;
    else if (f == "FIRE_L") P.fire[0] = true;
    else if (f == "FIRE_R") P.fire[1] = true;
    else if (f == "FCS") P.fail_fcs = true;
    else if (f == "GEAR") P.fail_gear = true;
    else if (f == "PITOT") { P.fail_pitot = true; P.ias_frozen = P.ias; }
}
EFM_API bool ed_fm_need_to_be_repaired() {
    return P.burn[0] < 1 || P.burn[1] < 1 || P.wingL < 1 || P.wingR < 1 || P.tail < 1 || P.kSL < 1 || P.kSR < 1 || P.kFL < 1 || P.kFR < 1 || P.kVL < 1 || P.kVR < 1;
}
EFM_API bool ed_fm_pop_simulation_event(ed_fm_simulation_event&) { return false; }
EFM_API bool ed_fm_push_simulation_event(const ed_fm_simulation_event&) { return false; }
EFM_API bool ed_fm_add_local_force_component(double&, double&, double&, double&, double&, double&) { return false; }
EFM_API bool ed_fm_add_global_force_component(double&, double&, double&, double&, double&, double&) { return false; }
EFM_API bool ed_fm_add_local_moment_component(double&, double&, double&) { return false; }
EFM_API bool ed_fm_add_global_moment_component(double&, double&, double&) { return false; }

#ifdef SU57_OFFLINE
// Test-harness hooks (not exported to DCS).
namespace su57 { namespace offline {
const AeroOutput& aero() { return P.ao; }
const FcsOutput& fcs() { return P.fo; }
double nz() { return P.nz; }
double alpha() { return P.alpha; }
double heading() { return P.psi; }
double thrust(int i) { return P.eng[i].thrust(); }
double fuel() { return P.fuel.total(); }
void setWow(bool w) { P.wow = w; }
int apMode() { return P.ap_mode; }
double n2(int i) { return P.eng[i].n2(); }
int engState(int i) { return (int)P.eng[i].state(); }
double hydAvail() { return P.hyd_avail; }
int chute() { return P.chute; }
double gear() { return P.gear; }
bool fire(int i) { return P.fire[i]; }
double oxygen() { return P.oxy_s; }
double pedal() { return P.pedal; }
double stickP() { return P.stick_p; }
double stickR() { return P.stick_r; }
double V() { return P.V; }
}}
#endif
