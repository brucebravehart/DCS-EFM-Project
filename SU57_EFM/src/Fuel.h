#pragma once
// Five-tank internal fuel system with CG-keeping feed sequence:
// wing tanks first, then FWD/AFT drawn together to hold CG, CENTER (feed tank) last.
#include "Data.h"
#include <vector>

namespace su57 {

struct MassDelta { double dm; Vec3 pos; };   // DCS frame

class Fuel {
public:
    void setTotal(double kg) {                // fill proportionally to capacity
        double f = clamp(kg / data::fuel_int, 0, 1);
        for (int i = 0; i < data::n_tanks; ++i) q_[i] = data::tanks[i].cap * f;
    }
    double total() const { double s = 0; for (double v : q_) s += v; return s; }
    double tank(int i) const { return q_[i]; }

    // Draw `kg` of fuel; records mass changes for ed_fm_change_mass.
    void consume(double kg) {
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
        pending_.push_back({kg, data::tanks[i].pos});   // DCS: positive delta_mass = mass removed
    }
    double q_[data::n_tanks] = {};
    std::vector<MassDelta> pending_;
};

} // namespace su57
