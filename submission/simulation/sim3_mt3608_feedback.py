"""Sim 3 -- MT3608 5 V boost output / feedback divider (R16/R17).

Circuit (from simulation/inputs/cansat_kicad.net + docs/netlist_review.md):
    B5_OUT -- R16 (73.2k) -- FB_NODE -- R17 (10k) -- GND
    FB_NODE -> U7 pin 3 (FB). MT3608 FB reference = 0.6 V (stage1_plan.md:68,
    [V]-marked). The divider programs the boost output setpoint:
        Vout_setpoint = 0.6 * (1 + R16/R17)

Model: passive divider with exact netlist values. The switching converter
itself is NOT simulated (no vendor model exists; a behavioral boost would
test an invented control loop, not the hardware) -- this simulation verifies
the feedback network that sets the output voltage, plus divider loading.

Criteria: sourced anchor is FB = 0.6 V (stage1:68). The implied setpoint is
compared against the "5 V rail" design intent. No output tolerance is
documented in the project docs -> tolerance verdict is reported as UNKNOWN;
resistor-tolerance sensitivity is analytic (labeled).
"""
import os
import sys
import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_common as sc  # noqa: E402
import numpy as np  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

nl = sc.NetlistData(sc.INPUT_NETLIST)

r16 = nl.value("R16")
r17 = nl.value("R17")
print("R16 = %s (%g ohm)" % (nl.raw("R16"), r16))
print("R17 = %s (%g ohm)" % (nl.raw("R17"), r17))

# ---- connectivity checks vs docs/netlist_review.md ----
checks = [
    ("R16.2 on FB_NODE", nl.check("R16", "2", "FB_NODE")),
    ("R17.1 on FB_NODE", nl.check("R17", "1", "FB_NODE")),
    ("U7.3 (FB) on FB_NODE", nl.check("U7", "3", "FB_NODE")),
    ("R16.1 on B5_OUT", nl.check("R16", "1", "B5_OUT")),
    ("R17.2 on GND", nl.check("R17", "2", "GND")),
]
for desc, ok in checks:
    print("  [%s] %s" % ("PASS" if ok else "FAIL", desc))
if not all(ok for _, ok in checks):
    raise SystemExit("connectivity mismatch -- aborting")

VREF = 0.6  # FB reference, stage1_plan.md:68 [V]
vset_ideal = VREF * (1.0 + r16 / r17)
print("ideal setpoint = 0.6 * (1 + %g/%g) = %.4f V" % (r16, r17, vset_ideal))

netlist = """sim3_mt3608_feedback
* MT3608 FB divider: B5_OUT -- R16 -- FB -- R17 -- GND (exact netlist values)
* Passive network only; switching converter not modeled (no vendor model).
Vout b5_out 0 DC 0
R16 b5_out fb %s
R17 fb 0 %s
.options TEMP=27
.dc Vout 0 6 0.002
.end
""" % (sc.fmt_spice(r16), sc.fmt_spice(r17))

runner = sc.SimRunner()
plot, vecs = runner.run(netlist, "sim3_mt3608_feedback")
print("plot:", plot, "| vectors:", sorted(vecs.keys()))

vs = vecs["v-sweep"]      # swept B5_OUT voltage
vfb = vecs["fb"]

# ---- find setpoint: simulated V(fb) crossing 0.6 V ----
i_set = sc.cross_up(vs, vfb, VREF)
if i_set is None:
    raise SystemExit("FAIL: V(fb) never crosses %.2f V in 0..6 V sweep" % VREF)
vfb_at_set = float(np.interp(i_set, vs, vfb))
div_current = vfb_at_set / r17            # series current, computed from simulated V(fb)
r_total = r16 + r17

print("\n--- results ---")
print("simulated setpoint (V(fb)=%.1f V) at Vout = %.4f V" % (VREF, i_set))
print("ideal analytic setpoint           = %.4f V" % vset_ideal)
print("deviation from 5 V rail intent    = %+.1f mV (%+.2f %%)"
      % ((i_set - 5.0) * 1e3, (i_set - 5.0) / 5.0 * 100))
print("divider current at setpoint       = %.1f uA (= V(fb)/R17)" % (div_current * 1e6))
print("divider Thevenin/total resistance = %g ohm" % r_total)
# analytic tolerance sensitivity (labeled; resistor tolerance not in docs)
dv_d_r16 = VREF / r17                     # V per ohm of R16
for tol in (0.01, 0.05):
    worst_hi = VREF * (1 + r16 * (1 + tol) / (r17 * (1 - tol)))
    worst_lo = VREF * (1 + r16 * (1 - tol) / (r17 * (1 + tol)))
    print("  +- %d%% resistors (assumed, not documented): setpoint range "
          "%.3f .. %.3f V (%+.0f/-%.0f mV worst case)"
          % (tol * 100, worst_lo, worst_hi,
             (worst_hi - i_set) * 1e3, (i_set - worst_lo) * 1e3))
print("criterion: FB=0.6 V sourced (stage1:68); output tolerance UNKNOWN "
      "(not documented)")

# ---- CSVs ----
sc.save_csv(
    os.path.join(sc.RESULTS_DIR, "sim3_feedback_sweep.csv"),
    ["Sim3 MT3608 FB divider sweep -- passive, exact netlist values",
     "netlist: simulation/netlists/sim3_mt3608_feedback.cir",
     "generated: %s" % datetime.datetime.now().isoformat(),
     "R16=%g R17=%g, Vref(FB)=%g V (stage1_plan.md:68)" % (r16, r17, VREF)],
    [("vout_V", vs), ("vfb_V", vfb)])

with open(os.path.join(sc.RESULTS_DIR, "sim3_measurements.csv"), "w",
          encoding="utf-8", newline="") as f:
    f.write("# Sim3 measurements -- passive divider model\n")
    f.write("# metric,value,unit,note\n")
    f.write("setpoint_simulated,%.6f,V,first crossing of V(fb)=%.1f V\n" % (i_set, VREF))
    f.write("setpoint_ideal,%.6f,V,0.6*(1+R16/R17)\n" % vset_ideal)
    f.write("deviation_vs_5V,%.6f,V,%%: %+.2f%%\n" % (i_set - 5.0, (i_set - 5.0) / 5.0 * 100))
    f.write("divider_current,%.9g,A,= V(fb)/R17 at setpoint\n" % div_current)
    f.write("fb_slope_dVfb_dVout,%.9g,,R17/(R16+R17)\n" % (r17 / r_total))

# ---- plot ----
sc.style_plot()
fig, ax = plt.subplots(figsize=(8.5, 4.6))
ax.plot(vs, vfb, lw=2, color="#1f77b4", label="simulated V(FB)")
ax.plot(vs, vs * (r17 / r_total), "--", lw=1.0, color="0.5",
        label="ideal %.6f x Vout" % (r17 / r_total))
ax.axhline(VREF, color="#d62728", lw=1.0, ls="--")
ax.annotate("FB reference 0.6 V (stage1:68)", (0.15, 0.62), fontsize=9,
            color="#d62728")
ax.axvline(i_set, color="#2ca02c", lw=1.0, ls=":")
ax.annotate("setpoint %.3f V\n(%+.1f mV vs 5 V)" % (i_set, (i_set - 5) * 1e3),
            (i_set, 0.3), xytext=(3.4, 0.18),
            arrowprops=dict(arrowstyle="->", lw=0.8), fontsize=9)
ax.set_xlabel("B5_OUT voltage (V)")
ax.set_ylabel("FB_NODE voltage (V)")
ax.set_title("Sim 3: MT3608 feedback divider (R16=%s, R17=%s)"
             % (nl.raw("R16"), nl.raw("R17")))
ax.legend(loc="lower right", fontsize=9)
sc.model_note(ax, "Passive divider only -- switching converter not modeled "
                  "(no vendor model).")
fig.tight_layout()
fig.savefig(os.path.join(sc.PLOTS_DIR, "sim3_mt3608_feedback.png"),
            bbox_inches="tight")
print("\nwrote: results/sim3_*.csv, plots/sim3_mt3608_feedback.png")
runner.destroy()
