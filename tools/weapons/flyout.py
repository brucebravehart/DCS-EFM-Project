"""2-D point-mass missile flyout model used to derive/check the DCS weapon parameters.

Physics: ISA atmosphere, Mach-dependent zero-lift drag (power-on/off base drag), induced drag
from the lift needed to manoeuvre, boost + sustain (or dual-pulse) motor with mass flow from Isp,
proportional navigation (N=4) with a loft bias for long shots, g-limit from fins (CL max).
Prints max head-on ranges and writes weapons.json consumed by gen_lua.py.
"""
import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__))

G = 9.80665

def isa(h):
    if h < 11000:
        T = 288.15 - 0.0065 * h; p = 101325 * (T / 288.15) ** 5.2559
    else:
        T = 216.65; p = 22632 * math.exp(-(h - 11000) / 6341.6)
    return p / (287.05 * T), math.sqrt(1.4 * 287.05 * T)

def interp(x, xs, ys):
    if x <= xs[0]: return ys[0]
    for i in range(1, len(xs)):
        if x <= xs[i]:
            return ys[i-1] + (ys[i] - ys[i-1]) * (x - xs[i-1]) / (xs[i] - xs[i-1])
    return ys[-1]

# Body+fins zero-lift drag on body cross-section, generic slender missile (L/D ~ 18-20).
M_TAB = [0, 0.8, 1.0, 1.2, 2.0, 3.0, 4.0, 5.0]
CD_OFF = [0.32, 0.34, 0.58, 0.60, 0.46, 0.36, 0.30, 0.27]
BASE = [0.10, 0.10, 0.14, 0.13, 0.09, 0.06, 0.04, 0.03]   # base drag removed while motor burns

# name: mass kg, dia m, stages [(propellant kg, burn s, Isp s, ignite_at s or None=after prev)], g_max, CLa(/rad,
# body area), alpha_max deg, life s, seeker, guidance type
WEAPONS = {
    "R77M":  dict(m=210, d=0.20, L=3.71, stages=[(52, 6.0, 245, 0), (36, 9.0, 240, "mach<1.6")], gmax=40, cla=22, amax=25, life=150, kind="aa"),
    "R74M2": dict(m=105, d=0.17, L=2.90, stages=[(31, 4.5, 235, 0)], gmax=60, cla=18, amax=40, life=45, kind="aa"),
    "R37M":  dict(m=510, d=0.38, L=4.20, stages=[(130, 7.0, 248, 0), (95, 18.0, 245, None)], gmax=25, cla=24, amax=20, life=300, kind="aa", loft=40, loft_frac=0.35),
    "KH58USHK": dict(m=650, d=0.38, L=4.80, stages=[(110, 5.0, 240, 0), (130, 22.0, 238, None)], gmax=12, cla=20, amax=15, life=300, kind="ag", loft=35, loft_frac=0.35),
}

def fly(w, h0, M0, R0, ht, Mt, loft=True, dt=0.02):
    rho, a = isa(h0)
    x, y, v, gam = 0.0, h0, M0 * a, 0.0
    tx, ty = R0, ht
    vt = -Mt * isa(ht)[1]                       # target heading toward the shooter
    m, t, area = w["m"], 0.0, math.pi * w["d"] ** 2 / 4
    stages = [list(s) for s in w["stages"]]
    active, burn_left, mdot, isp, prev_end = None, 0, 0, 0, 0
    los_prev = None
    while t < w["life"]:
        rho, a = isa(max(y, 0)); M = v / a; q = 0.5 * rho * v * v
        # motor sequencing
        if active is None and stages:
            s = stages[0]; ign = s[3]
            fire = (ign == 0 and t == 0) or (ign is None and t >= prev_end) or (ign == "mach<1.6" and M < 1.6 and t > prev_end)
            if fire:
                stages.pop(0); active, burn_left = True, s[1]; mdot, isp = s[0] / s[1], s[2]
        T = 0.0
        if active:
            T = mdot * isp * G; m -= mdot * dt; burn_left -= dt
            if burn_left <= 0: active, prev_end = None, t
        # guidance: PN on line of sight + loft bias in the first part of a long shot
        rx, ry = tx - x, ty - y; rng = math.hypot(rx, ry); los = math.atan2(ry, rx)
        if rng < 25 or rx < 0:
            return dict(hit=rng < 25, t=t, v=v, M=M)
        losdot = 0 if los_prev is None else (los - los_prev) / dt
        los_prev = los
        vc = v + abs(vt)
        n_cmd = 4 * vc * losdot / G + math.cos(gam)
        if loft and rng > 25000 and t < w.get("loft_frac", 0.25) * rng / max(v, 300):
            n_cmd = math.cos(gam) + 6.0 * (math.radians(min(w.get("loft", 30), rng / 2000)) - gam)  # loft replaces PN
        n_max = min(w["gmax"], q * area * w["cla"] * math.radians(w["amax"]) / (m * G))
        n = max(-n_max, min(n_max, n_cmd))
        CL = n * m * G / max(q * area, 1)
        cd0 = interp(M, M_TAB, CD_OFF) - (interp(M, M_TAB, BASE) if T > 0 else 0)
        D = q * area * (cd0 + CL * CL / w["cla"])
        v += ((T - D) / m - G * math.sin(gam)) * dt
        gam += (n - math.cos(gam)) * G / max(v, 50) * dt
        x += v * math.cos(gam) * dt; y += v * math.sin(gam) * dt
        tx += vt * dt; t += dt
        if y < 0 or v < 150: return dict(hit=False, t=t, v=v, M=M)
    return dict(hit=False, t=t, v=v, M=0)

def max_range(w, h0, M0, ht, Mt, vmin=280):
    lo, hi = 1000, 400000
    for _ in range(30):
        mid = (lo + hi) / 2
        r = fly(w, h0, M0, mid, ht, Mt)
        lo, hi = (mid, hi) if r["hit"] and r["v"] > vmin else (lo, mid)
    return lo, fly(w, h0, M0, lo, ht, Mt)

if __name__ == "__main__":
    out = {}
    print(f"{'weapon':9} {'case':28} {'Rmax km':>8} {'ToF s':>6} {'Vimp':>6}")
    for name, w in WEAPONS.items():
        cases = [("10 km M1.2 head-on M0.9", 10000, 1.2, 10000, 0.9), ("1 km M0.8 head-on M0.8", 1000, 0.8, 1000, 0.8)]
        if w["kind"] == "ag":
            cases = [("10 km M1.0 vs ground radar", 10000, 1.0, 0, 0.0)]
        res = {}
        for lab, h0, M0, ht, Mt in cases:
            R, r = max_range(w, h0, M0, ht, Mt, vmin=280 if w["kind"] == "aa" else 200)
            res[lab] = dict(R=R, tof=r["t"], v=r["v"])
            print(f"{name:9} {lab:28} {R/1000:8.1f} {r['t']:6.1f} {r['v']:6.0f}")
        s = w["stages"]
        out[name] = dict(w, results=res, total_burn=sum(st[1] for st in s), impulse=sum(st[0] * st[2] * G for st in s))
    json.dump(out, open(os.path.join(HERE, "weapons.json"), "w"), indent=1)
