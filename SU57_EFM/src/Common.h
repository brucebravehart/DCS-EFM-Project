#pragma once
// Shared math. Internal convention is the standard aero body frame:
//   x forward, y right, z down; p roll(right +), q pitch(up +), r yaw(right +).
// Conversion to the DCS frame (x fwd, y up, z right) happens only in EFM.cpp.
#include <cmath>
#include <cstddef>
#include <algorithm>

namespace su57 {

constexpr double PI = 3.14159265358979323846;
constexpr double G0 = 9.80665;
constexpr double RHO0 = 1.225;

constexpr double rad(double d) { return d * PI / 180.0; }
constexpr double deg(double r) { return r * 180.0 / PI; }
inline double clamp(double v, double lo, double hi) { return v < lo ? lo : (v > hi ? hi : v); }
inline double sgn(double v) { return v < 0 ? -1.0 : 1.0; }
inline double smoothstep(double e0, double e1, double x) {
    double t = clamp((x - e0) / (e1 - e0), 0, 1);
    return t * t * (3 - 2 * t);
}
// Move value toward target with a rate limit (units/s) and dt.
inline double rateLimit(double v, double target, double rate, double dt) {
    double d = clamp(target - v, -rate * dt, rate * dt);
    return v + d;
}

struct Vec3 {
    double x = 0, y = 0, z = 0;
    Vec3() = default;
    Vec3(double x_, double y_, double z_) : x(x_), y(y_), z(z_) {}
    Vec3 operator+(const Vec3& o) const { return {x + o.x, y + o.y, z + o.z}; }
    Vec3 operator-(const Vec3& o) const { return {x - o.x, y - o.y, z - o.z}; }
    Vec3 operator*(double s) const { return {x * s, y * s, z * s}; }
    Vec3& operator+=(const Vec3& o) { x += o.x; y += o.y; z += o.z; return *this; }
    double norm() const { return std::sqrt(x * x + y * y + z * z); }
};
inline Vec3 cross(const Vec3& a, const Vec3& b) {
    return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x};
}

// 1D table, clamped at the ends.
template <size_t N>
struct Table1 {
    double x[N], y[N];
    double operator()(double t) const {
        if (t <= x[0]) return y[0];
        for (size_t i = 1; i < N; ++i)
            if (t <= x[i]) return y[i - 1] + (y[i] - y[i - 1]) * (t - x[i - 1]) / (x[i] - x[i - 1]);
        return y[N - 1];
    }
};

// 2D table v[row=a][col=b], bilinear, clamped.
template <size_t NA, size_t NB>
struct Table2 {
    double a[NA], b[NB], v[NA][NB];
    static void find(const double* g, size_t n, double t, size_t& i, double& f) {
        if (t <= g[0]) { i = 0; f = 0; return; }
        for (i = 0; i + 1 < n; ++i)
            if (t <= g[i + 1]) { f = (t - g[i]) / (g[i + 1] - g[i]); return; }
        i = n - 2; f = 1;
    }
    double operator()(double ta, double tb) const {
        size_t i, j; double fa, fb;
        find(a, NA, ta, i, fa); find(b, NB, tb, j, fb);
        double v0 = v[i][j] + (v[i][j + 1] - v[i][j]) * fb;
        double v1 = v[i + 1][j] + (v[i + 1][j + 1] - v[i + 1][j]) * fb;
        return v0 + (v1 - v0) * fa;
    }
};

// Second-order-free actuator: first-order lag + rate limit + position limits.
struct Actuator {
    double pos = 0, lo, hi, rate, tau;
    Actuator(double lo_, double hi_, double rate_, double tau_ = 0.02) : lo(lo_), hi(hi_), rate(rate_), tau(tau_) {}
    double update(double cmd, double dt, double rateScale = 1.0) {
        cmd = clamp(cmd, lo, hi);
        double v = (cmd - pos) / std::max(tau, dt);
        v = clamp(v, -rate * rateScale, rate * rateScale);
        pos = clamp(pos + v * dt, lo, hi);
        return pos;
    }
};

} // namespace su57
