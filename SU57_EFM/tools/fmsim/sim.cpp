// Offline 6-DOF harness: flies the SU57 EFM through its real DCS entry points (ed_fm_*),
// with ISA atmosphere, flat earth, rigid body. Writes CSV time histories + a summary.
// Build: see build.sh in this folder
#include <filesystem>
#include "../../src/Aero.h"
#include "../../src/Data.h"
#include "../../src/FCS.h"
#include "../../src/Params.h"
#include "../../ed_api/FM/wHumanCustomPhysicsAPI.h"
#include <cstdio>
#include <cstdlib>
#include <functional>
#include <string>
#include <vector>

extern "C" {
void ed_fm_simulate(double);
void ed_fm_add_local_force(double&, double&, double&, double&, double&, double&);
void ed_fm_add_local_moment(double&, double&, double&);
void ed_fm_set_atmosphere(double, double, double, double, double, double, double, double);
void ed_fm_set_surface(double, double, unsigned, double, double, double);
void ed_fm_set_current_mass_state(double, double, double, double, double, double, double);
void ed_fm_set_current_state_body_axis(double, double, double, double, double, double, double, double, double,
                                       double, double, double, double, double, double, double, double, double, double, double);
void ed_fm_set_command(int, float);
void ed_fm_set_internal_fuel(double);
void ed_fm_hot_start_in_air();
void ed_fm_unlimited_fuel(bool);
void ed_fm_on_damage(int, double);
void ed_fm_release();
double ed_fm_get_param(unsigned);
void ed_fm_set_external_fuel(int, double, double, double, double);
double ed_fm_get_external_fuel();
void ed_fm_refueling_add_fuel(double);
bool ed_fm_change_mass(double&, double&, double&, double&, double&, double&, double&);
void ed_fm_on_planned_failure(const char*);
void ed_fm_set_draw_args_v2(float*, size_t);
void ed_fm_set_current_state(double, double, double, double, double, double, double, double, double, double, double,
                             double, double, double, double, double, double, double, double);
}
namespace su57 { namespace offline { const AeroOutput& aero(); const FcsOutput& fcs(); double nz(); double thrust(int);
                                     int apMode(); int chute(); double V(); double n2(int); int engState(int);
                                     double hydAvail(); void setWow(bool); double gear(); double fuel(); bool fire(int); double oxygen(); double pedal(); double stickP();
                                     double stickR(); double heading(); } }
using namespace su57;

struct Quat { double w = 1, x = 0, y = 0, z = 0; };
// NED world, std body. Returns body->world rotated vector.
Vec3 rot(const Quat& q, const Vec3& v) {
    double w = q.w, x = q.x, y = q.y, z = q.z;
    return {(1 - 2 * (y * y + z * z)) * v.x + 2 * (x * y - w * z) * v.y + 2 * (x * z + w * y) * v.z,
            2 * (x * y + w * z) * v.x + (1 - 2 * (x * x + z * z)) * v.y + 2 * (y * z - w * x) * v.z,
            2 * (x * z - w * y) * v.x + 2 * (y * z + w * x) * v.y + (1 - 2 * (x * x + y * y)) * v.z};
}
Vec3 rotT(const Quat& q, const Vec3& v) { Quat c{q.w, -q.x, -q.y, -q.z}; return rot(c, v); }
Quat fromEuler(double phi, double th, double psi) {
    double cr = cos(phi / 2), sr = sin(phi / 2), cp = cos(th / 2), sp = sin(th / 2), cy = cos(psi / 2), sy = sin(psi / 2);
    return {cr * cp * cy + sr * sp * sy, sr * cp * cy - cr * sp * sy, cr * sp * cy + sr * cp * sy, cr * cp * sy - sr * sp * cy};
}
void euler(const Quat& q, double& phi, double& th, double& psi) {
    phi = atan2(2 * (q.w * q.x + q.y * q.z), 1 - 2 * (q.x * q.x + q.y * q.y));
    th = asin(clamp(2 * (q.w * q.y - q.z * q.x), -1, 1));
    psi = atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z));
}
void isa(double h, double& T, double& p, double& rho, double& a) {
    if (h < 11000) { T = 288.15 - 0.0065 * h; p = 101325 * pow(T / 288.15, 5.2559); }
    else { T = 216.65; p = 22632 * exp(-(h - 11000) / 6341.6); }
    rho = p / (287.05 * T); a = sqrt(1.4 * 287.05 * T);
}

struct Sim {
    Vec3 pos{0, 0, -3000}, vb{200, 0, 0}, w;  // NED pos, std body vel, std body rates
    Quat q;
    double mass = data::m_nominal, t = 0, dt = 0.006;
    Vec3 I{45000, 260000, 290000};
    Vec3 cg_dcs{0.10, 0.0, 0.0};
    double alt() const { return -pos.z; }
    void init(double h, double V, double alpha, double phi = 0, double psi = 0) {
        pos = {0, 0, -h}; vb = {V * cos(alpha), 0, V * sin(alpha)}; w = {};
        q = fromEuler(phi, alpha, psi); t = 0;
        ed_fm_set_current_mass_state(mass, cg_dcs.x, cg_dcs.y, cg_dcs.z, I.x, I.z, I.y);
        ed_fm_hot_start_in_air(); ed_fm_unlimited_fuel(true); ed_fm_set_internal_fuel(6000);
    }
    void step() {
        double T, p, rho, a; isa(alt(), T, p, rho, a);
        ed_fm_set_atmosphere(alt(), T, a, rho, p, 0, 0, 0);
        ed_fm_set_surface(0, 0, 0, 0, 1, 0);
        ed_fm_set_current_mass_state(mass, cg_dcs.x, cg_dcs.y, cg_dcs.z, I.x, I.z, I.y);
        double phi, th, psi; euler(q, phi, th, psi);
        // std -> DCS: v(x, -z, y); omega: wx=p, wy=-r, wz=q
        ed_fm_set_current_state_body_axis(0, 0, 0, vb.x, -vb.z, vb.y, 0, 0, 0, 0, 0, 0, w.x, -w.z, w.y, -psi, th, phi, 0, 0);   // DCS yaw is positive to the left
        Vec3 vn = rot(q, vb);                                // NED; DCS world vy = up
        ed_fm_set_current_state(0, 0, 0, vn.x, -vn.z, vn.y, pos.x, -pos.z, pos.y, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1);
        ed_fm_simulate(dt);
        double fx, fy, fz, px, py, pz, mx, my, mz;
        ed_fm_add_local_force(fx, fy, fz, px, py, pz);
        ed_fm_add_local_moment(mx, my, mz);
        Vec3 F(fx, fz, -fy), M(mx, mz, -my);                // DCS -> std
        Vec3 g = rotT(q, Vec3(0, 0, G0));
        Vec3 vdot = F * (1.0 / mass) + g - cross(w, vb);
        Vec3 Iw(I.x * w.x, I.y * w.y, I.z * w.z), h = M - cross(w, Iw);
        Vec3 wdot(h.x / I.x, h.y / I.y, h.z / I.z);
        vb += vdot * dt; w += wdot * dt;
        pos += rot(q, vb) * dt;
        Quat dq{0, w.x, w.y, w.z};                          // q_dot = 0.5 q * (0,w)
        Quat qd{-0.5 * (q.x * dq.x + q.y * dq.y + q.z * dq.z), 0.5 * (q.w * dq.x + q.y * dq.z - q.z * dq.y),
                0.5 * (q.w * dq.y + q.z * dq.x - q.x * dq.z), 0.5 * (q.w * dq.z + q.x * dq.y - q.y * dq.x)};
        q.w += qd.w * dt; q.x += qd.x * dt; q.y += qd.y * dt; q.z += qd.z * dt;
        double n = sqrt(q.w * q.w + q.x * q.x + q.y * q.y + q.z * q.z); q.w /= n; q.x /= n; q.y /= n; q.z /= n;
        t += dt;
    }
    double V() const { return vb.norm(); }
    double alpha() const { return atan2(vb.z, vb.x); }
    double beta() const { return asin(clamp(vb.y / V(), -1, 1)); }
};

static double casKmh(const Sim&) { return Param("FM_IAS").get(); }
static void cmd(int c, float v) { ed_fm_set_command(c, v); }
static void setFcs(int mode) { Param("FCS_MODE").set(mode); }

struct Log {
    FILE* f;
    explicit Log(const std::string& n) { f = fopen(("out/" + n + ".csv").c_str(), "w");
        fprintf(f, "t,V_kmh,alt,alpha,beta,nz,phi,theta,p,q,r,x_sep,CL,stick,dh,tvc,mach\n"); }
    ~Log() { fclose(f); }
    void row(const Sim& s, double stick) {
        double phi, th, psi; euler(s.q, phi, th, psi);
        double T, p, rho, a; isa(s.alt(), T, p, rho, a);
        fprintf(f, "%.3f,%.1f,%.1f,%.2f,%.2f,%.2f,%.1f,%.1f,%.1f,%.1f,%.1f,%.3f,%.3f,%.3f,%.2f,%.2f,%.3f\n", s.t, s.V() * 3.6,
                s.alt(), deg(s.alpha()), deg(s.beta()), offline::nz(), deg(phi), deg(th), deg(s.w.x), deg(s.w.y), deg(s.w.z),
                offline::aero().x_sep, offline::aero().CL, stick, deg(offline::fcs().dh), deg(offline::fcs().tvc_pL), s.V() / a);
    }
};

// Throttle helper: 0 idle, 0.8 MIL, 1.0 max AB  (DCS axis value = 1 - 2*thr)
static void throttle(double thr) { cmd(2004, (float)(1 - 2 * thr)); }

// ---------------------------------------------------------------- scenarios
// Decelerating constant-load-factor turn: pilot bank = acos(1/n) and pulls to hold n.
// Returns the speed at which n can no longer be held (stall or limiter).
double turnStall(double n, int mode, bool landing, const char* name, double* aoa_at = nullptr, double* drop = nullptr, double* Vbreak = nullptr) {
    Sim s; double V0 = landing ? (330 + 70 * (n - 1)) / 3.6 : 450 / 3.6 + 60 * (n - 1);
    s.init(landing ? 1500 : 3000, V0, rad(6), acos(1 / n));
    setFcs(mode);
    cmd(landing ? 431 : 430, 0); cmd(landing ? 146 : 145, 0);
    throttle(0.0);
    Log log(name);
    double stick = 0, i_err = 0, Vstall = -1, phi_ref = acos(1 / n), held = 0, t_st = 0;
    for (int k = 0; s.t < 90; ++k) {
        double phi, th, psi; euler(s.q, phi, th, psi);
        double e = n - offline::nz();
        i_err = clamp(i_err + e * s.dt, -3, 3);
        stick = clamp(0.15 * e + 0.25 * i_err, -1, 1);
        double roll = clamp(1.5 * (phi_ref - phi) - 0.3 * s.w.x, -1, 1);
        if (Vstall > 0) roll = 0, stick = 1;                 // after the break the pilot keeps pulling (worst case)
        cmd(2001, (float)stick); cmd(2002, (float)roll);
        s.step();
        if (Vbreak && *Vbreak <= 0 && offline::aero().x_sep < 0.5) *Vbreak = s.V() * 3.6;
        if (s.t > 8 && e > 0.15) held += s.dt; else held = 0;
        if (Vstall < 0 && held > 0.5) {
            Vstall = s.V() * 3.6; t_st = s.t; if (aoa_at) *aoa_at = deg(s.alpha());
        }
        if (k % 10 == 0) log.row(s, stick);
        if (Vstall > 0 && drop) *drop = std::max(*drop, std::fabs(deg(phi) - deg(phi_ref)));
        if (Vstall > 0 && s.t > t_st + 6) break;
        if (s.alt() < 50) break;
    }
    return Vstall;
}

// Level acceleration run at fixed throttle to measure top speed (altitude hold by stick).
double topSpeed(double h, double thr, double V0, double tmax, const char* name) {
    Sim s; s.init(h, V0, rad(3)); setFcs(0); cmd(430, 0); throttle(thr);
    Log log(name); double ih = 0, Vprev = 0, M = 0;
    for (int k = 0; s.t < tmax; ++k) {
        double eh = h - s.alt(), vz = -rot(s.q, s.vb).z;
        ih = clamp(ih + eh * s.dt, -200, 200);
        double stick = clamp(0.004 * eh - 0.02 * vz + 0.0004 * ih, -0.3, 0.3);
        cmd(2001, (float)stick); cmd(2002, 0);
        s.step();
        if (k % 50 == 0) log.row(s, stick);
        if (k % 1667 == 0) { if (std::fabs(s.V() - Vprev) < 0.3 && s.t > 30) break; Vprev = s.V(); }
        double T, p, rho, a; isa(s.alt(), T, p, rho, a); M = s.V() / a;
    }
    return M;
}

// Sustained level turn at max afterburner: the load factor at which speed and altitude both hold.
double sustainedTurn(double h, double Vkmh) {
    const double V0 = Vkmh / 3.6; Sim s; s.init(h, V0, rad(4), rad(75)); setFcs(0); cmd(430, 0); throttle(1.0);
    double n = 4, ei = 0, sum = 0, cnt = 0, Vf = V0;
    for (int k = 0; s.t < 90; ++k) {
        double phi, th, psi; euler(s.q, phi, th, psi);
        double vz = -rot(s.q, s.vb).z, acc = (s.V() - Vf) / 0.5; Vf += (s.V() - Vf) * s.dt / 0.5;
        n = clamp(n + (0.02 * (s.V() - V0) + 0.12 * acc) * s.dt, 1.2, 9.0);                     // too fast: pull harder
        double phi_ref = acos(clamp((1 + clamp(0.002 * (h - s.alt()) - 0.02 * vz, -0.5, 0.5)) / n, -1, 1));
        double e = n - offline::nz(); ei = clamp(ei + e * s.dt, -4, 4);
        cmd(2001, (float)clamp(0.15 * e + 0.25 * ei, -1, 1)); cmd(2002, (float)clamp(1.5 * (phi_ref - phi) - 0.3 * s.w.x, -1, 1));
        s.step();
        if (s.t > 70) { sum += offline::nz(); cnt += 1; }
    }
    return n > 8.9 || std::fabs(s.V() - V0) < 5 && std::fabs(s.alt() - h) < 150 ? sum / cnt : -(sum / cnt);
}

// Full-stick roll at given speed, returns peak roll rate deg/s.
double rollRate(double Vkmh, double h, const char* name) {
    Sim s; s.init(h, Vkmh / 3.6, rad(3)); setFcs(0); throttle(0.75);
    Log log(name); double pk = 0;
    for (int k = 0; s.t < 6; ++k) {
        cmd(2001, 0.0f); cmd(2002, s.t > 1 && s.t < 4 ? 1.0f : 0.0f);
        s.step(); pk = std::max(pk, deg(s.w.x)); if (k % 5 == 0) log.row(s, 0);
    }
    return pk;
}

// Sign check: +1 on an axis command for 3 s, returns change of heading / bank / pitch (deg, NED: + = right / right wing down / nose up).
void signCheck(int command, double& dpsi, double& dphi, double& dth) {
    Sim s; s.init(3000, 600 / 3.6, rad(3)); setFcs(0); throttle(0.75);
    double phi0, th0, psi0; euler(s.q, phi0, th0, psi0);
    double wx_pk = 0, wy_pk = 0;
    while (s.t < 3) {
        cmd(2001, command == 2001 ? 0.3f : 0.0f); cmd(2002, command == 2002 ? 0.3f : 0.0f); cmd(2003, command == 2003 ? 1.0f : 0.0f); s.step();
        if (s.t < 1.0) { if (std::fabs(s.w.x) > std::fabs(wx_pk)) wx_pk = s.w.x; if (std::fabs(s.w.z) > std::fabs(wy_pk)) wy_pk = s.w.z; }
    }
    // std body rates (x fwd, y right, z down): w.x > 0 = right roll, w.z > 0 = nose right
    printf("  first second, DCS body rates: roll w.x %+.1f deg/s (%s), yaw w.y %+.1f deg/s (%s)\n",
           deg(wx_pk), wx_pk > 0 ? "right" : "left", deg(wy_pk), wy_pk > 0 ? "nose right" : "nose left");
    double phi, th, psi; euler(s.q, phi, th, psi);
    dpsi = deg(psi - psi0); dphi = deg(phi - phi0); dth = deg(th - th0);
}

// Pitch step: full aft stick for 4 s at given speed; returns peak nz and peak alpha.
void pitchPull(double Vkmh, double h, int mode, const char* name, double& nzpk, double& apk) {
    Sim s; s.init(h, Vkmh / 3.6, rad(3)); setFcs(mode); throttle(0.9);
    Log log(name); nzpk = apk = 0;
    for (int k = 0; s.t < 8; ++k) {
        cmd(2001, s.t > 1 && s.t < 5 ? 1.0f : 0.0f); cmd(2002, 0);
        s.step(); nzpk = std::max(nzpk, offline::nz()); apk = std::max(apk, deg(s.alpha()));
        if (k % 5 == 0) log.row(s, 0);
    }
}

// Alpha sweep "stall" with FCS in DIRECT: slow pitch-up to 60 deg, then back: shows CL hysteresis.
void hysteresis(const char* name) {
    FILE* f = fopen((std::string("out/") + name + ".csv").c_str(), "w");
    fprintf(f, "alpha,CL_up,CL_down,CL_static\n");
    Aero up, dn, st; AeroInput in; in.V = 120; in.mach = 0.35; in.rho = 1.0;
    std::vector<double> a_up, cl_up;
    double dt = 0.006, rate = rad(15);  // 15 deg/s sweep
    for (double a = 0; a <= rad(60); a += rate * dt) { in.alpha = a; a_up.push_back(a); cl_up.push_back(up.compute(in, dt, true).CL); }
    dn = up; std::vector<double> cl_dn(a_up.size());
    for (int i = (int)a_up.size() - 1; i >= 0; --i) { in.alpha = a_up[i]; cl_dn[i] = dn.compute(in, dt, true).CL; }
    for (size_t i = 0; i < a_up.size(); i += 10) {
        in.alpha = a_up[i]; Aero s2; for (int k = 0; k < 2000; ++k) s2.compute(in, dt, true);
        fprintf(f, "%.2f,%.4f,%.4f,%.4f\n", deg(a_up[i]), cl_up[i], cl_dn[i], s2.compute(in, dt, false).CL);
    }
    fclose(f);
}

int main() {
    std::filesystem::create_directories("out");   // portable (cmd.exe has no mkdir -p)
    FILE* sum = fopen("out/summary.txt", "w");
    auto P = [&](const char* fmt, auto... v) { printf(fmt, v...); fprintf(sum, fmt, v...); };
    if (std::getenv("SIGNS")) {
        for (int c : {2001, 2002, 2003}) { double a, b, d; signCheck(c, a, b, d); printf("cmd %d +: dHeading %+.1f  dBank %+.1f  dPitch %+.1f\n", c, a, b, d); }
        return 0;
    }
    hysteresis("cl_hysteresis");

    P("== Stall / minimum speed vs load factor (decelerating level turn at idle, 25 t) ==\n");
    P("V_hold = speed where n can no longer be held; V_break = flow breakdown (x_sep<0.5).\n");
    P("%-3s | %-22s | %-36s | %-22s | %-40s\n", "n", "clean NORMAL V_hold", "clean OVERRIDE V_break (sqrt-n law)", "landing NORMAL V_hold", "landing OVERRIDE V_break (sqrt-n) wingdrop");
    double Vb1 = 0, Vl1 = 0;
    for (double n : {1.0, 1.5, 2.0, 3.0, 4.0}) {
        char a[64]; double an = 0, ao = 0, al = 0, aln = 0, d = 0, d0 = 0, vbo = 0, vbl = 0;
        snprintf(a, 64, "turn_n%.1f_normal", n);   double vn = turnStall(n, 0, false, a, &an);
        snprintf(a, 64, "turn_n%.1f_override", n); turnStall(n, 1, false, a, &ao, &d0, &vbo);
        snprintf(a, 64, "turn_n%.1f_land_norm", n); double vln = n <= 2 ? turnStall(n, 0, true, a, &aln) : -1;
        snprintf(a, 64, "turn_n%.1f_land_ovrd", n); if (n <= 2) turnStall(n, 1, true, a, &al, &d, &vbl);
        if (n == 1) { Vb1 = vbo; Vl1 = vbl; }
        P("%-3.1f | %4.0f km/h @ a=%4.1f      | %4.0f km/h (%4.0f)                   | %4.0f km/h @ a=%4.1f    | %4.0f km/h (%4.0f)  %3.0f deg\n",
          n, vn, an, vbo, Vb1 * sqrt(n), vln, aln, n <= 2 ? vbl : -1, Vl1 * sqrt(n), d);
    }
    P("\n== Point performance ==\n");
    P("Max Mach, MIL,   11 km : %.2f (supercruise)\n", topSpeed(11000, 0.80, 330, 600, "top_mil_11km"));
    P("Max Mach, MAX AB 11 km : %.2f\n", topSpeed(11000, 1.00, 450, 600, "top_ab_11km"));
    P("Max Mach, MAX AB  SL   : %.2f\n", topSpeed(200, 1.00, 300, 300, "top_ab_sl"));
    for (double v : {700.0, 900.0, 1100.0}) for (double h : {200.0, 5000.0}) P("Sustained turn %.0f km/h %.0f m: %.2f g\n", v, h, sustainedTurn(h, v));
    P("Roll rate 600 km/h 3 km: %.0f deg/s\n", rollRate(600, 3000, "roll_600"));
    double nz, a;
    pitchPull(800, 3000, 0, "pull_800_normal", nz, a);  P("Full pull 800 km/h NORMAL : nz %.1f  alpha %.1f\n", nz, a);
    pitchPull(400, 3000, 0, "pull_400_normal", nz, a);  P("Full pull 400 km/h NORMAL : nz %.1f  alpha %.1f\n", nz, a);
    pitchPull(400, 3000, 1, "pull_400_override", nz, a); P("Full pull 400 km/h OVERRIDE: nz %.1f  alpha %.1f\n", nz, a);

    // Cockpit switches (roadmap EN-3 / FM-3). Every case above runs with no cockpit parameters set, which must
    // mean "fuel on, TVC on". These two set the inverted-sense parameters and must cut exactly what they name.
    P("\n== Cockpit switches ==\n");
    {
        Sim s; s.init(6000, 250, rad(3)); throttle(0.8);
        Param("ENG_FUEL_CUT_L").set(1);
        for (int k = 0; s.t < 6; ++k) s.step();
        P("Fuel cut L, 6 s: thrust L %.0f N  R %.0f N\n", offline::thrust(0), offline::thrust(1));
        Param("ENG_FUEL_CUT_L").set(0);
    }
    {
        Sim s; s.init(3000, 400 / 3.6, rad(5)); setFcs(1); Param("FCS_TVC_OFF").set(1);
        double tv = 0, apk = 0;
        for (int k = 0; s.t < 6; ++k) {
            cmd(2001, s.t > 0.5 ? 1.0f : 0.0f); cmd(2002, 0); s.step();
            tv = std::max(tv, std::fabs(deg(offline::fcs().tvc_pL))); apk = std::max(apk, deg(s.alpha()));
        }
        P("TVC off, full pull 400 km/h OVERRIDE: max nozzle %.2f deg  alpha %.1f\n", tv, apk);
        Param("FCS_TVC_OFF").set(0); setFcs(0);
    }

    // 0.17.0: AL-51F1 option, LEVCONs in rolls and on the take-off run, separate main bays, sensor ball, gun port
    P("\n== AL-51F1, LEVCONs, doors ==\n");
    {
        Param("ENG_AL51").set(1);
        double m = topSpeed(11000, 0.80, 330, 600, "top_mil_11km_al51");
        Sim s; s.init(6000, 250, rad(3)); throttle(0.8); for (; s.t < 6;) s.step();
        double t1 = offline::thrust(1);
        Param("ENG_AL51").set(0);
        Sim z; z.init(6000, 250, rad(3)); throttle(0.8); for (; z.t < 6;) z.step();
        P("AL-51F1: Max Mach, MIL, 11 km %.2f  dry thrust ratio %.3f\n", m, t1 / offline::thrust(1));
    }
    {
        Sim s; s.init(3000, 400 / 3.6, rad(5)); throttle(1); double d = 0, r = 0;
        for (; s.t < 5;) { cmd(2001, s.t > 0.5 ? 1.0f : 0.0f); cmd(2002, s.t > 2.5 ? 1.0f : 0.0f); s.step();
                           d = std::max(d, offline::fcs().levcon_L - offline::fcs().levcon_R); r = std::max(r, deg(s.w.x)); }
        P("LEVCON split in a high-alpha right roll: %.2f  roll rate %.0f deg/s\n", d, r);
        cmd(2001, 0); cmd(2002, 0);
    }
    {
        Sim s; s.init(100, 60, 0); offline::setWow(true); cmd(2001, 1.0f);
        std::vector<float> a(700);
        Param("WPN_BAY_REAR_CMD").set(1); Param("SENS_IRST").set(1); Param("WPN_GUN_DOOR").set(1);
        for (; s.t < 2;) { offline::setWow(true); s.step(); }
        ed_fm_set_draw_args_v2(a.data(), a.size());
        P("Take-off run, stick back: LEVCON args %.2f %.2f\n", a[13], a[14]);
        P("Rear bay only: args 26 %.2f  338 %.2f  IRST parked %.2f  gun port %.2f\n", a[26], a[338], a[339], a[340]);
        Param("WPN_BAY_REAR_CMD").set(0); Param("SENS_IRST").set(0); Param("WPN_GUN_DOOR").set(0); cmd(2001, 0); offline::setWow(false);
    }

    // Hands-off air start (test reports 1b-3 / 2-7: "rolls by itself"): no stick, pedal or trim for 60 s.
    P("\n== Hands-off air start ==\n");
    // Matches the DCS track of 2026-12-11 (Free Flight: 6000 m, 800 km/h): it rolled -18 deg in the first second.
    struct Case { const char* name; double h, Vk; int mode; int dist; };
    for (const Case& c : {Case{"NORMAL, clean   ", 6000, 800, 0, 0}, Case{"NORMAL, 10 deg kick", 6000, 800, 0, 1},
                          Case{"NORMAL, cg y 3 cm", 6000, 800, 0, 2}, Case{"NORMAL, 500 km/h kick", 3000, 500, 0, 1},
                          Case{"DIRECT, clean   ", 6000, 800, 2, 0}, Case{"DIRECT, 10 deg kick", 6000, 800, 2, 1},
                          Case{"OVERRIDE, 10 deg kick", 6000, 800, 1, 1}}) {
        Sim s; if (c.dist == 2) s.cg_dcs.z = 0.03;
        s.init(c.h, c.Vk / 3.6, rad(2), c.dist == 1 ? rad(10) : 0); if (c.dist == 1) s.w.x = rad(10);
        ed_fm_set_internal_fuel(5200); throttle(0.75); setFcs(c.mode);
        cmd(2001, 0); cmd(2002, 0); cmd(2003, 0);
        double phipk = 0, p_pk = 0, th, phi, psi, phi1 = 0;
        for (int k = 0; s.t < 30; ++k) {
            s.step(); euler(s.q, phi, th, psi);
            phipk = std::max(phipk, std::fabs(deg(phi))); p_pk = std::max(p_pk, std::fabs(deg(s.w.x)));
            if (phi1 == 0 && s.t >= 1.0) phi1 = deg(phi);
        }
        P("Hands-off %-22s 30 s: bank at 1 s %6.1f  max bank %6.1f  end bank %6.1f deg  max roll rate %6.1f deg/s\n",
          c.name, phi1, phipk, deg(phi), p_pk);
    }
    // Respawn after a damaged flight: the DLL stays loaded, so nothing from the last flight may carry over.
    {
        { Sim s; s.init(6000, 800 / 3.6, rad(2)); ed_fm_on_damage(23, 0.0); ed_fm_on_damage(53, 0.0); s.step(); }
        ed_fm_release();
        Sim s; s.init(6000, 800 / 3.6, rad(2)); ed_fm_set_internal_fuel(5200); throttle(0.75); setFcs(0);
        double phipk = 0, th, phi, psi;
        for (int k = 0; s.t < 30; ++k) { s.step(); euler(s.q, phi, th, psi); phipk = std::max(phipk, std::fabs(deg(phi))); }
        P("Respawn after wing + fin damage, hands-off 30 s: max bank %.1f deg\n", phipk);
    }
    // Autopilot (roadmap FM-7): AP_REQ_N counts requests, AP_REQ_MODE 1 attitude, 2 altitude, 3 level.
    P("\n== Autopilot ==\n");
    static double apn = 0;
    auto apReq = [&](int m) { Param("AP_REQ_MODE").set(m); Param("AP_REQ_N").set(++apn); };
    {
        Sim s; s.init(6000, 910 / 3.6, rad(2)); ed_fm_set_internal_fuel(5200); throttle(0.8); setFcs(0);
        cmd(2001, 0); cmd(2002, 0); cmd(2003, 0);
        for (int k = 0; s.t < 1; ++k) s.step();
        double h0 = s.alt(); apReq(2); double dev = 0;
        for (int k = 0; s.t < 61; ++k) { s.step(); dev = std::max(dev, std::fabs(s.alt() - h0)); }
        P("AP altitude hold M0.8 6 km, 60 s: max altitude error %.1f m  mode %d\n", dev, offline::apMode());
        cmd(2001, 0.5f); for (int k = 0; k < 20; ++k) s.step(); cmd(2001, 0);
        P("AP stick input disengages: mode %d\n", offline::apMode());
    }
    {
        Sim s; s.init(5000, 700 / 3.6, rad(2), rad(120)); ed_fm_set_internal_fuel(5200); throttle(0.8); setFcs(0);
        cmd(2001, 0); cmd(2002, 0); apReq(3);
        double th, phi, psi, h_lvl = 0, dev = 0; bool lv = false;
        for (int k = 0; s.t < 60; ++k) {
            s.step(); euler(s.q, phi, th, psi);
            if (!lv && offline::apMode() == 2) { lv = true; h_lvl = s.alt(); }
            if (lv && s.t > 30) dev = std::max(dev, std::fabs(s.alt() - h_lvl));
        }
        P("AP return to level from 120 deg bank: end bank %.1f deg  end pitch %.1f deg  then altitude error %.1f m  mode %d\n",
          deg(phi), deg(th), dev, offline::apMode());
    }
    // Route (FM-14) and ILS approach (FM-16): the guidance of Systems/nav_math.lua written out again in C++.
    auto guide = [&](double ok, double trk, double alt, double vs) {
        Param("AP_NAV_OK").set(ok); Param("AP_NAV_TRK").set(trk); Param("AP_NAV_ALT").set(alt); Param("AP_NAV_VS").set(vs); };
    static double atn = 0;
    auto atReq = [&](int on, double kmh) { Param("AT_SPD").set(kmh); Param("AT_REQ").set(on); Param("AT_REQ_N").set(++atn); };
    {
        Sim s; s.init(3000, 800 / 3.6, rad(2)); ed_fm_set_internal_fuel(5200); throttle(0.7); setFcs(0);
        const double wp[3][3] = {{25000, 0, 3500}, {40000, 25000, 4000}, {20000, 45000, 3000}};   // north, east, altitude
        int i = 0; double miss = 0, near = 1e9, alt_err = 0; bool on = false;
        while (i < 3 && s.t < 600) {
            double dn = wp[i][0] - s.pos.x, de = wp[i][1] - s.pos.y, d = std::hypot(dn, de), gs = std::hypot(rot(s.q, s.vb).x, rot(s.q, s.vb).y);
            guide(1, deg(std::atan2(de, dn)), wp[i][2], 0);
            if (!on) { apReq(4); on = true; }
            s.step(); near = std::min(near, d);
            if (d < std::max(300.0, gs) || (near < 2500 && d > near + 200)) {
                miss = std::max(miss, near); alt_err = std::max(alt_err, std::fabs(s.alt() - wp[i][2])); near = 1e9; ++i; }
        }
        P("AP route: points reached %d  largest miss %.0f m  altitude error %.0f m  mode %d\n", i, miss, alt_err, offline::apMode());
        guide(0, 0, 0, 0); s.step();
        P("AP route end: mode %d\n", offline::apMode());
    }
    {   // localizer antenna at the origin, landing north; glide path antenna 2 km before it; start 22 km out, 2 km off
        Sim s; s.init(800, 340 / 3.6, rad(8)); s.pos = {-22000, 2000, -800}; ed_fm_set_internal_fuel(3000); throttle(0.5); setFcs(0);
        cmd(431, 1); bool on = false; double off = 0, high = 0, spd = 0, t60 = 0;
        while (s.t < 400) {
            Vec3 v = rot(s.q, s.vb); double gs = std::hypot(v.x, v.y), r = std::hypot(s.pos.x + 2000, s.pos.y);
            double trk = clamp(deg(std::atan(-s.pos.y / 1200)), -30, 30), path = -gs * std::tan(rad(3)), h = s.alt() - r * std::tan(rad(3));
            bool gp = r < 20000 && std::fabs(deg(std::atan2(s.pos.y, -s.pos.x))) < 5;
            guide(2, trk, 0, gp ? std::max(1.8 * path, std::min(0.0, path - 0.15 * h)) : 0);
            if (!on && s.t > 1) { apReq(5); atReq(1, 300); on = true; }
            if (on && s.t > 2 && offline::apMode() != 5) break;
            off = s.pos.y; high = h; spd = casKmh(s); t60 = s.t;
            s.step();
        }
        P("AP approach: ends at %.0f m  off centre line %.1f m  off glide path %.1f m  speed error %.1f km/h  after %.0f s\n", s.alt(), off, high, spd - 300, t60);
        cmd(430, 1); guide(0, 0, 0, 0); atReq(0, 0);
    }
    // Auto-throttle (FM-15)
    {
        Sim s; s.init(3000, 750 / 3.6, rad(2)); ed_fm_set_internal_fuel(5200); throttle(0.6); setFcs(0);
        for (int k = 0; s.t < 1; ++k) s.step();
        apReq(2); atReq(1, 650); double lvl = 0, turn = 0;
        while (s.t < 90) { s.step(); if (s.t > 50) lvl = std::max(lvl, std::fabs(casKmh(s) - 650)); }
        // 2 g turn: 60 deg bank held by attitude mode
        apReq(0); double phi = 0, th, psi;
        for (double t0 = s.t; phi < rad(51) && s.t < t0 + 10;) { cmd(2002, 0.15f); s.step(); euler(s.q, phi, th, psi); }
        cmd(2002, 0); for (double t0 = s.t; s.t < t0 + 0.5;) s.step();
        apReq(1); for (double t0 = s.t; s.t < t0 + 60;) { s.step(); turn = std::max(turn, std::fabs(casKmh(s) - 650)); }
        int held = offline::apMode();
        P("Auto-throttle: level error %.1f km/h  in a 2 g turn %.1f km/h  load %.1f g  mode %d\n", lvl, turn, offline::nz(), held);
        double on = Param("FM_AT").get(); throttle(0.3); for (int k = 0; k < 20; ++k) s.step();
        P("Auto-throttle lever: before %.0f  after moving it %.0f\n", on, Param("FM_AT").get());
    }
    apReq(0);
    // Control-surface damage (roadmap FM-5): left stabilator shot off, full pull at 800 km/h.
    P("\n== Damage and failures ==\n");
    {
        Sim s; s.init(3000, 800 / 3.6, rad(3)); setFcs(0); throttle(0.9);
        ed_fm_on_damage(51, 0.0);
        double nzpk = 0, phipk = 0, th, phi, psi;
        for (int k = 0; s.t < 8; ++k) {
            cmd(2001, s.t > 1 && s.t < 5 ? 1.0f : 0.0f); cmd(2002, 0); s.step(); euler(s.q, phi, th, psi);
            nzpk = std::max(nzpk, offline::nz()); phipk = std::max(phipk, std::fabs(deg(s.w.x)));   // roll rate (the pull loops)
        }
        P("Left stabilator shot off, full pull 800 km/h: nz %.1f  max roll rate %.1f deg/s\n", nzpk, phipk);
        ed_fm_release();
    }
    {
        Sim s; s.init(6000, 250, rad(3)); throttle(0.8); setFcs(0);
        ed_fm_on_planned_failure("ENG_L");
        for (int k = 0; s.t < 6; ++k) s.step();
        P("Failure ENG_L, 6 s: thrust L %.0f N  R %.0f N\n", offline::thrust(0), offline::thrust(1));
        ed_fm_release();
    }
    // Windmilling (EN-6): both engines cut at 6 km / M0.8, then a windmill air start (no APU) low and fast.
    {
        Sim s; s.init(6000, 0.8 * 316, rad(2)); throttle(0.6); setFcs(0);
        Param("ENG_FUEL_CUT_L").set(1); Param("ENG_FUEL_CUT_R").set(1);
        for (int k = 0; s.t < 40; ++k) s.step();
        P("Windmill both engines out, 6 km M0.8, 40 s: N2 %.0f %%  hydraulics %.2f\n", offline::n2(0) * 100, offline::hydAvail());
        Param("ENG_FUEL_CUT_L").set(0); Param("ENG_FUEL_CUT_R").set(0);
        ed_fm_release();
        Sim a; a.init(1500, 0.85 * 336, rad(1)); throttle(0.3); setFcs(0);
        Param("ENG_FUEL_CUT_L").set(1); for (int k = 0; a.t < 20; ++k) a.step();
        Param("ENG_FUEL_CUT_L").set(0); Param("ENG_FUEL_CUT_R").set(1);     // right out too: no cross-bleed
        for (int k = 0; a.t < 22; ++k) a.step();
        cmd(311, 1); for (int k = 0; a.t < 60; ++k) a.step();
        P("Windmill air start 1.5 km M0.85 (no APU, no cross-bleed): left engine state %d (3 = running)  N2 %.0f %%\n",
          offline::engState(0), offline::n2(0) * 100);
        Param("ENG_FUEL_CUT_R").set(0); ed_fm_release();
    }
    // Drag chute (roadmap FM-12): released at 250 km/h, then a second jet released at 400 km/h (torn off).
    {
        Sim s; s.init(1000, 250 / 3.6, rad(6)); throttle(0.0); setFcs(0);
        for (int k = 0; s.t < 1; ++k) s.step();
        double v0 = s.V(); for (int k = 0; s.t < 3; ++k) s.step(); double dv_clean = v0 - s.V();
        ed_fm_release();
        Sim c; c.init(1000, 250 / 3.6, rad(6)); throttle(0.0); setFcs(0);
        for (int k = 0; c.t < 1; ++k) c.step();
        Param("CHUTE_CMD").set(1); v0 = c.V(); for (int k = 0; c.t < 3; ++k) c.step(); double dv_chute = v0 - c.V();
        P("Drag chute at 250 km/h: speed lost in 2 s %.1f m/s (no chute %.1f m/s)  state %d\n", dv_chute, dv_clean, offline::chute());
        Param("CHUTE_CMD").set(0); ed_fm_release();
        Sim t; t.init(1000, 400 / 3.6, rad(3)); throttle(0.0);
        Param("CHUTE_CMD").set(1); for (int k = 0; t.t < 1; ++k) t.step();
        P("Drag chute at 400 km/h: state %d (2 = torn off)\n", offline::chute());
        Param("CHUTE_CMD").set(0); ed_fm_release();
    }
    // 0.7.0 systems: joystick axes, engine fire, fuel dump, hydraulic systems, emergency gear, probe
    P("\n== Axes and systems ==\n");
    {
        { Sim h; h.init(3000, 200, rad(3), 0, rad(87)); h.step(); P("Heading 087 in the cockpit: %.1f\n", deg(offline::heading())); }
        Sim s; s.init(3000, 200, rad(3)); throttle(0.7); setFcs(0);
        cmd(2001, 0.4f); cmd(2002, -0.3f); cmd(2003, 0.2f); s.step();
        P("Axes: pitch %.2f  roll %.2f  yaw %.2f\n", offline::stickP(), offline::stickR(), offline::pedal());
        cmd(2001, 0); cmd(2002, 0); cmd(2003, 0); cmd(3205, -1); cmd(3206, 1); s.step();
        P("Split rudder axes, right pedal down: yaw %.2f\n", offline::pedal());
        cmd(3202, 1); cmd(3203, -1);
        P("Toe brake left: L %.2f  R %.2f\n", ed_fm_get_param(ED_FM_SUSPENSION_1_RELATIVE_BRAKE_MOMENT), ed_fm_get_param(ED_FM_SUSPENSION_2_RELATIVE_BRAKE_MOMENT));
        ed_fm_release();
    }
    {
        Sim s; s.init(6000, 250, rad(3)); throttle(0.8); setFcs(0); ed_fm_on_planned_failure("FIRE_L");
        for (int k = 0; s.t < 5; ++k) s.step();
        bool burning = offline::fire(0); Param("FIRE_HANDLE_L").set(1);
        for (int k = 0; s.t < 30; ++k) s.step();
        P("Fire L, handle at 5 s: burning before %d after %d  thrust L %.0f N  R %.0f N  hydraulics %.2f\n", burning, offline::fire(0),
          offline::thrust(0), offline::thrust(1), offline::hydAvail());
        Param("FIRE_HANDLE_L").set(0); ed_fm_release();
        Sim n; n.init(6000, 250, rad(3)); throttle(0.8); ed_fm_on_planned_failure("FIRE_L");
        for (int k = 0; n.t < 45; ++k) n.step();
        P("Fire L ignored, 45 s: thrust L %.0f N\n", offline::thrust(0));
        ed_fm_release();
    }
    {
        Sim s; s.init(6000, 250, rad(3)); ed_fm_set_internal_fuel(4000); throttle(0.6); Param("FUEL_DUMP_CMD").set(1);
        for (int k = 0; s.t < 20; ++k) s.step();
        P("Fuel dump 20 s from 4000 kg: %.0f kg left\n", offline::fuel());
        for (int k = 0; s.t < 90; ++k) s.step();
        P("Fuel dump closes itself: %.0f kg left\n", offline::fuel());
        Param("FUEL_DUMP_CMD").set(0); ed_fm_release();
    }
    // drop tanks: burnt before the internal fuel, mass reported to DCS where the tank hangs, gone when jettisoned
    {
        Sim s; s.init(6000, 250, rad(3)); ed_fm_unlimited_fuel(false); throttle(0.8);
        auto drain = [](double& out) { double d, x, y, z, a, b, c, t = 0; out = 0; while (ed_fm_change_mass(d, x, y, z, a, b, c)) { t += d; if (std::fabs(z) > 3) out += d; } return t; };
        double out; ed_fm_set_internal_fuel(5000); drain(out);
        ed_fm_set_external_fuel(2, 1700, 0, -0.4, -3.2); ed_fm_set_external_fuel(9, 1700, 0, -0.4, 3.2);
        double in = drain(out); P("Drop tanks: mass reported %.0f kg, at the pylons %.0f kg\n", in, out);
        Param("WPN_ST2_TYPE").set(11); Param("WPN_ST11_TYPE").set(11);
        for (int k = 0; s.t < 20; ++k) s.step();
        double burnt = 3400 - ed_fm_get_external_fuel(), rep = drain(out);
        P("Drop tanks after 20 s: internal %.0f kg, burnt minus reported %.2f kg\n", offline::fuel() - ed_fm_get_external_fuel(), burnt + rep);
        Param("WPN_ST2_TYPE").set(0); double before = ed_fm_get_external_fuel(); s.step();
        P("Left tank jettisoned: share left %.3f\n", ed_fm_get_external_fuel() / before);
        ed_fm_refueling_add_fuel(20000); P("Refuelled: %.0f kg\n", offline::fuel());
        Param("WPN_ST11_TYPE").set(0); ed_fm_release(); ed_fm_unlimited_fuel(true);
    }
    {
        Sim s; s.init(2000, 130, rad(6)); throttle(0.6); ed_fm_on_planned_failure("GEAR"); cmd(431, 1);
        for (int k = 0; s.t < 10; ++k) s.step();
        double jammed = offline::gear(); Param("GEAR_EMERG_CMD").set(1);
        for (int k = 0; s.t < 21; ++k) s.step();
        P("Gear jam: lever %.2f  emergency %.2f\n", jammed, offline::gear());
        Param("GEAR_EMERG_CMD").set(0); ed_fm_release();
        Sim h; h.init(6000, 250, rad(3)); throttle(0.8); ed_fm_on_planned_failure("HYD"); ed_fm_on_planned_failure("HYD2");
        h.step(); P("Both hydraulic systems failed: rate %.2f\n", offline::hydAvail()); ed_fm_release();
    }
    {
        Sim s; s.init(6000, 200, rad(3)); throttle(0.7); s.step();
        double in = ed_fm_get_param(ED_FM_CAN_ACCEPT_FUEL_FROM_TANKER); Param("PROBE_CMD").set(1);
        for (int k = 0; s.t < 6; ++k) s.step();
        P("Probe: accepts fuel stowed %.0f  out %.0f\n", in, ed_fm_get_param(ED_FM_CAN_ACCEPT_FUEL_FROM_TANKER));
        Param("PROBE_CMD").set(0); ed_fm_release();
    }
    setFcs(0);
    fclose(sum);
}
