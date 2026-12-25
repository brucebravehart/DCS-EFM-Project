#pragma once
// Track keeping for the missile warning, the data link and the IRST. Pure maths on numbers, no DCS access, so
// tools/check/native_test.py runs it offline. Frame: DCS world axes x north, y up, z east, metres, seconds.
#include <algorithm>
#include <cmath>
#include <map>
#include <vector>

namespace su57 {

struct Dir { double x = 0, y = 0, z = 0; };
inline Dir operator-(const Dir& a, const Dir& b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
inline Dir operator+(const Dir& a, const Dir& b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
inline Dir operator*(const Dir& a, double k) { return {a.x * k, a.y * k, a.z * k}; }
inline double dot(const Dir& a, const Dir& b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
inline double len(const Dir& a) { return std::sqrt(dot(a, a)); }

// ------------------------------------------------------------------ missile approach warning
// The sensor reports every rocket motor it sees, ours and those flying at others included. One is a threat when its
// measured path comes close to us soon: closing, closest approach within horizon_s, miss distance small for its range.
class MissileFilter {
public:
    static constexpr double horizon_s = 60, hold_s = 4, lost_s = 1, min_step_s = 0.1, closing_min = 40;
    struct Track {
        Dir pos;                       // relative to us
        double t = 0, seen = 0;        // last measurement used / last seen
        double closing = 0, tgo = -1;  // m/s, s to the closest approach
        double threat_until = -1;
        int good = 0, opening = 0;     // measurements in a row that approach / move away
        bool threat = false;
    };

    void feed(unsigned id, double t, const Dir& rel) {
        auto it = tracks_.find(id);
        if (it == tracks_.end() || t < it->second.seen || t - it->second.seen > lost_s) {
            Track n; n.pos = rel; n.t = n.seen = t; tracks_[id] = n;
            return;
        }
        Track& k = it->second;
        k.seen = t;
        double dt = t - k.t;
        if (dt < min_step_s) return;
        Dir v = (rel - k.pos) * (1 / dt);
        double r = std::max(1.0, len(rel)), v2 = dot(v, v);
        k.closing = -dot(rel, v) / r;
        k.tgo = v2 > 1 ? -dot(rel, v) / v2 : -1;
        double miss = k.tgo > 0 ? len(rel + v * k.tgo) : r;
        k.pos = rel; k.t = t;
        // A lofted or manoeuvring missile does not point at us all the way: allow a quarter of the range.
        bool coming = k.closing > closing_min && k.tgo > 0 && k.tgo <= horizon_s && miss < std::max(1500.0, 0.25 * r);
        k.good = coming ? k.good + 1 : 0;
        k.opening = k.closing < -closing_min ? k.opening + 1 : 0;
        if (k.good >= 2) k.threat_until = t + hold_s;
        if (k.opening >= 8) k.threat_until = -1;             // has passed us or turned away for good
        k.threat = t <= k.threat_until;
    }
    void expire(double now) {
        for (auto it = tracks_.begin(); it != tracks_.end();) {
            it->second.threat = now <= it->second.threat_until;
            if (now - it->second.seen > lost_s || now + 0.05 < it->second.seen) it = tracks_.erase(it); else ++it;
        }
    }
    void clear() { tracks_.clear(); }
    const std::map<unsigned, Track>& tracks() const { return tracks_; }
private:
    std::map<unsigned, Track> tracks_;
};

// ------------------------------------------------------------------ data link
struct LinkTrack {
    unsigned id = 0, sender = 0;
    double t = 0;                      // received
    Dir pos, vel;
    int side = 0;                      // 1 friend, 2 hostile, 0 unknown
    bool member = false;               // the sender's own position report
};
class LinkPicture {
public:
    static constexpr double life_s = 26;                      // reports come about every 12 s: one may be missed
    static constexpr std::size_t max_tracks = 64;
    void add(const LinkTrack& k) {
        auto it = m_.find(k.id);
        // a participant knows its own position best: another reporter's track does not replace a live one
        if (it != m_.end() && it->second.member && !k.member && k.t - it->second.t < life_s / 2) return;
        if (it == m_.end() && m_.size() >= max_tracks) {
            auto old = std::min_element(m_.begin(), m_.end(), [](auto& a, auto& b) { return a.second.t < b.second.t; });
            m_.erase(old);
        }
        m_[k.id] = k;
    }
    // Live tracks moved on to `now`, nearest first.
    std::vector<LinkTrack> now(double now, const Dir& own) {
        std::vector<LinkTrack> out;
        for (auto it = m_.begin(); it != m_.end();) {
            double age = now - it->second.t;
            if (age > life_s || age < -0.05) { it = m_.erase(it); continue; }
            LinkTrack k = it->second; k.pos = k.pos + k.vel * age; out.push_back(k); ++it;
        }
        std::sort(out.begin(), out.end(), [&](const LinkTrack& a, const LinkTrack& b) { return len(a.pos - own) < len(b.pos - own); });
        return out;
    }
    void clear() { m_.clear(); }
private:
    std::map<unsigned, LinkTrack> m_;
};

// ------------------------------------------------------------------ IRST: bearings only
struct Axes { Dir f{1, 0, 0}, u{0, 1, 0}, r{0, 0, 1}; };
inline Dir toWorld(const Axes& a, const Dir& v) { return a.f * v.x + a.u * v.y + a.r * v.z; }
inline Dir toBody(const Axes& a, const Dir& v) { return {dot(a.f, v), dot(a.u, v), dot(a.r, v)}; }
inline Dir ray(double az, double el) { return {std::cos(el) * std::cos(az), std::sin(el), std::cos(el) * std::sin(az)}; }   // az + right

class BearingMemory {
public:
    static constexpr double life_s = 2.5;
    static constexpr std::size_t slots = 16;
    struct Track { unsigned number = 0; double t = 0; Dir world; double az = 0, el = 0; };
    void see(unsigned id, double t, const Dir& world) {
        auto it = m_.find(id);
        if (it == m_.end()) {
            if (m_.size() >= slots) return;
            it = m_.emplace(id, Track()).first;
            it->second.number = next_ = next_ % 99 + 1;
        }
        it->second.t = t; it->second.world = world;
    }
    void project(double now, const Axes& body) {
        for (auto it = m_.begin(); it != m_.end();) {
            if (now - it->second.t > life_s || now + 0.05 < it->second.t) { it = m_.erase(it); continue; }
            Dir b = toBody(body, it->second.world);
            it->second.az = std::atan2(b.z, b.x); it->second.el = std::atan2(b.y, std::hypot(b.x, b.z)); ++it;
        }
    }
    const std::map<unsigned, Track>& tracks() const { return m_; }
    void clear() { m_.clear(); }
private:
    std::map<unsigned, Track> m_;
    unsigned next_ = 0;
};
// Search pattern: 5 columns x 3 rows of a 16 deg half-angle beam, 0.1 s each: +-66 deg by -24 .. +48 deg in 1.5 s.
inline void scanStep(unsigned n, double& az, double& el) {
    static const double d = 3.14159265358979 / 180;
    int row = (n / 5) % 3, col = n % 5;
    if (row % 2) col = 4 - col;
    az = (-52 + 26 * col) * d; el = (-10 + 22 * row) * d;
}
// How far an infrared sensor of the class sees a fighter (m): 90 km from behind, 35 km head-on (published for the
// OLS-35). aspect_cos: +1 flying straight away from us, -1 nose-on.
inline double irstRange(double aspect_cos) { return 35000 + 55000 * (1 + std::max(-1.0, std::min(1.0, aspect_cos))) / 2; }

} // namespace su57
