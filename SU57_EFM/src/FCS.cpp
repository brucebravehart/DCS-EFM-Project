#include "FCS.h"
#include "Data.h"

namespace su57 {
using namespace data;

// Physical sign conventions: stab + = trailing edge up, flaperon + = TE down, fin + = TE right.
FCS::FCS()
    : stabL_(rad(-15), rad(20), rad(60)), stabR_(rad(-15), rad(20), rad(60)),
      flpL_(rad(-20), rad(30), rad(80)), flpR_(rad(-20), rad(30), rad(80)),
      finL_(rad(-25), rad(25), rad(90)), finR_(rad(-25), rad(25), rad(90)),
      tpL_(-tvc_max, tvc_max, tvc_rate, 0.05), tpR_(-tvc_max, tvc_max, tvc_rate, 0.05),
      tyL_(-tvc_max, tvc_max, tvc_rate, 0.05), tyR_(-tvc_max, tvc_max, tvc_rate, 0.05),
      levL_(levcon_up, 1, 0.6, 0.1), levR_(levcon_up, 1, 0.6, 0.1),
      acts_{&stabL_, &stabR_, &flpL_, &flpR_, &finL_, &finR_, &tpL_, &tpR_, &tyL_, &tyR_, &levL_, &levR_} {}

FcsOutput FCS::update(const FcsInput& in, double dt) {
    FcsOutput o;
    const double V = std::max(in.V, 20.0), A = in.alpha;
    const double ca = std::max(std::cos(A), 0.3), sa = std::sin(A);
    const bool direct = in.mode == FcsMode::DIRECT;
    const bool ground = in.wow && in.V < 75.0;

    // ---- Configuration scheduling ----
    o.levcon = (1 - smoothstep(0.9, 1.3, in.mach)) * smoothstep(rad(4), rad(24), A);
    if (in.wow && in.V > 25 && in.stick_pitch > 0.1) o.levcon = levcon_up;      // raised to help the nose up on take-off
    double land_flap = (in.flap_switch || in.gear_down) && in.V < 120.0 ? 1.0 : 0.0;
    double man_flap = (1 - smoothstep(0.8, 1.0, in.mach)) * 0.35 * smoothstep(rad(4), rad(14), A);
    o.flap = std::max(land_flap, ground ? 0.0 : man_flap);
    o.airbrake = in.airbrake ? 1.0 : 0.0;

    // ---- Outer loops: pilot command -> body-rate command ----
    double nmax = clamp(nz_max - 2.0 * (in.mass - m_nominal) / 10000.0, 7.0, nz_max);
    double a_lim = in.mode == FcsMode::OVERRIDE ? rad(70)
                 : rad(std::min(in.gear_down ? 20.0 : 26.0, a_star(in.mach) - 3.0));
    o.alpha_limit = direct ? rad(90) : a_lim;

    double cphi = std::cos(in.phi), cth = std::cos(in.theta);
    double nz_ref = cth * (cphi > 0.1 ? clamp(1.0 / cphi, 1.0, 2.0) : 1.0) + in.pitch_trim;
    double sp = in.stick_pitch;
    double nz_cmd = sp >= 0 ? nz_ref + sp * (nmax - nz_ref) : nz_ref + sp * (nz_ref - nz_min);
    if (in.ap && !direct) nz_cmd = clamp(in.ap_nz, 0.0, 3.0);
    nzf_ += (nz_cmd - nzf_) * std::min(1.0, dt / 0.25);   // command prefilter limits g overshoot
    nz_cmd = nzf_; o.nz_cmd = nz_cmd;

    double q_path = G0 * (in.nz - cth * cphi) / V;          // flight-path rate in pitch plane
    double q_cmd;
    if (direct) {
        q_cmd = sp * rad(25) + in.pitch_trim * rad(5);       // plain rate command, no protections
    } else {
        double enz = nz_cmd - in.nz;
        inz_ = clamp(inz_ + enz * dt * (ground ? 0 : 1), -2.0, 2.0);
        q_cmd = G0 * (nz_cmd - cth * cphi) / V + G0 / V * (1.2 * enz + 0.8 * inz_);
        q_cmd = clamp(q_cmd, -rad(40), rad(40));
        double q_hi = q_path + 2.5 * (a_lim - A);           // alpha-dot = q - q_path
        double q_lo = q_path + 2.5 * (rad(-12) - A);
        if (q_cmd > q_hi) { q_cmd = q_hi; o.limiter_active = true; inz_ -= enz * dt; }
        if (q_cmd < q_lo) { q_cmd = q_lo; o.limiter_active = true; }
    }
    double pmax = rad(270) * (1 - 0.75 * smoothstep(rad(15), rad(35), A)) * clamp(in.qbar / 9000.0, 0.35, 1.0);
    if (in.gear_down) pmax = std::min(pmax, rad(140));
    double p_cmd = (in.stick_roll + 0.2 * in.roll_trim) * pmax;
    if (in.ap && !direct) p_cmd = clamp(in.ap_p, -rad(30), rad(30));
    // At high angle of attack the LEVCONs work against each other: more droop holds the vortex, and the lift, on that side.
    double lev_d = direct || ground ? 0 : levcon_diff * smoothstep(rad(15), rad(30), A) * clamp((p_cmd - 0.5 * in.p) / rad(60), -1, 1);
    double beta_cmd = -(in.pedals + 0.3 * in.yaw_trim) * rad(direct ? 12 : 6) * (1 - smoothstep(0.9, 1.4, in.mach) * 0.6);
    // Coordinated, stability-axis roll: solve beta-dot equation for the yaw rate that holds beta_cmd.
    double r_cmd = (in.p * sa + G0 / V * cth * std::sin(in.phi) + G0 * in.ny / V + 2.0 * (in.beta - beta_cmd)) / ca;
    if (direct) r_cmd = 1.5 * (in.beta - beta_cmd) + in.p * sa;  // weak yaw damper only

    // ---- Inner loop: desired angular acceleration ----
    double eq = q_cmd - in.q;
    iq_ = clamp(iq_ + eq * dt * (ground ? 0 : 1), -0.5, 0.5);
    Vec3 wdot(6.0 * (p_cmd - in.p), 5.0 * eq + 2.0 * iq_, 3.5 * (r_cmd - in.r));
    if (ground) { iq_ = inz_ = 0; }

    // ---- Dynamic inversion: M_req = I*wdot + w x Iw - M_free ----
    const Vec3& I = in.inertia;
    Vec3 w(in.p, in.q, in.r), Iw(I.x * w.x, I.y * w.y, I.z * w.z);
    Vec3 Mreq = Vec3(I.x * wdot.x, I.y * wdot.y, I.z * wdot.z) + cross(w, Iw) - in.M_free;

    double arm = in.cg.x - nozzle_L.x, Tsum = std::max(in.thrust_L + in.thrust_R, 0.0);
    bool tvc_ok = !direct && Tsum > 5000 && in.tvc_enabled;
    auto safe = [](double v) { return std::fabs(v) < 1.0 ? (v < 0 ? -1.0 : 1.0) : v; };

    double dh, dhd, da, dr, tvc_p = 0, tvc_d = 0, tvc_y = 0;
    if (ground) {
        dh = sp * rad(18) + in.pitch_trim * rad(4); da = in.stick_roll * rad(20); dhd = 0.5 * da; dr = in.pedals * rad(25);
        // Nozzles follow the stick / pedals on the ground too (pre-flight control check), whenever TVC is on.
        bool tvc_gnd = in.tvc_enabled && !direct;
        tvc_p = tvc_gnd ? -sp * rad(10) : 0;
        tvc_d = tvc_gnd ? (in.cp.L_da < 0 ? -1.0 : 1.0) * in.stick_roll * rad(6) : 0;
        tvc_y = tvc_gnd ? (in.cp.N_dr < 0 ? -1.0 : 1.0) * in.pedals * rad(8) : 0;
    } else {
        // Pitch: stabilators first, residual to TVC.
        // Pitch: TVC takes a fixed share (tvc_share) of the demand, the stabilators the rest, TVC the residual
        // the stabilators cannot reach. Without the share the nozzles never moved in normal flight.
        double Mt = -(Tsum * arm);                                       // pitch / yaw moment per rad of nozzle
        double tp0 = tvc_ok ? clamp(tvc_share * Mreq.y / Mt, -tvc_max, tvc_max) : 0;
        dh = clamp((Mreq.y - Mt * tp0) / safe(in.cp.M_dh), rad(-14), rad(19));
        if (tvc_ok) tvc_p = clamp((Mreq.y - in.cp.M_dh * dh) / Mt, -tvc_max, tvc_max);
        // Roll: flaperons + differential stabs, residual to differential TVC.
        double Leff = in.cp.L_da + 0.5 * in.cp.L_dhd;
        Mreq.x -= in.roll_per_dh * dh + in.roll_per_flap * o.flap * rad(20);   // one-sided surface damage
        // and a small fixed share (tvc_share_roll): the nozzles work against each other in every roll.
        double td0 = tvc_ok ? clamp(tvc_share_roll * Mreq.x / (Tsum * 1.55), -rad(8), rad(8)) : 0;
        da = clamp((Mreq.x - Tsum * 1.55 * td0) / safe(Leff), rad(-20), rad(20)); dhd = 0.5 * da;
        if (tvc_ok) tvc_d = clamp((Mreq.x - Leff * da) / (Tsum * 1.55), -rad(8), rad(8));
        // Yaw: fins, residual to TVC yaw.
        double fin_room = rad(25) - (o.airbrake ? rad(20) : 0);
        double ty0 = tvc_ok ? clamp(tvc_share * (Mreq.z - in.cp.N_da * da) / Mt, -tvc_max, tvc_max) : 0;
        dr = clamp((Mreq.z - in.cp.N_da * da - Mt * ty0) / safe(in.cp.N_dr), -fin_room, fin_room);
        if (tvc_ok) tvc_y = clamp((Mreq.z - in.cp.N_dr * dr - in.cp.N_da * da) / Mt, -tvc_max, tvc_max);
    }

    // ---- Surface mixing + actuators ----
    double rs = in.hydraulics ? in.hyd_rate : 0.0, toe = o.airbrake * rad(20);
    double flap_def = o.flap * rad(20);
    o.stab_L = stabL_.update(dh - dhd, dt, rs);
    o.stab_R = stabR_.update(dh + dhd, dt, rs);
    o.flaperon_L = flpL_.update(flap_def + da, dt, rs);
    o.flaperon_R = flpR_.update(flap_def - da, dt, rs);
    o.fin_L = finL_.update(dr - toe, dt, rs);
    o.fin_R = finR_.update(dr + toe, dt, rs);
    o.tvc_pL = tpL_.update(tvc_p + tvc_d, dt, rs);
    o.tvc_pR = tpR_.update(tvc_p - tvc_d, dt, rs);
    o.tvc_yL = tyL_.update(tvc_y, dt, rs);
    o.tvc_yR = tyR_.update(tvc_y, dt, rs);
    double lev = std::min(o.levcon, 1 - std::fabs(lev_d));      // room for both to move
    o.levcon_L = levL_.update(lev + lev_d, dt, rs);
    o.levcon_R = levR_.update(lev - lev_d, dt, rs);
    o.levcon = 0.5 * (o.levcon_L + o.levcon_R);
    // Effective (aero) deflections from actual surface positions.
    o.dh = 0.5 * (o.stab_L + o.stab_R);
    o.dhd = 0.5 * (o.stab_R - o.stab_L);
    o.da = 0.5 * (o.flaperon_L - o.flaperon_R);
    o.dr = 0.5 * (o.fin_L + o.fin_R);
    return o;
}

} // namespace su57
