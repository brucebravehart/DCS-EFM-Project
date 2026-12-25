// Offline test of the parts of the native sensors that need no DCS: fault guard, missile filter, link picture, IRST memory.
#include "../../src/Contacts.h"
#include "../../src/Host.h"
#include <cstdio>
using namespace su57;
static int bad = 0;
static void check(bool ok, const char* what) { std::printf("%s %s\n", ok ? "ok  " : "FAIL", what); bad += !ok; }
static volatile int sink;

// Fault with many registers in use; everything the caller holds must survive.
__attribute__((noinline)) static double work(double a, double b, double c, int n, bool fault) {
    double x = a * 1.5, y = b * 2.5, z = c * 3.5; long i = n * 3L, j = n * 5L, k = n * 7L;
    bool ok = host::guarded([&] { if (fault) { volatile int* p = reinterpret_cast<volatile int*>(8); sink = *p; } });
    if (ok == fault) return -1;
    return x + y + z + i + j + k;
}
// A missile starting at rel with velocity v relative to us; time of the first threat report, -1 = never.
static double firstThreat(Dir rel, Dir v, double secs, double* cleared = nullptr) {
    MissileFilter f; double first = -1;
    for (double t = 10; t < 10 + secs; t += 0.05) {
        f.feed(7, t, rel + v * (t - 10)); f.expire(t);
        bool thr = !f.tracks().empty() && f.tracks().begin()->second.threat;
        if (thr && first < 0) first = t - 10;
        if (cleared) { if (thr) *cleared = -1; else if (first >= 0 && *cleared < 0) *cleared = t - 10; }
    }
    return first;
}
int main() {
    for (int i = 1; i < 200; ++i) for (bool f : {false, true})
        if (std::fabs(work(i, i + 1, i + 2, i, f) - (i * 1.5 + (i + 1) * 2.5 + (i + 2) * 3.5 + i * 15)) > 1e-9) { check(false, "values survive a contained fault"); i = 999; break; }
    check(!host::guarded([] { sink = *reinterpret_cast<volatile int*>(16); }), "access violation is contained");
    check(host::guarded([] { sink = 1; }), "the guard works again afterwards");
    bool caught = false;
    try { throw 1; } catch (int) { caught = true; }
    check(caught, "C++ exceptions still work with the handler installed");
    check(!host::readable(nullptr, 8) && host::readable(&bad, 4), "readable()");

    double t = firstThreat({20000, 0, 0}, {-900, 0, 0}, 15);
    check(t >= 0 && t < 0.5, "missile coming head-on is a threat within half a second");
    check(firstThreat({3000, 0, 0}, {600, 50, 0}, 10) < 0, "our own missile flying away is not");
    check(firstThreat({15000, 0, -12000}, {0, 0, 800}, 15) < 0, "missile crossing 15 km ahead is not");
    check(firstThreat({0, -3000, 5000}, {-50, 300, -500}, 8) >= 0, "SAM climbing towards us is");
    double cl = -1; t = firstThreat({5000, 0, 100}, {-900, 0, 0}, 20, &cl);
    check(t >= 0 && cl > 5.5 && cl < 9, "warning ends after the missile has passed");
    MissileFilter gone; for (double x = 0; x < 2; x += 0.05) gone.feed(1, x, {20000 - 900 * x, 0, 0});
    gone.expire(3.5); check(gone.tracks().empty(), "a contact not seen for a second is dropped");

    LinkPicture p; LinkTrack k; k.id = 5; k.sender = 9; k.t = 100; k.pos = {1000, 5000, 0}; k.vel = {200, 0, 0}; p.add(k);
    auto v = p.now(110, {});
    check(v.size() == 1 && std::fabs(v[0].pos.x - 3000) < 1e-6, "link track moves on between reports");
    check(p.now(127, {}).empty(), "link track expires after 26 s");
    k.member = true; k.t = 200; p.add(k); k.member = false; k.sender = 3; k.t = 201; k.pos = {9e5, 0, 0}; p.add(k);
    check(p.now(201, {})[0].member, "own report of a participant is not replaced by somebody else's track");
    for (unsigned i = 100; i < 300; ++i) { k.id = i; k.t = 202; p.add(k); }
    check(p.now(202, {}).size() == LinkPicture::max_tracks, "number of link tracks is limited");

    BearingMemory m; m.see(3, 1.0, ray(0.3, 0.1)); m.project(1.1, Axes{});
    auto& b = m.tracks().begin()->second;
    check(std::fabs(b.az - 0.3) < 1e-9 && std::fabs(b.el - 0.1) < 1e-9, "bearing survives the trip through world axes");
    m.project(4, Axes{}); check(m.tracks().empty(), "IRST track expires");
    double lo = 9, hi = -9, az, el; for (unsigned i = 0; i < 15; ++i) { scanStep(i, az, el); lo = std::min(lo, az); hi = std::max(hi, az); }
    check(std::fabs(lo + hi) < 1e-9 && hi > 0.9, "IRST scan is symmetrical");
    check(irstRange(1) > irstRange(-1) && std::fabs(irstRange(1) - 90000) < 1, "IRST sees a tail further than a nose");
    std::printf("%d problem(s)\n", bad); return bad != 0;
}
