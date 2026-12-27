> **NOTE (27 Dec 2026):** the budget in docs/design_document.md section 6 is the final one (LoRa airtime 174 ms, average 6.34 mA, about 315 h). This earlier draft used 170 ms and gives 6.12 mA / about 327 h. Its peak estimate (139 mA) also differs from the 126.6 mA in the design document and from the 313 mA Stage 1 figure used in Sim 2. None of them includes microSD or flash currents. No figure here was measured.

# Power Budget â€” CanSat Telemetry Board

Date: 2026-12-26. Status: DRAFT budget, written from existing project evidence only.
Sources: `docs/stage1_plan.md`, `docs/stage2_decisions.md`, `docs/netlist_review.md`,
`simulation/summary.md`. R5 value read from `generated/power/schematic/power.json`
(the source of the exported netlist in `docs/netlist_review.md`). No new measurements,
research or simulation were performed for this document.

Legend: **[V]** = datasheet/vendor figure recorded in a project doc Â· **[S]** = simulated
in `simulation/summary.md` Â· **[U]** = UNVERIFIED (assumption, placeholder, or derived
estimate â€” do not treat as measured).

## 1. Basis and scenario assumptions

| Item | Value | Mark |
|---|---|---|
| Cell | 3.7 V nominal Li-ion, 2000 mAh (3.0â€“4.2 V operating) | user-stated |
| Cycle period | 10 s (Stage 1 budget basis; Stage 2 changed airtime and the LDO factor but did not restate the period) | [U] carried over |
| Active window per cycle | LoRa TX airtime â‰ˆ 170 ms (Stage 2 change 2, ~100 B at SF7/BW125) | [V] Stage 2 |
| RX listen window | none in baseline â€” no RX window is specified anywhere in the project docs | [U] |
| 5 V boost | OFF in baseline mission (EN-gated, powers only header/debug options) | [U] |
| LDO conversion | battery current = 3.3 V load current, no efficiency factor (Stage 2 change 2) | [V] directed |
| LED states | PWR LED always on after SW1; CHG LED only on USB charge (excluded); ACT/FLT assumed firmware-off | [U] |

## 2. Per-block currents

Sleep = idle state between transmissions. Active = the 170 ms TX window (all blocks below
that are still running).

| Block | Sleep | Active | Marks |
|---|---|---|---|
| MCU STM32L476RGT6 | 2 uA (standby w/ RTC placeholder) | 6.72 mA @ 80 MHz (84 uA/MHz family fig.) | [U] both; 84 uA/MHz is [V] L4-family, exact L476 [U], run clock assumed 80 MHz [U] |
| LoRa E22-900M22S | 185 uA | 119 mA typ / 124 mA max @ 22 dBm | [V] Stage 2 confirmed (sleep, RX); [V] Stage 1 datasheet (TX) |
| â€” E22 RX (not in baseline cycle) | â€” | 6.8 mA | [V] Stage 2 confirmed |
| BME280 | 0.1 uA (sleep mode) | 0.72 mA burst (one forced conversion) | [V] Stage 1; 3.6 uA in 1 Hz forced mode between bursts |
| IMU (ICM-42670-P) | 5 uA idle placeholder | 3.8 mA full 6-axis placeholder | [U] â€” replacement part; figures are MPU6050-class placeholders from Stage 1, ICM-42670-P currents are not in any project doc |
| W25Q128JV flash | no figure â€” excluded | no figure â€” excluded | [U] currents unknown; totals below are underestimates |
| microSD card | no figure â€” excluded | write peak unknown â€” excluded | [U]; this is the main gap in the peak figure |
| AP2112-3.3 LDO | 55 uA Iq | 55 uA Iq | [V] Stage 1 |
| DW01A protection | 3 uA Iq | 3 uA Iq | [V] Stage 1 |
| VBAT ADC divider R14/R15 (1M/680k) | 2.2 uA @ 3.7 V | 2.2 uA | computed; method verified by Sim 1 (2.5 uA @ 4.2 V) [S] |
| Power LED LED1 + R5 = 470 Î© | 3.62 mA @ 3.7 V (4.68 mA @ 4.2 V, 2.13 mA @ 3.0 V) | same | R5 = 470 Î© [V] from power.json; LED Vf = 2.0 V assumed (generic 0603 LED symbol, color not specified) [U] |
| Boost FB divider backfeed (boost OFF) | 42 uA | 42 uA | [U] derived from netlist topology: VBAT_SYS â†’ L1 â†’ D1 â†’ B5_OUT â†’ R16/R17 (73.2k/10k) â†’ GND; D1 Vf â‰ˆ 0.2 V assumed. This is the Stage 1 change-3 "no isolation" effect: the divider sits before load switch Q5, so it drains even with Q5 off |
| Boost FB divider (boost ON, if enabled) | 60 uA at 4.992 V output | 60 uA | [S] Sim 3 (R16 = 73.2k, R17 = 10k); plus MT3608 PFM Iq 100â€“200 uA [V] Stage 1 and any 5 V load |
| Buzzer, ACT/FLT LEDs | 0 (off) | 0 (off) | [U] assumed |

## 3. Totals

| Quantity | Value | Marks |
|---|---|---|
| Sleep total | 3.91 mA | sum of Â§2; the PWR LED alone is 92 % of it [U on LED Vf] |
| Active total (TX window) | 134 mA typ (139 mA with TX max) | sum of Â§2; excludes flash/SD [U] |
| Sleep charge per cycle | 38.4 mAs (9.83 s) | computed |
| Active charge per cycle | 22.8 mAs (0.170 s) | computed |
| Charge per 10 s cycle | 61.2 mAs | computed |
| **Average current** | **6.12 mA** | computed from above; carries all [U] marks of Â§2 |
| **Runtime on 2000 mAh** | **â‰ˆ 327 h â‰ˆ 13.6 days** | computed; assumes full rated capacity usable, no temperature/rate derating [U] |

Sensitivity (each computed from the same basis):

- +1 s RX listen per cycle at 6.8 mA: avg 6.78 mA â†’ â‰ˆ 295 h. Each extra RX second costs
  â‰ˆ 0.66 mA of average.
- PWR LED removed or gated (or R5 raised): avg 2.51 mA â†’ â‰ˆ 798 h, a 2.4Ã— runtime gain.
  The always-on 470 Î© LED is the single largest sleep load on this board.
- If the E22 module could sleep at chip level (Stage 1 cites SX1262 sleep 2 uA [V] vs the
  185 uA module figure [V] Stage 2): avg 5.94 mA â†’ â‰ˆ 337 h. Why the module sleeps at
  185 uA (RXEN/TXEN state, on-board circuitry) is not documented â€” [U] hypothesis,
  check the module datasheet before counting on it.

## 4. 3.3 V peak vs AP2112 limit

| Basis | Peak | vs 600 mA limit | Marks |
|---|---|---|---|
| Stage 1 design peak | 313 mA | 1.92Ã— margin | [U] â€” the 313 mA figure is used by Sim 2 but is not itemized anywhere in the project docs; it predates the Stage 2 recompute |
| Stage 2 recompute (TX max 124 mA + MCU 6.7 + BME280 0.72 + IMU 3.8 + always-on â‰ˆ 3.7) | â‰ˆ 139 mA | â‰ˆ 4.3Ã— margin | [U] â€” excludes microSD write peak and flash currents, which are unknown |

The 600 mA current limit is not the binding constraint on either basis. The real limit is
dropout: Stage 1 risk R6 requires Vin â‰¥ ~3.55 V at the 313 mA peak, and Sim 2 measured a
model dropout knee at 3.43 V battery-side input (~120 mV margin) [S]. Model limitation:
ideal source behind 0.4167 Î©, no loop response or capacitor ESR (Sim 2 Â§4). Bench-test the
peak as listed in `simulation/summary.md` open items. Note the runtime-relevant corollary:
the PVD/brown-out stop (~3.4 V, Stage 1 R6) plus the ~3.55 V dropout requirement means the
last part of the cell capacity is unusable at high peak loads â€” runtime above assumes the
full 2000 mAh, which is optimistic near end-of-discharge [U].

## 5. Consolidated unverified items

1. MCU standby current (2 uA placeholder) and run current at 80 MHz â€” no L476-specific
   figures in project docs. [U]
2. All ICM-42670-P currents â€” placeholders taken from the obsolete MPU6050 class. [U]
3. W25Q128 and microSD currents â€” unknown; sleep and peak totals are underestimates. [U]
4. LED1 forward voltage (2.0 V assumed; symbol is generic, color unspecified) â†’ power LED
   current 3.6 mA is the dominant sleep term and its uncertainty propagates to the average. [U]
5. Boost-off backfeed â‰ˆ 42 uA â€” derived from netlist topology (L1/D1 path to the FB
   divider ahead of load switch Q5), D1 Vf assumed; not simulated. [U]
6. Q5/Q7 off-state leakage â€” not in project docs (expected negligible, excluded). [U]
7. 10 s cycle period â€” Stage 1 basis, not restated in Stage 2. [U]
8. No RX listen window in the baseline; real mission profile may add one (see sensitivity). [U]
9. Runtime assumes 100 % of rated cell capacity and no derating. [U]
10. Stage 1's own sleep figure (~0.19 mA) is inconsistent with its own "PWR from VBAT via
    470R" note â€” it evidently did not count the always-on power LED. This document's
    3.91 mA sleep figure supersedes it.

## 6. What is verified vs not

Verified-ish ([V]/[S]): E22 sleep/RX/TX currents, airtime ~170 ms, BME280 mode currents,
AP2112 Iq and 600 mA limit, DW01A Iq, R5 = 470 Î©, FB divider 60 uA and 4.992 V setpoint,
VBAT divider drain, dropout knee at 313 mA (model).
Everything in Â§5 is unverified. No number in this document has been measured on hardware.
