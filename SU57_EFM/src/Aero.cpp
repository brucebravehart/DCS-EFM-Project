// Component-buildup aerodynamics with Goman-Khrabrov dynamic separation on each half-wing.
// Stall, CLmax, post-stall lift/drag, hysteresis, wing drop and autorotation all come from
// the flow-attachment states xL/xR; nothing is scripted. Stall speed therefore rises with
// load factor exactly as Vs(n) = Vs1*sqrt(n), because n just sets the CL the wing must make.
#include "Aero.h"
#include "Data.h"

namespace su57 {
using namespace data;

namespace {
struct HalfWing { double CL, CD, kx; };

// Kirchhoff/Polhamus half-wing: attached potential + vortex lift, blending to flat plate as x->0.
HalfWing halfWing(double alpha, double x, double mach, double flap, double levcon) {
    double A = std::fabs(alpha), s = std::sin(A), c = std::cos(A);
    double kx = 0.25 * (1 + std::sqrt(clamp(x, 0, 1))) * (1 + std::sqrt(clamp(x, 0, 1)));
    double cla = CLa(mach);
    double CLpot = cla * s * c;
    double CLv   = Kv(mach) * (1 + 0.3 * levcon) * s * s * c * x;   // vortex bursts with separation
    double CLsep = CN_fp * s * s * c;
    double CL = (CLpot + CLv) * kx + (1 - kx) * CLsep;
    // Leading-edge suction is progressively lost above ~8 deg -> K tends to 1/CLa.
    double sl = smoothstep(rad(8), rad(25), A);
    double K = Kind(mach) + std::max(0.0, 1.0 / cla - Kind(mach)) * sl;
    double CLatt = CLpot * kx;
    double CD = K * CLatt * CLatt + (CLv * kx + (1 - kx) * CLsep) * std::tan(std::min(A, rad(89)));
    CL = sgn(alpha) * CL + dCL_flap * flap * (0.5 + 0.5 * kx) + dCL_levcon * levcon * kx;
    CD += dCD_flap * flap;
    return {CL, CD, kx};
}

double x0(double alpha_deg, double astar) { return 1.0 / (1.0 + std::exp(sep_sigma * (std::fabs(alpha_deg) - astar))); }
} // namespace

AeroOutput Aero::compute(const AeroInput& in, double dt, bool advance) {
    AeroOutput o;
    if (in.V < 1.0) return o;
    const double V = in.V, M = in.mach, qbar = 0.5 * in.rho * V * V;

    // Local half-wing angles from roll rate (right wing descends for p>0).
    double dap = std::atan(in.p * y_half_lift / V);
    double aR = in.alpha + dap, aL = in.alpha - dap;

    double adot = adot_;
    if (advance && dt > 0) {
        adot = clamp((in.alpha - alpha_prev_) / dt, -3.0, 3.0);
        adot_ += (adot - adot_) * std::min(1.0, dt / 0.03);  // light filter
        adot = adot_;
        alpha_prev_ = in.alpha;
    }
    double tc = cbar / V;
    double astar = a_star(M) + in.flap * dastar_flap + in.levcon * dastar_levcon, ddl = in.dlev * dastar_levcon;
    double xL = xL_, xR = xR_;
    if (advance && dt > 0) {
        double tau = std::max(tau1_c * tc, 0.02);
        double lag = tau2_c * tc * adot;
        xL += (x0(deg(aL - lag), astar + ddl - wing_bias_deg) - xL) * std::min(1.0, dt / tau);
        xR += (x0(deg(aR - lag), astar - ddl) - xR) * std::min(1.0, dt / tau);
        xL_ = xL; xR_ = xR;
    }
    HalfWing L = halfWing(aL, xL, M, in.flap, in.levcon + in.dlev), R = halfWing(aR, xR, M, in.flap, in.levcon - in.dlev);
    L.CL *= in.wingL; R.CL *= in.wingR; L.CD *= 0.5 + 0.5 * in.wingL; R.CD *= 0.5 + 0.5 * in.wingR;
    double kx = 0.5 * (L.kx + R.kx);
    double A = std::fabs(in.alpha);
    double ctrl = ctrl_mach(M) * in.tail;

    // Ground effect on lift and induced drag (Wieselsberger-type).
    double hb = 16.0 * std::max(in.h_agl, 0.5) / b, phi = hb * hb / (1 + hb * hb);

    double CLw = 0.5 * (L.CL + R.CL);
    double CL = CLw * (1 + 0.10 * (1 - phi)) + CL_dh * in.dh * ctrl;
    double CDi = 0.5 * (L.CD + R.CD) * (0.4 + 0.6 * phi);
    double CD = CD0(M) + CDi + dCD_gear * in.gear + dCD_bays * in.bays + dCD_airbrake * in.airbrake
              + in.store_cd + 0.25 * in.dh * in.dh + 0.15 * in.dr * in.dr;

    double pb = in.p * b / (2 * V), rb = in.r * b / (2 * V), qc = in.q * cbar / (2 * V);
    double fin = 1.0 - 0.6 * smoothstep(rad(25), rad(50), A);   // fins blanketed at high alpha
    double Cm = Cm0 + dCm_levcon * in.levcon + Cm_dh * in.dh * ctrl + Cmq * qc - 1.5 * adot * cbar / (2 * V)
              + Cm_sep * (1 - kx) / 0.75 * std::sin(2 * A) * sgn(in.alpha);
    double CY = CYb * in.beta + CY_dr * in.dr * ctrl * fin;
    double Cl = Clb(deg(A)) * ctrl * in.beta + Clp_body * pb + Clr * rb
              + Cl_da * in.da * ctrl * (0.3 + 0.7 * kx) + Cl_dhd * in.dhd * ctrl + Cl_dr * in.dr * fin
              + 0.5 * (L.CL - R.CL) * y_half_lift / b;
    double Cn = Cnb(M, deg(A)) * in.beta + Cnr * rb * fin + Cnp * pb + Cn_da * in.da + Cn_dr * in.dr * ctrl * fin
              + 0.5 * (R.CD - L.CD) * y_half_lift / b;

    double ca = std::cos(in.alpha), sa = std::sin(in.alpha), cb = std::cos(in.beta), sb = std::sin(in.beta);
    double qS = qbar * S;
    o.F = Vec3((-CD * ca * cb + CL * sa) * qS, (CY - CD * sb) * qS, (-CD * sa * cb - CL * ca) * qS);
    Vec3 np(x_np(M), 0.0, -ref_y);                      // DCS(x,y,z)->std(x,z,-y); np on centreline
    o.M = Vec3(Cl * qS * b, Cm * qS * cbar, Cn * qS * b) + cross(np - in.cg, o.F);
    o.CL = CL; o.CD = CD; o.Cm = Cm; o.x_sep = 0.5 * (xL + xR);
    o.buffet = clamp((1 - kx) / 0.75 + 0.6 * smoothstep(rad(14), rad(28), A) * (M < 1.0 ? 1 : 0.3), 0, 1)
             * clamp(qbar / 15000.0, 0.1, 1.0);
    return o;
}

ControlPower Aero::controlPower(const AeroInput& in) const {
    double qbar = 0.5 * in.rho * in.V * in.V, qS = qbar * S, ctrl = ctrl_mach(in.mach) * in.tail;
    double A = std::fabs(in.alpha), fin = 1.0 - 0.6 * smoothstep(rad(25), rad(50), A);
    double kx = 0.25 * (1 + std::sqrt(0.5 * (xL_ + xR_))) * (1 + std::sqrt(0.5 * (xL_ + xR_)));
    return {Cm_dh * ctrl * qS * cbar, Cl_da * ctrl * (0.3 + 0.7 * kx) * qS * b, Cl_dhd * ctrl * qS * b,
            Cn_dr * ctrl * fin * qS * b, Cn_da * qS * b, Cl_dr * fin * qS * b};
}

} // namespace su57
