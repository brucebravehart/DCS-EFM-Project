#pragma once
#include "Common.h"
#include "Data.h"

namespace su57 {

// AL-41F1 (izd. 117) or AL-51F1 (izd. 30) turbofan: start sequence, spool dynamics, afterburner, 3D thrust vectoring.
class Engine {
public:
    enum State { OFF, CRANKING, LIGHTING, RUNNING, FLAMEOUT };
    void update(double dt, double throttle, double mach, double alt_m, double T_amb_K, bool fuel_ok, bool starter_air);
    void startCmd()    { if (state_ == OFF || state_ == FLAMEOUT) state_ = CRANKING; }
    void stopCmd()     { if (state_ != OFF) state_ = OFF; }
    void hotStart(double n2) { state_ = RUNNING; n2_ = n2; ab_ = 0; }
    void coldStart()   { state_ = OFF; n2_ = 0; ab_ = 0; egt_ = -1; }
    void setAL51(bool on)       { k_mil_ = on ? data::al51_mil : 1; k_max_ = on ? data::al51_max : 1; k_sfc_ = on ? data::al51_sfc : 1; }
    void setInlet(double k) { inlet_ = clamp(k, 0, 1); }            // intake ramps off their schedule
    void setIntegrity(double k) { integrity_ = clamp(k, 0, 1); }

    // Thrust vector in std body frame for a nozzle deflected by pitch (+ up-thrust => nose down) / yaw.
    Vec3 thrustVector() const;
    double thrust() const     { return thrust_; }
    double fuelFlow() const   { return ff_; }       // kg/s
    double n2() const         { return n2_; }       // 0..1.1
    double ab() const         { return ab_; }       // 0..1 afterburner stage
    double egt() const        { return egt_; }      // deg C
    double nozzleArea() const { return nozzle_; }   // 0 closed .. 1 fully open (draw arg)
    bool   running() const    { return state_ == RUNNING; }
    State  state() const      { return state_; }
    double windmill() const   { return windmill_; } // N2 the airflow alone would turn the core at

    double tvc_pitch = 0, tvc_yaw = 0;              // nozzle deflection, rad (set by FCS)
private:
    State state_ = OFF;
    double windmill_ = 0;
    double n2_ = 0, ab_ = 0, ab_delay_ = 0, thrust_ = 0, ff_ = 0, egt_ = 15, nozzle_ = 0.5, integrity_ = 1, inlet_ = 1;
    double k_mil_ = 1, k_max_ = 1, k_sfc_ = 1;      // AL-51F1 against AL-41F1
};

} // namespace su57
