// Weapon bay doors of AI aircraft (roadmap ME-11), through DCS's documented object interface (API/include/
// ed_object_access.h). The flight model and the cockpit only exist in the player's jet; an AI Su-57 fired through closed
// doors. Every bay station has a draw argument that says "loaded" (SU57.lua); when one changes, its bay opens for a moment.
#include <algorithm>
#include <cstddef>
#include <cstdint>
#include "../ed_api/ed_object_access.h"

namespace {
const ed_object_api_entry* api = nullptr;
constexpr int kFirst = 331, kStations = 6, kPlayer = 337;      // stations 4 .. 9; side bays are 4 and 9
constexpr int kDoors = 3, kDoor[kDoors] = {26, 338, 27};       // front main bay, rear main bay, side bays
constexpr int kBay[kStations] = {2, 0, 1, 1, 0, 2};            // which of them each station uses
constexpr double kOpen = 0.35, kHold = 1.8, kClose = 0.9;      // s
struct Doors { float loaded[kStations]; double born, fired[kDoors] = {-1e9, -1e9, -1e9}; bool started = false, shown[kDoors] = {false, false, false}; };
}

extern "C" {
__declspec(dllexport) void ed_setup_object_api(const ed_object_api_entry* a) { api = a; }
__declspec(dllexport) void ed_on_object_create(ED_OBJECT_HANDLE, uint64_t& cookie) { cookie = reinterpret_cast<uint64_t>(new Doors); }
__declspec(dllexport) void ed_on_object_destroy(ED_OBJECT_HANDLE, uint64_t& cookie) { delete reinterpret_cast<Doors*>(cookie); cookie = 0; }
__declspec(dllexport) void ed_on_object_simulate(ED_OBJECT_HANDLE h, uint64_t& cookie, double t) {
    auto* d = reinterpret_cast<Doors*>(cookie);
    if (!d || !h || !api || !api->ed_get_object_args || !api->ed_set_single_arg) return;
    ed_object_args a = api->ed_get_object_args(h);
    if (!a.data || a.size <= (size_t)kPlayer || a.data[kPlayer] > 0.5f) return;       // the player's jet works its own doors
    const float* now = a.data + kFirst;
    if (!d->started || t < d->born) { d->started = true; d->born = t; std::copy(now, now + kStations, d->loaded); return; }
    for (int i = 0; i < kStations; ++i) {
        if (now[i] == d->loaded[i]) continue;
        d->loaded[i] = now[i];
        if (t - d->born > 5) d->fired[kBay[i]] = t;              // the first seconds are loading
    }
    for (int b = 0; b < kDoors; ++b) {
        double s = t - d->fired[b];
        double v = s < 0 ? 0 : s < kOpen ? s / kOpen : s < kOpen + kHold ? 1 : 1 - (s - kOpen - kHold) / kClose;
        if (v > 0) { api->ed_set_single_arg(h, kDoor[b], (float)v); d->shown[b] = true; }
        else if (d->shown[b]) { api->ed_set_single_arg(h, kDoor[b], 0.f); d->shown[b] = false; }
    }
}
}
