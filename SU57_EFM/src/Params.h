#pragma once
// Bridge to DCS cockpit parameters (shared with the Lua cockpit via get_param_handle).
// SU57_OFFLINE builds use an in-memory map so the FM runs in the test harness.
#include <string>
#ifdef SU57_OFFLINE
#include <map>
namespace su57 {
struct Param {
    static std::map<std::string, double>& store() { static std::map<std::string, double> m; return m; }
    std::string name;
    explicit Param(const char* n) : name(n) {}
    void set(double v) { store()[name] = v; }
    double get() const { auto it = store().find(name); return it == store().end() ? 0 : it->second; }
};
}
#else
#include <windows.h>
#include "../../Basic_EFM_Template/include/Cockpit/ccParametersAPI.h"
namespace su57 {
struct Param {
    static cockpit_param_api& api() { static cockpit_param_api a = ed_get_cockpit_param_api(); return a; }
    const char* name; void* h = nullptr;
    explicit Param(const char* n) : name(n) {}
    void* handle() { if (!h && api().pfn_ed_cockpit_get_parameter_handle) h = api().pfn_ed_cockpit_get_parameter_handle(name); return h; }
    void set(double v) { if (handle()) api().pfn_ed_cockpit_update_parameter_with_number(h, v); }
    double get() { double r = 0; if (handle()) api().pfn_ed_cockpit_parameter_value_to_number(h, r, false); return r; }
};
}
#endif
