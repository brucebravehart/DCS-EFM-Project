#pragma once
// Su-57 (T-50) data. Sources: open literature (UAC/Sukhoi brochures, Jane's, Gordon "Sukhoi T-50"),
// plus engineering estimates where nothing is published. Estimated values are marked (est).
// Positions are in the DCS model frame (x fwd, y up, z right), metres, origin = model origin.
#include "Common.h"

namespace su57 { namespace data {

// ---- Geometry ----
constexpr double S    = 78.8;   // wing reference area, m^2
constexpr double b    = 14.1;   // span, m
constexpr double cbar = 5.9;    // MAC, m (est)
constexpr double y_half_lift = 0.42 * b / 2; // spanwise centre of lift of one half-wing (elliptic ~0.42)

// ---- Mass (DCS supplies actual mass/CG/inertia; these are for limits & offline harness) ----
constexpr double m_empty   = 18500;  // kg
constexpr double m_nominal = 25000;  // kg, normal take-off
constexpr double m_max     = 35000;  // kg
constexpr double fuel_int  = 10300;  // kg internal

// ---- Limits ----
constexpr double nz_max = 9.0, nz_min = -3.0;
constexpr double mach_max_struct = 2.25;
constexpr double q_max = 95000;      // Pa, ~1450 km/h EAS dynamic pressure limit (est)

// ---- Aerodynamics ----
// Lift-curve slope of the attached-flow potential term, 1/rad, vs Mach.
inline const Table1<8> CLa = {{0, 0.6, 0.85, 0.95, 1.1, 1.4, 1.8, 2.2},
                              {3.03, 3.20, 3.45, 3.55, 3.40, 2.90, 2.35, 2.00}};
// Polhamus-type vortex-lift constant from LERX + LEVCON (multiplies sin^2 a cos a).
inline const Table1<5> Kv  = {{0, 0.8, 1.0, 1.4, 2.0}, {1.75, 1.50, 0.9, 0.4, 0.2}};
// Separation break angle a* (deg) and steepness, vs Mach (clean, slats scheduled).
inline const Table1<7> a_star = {{0, 0.4, 0.6, 0.8, 0.95, 1.2, 2.0}, {33, 33, 30, 26, 20, 17, 15}};
constexpr double sep_sigma = 0.40;   // 1/deg, steepness of x0(a)
constexpr double tau1_c = 6.0;       // separation lag, in units of cbar/V (Goman-Khrabrov)
constexpr double tau2_c = 2.5;       // vortex/flow delay on a-dot, in cbar/V
constexpr double CN_fp = 1.45;       // fully separated normal-force coefficient (flat plate ~1.2-1.8)
constexpr double wing_bias_deg = 0.4;// left wing separates this much earlier: seeds realistic wing drop

// Zero-lift drag, clean (internal carriage), vs Mach.
inline const Table1<11> CD0 = {{0, 0.6, 0.8, 0.9, 0.95, 1.0, 1.1, 1.2, 1.5, 2.0, 2.4},
                               {0.0195, 0.0195, 0.0200, 0.0225, 0.0290, 0.0380, 0.0430, 0.0425, 0.0395, 0.0360, 0.0350}};
// Induced drag factor K (attached flow), vs Mach. 1/(pi e AR) subsonic, supersonic wave-lift growth.
inline const Table1<7> Kind = {{0, 0.8, 0.95, 1.1, 1.5, 2.0, 2.4}, {0.150, 0.152, 0.170, 0.215, 0.280, 0.360, 0.420}};

// Neutral point (x, model frame) vs Mach: ~3% MAC unstable subsonic, strongly stable supersonic.
inline const Table1<7> x_np = {{0, 0.8, 0.9, 1.0, 1.1, 1.5, 2.2}, {0.33, 0.28, 0.15, -0.35, -0.90, -1.30, -1.40}};
constexpr double ref_y = 0.0;
constexpr double Cm0   = 0.010;
constexpr double Cmq   = -4.2;       // pitch damping, per q*cbar/2V (fuselage + tail; wing part is in a-dot)
constexpr double Cm_sep = -0.16;     // nose-down moment once flow is separated (blanketed tail + flat-plate CP aft)

// Lateral-directional (per rad, rates per p*b/2V).
constexpr double CYb  = -0.95;
inline const Table2<4, 5> Cnb = {      // directional stability vs Mach (rows) and alpha deg (cols)
    {0, 0.9, 1.4, 2.2}, {0, 15, 25, 35, 50},
    {{0.130, 0.110, 0.040, -0.060, -0.030},
     {0.140, 0.110, 0.030, -0.060, -0.030},
     {0.085, 0.060, 0.010, -0.060, -0.030},
     {0.045, 0.030, 0.000, -0.060, -0.030}}};
inline const Table1<5> Clb = {{0, 10, 20, 30, 50}, {-0.06, -0.10, -0.15, -0.12, -0.04}}; // vs alpha deg
constexpr double Clp_body = -0.05;   // fuselage/tail roll damping; wing part emerges from half-wing model
constexpr double Clr = 0.12, Cnp = -0.03, Cnr = -0.32;

// Control power (per rad of surface deflection). Mach scaling applied in Aero.cpp.
constexpr double Cm_dh  = 0.85;      // all-moving stabilators, symmetric (positive = nose up)
constexpr double CL_dh  = 0.22;
constexpr double Cl_da  = 0.110;     // flaperons, differential
constexpr double Cl_dhd = 0.070;     // stabilators, differential
constexpr double Cn_da  = -0.010;    // adverse yaw from flaperons
constexpr double Cn_dr  = 0.085;     // all-moving fins
constexpr double Cl_dr  = 0.010;
constexpr double CY_dr  = 0.18;
inline const Table1<6> ctrl_mach = {{0, 0.8, 0.95, 1.2, 1.6, 2.2}, {1.0, 1.0, 0.90, 0.65, 0.50, 0.40}};

// High-lift / config increments.
constexpr double dCL_flap = 0.28, dCD_flap = 0.030, dastar_flap = -3.0; // flaperons at landing (20 deg)
constexpr double dCL_levcon = 0.06, dastar_levcon = 3.0;                  // LEVCON fully scheduled
// Drooped LEVCONs push the nose down, raised ones (take-off run) lift it. They also work against each other in rolls
// at high angle of attack. Estimates; the behaviour follows published descriptions of the aircraft.
constexpr double dCm_levcon = -0.012, levcon_up = -0.25, levcon_diff = 0.25;
constexpr double dCD_gear = 0.028, dCD_bays = 0.012, dCD_airbrake = 0.070;

// ---- Propulsion: 2x AL-41F1 (izd. 117) ----
constexpr double T_mil_sl = 88.3e3;   // N per engine, max dry, SL static
constexpr double T_max_sl = 142.2e3;  // N per engine, full afterburner, SL static
// AL-51F1 (izd. 30), mission-editor option "Engines": published 108 / 167 kN against 93 / 147 kN for the AL-41F1.
// Fuel use: figures between -10 and -20 % are quoted, 15 % taken here. The engine's lower mass is not modelled.
constexpr double al51_mil = 108.0 / 93.0, al51_max = 167.0 / 147.0, al51_sfc = 0.85;
// Thrust lapse vs Mach (rows) and altitude km (cols), relative to SL static.
inline const Table2<8, 6> lapse_mil = {
    {0, 0.4, 0.8, 1.2, 1.6, 2.0, 2.2, 2.5}, {0, 3, 6, 9, 11, 16},
    {{1.00, 0.80, 0.63, 0.48, 0.39, 0.19},
     {0.92, 0.76, 0.61, 0.47, 0.39, 0.19},
     {0.95, 0.80, 0.66, 0.53, 0.44, 0.22},
     {1.05, 0.90, 0.76, 0.63, 0.53, 0.27},
     {1.05, 0.95, 0.82, 0.70, 0.59, 0.30},
     {0.85, 0.82, 0.75, 0.66, 0.56, 0.29},
     {0.70, 0.70, 0.66, 0.59, 0.50, 0.26},
     {0.40, 0.42, 0.42, 0.38, 0.33, 0.17}}};
inline const Table2<8, 6> lapse_max = {
    {0, 0.4, 0.8, 1.2, 1.6, 2.0, 2.2, 2.5}, {0, 3, 6, 9, 11, 16},
    {{1.00, 0.82, 0.65, 0.50, 0.41, 0.20},
     {1.02, 0.84, 0.68, 0.53, 0.43, 0.21},
     {1.15, 0.97, 0.80, 0.64, 0.53, 0.26},
     {1.25, 1.15, 0.97, 0.80, 0.67, 0.33},
     {1.40, 1.33, 1.13, 0.95, 0.80, 0.39},
     {1.32, 1.26, 1.10, 0.92, 0.77, 0.38},
     {1.15, 1.12, 0.99, 0.83, 0.70, 0.34},
     {1.10, 1.05, 0.97, 0.86, 0.75, 0.38}}};
constexpr double tsfc_mil = 1.95e-5;  // kg/(N s) (~0.69 kg/kgf/h)
constexpr double tsfc_ab  = 5.40e-5;  // kg/(N s) (~1.9 kg/kgf/h)
constexpr double n2_idle = 0.66, n2_start_light = 0.22;
constexpr double idle_thrust_frac = 0.03;   // ground idle thrust / max dry thrust (~2.6 kN per engine)
constexpr double tvc_max = rad(15.0), tvc_rate = rad(60.0);
// Share of the moment demand flown by the nozzles in normal flight: pitch and yaw, roll (differential). FCS.cpp
constexpr double tvc_share = 0.55, tvc_share_roll = 0.25;
inline const Vec3 nozzle_L = {-8.60, -0.15, -1.55};
inline const Vec3 nozzle_R = {-8.60, -0.15,  1.55};

// ---- Drag chute (roadmap FM-12): estimates for a ~4.5 m cruciform landing chute in a tail container ----
constexpr double chute_CdS = 14.0;           // m^2, drag area when fully open
constexpr double fuel_dump_rate = 25, fuel_dump_floor = 2500;   // kg/s, kg left when the dump valve closes (est.)
constexpr double chute_v_tear = 330 / 3.6;   // m/s TAS: above this the chute is torn off
constexpr double chute_open_s = 1.2;         // s from release to fully open
inline const Vec3 chute_attach = {-10.2, 0.25, 0.0};   // DCS frame, between the engine nozzles

// ---- Autopilot (roadmap FM-7) ----
constexpr double ap_alt_gain = 0.12;         // 1/s, altitude error -> vertical speed command
constexpr double ap_vs_max = 12.0;           // m/s
constexpr double ap_trk_gain = 0.25;         // 1/s, course error -> turn rate (route and approach modes)
constexpr double ap_bank_route = 45.0, ap_bank_appr = 30.0;   // deg, bank limits of those modes
constexpr double ap_vs_route = 25.0;         // m/s, climb / descent limit on the route
constexpr double ap_min_agl = 150.0;         // m, the route mode climbs below this height above the ground
constexpr double ap_decision_h = 60.0;       // m above the ground: the approach mode hands the jet back
constexpr double at_max = 0.80;              // auto-throttle: full dry thrust, never the afterburner
constexpr double at_kp = 0.045, at_ki = 0.006, at_kd = 0.10;   // per m/s, per m, per m/s2
constexpr double at_lever_out = 0.10;        // lever movement that disengages the auto-throttle
constexpr double ap_stick_out = 0.12;        // stick deflection that disengages the autopilot

// ---- Fuel tanks (kg capacity, DCS-frame position). Sum = fuel_int. ----
struct TankDef { const char* name; double cap; Vec3 pos; };
inline const TankDef tanks[] = {
    {"FWD",    2900, {  2.6, 0.30,  0.0}},
    {"CENTER", 3600, {  0.0, 0.20,  0.0}},
    {"AFT",    1600, { -2.8, 0.25,  0.0}},
    {"WING_L", 1100, { -0.6, 0.05, -2.6}},
    {"WING_R", 1100, { -0.6, 0.05,  2.6}},
};
constexpr int n_tanks = 5;

}} // namespace su57::data
