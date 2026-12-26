"""Sim 1 -- Battery voltage monitor divider (R14/R15/C13 -> PA0/ADC).

Circuit (from simulation/inputs/cansat_kicad.net + docs/netlist_review.md):
    VBAT_SYS -- R14 (1M) -- VBAT_ADC -- R15 (680k) -- GND
    C13 (100n) on VBAT_ADC; VBAT_ADC -> U1 pin 14 (PA0).

Model: passive network with exact netlist values. ADC input modeled as
ideal (infinite impedance, no leakage) -- no STM32 ADC model exists in the
project; leakage sensitivity is reported analytically instead.

Criteria: stage1_plan.md:146 design intent "1M/680k => 4.2 V -> 1.70 V;
drain 2.5 uA". The 3.0 V point has no documented target; the ideal-divider
value is computed for reference only. No pass/fail threshold is invented.
"""
import os
import sys
import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_common as sc  # noqa: E402
import numpy as np  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

nl = sc.NetlistData(sc.INPUT_NETLIST)

# ---- values (must parse or fail loudly) ----
r14 = nl.value("R14")
r15 = nl.value("R15")
c13 = nl.value("C13")
print("R14 = %s (%g ohm)" % (nl.raw("R14"), r14))
print("R15 = %s (%g ohm)" % (nl.raw("R15"), r15))
print("C13 = %s (%g F)" % (nl.raw("C13"), c13))

# ---- connectivity checks vs docs/netlist_review.md ----
checks = [
    ("R14.2 on VBAT_ADC", nl.check("R14", "2", "VBAT_ADC")),
    ("R15.1 on VBAT_ADC", nl.check("R15", "1", "VBAT_ADC")),
    ("C13.1 on VBAT_ADC", nl.check("C13", "1", "VBAT_ADC")),
    ("U1.14 (PA0) on VBAT_ADC", nl.check("U1", "14", "VBAT_ADC")),
    ("R15.2 on GND", nl.check("R15", "2", "GND")),
    ("C13.2 on GND", nl.check("C13", "2", "GND")),
    ("R14.1 on VBAT_SYS", nl.check("R14", "1", "VBAT_SYS")),
]
for desc, ok in checks:
    print("  [%s] %s" % ("PASS" if ok else "FAIL", desc))
if not all(ok for _, ok in checks):
    raise SystemExit("connectivity mismatch -- aborting")

# ---- netlist ----
netlist = """sim1_battery_divider
* Battery voltage monitor: VBAT_SYS -- R14 -- VBAT_ADC -- R15 -- GND, C13 on node
* Values from simulation/inputs/cansat_kicad.net (kicad-cli export).
* Generic model: ideal ADC input on VBAT_ADC (no leakage modeled).
Vbat vbat_sys 0 DC 0
R14 vbat_sys vbat_adc %s
R15 vbat_adc 0 %s
C13 vbat_adc 0 %s
.options TEMP=27
.dc Vbat 2.5 4.5 0.005
.end
""" % (sc.fmt_spice(r14), sc.fmt_spice(r15), sc.fmt_spice(c13))

runner = sc.SimRunner()
plot, vecs = runner.run(netlist, "sim1_battery_divider")
print("plot:", plot, "| vectors:", sorted(vecs.keys()))

vsweep = vecs["v-sweep"]
vadc = vecs["vbat_adc"]
idiv = np.abs(np.array(vecs["vbat#branch"]))  # magnitude of divider drain

# ---- measurements ----
def at(vbat_target):
    i = int(np.argmin(np.abs(vsweep - vbat_target)))
    return float(vsweep[i]), float(vadc[i]), float(idiv[i])

v3, a3, i3 = at(3.0)
v42, a42, i42 = at(4.2)
ideal_ratio = r15 / (r14 + r15)
r_src = r14 * r15 / (r14 + r15)          # Thevenin source impedance at PA0
tau_settle = r_src * c13                 # ADC-node settling (analytic)

print("\n--- results ---")
print("ideal ratio R15/(R14+R15)      = %.6f" % ideal_ratio)
print("Vbat=3.0 V -> V(ADC) = %.4f V (ideal %.4f V), drain %.3f uA"
      % (a3, 3.0 * ideal_ratio, i3 * 1e6))
print("Vbat=4.2 V -> V(ADC) = %.4f V (design intent 1.70 V, stage1:146), drain %.3f uA (intent 2.5 uA)"
      % (a42, i42 * 1e6))
print("source impedance at PA0        = %.1f k ohm" % (r_src / 1e3))
print("ADC-node settling tau (R||C13) = %.2f ms (analytic; C13 has no DC effect)"
      % (tau_settle * 1e3))
# leakage sensitivity (analytic, labeled): error = I_leak * R_src
for ileak in (1e-9, 10e-9):
    print("  if ADC leakage = %.0f nA -> error = %.2f mV (analytic)"
          % (ileak * 1e9, ileak * r_src * 1e3))

# ---- CSV ----
sc.save_csv(
    os.path.join(sc.RESULTS_DIR, "sim1_divider_sweep.csv"),
    ["Sim1 battery divider DC sweep", "netlist: simulation/netlists/sim1_battery_divider.cir",
     "generated: %s" % datetime.datetime.now().isoformat(),
     "R14=%g R15=%g C13=%g (from %s)" % (r14, r15, c13, os.path.basename(nl.path))],
    [("vbat_V", vsweep), ("vadc_V", vadc), ("divider_current_A", idiv)])

summary_rows = [
    ("Vbat=3.0V", v3, a3, 3.0 * ideal_ratio, i3),
    ("Vbat=4.2V", v42, a42, 4.2 * ideal_ratio, i42),
]
with open(os.path.join(sc.RESULTS_DIR, "sim1_measurements.csv"), "w",
          encoding="utf-8", newline="") as f:
    f.write("# Sim1 measurements -- generic passive model, exact netlist values\n")
    f.write("# point,vbat_V,vadc_measured_V,vadc_ideal_V,drain_current_A\n")
    for name, vb, va, vi, idr in summary_rows:
        f.write("%s,%.4f,%.6f,%.6f,%.9g\n" % (name, vb, va, vi, idr))

# ---- plots ----
sc.style_plot()
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2))
ax1.plot(vsweep, vadc, lw=2, color="#1f77b4", label="simulated V(PA0)")
ax1.plot(vsweep, vsweep * ideal_ratio, "--", lw=1.2, color="0.4",
         label="ideal ratio %.4f" % ideal_ratio)
ax1.plot([v3], [a3], "o", color="#1f77b4")
ax1.plot([v42], [a42], "o", color="#1f77b4")
ax1.annotate("3.0 V -> %.3f V" % a3, (v3, a3), xytext=(2.62, 1.35),
             arrowprops=dict(arrowstyle="->", lw=0.8), fontsize=9)
ax1.annotate("4.2 V -> %.3f V" % a42, (v42, a42), xytext=(3.35, 1.85),
             arrowprops=dict(arrowstyle="->", lw=0.8), fontsize=9)
ax1.axhline(1.70, color="#d62728", lw=0.8, ls=":")
ax1.annotate("design intent 1.70 V @ 4.2 V (stage1_plan.md:146)", (2.52, 1.72),
             fontsize=8, color="#d62728")
ax1.set_xlabel("VBAT_SYS (V)")
ax1.set_ylabel("V(PA0 / VBAT_ADC) (V)")
ax1.set_title("Sim 1: battery divider transfer (R14/R15, C13 on node)")
ax1.legend(loc="lower right", fontsize=9)
sc.model_note(ax1, "Generic model: ideal ADC input; passive values exact from netlist.")

ax2.plot(vsweep, idiv * 1e6, lw=2, color="#2ca02c")
ax2.plot([v42], [i42 * 1e6], "o", color="#2ca02c")
ax2.annotate("%.2f uA @ 4.2 V (intent 2.5 uA)" % (i42 * 1e6), (v42, i42 * 1e6),
             xytext=(3.3, 2.9), arrowprops=dict(arrowstyle="->", lw=0.8), fontsize=9)
ax2.set_xlabel("VBAT_SYS (V)")
ax2.set_ylabel("divider drain (uA)")
ax2.set_title("Sim 1: divider drain current")
sc.model_note(ax2, "Drain = Vbat/(R14+R15); C13 does not affect DC.")
fig.tight_layout()
fig.savefig(os.path.join(sc.PLOTS_DIR, "sim1_battery_divider.png"),
            bbox_inches="tight")
print("\nwrote: results/sim1_divider_sweep.csv, results/sim1_measurements.csv, "
      "plots/sim1_battery_divider.png")
runner.destroy()
