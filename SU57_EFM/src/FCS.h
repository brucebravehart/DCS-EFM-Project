#pragma once
#include "Common.h"
#include "Aero.h"

namespace su57 {

// KSU-50 style fly-by-wire, implemented as nonlinear dynamic inversion (NDI):
// outer loops turn pilot inputs into body-rate commands; the inner loop inverts the
// onboard aero model to get the moment needed, then allocates it to surfaces and TVC.
enum class FcsMode { NORMAL = 0, OVERRIDE = 1, DIRECT = 2 };

struct FcsInput {
    double stick_pitch = 0, stick_roll = 0, pedals = 0, pitch_trim = 0, roll_trim = 0, yaw_trim = 0; // -1..1
    double alpha = 0, beta = 0, p = 0, q = 0, r = 0, nz = 1, ny = 0, V = 0, mach = 0, qbar = 0;
    double theta = 0, phi = 0, mass = 25000, alt = 0;
    Vec3 inertia{45000, 260000, 290000};   // std: Ixx roll, Iyy pitch, Izz yaw
    Vec3 cg;                               // std frame
    bool wow = false, gear_down = false, flap_switch = false, airbrake = false, hydraulics = true;
    bool tvc_enabled = true;               // cockpit TVC switch (FCS_TVC_OFF = 1 turns it off)
    FcsMode mode = FcsMode::NORMAL;
    Vec3 M_free;                           // aero+thrust moment with zero control deflection (std)
    ControlPower cp{};
    double thrust_L = 0, thrust_R = 0;     // N
    double hyd_rate = 1;                   // actuator rate factor: 1 both hydraulic systems, 0.5 one failed
    // Autopilot (roadmap FM-7, EFM.cpp): when ap is set the pilot's stick is replaced by a load-factor and a
    // roll-rate command; all protections (AoA / g limiter) stay in the loop.
    bool ap = false; double ap_nz = 1, ap_p = 0;
    // Damaged surfaces (FM-5): rolling moment per rad of symmetric stabilator / flap that one-sided damage leaves
    // (EFM.cpp). The roll allocation cancels it, as surface monitoring in a real FBW does.
    double roll_per_dh = 0, roll_per_flap = 0;
};

struct FcsOutput {
    double dh = 0, dhd = 0, da = 0, dr = 0;      // effective deflections, rad
    double stab_L = 0, stab_R = 0, flaperon_L = 0, flaperon_R = 0, fin_L = 0, fin_R = 0; // physical, rad
    double tvc_pL = 0, tvc_pR = 0, tvc_yL = 0, tvc_yR = 0;
    double flap = 0, levcon = 0, airbrake = 0;   // 0..1
    double levcon_L = 0, levcon_R = 0;           // levcon_up (raised) .. 0 .. 1 (drooped); levcon = their mean
    double alpha_limit = 0, nz_cmd = 1;
    bool limiter_active = false;
};

class FCS {
public:
    FCS();
    FcsOutput update(const FcsInput& in, double dt);
    void reset() { iq_ = inz_ = 0; nzf_ = 1; for (auto* a : acts_) a->pos = 0; }
private:
    double iq_ = 0, inz_ = 0, nzf_ = 1;
    Actuator stabL_, stabR_, flpL_, flpR_, finL_, finR_, tpL_, tpR_, tyL_, tyR_, levL_, levR_;
    Actuator* acts_[12];
};

} // namespace su57
