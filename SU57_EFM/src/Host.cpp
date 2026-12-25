#include "Host.h"

namespace su57 { namespace host {
namespace {
void* jump[5];                           // __builtin_setjmp buffer
volatile DWORD guard_thread = 0;         // thread inside guardedCall, 0 = none
PVOID handler = nullptr;

[[noreturn]] __attribute__((noinline, used)) void unwind() { __builtin_longjmp(jump, 1); }

LONG CALLBACK onException(EXCEPTION_POINTERS* e) {
    if (!guard_thread || GetCurrentThreadId() != guard_thread) return EXCEPTION_CONTINUE_SEARCH;
    DWORD c = e->ExceptionRecord->ExceptionCode;
    if (c != EXCEPTION_ACCESS_VIOLATION && c != EXCEPTION_IN_PAGE_ERROR && c != EXCEPTION_ILLEGAL_INSTRUCTION)
        return EXCEPTION_CONTINUE_SEARCH;            // C++ exceptions and the like are DCS's own business
    e->ContextRecord->Rip = reinterpret_cast<DWORD64>(&unwind);
    e->ContextRecord->Rsp = (e->ContextRecord->Rsp & ~15ull) - 128 - 8;     // aligned as after a call
    return EXCEPTION_CONTINUE_EXECUTION;
}
} // namespace

__attribute__((noinline)) bool guardedCall(void (*fn)(void*), void* arg) {
    if (guard_thread) return false;                  // one at a time
    if (!handler) handler = AddVectoredExceptionHandler(1, onException);
    if (!handler) return false;
    if (__builtin_setjmp(jump)) { guard_thread = 0; return false; }
    guard_thread = GetCurrentThreadId();
    fn(arg);
    guard_thread = 0;
    return true;
}

bool readable(const void* p, std::size_t n) {
    auto a = reinterpret_cast<std::uintptr_t>(p);
    MEMORY_BASIC_INFORMATION m;
    if (a < 0x10000) return false;
    for (std::uintptr_t end = a + n; a < end;) {
        if (!VirtualQuery(reinterpret_cast<void*>(a), &m, sizeof m) || m.State != MEM_COMMIT ||
            (m.Protect & (PAGE_GUARD | PAGE_NOACCESS))) return false;
        a = reinterpret_cast<std::uintptr_t>(m.BaseAddress) + m.RegionSize;
    }
    return true;
}

HMODULE module(const wchar_t* name, std::uint32_t stamp, std::uint32_t size) {
    HMODULE m = GetModuleHandleW(name);
    auto* dos = reinterpret_cast<const IMAGE_DOS_HEADER*>(m);
    if (!m || dos->e_magic != IMAGE_DOS_SIGNATURE) return nullptr;
    auto* nt = reinterpret_cast<const IMAGE_NT_HEADERS64*>(reinterpret_cast<const char*>(m) + dos->e_lfanew);
    return nt->Signature == IMAGE_NT_SIGNATURE && nt->FileHeader.TimeDateStamp == stamp && nt->OptionalHeader.SizeOfImage == size
        ? m : nullptr;
}

}} // namespace su57::host
