#pragma once
// Five-tank internal fuel system with CG-keeping feed sequence: drop tanks first, then the wing tanks, then FWD/AFT
// drawn together to hold CG, CENTER (feed tank) last.
#include "Data.h"
#include <map>
#include <vector>

namespace su57 {

struct MassDelta { double dm; Vec3 pos; };   // DCS frame

class Fuel {
public:
    // Fill proportionally to capacity. The change is reported to DCS too: DCS does not count the internal fuel
    // itself (the 2026-12-11 trace showed 18.6 t with 5.2 t of fuel on board, i.e. empty + gun ammo). The Community
    // A-4E-C does the same (delta = new - previous, previous starting at 0). Also covers refuelling.
    void setTotal(double kg) {
        double f = clamp(kg / data::fuel_int, 0, 1);
        for (int i = 0; i < data::n_tanks; ++i) {
            double d = data::tanks[i].cap * f - q_[i];
            q_[i] += d;
            if (d != 0) pending_.push_back({d, data::tanks[i].pos});
        }
    }
    double internal() const { double s = 0; for (double v : q_) s += v; return s; }
    double external() const { double s = 0; for (auto& e : ext_) s += e.second.kg; return s; }
    double total() const { return internal() + external(); }

    // Drop tanks. DCS names the pylon, the fuel in the tank and its position; like the internal fuel this mass is ours
    // to report (Community A-4E-C). kg = 0: the tank is gone or empty.
    struct Drop { double kg = 0, cap = 0; Vec3 pos; bool seen = false; };
    void setExternal(int station, double kg, const Vec3& pos) {
        Drop& e = ext_[station];
        kg = std::max(kg, 0.0);
        if (kg != e.kg) pending_.push_back({kg - e.kg, e.kg > 0 ? e.pos : pos});
        e.kg = kg; e.cap = kg; e.pos = pos; e.seen = false;
    }
    std::map<int, Drop>& drops() { return ext_; }
    void refuel(double kg) {                               // from the tanker: inside first, then the drop tanks
        double in = std::min(kg, data::fuel_int - internal());
        setTotal(internal() + in); kg -= in;
        for (auto& e : ext_) if (kg > 0) {
            double d = std::min(kg, e.second.cap - e.second.kg);
            if (d > 0) { e.second.kg += d; pending_.push_back({d, e.second.pos}); kg -= d; }
        }
    }
    double tank(int i) const { return q_[i]; }

    // Draw `kg` of fuel; records mass changes for ed_fm_change_mass.
    void consume(double kg) {
        double ext = external(), take = std::min(kg, ext);
        for (auto& e : ext_) if (take > 0 && e.second.kg > 0) {   // evenly
            double d = take * e.second.kg / ext;
            e.second.kg = std::max(0.0, e.second.kg - d); kg -= d;
            pending_.push_back({-d, e.second.pos});
        }
        static const int order[][2] = {{3, 4}, {0, 2}, {1, 1}};
        for (auto& grp : order) {
            if (kg <= 0) break;
            int a = grp[0], c = grp[1];
            double avail = q_[a] + (a != c ? q_[c] : 0);
            if (avail <= 0) continue;
            double take = std::min(kg, avail);
            double fa = a != c ? q_[a] / avail : 1.0;
            draw(a, take * fa);
            if (a != c) draw(c, take * (1 - fa));
            kg -= take;
        }
    }
    bool popDelta(MassDelta& out) {
        if (pending_.empty()) return false;
        out = pending_.back(); pending_.pop_back(); return true;
    }
private:
    void draw(int i, double kg) {
        kg = std::min(kg, q_[i]);
        if (kg <= 0) return;
        q_[i] -= kg;
        // DCS adds delta_mass to the aircraft: burnt fuel is NEGATIVE (Community A-4E-C: new - previous quantity).
        // The ED template returns the consumption as a positive number, which made the jet heavier as it burnt fuel.
        pending_.push_back({-kg, data::tanks[i].pos});
    }
    double q_[data::n_tanks] = {};
    std::map<int, Drop> ext_;
    std::vector<MassDelta> pending_;
};

} // namespace su57
