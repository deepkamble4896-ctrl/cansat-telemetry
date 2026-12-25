# CanSat simulation summary (25 Dec 2026)

## 1. Setup
Scripts in `simulation/` were written with Agent-EDA and run with Python 3.15 and ngspice 47
(the "Unsupported Ngspice version 47" message is a warning). Plots are in `plots/`, data in `results/`.

## 2. Results

### Sim 1: battery voltage divider (R14 = 1M, R15 = 680k)
| Battery | ADC voltage | Source |
|---|---|---|
| 4.2 V | 1.700 V | simulated |
| 3.0 V | 1.214 V | calculated |

Divider drain at 4.2 V: 2.5 uA (calculated). See `results/sim1_measurements.csv`.

### Sim 2: 3.3 V rail load step, 5 mA to 150 mA (C = 150.11 uF)
| Quantity | Value |
|---|---|
| Before step | 3.2979 V |
| Minimum | 3.2375 V |
| Droop | 60.4 mV |
| Time constant | 67.6 us (analytic 62.5 us) |
| Model dropout knee at 150 mA | 3.36 V battery-side input |

The design's peak budget is 313 mA, higher than the simulated step. Calculated with the same model
(not simulated): droop about 128 mV, minimum about 3.17 V, dropout knee about 3.43 V.
The Stage 1 plan gives about 3.55 V as the input needed at peak.
No droop or recovery limit is documented, so there is no pass/fail result.

### Sim 3: 5 V boost feedback divider (R16 = 73.2k, R17 = 10k)
| Quantity | Value |
|---|---|
| Output setpoint (FB = 0.6 V) | 4.992 V (-0.16 % from 5 V) |
| Divider current | 60 uA |
| Range with 1 % resistors | 4.905 to 5.081 V |
| Range with 5 % resistors | 4.574 to 5.454 V |

Recommendation: use 1 % resistors. Output tolerance requirement is not documented.

### Sim 4: I2C rise time (4.7k pull-ups, 30-70 %)
| Bus capacitance | Rise time |
|---|---|
| 25 pF | 99.6 ns |
| 50 pF | 199.1 ns |
| 75 pF | 298.7 ns |
| 100 pF | 398.2 ns |
| 200 pF | 796.5 ns |
| 300 pF | 1194.7 ns |

- Fast mode (400 kHz, limit 300 ns): passes up to about 75 pF.
- Standard mode (100 kHz, limit 1000 ns): passes up to about 251 pF (calculated).
- With an assumed 10 pF per node (6 nodes, 60 pF) rise time is about 239 ns. Real capacitance is unknown,
  and a cable on J8 would add to it.

## 3. Open items
- Simulate or bench-test the 313 mA peak.
- Stop SD logging at low battery (about 3.0 V).
- Confirm the I2C speed used by firmware and measure rise time on hardware.
- Check the I2C limits against UM10204.

## 4. Models and limitations
- AP2112: no vendor model. Ideal 3.3 V source behind 0.4167 ohm (250 mV / 600 mA).
  Regulator loop response and capacitor ESR are not modelled.
- MT3608: only the feedback divider is simulated, not the switching converter. No ripple,
  efficiency or current-limit results.
- I2C: resistor and lumped-capacitor model. Capacitance is swept because it is not known.
