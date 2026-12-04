"""Plots for the offline FM verification. Run after build.sh:  python SU57_EFM/tools/fmsim/plots.py
Reads out/*.csv, writes plots/*.png (both next to this file)."""
import csv, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

C = ["#2a78d6", "#eb6834", "#1baf7a", "#6250d6"]
os.chdir(os.path.dirname(os.path.abspath(__file__)))
os.makedirs("plots", exist_ok=True)
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": "#e6e5e0", "lines.linewidth": 2, "font.size": 10})

def load(n):
    with open(f"out/{n}.csv") as f:
        r = list(csv.DictReader(f))
    return {k: [float(x[k]) for x in r] for k in r[0]}

# 1. CL hysteresis
d = load("cl_hysteresis")
fig, ax = plt.subplots(figsize=(7, 4.2))
ax.plot(d["alpha"], d["CL_static"], color="#8a8984", label="static")
ax.plot(d["alpha"], d["CL_up"], color=C[0], label="pitch-up 15 deg/s")
ax.plot(d["alpha"], d["CL_down"], color=C[1], label="pitch-down 15 deg/s")
ax.set(xlabel="Angle of attack (deg)", ylabel="CL", title="Lift: dynamic stall hysteresis (M 0.35, clean)")
ax.legend(frameon=False); fig.tight_layout(); fig.savefig("plots/cl_hysteresis.png", dpi=130)

# 2. Stall speed vs n, parsed from summary
rows = [l.split("|") for l in open("out/summary.txt") if l[:3].strip().replace(".", "").isdigit()]
n = [float(r[0]) for r in rows]
num = lambda s: float(s.split("km/h")[0])
fig, ax = plt.subplots(figsize=(7, 4.2))
for i, (col, lab) in enumerate([(2, "clean, aero stall"), (4, "landing, aero stall"), (1, "clean, FCS limit (NORMAL)")]):
    pts = [(nn, num(r[col])) for nn, r in zip(n, rows) if num(r[col]) > 0]
    ax.plot([p[0] for p in pts], [p[1] for p in pts], "o-", color=C[i], label=lab, markersize=7)
v1 = num(rows[0][2])
ax.plot([1, 4], [v1, v1 * 2], "--", color="#8a8984", lw=1, label="Vs1 * sqrt(n)")
ax.set(xlabel="Load factor n (g)", ylabel="Speed (km/h)", title="Stall speed rises with g (decelerating turns, 25 t)")
ax.legend(frameon=False); fig.tight_layout(); fig.savefig("plots/stall_vs_g.png", dpi=130)

# 3. Landing-pattern turn at 2 g: NORMAL vs OVERRIDE
fig, axs = plt.subplots(3, 1, figsize=(7, 7), sharex=True)
for i, (nm, lab) in enumerate([("turn_n2.0_land_norm", "NORMAL (limiter)"), ("turn_n2.0_land_ovrd", "OVERRIDE (no limiter)")]):
    d = load(nm)
    axs[0].plot(d["t"], d["V_kmh"], color=C[i], label=lab)
    axs[1].plot(d["t"], d["alpha"], color=C[i])
    axs[2].plot(d["t"], d["phi"], color=C[i])
axs[0].set(ylabel="TAS (km/h)", title="60 deg-bank (2 g) landing-configuration turn, idle")
axs[1].set(ylabel="AoA (deg)"); axs[2].set(ylabel="Bank (deg)", xlabel="Time (s)")
axs[0].legend(frameon=False); fig.tight_layout(); fig.savefig("plots/landing_turn_stall.png", dpi=130)
print("plots written to plots/")
