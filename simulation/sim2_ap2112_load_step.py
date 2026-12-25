"""Sim 2 -- AP2112 3.3 V rail, load step 5 mA -> 150 mA (+ Vin sensitivity).

Circuit (from simulation/inputs/cansat_kicad.net + docs/netlist_review.md):
    U6 AP2112-3.3: VIN/EN from VBAT_SYS, VOUT -> +3V3 rail (53 pins).
    Rail capacitance: every capacitor with pin 1 on +3V3 (parsed from the
    netlist export; see results/sim2_rail_caps.csv).

Generic model (NO vendor SPICE model exists for the AP2112; user-authorized
generic/ideal fallback -- nothing fetched, no research):
    - Ideal 3.3 V regulation setpoint behind an effective series resistance
      Rpass = 250 mV / 600 mA = 0.4167 ohm, linearized from the sourced
      dropout spec (stage1_plan.md:67, [V]-marked).
    - Rail caps placed exactly as enumerated; ESR, loop bandwidth, current
      limit and thermal effects are NOT modeled (first-order response only).
    - Iq (55 uA typ, stage1:67) flows input->ground and does not affect Vout;
      it is reported for the battery budget, not simulated here.
    - Vin sensitivity uses a behavioral first-order model
      Vout = MIN(3.3, Vin - Iload*Rpass) at fixed load currents; the dropout
      knee is a linear extrapolation of the single sourced spec point.

Criteria: no droop/recovery limit is documented anywhere in the project
docs, and the user request states none -> acceptance criterion = UNKNOWN
(reported values are model output, not a pass/fail verdict). Sourced context:
peak 3.3 V budget ~313 mA vs 600 mA rating (stage1:151); low-battery boundary
Vin >= ~3.55 V at peak (stage1:159).
"""
import os
import sys
import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_common as sc  # noqa: E402
import numpy as np  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

nl = sc.NetlistData(sc.INPUT_NETLIST)

# ---- rail capacitors: every cap with pin1 on +3V3, pin2 on GND ----
RAIL_CAPS = ["C8", "C9", "C20", "C21", "C22", "C23", "C24", "C25",
             "C301", "C302", "C303", "C401", "C402", "C403",
             "C501", "C502", "C503", "C504", "C505"]
cap_rows = []
c_total = 0.0
for ref in RAIL_CAPS:
    v = nl.value(ref)
    ok1 = nl.check(ref, "1", "+3V3")
    ok2 = nl.check(ref, "2", "GND")
    if not (ok1 and ok2):
        raise SystemExit("FAIL: %s not on +3V3/GND (pin1=%s pin2=%s)"
                         % (ref, ok1, ok2))
    cap_rows.append((ref, nl.raw(ref), v))
    c_total += v
print("rail caps verified on +3V3/GND: %d, total C = %.2f uF"
      % (len(cap_rows), c_total * 1e6))
if not nl.check("U6", "5", "+3V3"):
    raise SystemExit("FAIL: U6.5 (VOUT) not on +3V3")

R_PASS = 0.250 / 0.600          # ohm, from sourced dropout spec (stage1:67)
I_PRE, I_POST = 5e-3, 150e-3    # user-specified load step
V_NOM = 3.3

# ---- netlist A: load-step transient ----
cap_lines = "\n".join(
    "C%s vout 0 %s" % (ref, sc.fmt_spice(v)) for ref, _, v in cap_rows)
netlist_tr = """sim2_ap2112_load_step
* Generic first-order AP2112 model (no vendor model; see summary.md sec.4)
* Vset 3.3 V behind Rpass = 250mV/600mA = 0.4167 ohm (stage1_plan.md:67)
* Rail caps enumerated from netlist export; ESR/loop dynamics NOT modeled
Vset set 0 DC %s
Rpass set vout %s
%s
Iload vout ls_mid DC %s PULSE(%s %s 1m 10u 10u 2m 4m)
Vls ls_mid 0 DC 0
.options TEMP=27
.tran 1u 5m
.end
""" % (sc.fmt_spice(V_NOM), sc.fmt_spice(R_PASS), cap_lines,
       sc.fmt_spice(I_PRE), sc.fmt_spice(I_PRE), sc.fmt_spice(I_POST))

# ---- netlist B: Vin sensitivity at fixed loads (behavioral) ----
netlist_dc = """sim2_ap2112_vin_sweep
* First-order dropout-aware model: Vout = MIN(3.3, Vin - Iload*Rpass)
* Fixed-load approximation; knee is linear extrapolation of 250mV@600mA spec
Vsrc in 0 0
I150 n150 0 %s
B150 n150 0 V={MIN(%s, V(in) - %s*%s)}
I5 n5 0 %s
B5 n5 0 V={MIN(%s, V(in) - %s*%s)}
.options TEMP=27
.dc Vsrc 3.0 4.3 0.005
.end
""" % (sc.fmt_spice(I_POST), sc.fmt_spice(V_NOM), sc.fmt_spice(I_POST),
       sc.fmt_spice(R_PASS), sc.fmt_spice(I_PRE), sc.fmt_spice(V_NOM),
       sc.fmt_spice(I_PRE), sc.fmt_spice(R_PASS))

runner = sc.SimRunner()
plot_t, vt = runner.run(netlist_tr, "sim2_ap2112_load_step")
print("tran plot:", plot_t, "| vectors:", sorted(vt.keys()))
plot_d, vd = runner.run(netlist_dc, "sim2_ap2112_vin_sweep")
print("dc plot:", plot_d, "| vectors:", sorted(vd.keys()))

t = vt["time"]
vout = vt["vout"]
# load current sensed by the 0 V series source Vls (ngspice saves voltage-
# source branch currents by default); magnitude only, sign is convention
iload = np.abs(np.array(vt["vls#branch"]))

# ---- transient measurements ----
T_STEP_UP, T_STEP_DN = 1e-3, 3e-3
i_up = int(np.argmin(np.abs(t - T_STEP_UP)))
i_dn = int(np.argmin(np.abs(t - T_STEP_DN)))
v_pre = sc.window_mean(t, vout, 0.3e-3, 0.9e-3)
t_vmin, v_min = sc.window_argmin(t, vout, T_STEP_UP, 2.9e-3)
# t_vmin can land anywhere in the flat drooped region (numeric noise); the
# meaningful time is when the rail first comes within 1 mV of V(min):
t_99 = sc.cross_down(t, vout, v_min + 0.001, i0=i_up)
v_post = sc.window_mean(t, vout, 2.4e-3, 2.9e-3)
v_final = sc.window_mean(t, vout, 4.4e-3, 4.9e-3)
droop = v_pre - v_min
tau_expected = R_PASS * c_total
# 63.2% point of the droop decay -> effective tau
target63 = v_pre - 0.632 * droop
t63 = sc.cross_down(t, vout, target63, i0=i_up)
tau_eff = (t63 - T_STEP_UP) if t63 is not None else float("nan")
# recovery happens at the STEP-DOWN (rail rises back toward v_final):
rec10 = sc.cross_up(t, vout, v_final - 0.010, i0=i_dn)   # into 10 mV band
rec1p = sc.cross_up(t, vout, v_final - 0.033, i0=i_dn)   # into 1% (33 mV) band
ov = float(np.max(vout[(t >= T_STEP_DN) & (t <= 5e-3)])) - v_final

print("\n--- transient results (5 mA -> 150 mA @ t=1 ms, back @ t=3 ms) ---")
print("V(pre-step)            = %.4f V   (model OP: 3.3 - 5mA*Rpass = %.4f)"
      % (v_pre, V_NOM - I_PRE * R_PASS))
print("V(min) during step-up  = %.4f V   (first reached within 1 mV at t = %.3f ms)"
      % (v_min, t_99 * 1e3))
print("droop (pre -> min)     = %.1f mV  (145mA*Rpass analytic = %.1f mV)"
      % (droop * 1e3, (I_POST - I_PRE) * R_PASS * 1e3))
print("V(post-step plateau)   = %.4f V" % v_post)
print("V(final, 5 mA)         = %.4f V" % v_final)
print("tau_eff (63%% of droop) = %.1f us  (Rpass*C analytic = %.1f us)"
      % (tau_eff * 1e6, tau_expected * 1e6))
print("step-down recovery: 10 mV band = %.1f us, 1%% band = %.1f us after 3 ms"
      % ((rec10 - T_STEP_DN) * 1e6, (rec1p - T_STEP_DN) * 1e6))
print("step-down overshoot    = %.1f mV (first-order model: none expected)"
      % (ov * 1e3))
print("criterion: UNKNOWN -- no droop/recovery limit documented (see header)")
print("context: 150 mA step << 313 mA peak budget << 600 mA rating (stage1:151,67)")

# ---- Vin sweep measurements ----
vs = vd["v-sweep"]
v150 = vd["n150"]
v5 = vd["n5"]
knee150 = V_NOM + I_POST * R_PASS
print("\n--- Vin sensitivity (generic first-order model) ---")
for vb in (3.55, 3.7, 4.2):
    i = int(np.argmin(np.abs(vs - vb)))
    print("Vin=%.2f V: Vout(150mA)=%.4f V, Vout(5mA)=%.4f V"
          % (vs[i], v150[i], v5[i]))
print("model dropout knee @150 mA  = %.4f V (3.3 + 150mA*Rpass, linear extrap.)"
      % knee150)
print("sourced boundary: Vin >= ~3.55 V at peak (stage1:159) -> margin in "
      "this model = %.0f mV" % ((3.55 - knee150) * 1e3))

# ---- CSVs ----
sc.save_csv(
    os.path.join(sc.RESULTS_DIR, "sim2_load_step_transient.csv"),
    ["Sim2 AP2112 load step transient -- generic first-order model",
     "netlist: simulation/netlists/sim2_ap2112_load_step.cir",
     "generated: %s" % datetime.datetime.now().isoformat(),
     "Rpass=%g ohm, C_rail=%g uF, step 5mA->150mA @1ms, back @3ms"
     % (R_PASS, c_total * 1e6)],
    [("time_s", t), ("vout_V", vout), ("iload_A", iload)])

sc.save_csv(
    os.path.join(sc.RESULTS_DIR, "sim2_vin_sweep.csv"),
    ["Sim2 Vin sensitivity -- first-order dropout-aware model",
     "netlist: simulation/netlists/sim2_ap2112_vin_sweep.cir",
     "generated: %s" % datetime.datetime.now().isoformat()],
    [("vin_V", vs), ("vout_150mA_V", v150), ("vout_5mA_V", v5)])

with open(os.path.join(sc.RESULTS_DIR, "sim2_rail_caps.csv"), "w",
          encoding="utf-8", newline="") as f:
    f.write("# +3V3 rail capacitors from %s (all pin1=+3V3, pin2=GND verified)\n"
            % os.path.basename(nl.path))
    f.write("# ref,value_raw,value_F\n")
    for ref, raw, v in cap_rows:
        f.write("%s,%s,%.9g\n" % (ref, raw, v))
    f.write("# total,,%.9g\n" % c_total)

with open(os.path.join(sc.RESULTS_DIR, "sim2_measurements.csv"), "w",
          encoding="utf-8", newline="") as f:
    f.write("# Sim2 measurements -- generic first-order model; criterion UNKNOWN\n")
    f.write("# metric,value,unit,note\n")
    rows = [
        ("v_pre_step", v_pre, "V", "mean 0.3-0.9 ms"),
        ("v_min_stepup", v_min, "V", "first reached within 1 mV at t=%.3f ms"
         % (t_99 * 1e3)),
        ("droop_pre_to_min", droop, "V", "145 mA * Rpass analytic %.1f mV"
         % ((I_POST - I_PRE) * R_PASS * 1e3)),
        ("v_post_plateau", v_post, "V", "mean 2.4-2.9 ms"),
        ("v_final_5mA", v_final, "V", "mean 4.4-4.9 ms"),
        ("tau_eff", tau_eff, "s", "63.2%% droop point; Rpass*C analytic %.1f us"
         % (tau_expected * 1e6)),
        ("stepdown_recovery_10mV", rec10 - T_STEP_DN, "s",
         "after 3 ms step-down"),
        ("stepdown_recovery_1pct", rec1p - T_STEP_DN, "s",
         "after 3 ms step-down"),
        ("stepdown_overshoot", ov, "V", "none expected in first-order model"),
        ("vin_knee_150mA_model", knee150, "V",
         "linear extrapolation of 250mV@600mA"),
    ]
    for name, val, unit, note in rows:
        f.write("%s,%.9g,%s,%s\n" % (name, val, unit, note))

# ---- plots ----
sc.style_plot()
fig = plt.figure(figsize=(11.5, 8))
ax1 = fig.add_subplot(3, 1, 1)
ax1.plot(t * 1e3, vout, lw=1.8, color="#1f77b4", label="V(+3V3)")
ax1.set_ylabel("V(+3V3) (V)")
ax1.set_ylim(3.1, 3.35)
ax1.set_title("Sim 2: AP2112 rail, load step 5 mA -> 150 mA (generic first-order model)")
ax1.axvline(1.0, color="0.5", lw=0.8, ls=":")
ax1.axvline(3.0, color="0.5", lw=0.8, ls=":")
ax1.annotate("step up\n(5->150 mA)", (1.0, 3.335), fontsize=8, ha="left")
ax1.annotate("step down\n(150->5 mA)", (3.0, 3.335), fontsize=8, ha="left")
ax1.legend(loc="lower left", fontsize=9)
ax2 = ax1.twinx()
ax2.plot(t * 1e3, iload * 1e3, lw=1.0, color="#d62728", alpha=0.6)
ax2.set_ylabel("I(load) (mA)", color="#d62728")
ax2.tick_params(axis="y", colors="#d62728")
ax2.set_ylim(0, 170)

ax3 = fig.add_subplot(3, 2, 3)
m = (t >= 0.9e-3) & (t <= 1.6e-3)
ax3.plot(t[m] * 1e3, vout[m], lw=2, color="#1f77b4")
ax3.axhline(v_min, color="#d62728", lw=0.8, ls=":")
ax3.annotate("Vmin %.4f V\ndroop %.1f mV" % (v_min, droop * 1e3),
             (t_99 * 1e3, v_min), xytext=(1.18, 3.262),
             arrowprops=dict(arrowstyle="->", lw=0.8), fontsize=9)
ax3.set_xlabel("time (ms)")
ax3.set_ylabel("V(+3V3) (V)")
ax3.set_title("Droop zoom, step-up (tau_eff = %.0f us)" % (tau_eff * 1e6))

ax4 = fig.add_subplot(3, 2, 4)
ax4.plot(vs, v150, lw=2, color="#d62728", label="150 mA load")
ax4.plot(vs, v5, lw=2, color="#1f77b4", label="5 mA load")
ax4.axhline(3.3, color="0.4", lw=0.8, ls="--")
ax4.axvline(3.55, color="#2ca02c", lw=1.0, ls=":")
ax4.annotate("sourced boundary\nVin ~3.55 V (stage1:159)", (3.56, 3.05),
             fontsize=8, color="#2ca02c")
ax4.axvline(knee150, color="#d62728", lw=0.8, ls=":")
ax4.annotate("model knee\n%.3f V" % knee150, (knee150 + 0.01, 3.28), fontsize=8)
ax4.set_xlabel("Vin (V)")
ax4.set_ylabel("Vout (V)")
ax4.set_title("Vin sensitivity (first-order, fixed loads)")
ax4.legend(loc="lower right", fontsize=9)
sc.model_note(ax4, "Generic: MIN(3.3, Vin - I*Rpass); knee linearly extrapolated.")

ax5 = fig.add_subplot(3, 2, 5)
ax5.plot(t * 1e3, (vout - v_final) * 1e3, lw=1.8, color="#1f77b4")
ax5.axhline(-10, color="0.4", lw=0.8, ls="--")
ax5.axhline(-33, color="0.4", lw=0.8, ls="--")
ax5.annotate("10 mV band (recovery %.0f us)" % ((rec10 - T_STEP_DN) * 1e6),
             (3.05, -9.2), fontsize=8, color="0.3")
ax5.annotate("1%% band (%.0f us)" % ((rec1p - T_STEP_DN) * 1e6),
             (3.05, -32.2), fontsize=8, color="0.3")
ax5.set_xlabel("time (ms)")
ax5.set_ylabel("V - V(final) (mV)")
ax5.set_title("Error vs final settled value (overshoot = %.1f mV)" % (ov * 1e3))
ax5.axhline(0, color="0.4", lw=0.8)
sc.model_note(ax5, "First-order model cannot show loop-dynamics overshoot.")
fig.tight_layout()
fig.savefig(os.path.join(sc.PLOTS_DIR, "sim2_ap2112_load_step.png"),
            bbox_inches="tight")
print("\nwrote: results/sim2_*.csv, plots/sim2_ap2112_load_step.png")
runner.destroy()
