#!/bin/sh
# Builds and runs the offline FM harness (Linux/macOS/WSL, g++ >= 9).
cd "$(dirname "$0")"
g++ -std=c++17 -O2 -DSU57_OFFLINE -o fmsim sim.cpp ../../src/Aero.cpp ../../src/Engine.cpp ../../src/FCS.cpp ../../src/EFM.cpp && ./fmsim
