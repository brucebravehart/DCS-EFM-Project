#include "Engine.h"
#include "Data.h"

namespace su57 {
using namespace data;

// throttle: 0 idle .. 0.8 MIL (detent) .. 1.0 full afterburner.
void Engine::update(double dt, double throttle, double mach, double alt_m, double T_amb_K, bool fuel_ok, bool starter_air) {
    double T_amb_C = T_amb_K - 273.15;
    if (!fuel_ok && (state_ == RUNNING || state_ == LIGHTING)) state_ = FLAMEOUT;

    double n2_target = 0, rate_up = 0.08, rate_dn = 0.10;
    switch (state_) {
    case OFF: case FLAMEOUT:
        // Windmilling: ram air keeps the core turning in flight.
        n2_target = clamp(mach * 0.25, 0, 0.30); rate_dn = 0.04; break;
    case CRANKING:   // air turbine starter from the APU spins core to light-off speed
        if (!starter_air) { state_ = OFF; break; }
        n2_target = 0.26; rate_up = 0.025;
        if (n2_ >= n2_start_light) state_ = LIGHTING;
        break;
    case LIGHTING:   // combustion established, accelerate to ground idle
        n2_target = n2_idle; rate_up = 0.020;
        if (n2_ >= n2_idle - 0.005) state_ = RUNNING;
        break;
    case RUNNING: {
        double pla = clamp(throttle / 0.8, 0, 1);
        n2_target = n2_idle + (1.0 - n2_idle) * pla;
        // Spool rate is slow near idle, fast near MIL (idle->MIL ~4.5 s, MIL->idle ~3.5 s).
        rate_up = 0.04 + 0.16 * n2_; rate_dn = 0.12;
        break; }
    }
    double dn = n2_target - n2_;
    n2_ += clamp(dn, -rate_dn * dt, rate_up * dt) * (std::fabs(dn) < 0.01 ? std::min(1.0, dt * 5) : 1.0);
    n2_ = clamp(n2_, 0, 1.03);

    // Afterburner: lights ~0.7 s after the detent at >= 97% N2, then stages up/down.
    double ab_cmd = (state_ == RUNNING && throttle > 0.81 && n2_ > 0.97) ? (throttle - 0.8) / 0.2 : 0;
    ab_delay_ = ab_cmd > 0 ? ab_delay_ + dt : 0;
    if (ab_delay_ < 0.7 && ab_ < 0.01) ab_cmd = 0;
    ab_ = rateLimit(ab_, clamp(ab_cmd, 0, 1), ab_cmd > ab_ ? 0.6 : 1.5, dt);

    double h_km = alt_m / 1000.0;
    double lm = lapse_mil(mach, h_km), lx = lapse_max(mach, h_km);
    double run = (state_ == RUNNING || state_ == LIGHTING) ? 1.0 : 0.0;
    double nf = clamp((n2_ - 0.5) / 0.5, 0, 1);
    // Dry thrust from idle (idle_thrust_frac of MIL) to MIL. The old curve, 0.04 + 0.96 * nf^2.6, gave ~9% at
    // idle (nf = 0.32): ~16 kN for both engines, more than the wheels' rolling friction (0.04 x ~24 t ~ 9.5 kN),
    // so the jet crept forward with the throttle at idle. Modern turbofans idle at roughly 3% of max dry thrust.
    double ni = clamp((n2_ - n2_idle) / (1.0 - n2_idle), 0, 1);
    double dry = T_mil_sl * lm * (n2_ >= n2_idle ? idle_thrust_frac + (1 - idle_thrust_frac) * std::pow(ni, 1.6)
                                                 : idle_thrust_frac * clamp((n2_ - 0.5) / (n2_idle - 0.5), 0, 1)) * run;
    double wet = (T_max_sl * lx - T_mil_sl * lm) * ab_ * run;
    // Ram drag of a windmilling engine.
    double ram = (1 - run) * 1500.0 * mach * mach * clamp(1 - h_km / 20, 0.1, 1);
    thrust_ = (dry + std::max(wet, 0.0)) * integrity_ - ram;

    double tsfc_scale = 1.0 + 0.32 * mach;
    ff_ = run * ((0.11 + dry * tsfc_mil * tsfc_scale) + std::max(wet, 0.0) * tsfc_ab * tsfc_scale);

    double egt_t = run ? 420 + 380 * std::pow(nf, 1.5) + 120 * ab_ : T_amb_C + 30 * n2_;
    egt_ += (egt_t - egt_) * std::min(1.0, dt / 2.0);
    // Nozzle: open at idle, closes toward MIL, opens again with afterburner.
    double noz_t = run ? clamp(0.55 - 0.45 * nf + 0.9 * ab_, 0, 1) : 0.6;
    nozzle_ += (noz_t - nozzle_) * std::min(1.0, dt / 0.6);
}

Vec3 Engine::thrustVector() const {
    // Positive tvc_pitch tilts the jet down => thrust gets an upward (-z) component => nose-down moment
    // about a CG ahead of the nozzle. FCS uses the same sign convention.
    double T = thrust_;
    return Vec3(T * std::cos(tvc_pitch) * std::cos(tvc_yaw), T * std::sin(tvc_yaw), -T * std::sin(tvc_pitch));
}

} // namespace su57
