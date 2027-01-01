#pragma once
#include "Common.h"

namespace su57 {

struct AeroInput {
    double V = 0, rho = RHO0, mach = 0, alpha = 0, beta = 0;  // rad
    double p = 0, q = 0, r = 0;                                // rad/s, std body
    double h_agl = 1000;                                       // m
    // Surface deflections, rad (sign: positive gives positive std moment)
    double dh = 0, dhd = 0, da = 0, dr = 0;
    // Configuration 0..1
    double flap = 0, levcon = 0, dlev = 0 /* left minus right, half */, gear = 0, bays = 0, airbrake = 0, store_cd = 0;
    double wingL = 1, wingR = 1, tail = 1;                     // damage integrity 0..1
    Vec3 cg;                                                   // std body frame, m
};

struct AeroOutput {
    Vec3 F, M;            // std body forces (N) and moments about CG (N m)
    double CL = 0, CD = 0, Cm = 0;
    double buffet = 0;    // 0..1 separation-driven buffet intensity
    double x_sep = 1;     // mean flow-attachment state (1 attached, 0 separated)
};

// Per-control moment derivatives (N m per rad) for the FCS allocator.
struct ControlPower { double M_dh, L_da, L_dhd, N_dr, N_da, L_dr; };

class Aero {
public:
    // Full evaluation. advance=true integrates the separation state (call once per frame).
    AeroOutput compute(const AeroInput& in, double dt, bool advance);
    ControlPower controlPower(const AeroInput& in) const;
    void reset() { xL_ = xR_ = 1; alpha_prev_ = 0; adot_ = 0; }
    double alphaDot() const { return adot_; }
private:
    double xL_ = 1, xR_ = 1, alpha_prev_ = 0, adot_ = 0;
};

} // namespace su57
