#pragma once
// Missile approach warning, data link and IRST through DCS's own sensor and radio code (Native.cpp).
#include "Contacts.h"

namespace su57 { namespace native {
struct Own { Dir pos, vel; Axes body; };     // DCS world frame
void update(const Own& own);     // every flight-model step; does its work every 0.05 .. 0.1 s of model time
void release();                  // aircraft gone or a new spawn: hand everything back to DCS
}} // namespace su57::native
