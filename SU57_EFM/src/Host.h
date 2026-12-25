#pragma once
// Access to DCS's own program code and memory (Native.cpp). MinGW has no __try, so guarded() contains faults with a
// vectored exception handler that is only active while one of our calls runs.
#include <windows.h>
#include <cstdint>
#include <cstring>

namespace su57 { namespace host {

// Runs fn(). Returns false when it faulted (access violation, in-page error, illegal instruction); fn is abandoned
// where it stood, without running destructors.
bool guardedCall(void (*fn)(void*), void* arg);
template <class F> bool guarded(F&& f) { return guardedCall([](void* p) { (*static_cast<F*>(p))(); }, &f); }

bool readable(const void* p, std::size_t n);
// Loaded DLL whose link time stamp and image size are exactly these, else null.
HMODULE module(const wchar_t* name, std::uint32_t stamp, std::uint32_t size);

template <class T> bool read(const void* p, T& out) {
    if (!readable(p, sizeof(T))) return false;
    std::memcpy(&out, p, sizeof(T)); return true;
}
template <class T> bool at(const void* base, std::size_t off, T& out) { return base && read(static_cast<const char*>(base) + off, out); }
template <class F> F slot(void* object, std::size_t n) {                 // virtual function n of an object
    void** table = nullptr; void* fn = nullptr;
    return read(object, table) && read(table + n, fn) ? reinterpret_cast<F>(fn) : nullptr;
}
template <class F> bool bind(HMODULE m, F& f, const char* name) {
    f = m ? reinterpret_cast<F>(reinterpret_cast<void*>(GetProcAddress(m, name))) : nullptr;
    return f != nullptr;
}
}} // namespace su57::host
