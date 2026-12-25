#pragma once
// Written by tools/native/dcs_build.py --update; do not edit. The DCS build Native.cpp was checked against.
#include <cstddef>
#include <cstdint>
namespace su57 { namespace build {
constexpr const char* kVersion = "2.9.34.31370";
struct Image { const wchar_t* name; std::uint32_t stamp, size; };
constexpr Image kCockpitBase{L"CockpitBase.dll", 0x6b214e7a, 0x68f000}, kWorldGeneral{L"WorldGeneral.dll", 0x6b228b4d, 0x1271000}, kWorld{L"World.dll", 0x6b1c53cf, 0x14000}, kEdCore{L"edCore.dll", 0x6b1c53c6, 0xaad000}, kWRadio{L"wRadio.dll", 0x6b214cec, 0x153000};
constexpr std::size_t kMallocSlot = 0x5394b0, kFreeSlot = 0x5394a0, kContactTable = 0x557908,
                      kContactDtor = 0x424230, kFindObject = 0x2fea10;
}}
