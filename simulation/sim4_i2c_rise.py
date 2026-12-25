"""Sim 4 -- I2C1 bus rise time with the 4.7k pull-ups (parametric in Cbus).

Circuit (from simulation/inputs/cansat_kicad.net + docs/netlist_review.md):
    I2C1_SCL / I2C1_SDA, 6 pins each: U1 (MCU PB6/PB7), U501 (microSD),
    U502 (IMU), J8 (connector), TP7/TP8 (test points), R501/R502 (4.7k
    pull-ups to +3V3). SCL and SDA are electrically identical here (same
    pull-up value), so one topology is simulated and applied to both lines.

Model (generic -- no vendor IBIS/SPICE models exist for the bus devices and
none were fetched; user-authorized fallback):
    - Ideal RC bus: Rpu (exact netlist value) to 3.3 V, lumped bus
      capacitance Cbus from the node to ground.
    - Bus capacitance is NOT documented anywhere: per-pin capacitance of the
      MCU/socket/IMU/connector is unknown, so Cbus is swept parametrically
      (25..400 pF) instead of guessed. Results are conditional on Cbus.
    - Rise edge measured with UIC (bus starts discharged, i.e. just after an
      open-drain low pulse). Fall time is NOT simulated (driver behavior is
      a device characteristic outside this RC model).

Criteria: the project specifies I2C1 at 400 kHz (stage1_plan.md:142).
The I2C-bus specification (UM10204, external standard -- general knowledge,
not a project document and not fetched) limits Fast-Mode rise time to
300 ns max. Report: tr(Cbus) curve, the Cbus that meets 300 ns with the
actual 4.7k pull-ups, and analytic cross-check 0.8473*R*C.
"""
import os
import sys
import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_common as sc  # noqa: E402
import numpy as np  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

nl = sc.NetlistData(sc.INPUT_NETLIST)

r501 = nl.value("R501")
r502 = nl.value("R502")
print("R501 (SCL pull-up) = %s (%g ohm)" % (nl.raw("R501"), r501))
print("R502 (SDA pull-up) = %s (%g ohm)" % (nl.raw("R502"), r502))
if r501 != r502:
    raise SystemExit("FAIL: pull-ups differ -- simulate each line separately")

# ---- connectivity checks vs docs/netlist_review.md ----
scl_pins = sorted(nl.net_pins("I2C1_SCL"))
sda_pins = sorted(nl.net_pins("I2C1_SDA"))
checks = [
    ("R501.2 on I2C1_SCL", nl.check("R501", "2", "I2C1_SCL")),
    ("R501.1 on +3V3", nl.check("R501", "1", "+3V3")),
    ("R502.2 on I2C1_SDA", nl.check("R502", "2", "I2C1_SDA")),
    ("R502.1 on +3V3", nl.check("R502", "1", "+3V3")),
    ("I2C1_SCL has 6 pins", len(scl_pins) == 6),
    ("I2C1_SDA has 6 pins", len(sda_pins) == 6),
    ("U1.58 (PB6/SCL) on I2C1_SCL", nl.check("U1", "58", "I2C1_SCL")),
    ("U1.59 (PB7/SDA) on I2C1_SDA", nl.check("U1", "59", "I2C1_SDA")),
]
for desc, ok in checks:
    print("  [%s] %s" % ("PASS" if ok else "FAIL", desc))
print("  I2C1_SCL pins:", scl_pins)
print("  I2C1_SDA pins:", sda_pins)
if not all(ok for _, ok in checks):
    raise SystemExit("connectivity mismatch -- aborting")

VDD = 3.3
CBUS_LIST = [25e-12, 50e-12, 75e-12, 100e-12, 150e-12, 200e-12, 300e-12, 400e-12]
TR_LIMIT = 300e-9   # UM10204 Fast-Mode max rise (external standard, labeled)

# ---- one netlist, one independent RC section per Cbus value ----
sections = []
for i, c in enumerate(CBUS_LIST):
    sections.append("Rp%d vdd sda%d %s" % (i, i, sc.fmt_spice(r501)))
    sections.append("Cs%d sda%d 0 %s" % (i, i, sc.fmt_spice(c)))
netlist = """sim4_i2c_rise
* I2C bus rise: %s pull-up to 3.3 V, lumped Cbus swept 25..400 pF
* One identical RC section per Cbus value (all driven from ideal VDD).
* Generic model: no device models; UIC = bus discharged (just after low pulse).
Vvdd vdd 0 %s
%s
.options TEMP=27
.tran 0.2n 3u UIC
.end
""" % (nl.raw("R501"), sc.fmt_spice(VDD), "\n".join(sections))

runner = sc.SimRunner()
plot, vecs = runner.run(netlist, "sim4_i2c_rise")
print("plot:", plot, "| %d vectors" % len(vecs))

t = vecs["time"]
rows = []
for i, c in enumerate(CBUS_LIST):
    v = vecs["sda%d" % i]
    t30 = sc.cross_up(t, v, 0.30 * VDD)
    t70 = sc.cross_up(t, v, 0.70 * VDD)
    tr = t70 - t30
    tau = r501 * c
    tr_analytic = 0.8473 * tau
    rows.append((c, tr, tr_analytic, tau))
    print("Cbus=%3d pF: tr(30-70%%) = %6.1f ns  (analytic %6.1f ns, tau %5.1f ns)"
          % (c * 1e12, tr * 1e9, tr_analytic * 1e9, tau * 1e9))

c_max = TR_LIMIT / (0.8473 * r501)
print("\nmax Cbus for tr <= 300 ns with %s pull-ups: %.1f pF (analytic)"
      % (nl.raw("R501"), c_max * 1e12))
print("criterion: tr <= 300 ns @ 400 kHz (UM10204 Fast Mode, external std);")
print("bus capacitance is an assumption -> pass/fail is conditional on Cbus.")
print("6 pins/line: if each node contributed ~10 pF (generic assumption),")
print("Cbus ~ 60 pF -> tr ~ %.0f ns (within 300 ns). Sweep above covers 25-400 pF."
      % (0.8473 * r501 * 60e-12 * 1e9))

# ---- CSVs ----
sc.save_csv(
    os.path.join(sc.RESULTS_DIR, "sim4_rise_waveform_100pF.csv"),
    ["Sim4 I2C rise waveform @ Cbus=100 pF (representative mid-sweep value)",
     "netlist: simulation/netlists/sim4_i2c_rise.cir (section index 3)",
     "generated: %s" % datetime.datetime.now().isoformat()],
    [("time_s", t), ("sda_100pF_V", vecs["sda3"])])

with open(os.path.join(sc.RESULTS_DIR, "sim4_rise_summary.csv"), "w",
          encoding="utf-8", newline="") as f:
    f.write("# Sim4 I2C rise-time summary -- generic RC model, Cbus swept\n")
    f.write("# Rpu=%g ohm (R501=R502=%s), VDD=%g V, tr limit 300 ns (UM10204 FM)\n"
            % (r501, nl.raw("R501"), VDD))
    f.write("# cbus_pF,tr_sim_ns,tr_analytic_ns,tau_ns,meets_300ns\n")
    for c, tr, tra, tau in rows:
        f.write("%.1f,%.2f,%.2f,%.2f,%s\n"
                % (c * 1e12, tr * 1e9, tra * 1e9, tau * 1e9,
                   "yes" if tr <= TR_LIMIT else "no"))
    f.write("# cmax_for_300ns_pF,%.2f,,,\n" % (c_max * 1e12))

# ---- plots ----
sc.style_plot()
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2))
v100 = vecs["sda3"]
ax1.plot(t * 1e9, v100, lw=2, color="#1f77b4")
ax1.axhline(0.30 * VDD, color="0.4", lw=0.8, ls="--")
ax1.axhline(0.70 * VDD, color="0.4", lw=0.8, ls="--")
t30 = sc.cross_up(t, v100, 0.30 * VDD)
t70 = sc.cross_up(t, v100, 0.70 * VDD)
ax1.axvline(t30 * 1e9, color="#d62728", lw=0.8, ls=":")
ax1.axvline(t70 * 1e9, color="#d62728", lw=0.8, ls=":")
ax1.annotate("tr = %.0f ns (30%%->70%%)" % ((t70 - t30) * 1e9),
             ((t30 + t70) / 2 * 1e9, 1.9), xytext=(60, 2.4),
             arrowprops=dict(arrowstyle="->", lw=0.8), fontsize=9)
ax1.set_xlabel("time (ns)")
ax1.set_ylabel("SCL/SDA voltage (V)")
ax1.set_title("Sim 4: rise edge @ Cbus = 100 pF, Rpu = %s" % nl.raw("R501"))
sc.model_note(ax1, "Generic RC model; UIC start = bus discharged.")

cs = [r[0] * 1e12 for r in rows]
trs = [r[1] * 1e9 for r in rows]
tra = [r[2] * 1e9 for r in rows]
ax2.plot(cs, trs, "o-", lw=2, color="#1f77b4", label="simulated tr(30-70%)")
ax2.plot(cs, tra, "--", lw=1.2, color="0.5", label="analytic 0.8473*R*C")
ax2.axhline(300, color="#d62728", lw=1.2)
ax2.annotate("300 ns limit (UM10204 Fast Mode)", (25, 315), fontsize=8,
             color="#d62728")
ax2.axvline(c_max * 1e12, color="#2ca02c", lw=1.0, ls=":")
ax2.annotate("Cmax = %.0f pF" % (c_max * 1e12), (c_max * 1e12 + 5, 150),
             fontsize=9, color="#2ca02c")
ax2.set_xlabel("assumed bus capacitance Cbus (pF)")
ax2.set_ylabel("rise time 30%->70% (ns)")
ax2.set_title("Sim 4: tr vs Cbus (pull-up %s to 3.3 V)" % nl.raw("R501"))
ax2.legend(loc="upper left", fontsize=9)
sc.model_note(ax2, "Cbus unknown (no device data) -- parametric sweep, "
                   "6 pins/line per netlist review.")
fig.tight_layout()
fig.savefig(os.path.join(sc.PLOTS_DIR, "sim4_i2c_rise.png"),
            bbox_inches="tight")
print("\nwrote: results/sim4_*.csv, plots/sim4_i2c_rise.png")
runner.destroy()
