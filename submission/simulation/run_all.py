"""Run all four CanSat board simulations in order.

Usage (from the project root):
  "C:/Users/Deep/AppData/Local/Python/pythoncore-3.15-64/python.exe" simulation/run_all.py

Each script writes its .cir to simulation/netlists/, its ngspice log to
simulation/logs/, waveforms/measurements to simulation/results/ and its
figure to simulation/plots/. A failing script aborts the run (exit code
propagates) -- per the project rule, stop and ask after 2 failed attempts.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
SCRIPTS = [
    "sim1_battery_divider.py",
    "sim2_ap2112_load_step.py",
    "sim3_mt3608_feedback.py",
    "sim4_i2c_rise.py",
]

failures = []
for name in SCRIPTS:
    print("=" * 70)
    print("== running %s" % name)
    print("=" * 70)
    rc = subprocess.call([PY, os.path.join(HERE, name)])
    if rc != 0:
        failures.append((name, rc))
        print("!! %s FAILED (exit %d) -- stopping" % (name, rc))
        break

print("=" * 70)
if failures:
    print("RUN ABORTED: %s" % failures)
    sys.exit(1)
print("ALL SIMULATIONS COMPLETE")
print("artifacts: simulation/netlists/ simulation/logs/ simulation/results/ "
      "simulation/plots/")
