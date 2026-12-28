> **READ FIRST (27 Dec 2026):** this file is a chronological working log. Several sections describe intermediate states (2-layer placement, partial routing, a blocked 4-layer step) that were later superseded. The final state is in docs/design_document.md: 4 layers, fully routed, 0 DRC violations, 0 unconnected.

# PCB Stage 1 â€” Placement notes (CanSat telemetry board)

STATUS: **PLACEMENT DONE â€” waiting for your review. NOT routed.**
File: `full/cansat.kicad_pcb` (new). DRC report: `generated/pcb/cansat_placement_drc.json`.

Revision 2 (2026-12-25, after the mechanical / can-fit review approved by the user):
J6 changed from the horizontal JST PH to the **top-entry (vertical) JST PH**
(`Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical`) in the schematic generator, in
`full/power.kicad_sch` and in the PCB. Pads, values and nets are unchanged. No other
part moved.

Date: 2026-12-25. Board: 58 mm across-flats octagon, 2 layers, 1.6 mm FR4,
4 x M2.5 mounting holes (2.7 mm NPTH, `MountingHole_2.7mm_M2.5`) at
(10.5, 10.5), (47.5, 10.5), (10.5, 47.5), (47.5, 47.5) mm from the bottom-left of the
58 x 58 bounding square, each with a **2.6 mm screw-head keepout rule area**
(no tracks / vias / copper pours; pads and footprints allowed so the NPTH pad itself is
not a violation).

Coordinate convention in this file and in the tables: x right, y up, origin bottom-left of
the 58 x 58 square, mm; rotation = degrees clockwise as seen from the top.

---

## 1. What was done

- 116 components placed from the reviewed netlist (`generated/pcb/cansat.net`,
  exported from `full/cansat.kicad_sch`) + 4 mounting-hole footprints + 8-segment
  Edge.Cuts octagon + 4 screw-head keepout rule areas.
- Nets assigned pad-by-pad from `generated/pcb/net_nodes.csv` (73 real nets; the
  `unconnected-(...)` single-pin nets are left unconnected).
- **71 parts on top, 45 on the bottom.** All bottom-side parts are R/C only (Option A
  you approved): C1, C2, C3, C4, C5, C8, C9, C13, C14, C20..C28, C301..C303,
  C401..C403, C501..C505, R1, R2, R3, R14, R15, R20, R22, R23, R401..R406, R501, R502.
- Top side keeps: the LoRa RF matching parts (C304, R302, C305), the crystal and both
  crystal caps (Y1, C29, C30), FB1, D2, all LEDs (LED1..LED4), all test points
  (TP1..TP10), all connectors, all ICs and transistors.
- No routing, no copper pours, no silkscreen text cleanup (see sections 4 and 5).

## 2. Placement by functional block (reasons)

| Block | Parts | Where / why |
|---|---|---|
| Edge connectors (hand reachable) | J1 USB-C left edge (y 18.7..29.3), SW1 slide switch left edge (y 31.3..40.7), J4 SWD top edge, J8 I2C + J5 UART top edge, J7 expansion right edge (y 17.2..30.8), J401 microSD bottom edge (x 17.3..32.9), J6 JST-PH battery bottom edge (x 33.6..40.4, top-entry), J301 U.FL right edge (x 54.0..57.5) | every user-facing connector is on a flat edge; all pads are inside the outline (only the connector courtyards overhang the edge: J1 mouth 0.5 mm, J401 sits on the edge, J4 courtyard reaches 0.27 mm past the 0.5 mm clearance line). J6 (vertical) courtyard starts 3.66 mm inside the bottom edge |
| LoRa module + RF line | U301 at (37.75, 28.2) rot 180 (module at the right edge, antenna side to the right); **ANT pin 21 at (45.10, 35.93)** -> C304 pad 1 (47.25, 35.93) -> R302 (48.875 / 50.525, 35.93) -> C305 pad 1 (52.15, 35.93) -> J301 pad 1 (54.165, 35.93) | **straight horizontal line at y = 35.93**, all four RF parts + connector on top, shunt caps C304/C305 vertical (GND pad 1.55 mm off the line, GND vias), GND pins 20 (45.10, 34.66) and 22 (45.10, 37.20) of the module straddle the line; bottom side under the whole RF corridor (x 44.3..57.6, y 33.4..38.6) is empty so the ground plane stays solid there |
| LoRa decoupling | C301 (30.7, 24.0), C302 (30.9, 26.2), C303 (31.75, 29.3) on the bottom under the module, behind U301 pin 9 (+3V3 at (31.10, 22.74)) | +3V3 pads 1.3 mm / 3.5 mm / 6.9 mm from pin 9 (C303 is the 100 uF bulk), short vias |
| Crystal | Y1 (10.3, 35.1) rot 0, C29 (10.5, 32.9), C30 (7.2, 35.0) rot 90, FB1 (10.6, 37.4), D2 (10.6, 27.9) rot 270 | Y1 pad 1 is 2.2 mm from U1 pin 3 (13.58, 34.25), pad 2 4.7 mm from pin 4 (13.58, 33.75); C29 2.9 mm from Y1 pad 1 (OSC32_IN), C30 2.0 mm from Y1 pad 2 (OSC32_OUT); all on top; FB1 (VDDA ferrite) is above Y1, 8.4 mm from U1 pin 13 â€” the 1 uF/10 nF VDDA caps C26/C27 sit on the bottom 2.2 mm from pin 13 |
| MCU | U1 (19.25, 31.5) rot 0 | centre-left; pin 1 top-left; SPI1 (LoRa) pins on the bottom/left facing the module, SPI2 (SD) right/bottom facing J401, SPI3 (flash) top facing U401, I2C on the top pins, OSC32 on the left pins |
| MCU decoupling (bottom, under U1) | C20 (14.7, 36.4), C24 (17.9, 36.4), R501 (21.1, 36.4), R502 (24.3, 36.4); R20 (17.9, 34.6), C23 (24.3, 34.6); C28 (14.9, 32.6), C25 (18.2, 32.6); C26 (14.9, 29.9), C13 (18.2, 29.9); C27 (14.9, 28.2); R15 (14.9, 26.5); R14 (14.9, 24.8); C21 (18.2, 25.6), C22 (23.2, 25.6) | +3V3 pad to pin: C20 0.78 mm (pin 64), C24 3.3 mm (pin 64), C21 2.5 mm (pin 19), C22 1.0 mm (pin 32), C23 0.67 mm (pin 48), C25 4.7 uF bulk at the MCU centre; C26/C27 2.2/2.4 mm (pin 13 VDDA); C28 2.1 mm (pin 7 NRST); R20 2.9 mm (pin 60 BOOT0); R15 3.1 mm / C13 5.5 mm (pin 14 VBAT_ADC); R501 1.9 mm (pin 58 SCL), R502 5.5 mm (pin 59 SDA) |
| Boost converter (U7, L1, D1, C10, C11) | L1 (12.7, 19.9), D1 (20.45, 19.9), U7 (26.3, 19.9) in row 1; C7 (10.16, 22.9), C6 (13.58, 23.13), C10 (17.22, 23.13), C11 (20.64, 22.9), R16 (23.84, 22.9), R17 (27.04, 22.9) in row 2 â€” all inside x 8.7..28.5, y 17.9..24.1 | tight 2-row group in the strip below U1: SW node L1 pin 2 -> D1 anode -> U7 pin 1 (SW) left-to-right; C7/C6 at L1 pin 1 (3.0/4.4 mm), C10/C11 at D1 cathode (3.9/3.3 mm), R16/R17 at U7 pin 3 (FB, 4.0/4.1 mm). Distance to the antenna pin 24 mm, to the crystal 11 mm, to the IMU 7.5 mm, to the ADC divider (bottom, behind pin 14) 7.3 mm from L1; the top/bottom split keeps the ground plane between them |
| 5 V load switch | Q5 (50.3, 21.4), Q6 (50.3, 25.5), R11/R12/R13 (47.4, 20.0 / 23.3 / 26.5) rot 90, C12 (50.3, 18.45), TP5 (51.5, 31.6) | right-hand strip between the module and J7, next to J7 pin 1 (+5V at (55.74, 18.92)); Q5 pin 3 (+5V) 5.1 mm from J7 pin 1. Note: the B5_OUT feed from the boost (x ~20) to Q5 is ~30 mm long and the 5V_EN net runs from U1 pin 61 (17.5, 37.2) to U7 EN (27.4, 19.0) and to the R11/R12/R13 network â€” both are low-current control / 5 V rails (no base-board load), accepted |
| LDO | U6 (28.0, 26.04) rot 90; C4 (27.0, 27.4), C5 (27.0, 29.4), C8 (27.0, 25.2), C9 (27.0, 23.2) on the bottom | in the 3.86 mm channel between U1 and the LoRa module, next to U1's +3V3 pins and U301 pin 9; at rot 90 pin 5 (+3V3) is at (28.95, 24.9) and pins 1/3 (VBAT_SYS) at (28.95, 27.18)/(27.05, 27.18); C8 +3V3 pad 1.0 mm from pin 5, C9 2.1 mm, C4 VBAT_SYS pad 1.0 mm from pin 1, C5 2.5 mm |
| Battery protection + charger | U9 (35.3, 15.0), U8 (47.0, 15.3), Q1 (37.2, 11.3), Q3 (39.6, 15.0), Q7 (51.75, 15.5), R6 (41.6, 4.4), R7 (41.6, 7.75), R10 (43.4, 5.4), R18 (43.4, 8.6), TP2 (43.2, 12.0) on top; C3 (36.4, 12.9), R3 (48.6, 17.4), C14 (45.0, 16.2) on the bottom | all in the pocket above / right of J6, grouped around the battery connector (J6 pin 1 CELL_P at (36.0, 6.95)); C3 2.2 mm from U9 pin 5 (VCC_DW), R3 1.7 mm from U8 pin 5 (IPROG), C14 1.9 mm from U8 pin 3 (BATT_P) |
| Battery connector J6 | **top-entry (vertical) JST PH** `Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical`, pads unchanged at (36.0, 6.95) CELL_P and (38.0, 6.95) BATT_N, 0.75 mm drill; courtyard 6.89 x 5.49 mm at x 33.56..40.45, y 3.66..9.15 | changed from the horizontal S2B-PH-K because a PHR-2 plug cannot fit between the bottom edge and the 66 mm can wall (see section 3). Gaps after the swap: 0.36 mm to Q1, 0.37 mm to R6/R7, 0.55 mm to J401, 3.66 mm to the bottom edge. The plug inserts from above |
| USB-C input parts | C1 (2.3, 25.3), C2 (2.3, 22.3), R1 (5.8, 25.3), R2 (5.8, 23.3) â€” bottom side behind J1's pads; D2 on top at (10.6, 27.9) | R1 (CC1) / R2 (CC2) 0.73 mm from J1 pads A5 / B5 (at x 7.355), VBUS caps 4..6 mm from the VBUS pads; kept clear of J1's four shell holes (2.6/6.78, 19.68/28.32) and the two NPTH locating pegs (6.28, 21.11) and (6.28, 26.89) |
| microSD parts (bottom) | C401 (24.0, 13.1), C402 (27.2, 13.1), C403 (25.5, 11.0), R22 (26.4, 14.9), R403 (20.0, 14.9), R404 (29.6, 14.9), R405 (23.2, 14.9), R406 (18.6, 6.1) | +3V3 pads 3.5 / 4.9 / 5.9 mm from J401 pin 4 (24.55, 16.61); R22 (CS_SD) 2.1 mm from pin 2; R403..R405 (DAT1/DAT2/MISO pull-ups) 1.9..2.0 mm from pins 8/1/7; R406 (SD_DETECT) 0.5 mm from pin 10 |
| Flash | U401 (11.0, 41.5); R401 (10.5, 40.0), R402 (10.5, 42.0), R23 (10.5, 43.7) bottom side | SPI3 pins (51..53) are on U1's top edge, U401 above U1; R401 (WP) 2.4 mm, R402 (HOLD) 4.9 mm, R23 (CS) 2.3 mm from U401 pins 3/7/1 |
| BME280 | U501 (14.6, 50.5); C501 (15.0, 48.9), C502 (15.0, 47.1), C504 (15.0, 45.3) bottom | top-left, 1.5 mm from the diagonal board edge; 27..28 mm from the LDO and the boost, 16 mm from the LoRa module courtyard, 8 mm from the buzzer; caps 3.1 / 2.6 / 6.4 mm from U501 pins 2 / 6 |
| IMU | U502 (28.05, 30.2) rot 90; C503 (29.8, 32.2), C505 (26.5, 32.0) bottom | 1.5 mm from the board centre (29, 29), between U1 and the module, I2C pins facing U1; C505 1.3 mm from pin 5, C503 3.0 mm from pin 12 |
| Buzzer + driver | BZ1 (22.5, 45.0); Q4 (30.7, 43.2) rot 90, R26 (30.0, 39.75), R27 (33.3, 39.75), R28 (36.6, 39.75) | Q4 collector (pin 3) at (30.7, 42.26), 5.2 mm from BZ1 pin 2 (BUZ_C at (26.3, 45.1)); R26/R27 4.5 mm from Q4 base, R28 (BUZ_C pull-up) 7.2 mm from the collector |
| LEDs | LED1 (39.9, 39.75), LED2 (43.2, 39.75), LED3 (46.5, 39.75), LED4 (49.8, 39.75); R5, R4, R24, R25 at y 41.5 | one visible row in the open band above the LoRa module (y 39.0..40.5), nothing above them, series resistors directly below |
| Test points | TP3/TP4/TP6/TP9/TP10 at y 43.8 (x 33.9, 36.7, 39.5, 42.3, 45.1), TP1 (53.0, 42.0), TP2 (43.2, 12.0), TP5 (51.5, 31.6), TP7 (51.8, 28.7), TP8 (48.7, 31.6) | all top side, all outside courtyards and keepouts, reachable; TP9/TP10 (DBG_TX/RX) ~10 mm below J5, TP7/TP8 (I2C) next to R21/J7, TP1 (BOOT0) top-right, TP2 (BATT_P) at the protection group, TP5 (+5V) at the load switch |

## 3. Mechanical / can-fit check and approved changes

Can envelope: 66 mm inner diameter -> inner radius 33 mm about the board centre (29, 29).
The 58 mm octagon's vertex radius is 29 / cos(22.5 deg) = **31.38 mm**, so the board itself
clears the can by **1.62 mm at the vertices and 4.0 mm at the flat-edge midpoints**; 4.0 mm
is the maximum radial space anywhere on the perimeter.

### 3.1 J6 battery connector â€” changed to top-entry (approved)
- The horizontal S2B-PH-K had its mating face at y = 0.59 on the bottom edge. The can wall
  below that edge is at y = -3.69 (x 33.5) .. -1.93 (x 40.5), i.e. only **2.7..3.8 mm** from
  the connector face. A PHR-2 plug plus the battery wires needs ~5-6 mm beyond the face
  (housing ~3 mm + wire bend ~2-3 mm), so the plug would have interfered by 1.5-3 mm, and
  no other flat edge has more than 4 mm.
- **Changed (user-approved) to the top-entry (vertical) JST PH**
  `Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical` at the same two pads
  (36.0, 6.95) and (38.0, 6.95). The plug inserts vertically from above.
- Updated in: `generated/power/schematic/generate.py` (source), `power.json`,
  `generated/power/schematic/schematic.kicad_sch`, `full/power.kicad_sch` (the source of
  truth) and `full/cansat.kicad_pcb`. Netlist re-exported: 112 nets, **0 node
  differences**; ERC 0 errors / 3 warnings (unchanged).
- **ASSUMPTION (user-approved): 25 mm clear height above the board inside the can.** The
  vertical JST PH needs about 20-25 mm above the board for the plug (header ~7 mm, plug
  ~6 mm) and the battery wire bend. This has not been checked against a real can.
- If the 25 mm is not available, the fallback is a recessed horizontal J6 in a ~3.5 mm deep
  notch in the bottom edge plus moving Q1/R6/R7 (not done).

### 3.2 J4 SWD 10-pin header â€” used with individual 2.54 mm jumper sockets
- As placed, a standard 2x5 IDC ribbon plug (assumed 20.3 x 8.5 mm body, sitting at
  z ~2.5..13 mm) does not fit: it overlaps J8's courtyard by 17 mm2 (would sit on J8's
  pins), overlaps the buzzer body by 2.6 mm2 (~0.7 mm deep; buzzer is 9.5 mm tall) and its
  left end corner is 33.56 mm from the board centre -> 0.56 mm outside the 33 mm can
  circle. Moving J4 along the top edge cannot fix it: with J8 and J5 pushed to their
  octagon limits the free span between their courtyards is only 17.6 mm < 20.3 mm.
- **Decision (approved): J4 is used with individual 2.54 mm jumper sockets, NOT an IDC
  ribbon plug.** The socket block is 12.7 x 5.08 mm: 1.0 mm to the buzzer body, 1.4 mm to
  J8, 5.9 mm to J5, worst corner 30.44 mm from the centre (2.6 mm inside the can).
  No parts move.

### 3.3 microSD card (J401)
- The card protrudes 4.9 mm beyond the bottom edge when inserted; the radial space to the
  can wall at x 18..32 is only 2.2..3.8 mm.
- **The microSD card must be inserted before the board goes into the can** (and removed
  after), or the can needs a slot. Not a placement error.

## 4. Verification performed (revision 2, after the J6 swap)

Geometry checks on the placement (Shapely, courtyard polygons measured from the actual
KiCad footprints):

- 116/116 components placed (71 top + 45 bottom), 4 mounting holes, 73 nets assigned.
- **No courtyard overlaps** (minimum courtyard-to-courtyard gap 0.25 mm on both sides).
- Every footprint's pads are inside the board outline; all pad positions read back from
  `full/cansat.kicad_pcb` match the intended pose to **0.000 mm** (including rotations
  and the 45 flipped bottom footprints).
- No part (top or bottom) inside the 2.6 mm screw-head keepout circles (closest 3.03 mm
  from a hole centre; the mounting-hole courtyard itself is r = 2.94 mm, so nothing
  overlaps it either).
- No bottom-side part inside the RF corridor x 44.3..57.6, y 33.4..38.6.
- No bottom-side part under any through-hole pad or NPTH hole (J1 shell pads + locating
  pegs, J4/J5/J7/J8, SW1, BZ1, J6).
- Every bottom-side part is a resistor or capacitor (45/45).
- Nets: all 364 pad-to-net assignments read back from the board match
  `generated/pcb/net_nodes.csv` (0 mismatches, 0 extra nets); 73 nets. Netlist before vs
  after the J6 footprint change: 112 nets, 0 differences.

`kicad-cli pcb drc` on `full/cansat.kicad_pcb`:

| Item | Count | Comment |
|---|---|---|
| Courtyard overlap | **0** | required check passed |
| Unconnected items | 287 | expected â€” nothing is routed yet |
| `clearance` error | 13 | **all inside footprint U502** (ICM-42670 LGA-14: its own 0.5 mm-pitch pads are 0.15..0.175 mm apart, board rule is 0.20 mm) â€” library footprint geometry, not placement |
| `hole_clearance` error | 4 | **inside footprint J1** (its own NPTH locating pegs 0.194 mm from pads A1/A12/B1/B12) â€” library footprint geometry, not placement |
| `silk_over_copper` / `silk_overlap` / `silk_edge_clearance` | 99 / 71 / 5 (warnings) | reference designator text left at the library default positions lands on pads / other silk in this dense layout â€” silkscreen cleanup pass, not done here |

## 5. Footprint problems / observations

- **E22-900M22S pad size 1.0 x 1.8 mm is an ASSUMPTION** (project footprint
  `lib/CanSat.pretty/E22-900M22S.kicad_mod`; not confirmed against the Ebyte mechanical
  drawing). Module body 14 x 20 mm, courtyard 16.29 x 20.49 mm. Pad rows at local
  x = +6.65 (pins 1..11) and x = -7.35 (pins 12..22), asymmetric; ANT pad (pin 21) at
  local (-7.35, -7.73), i.e. at (45.10, 35.93) with the module at (37.75, 28.2) rot 180.
- U502 (ICM-42670-P, `LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y`) violates the board's
  default 0.20 mm pad clearance by design (0.15..0.175 mm). Either add a 0.15 mm
  clearance override for this footprint / net class, or pick a footprint with smaller
  pads. Not changed here (no footprint edits in this stage).
- J1 (USB-C `USB4105-xx-A_16P_TopMnt_Horizontal`) has four shell holes and two NPTH
  locating pegs (6.28, 21.11) and (6.28, 26.89); its own peg-to-pad clearance is
  0.194 mm, below the 0.25 mm hole-clearance rule. Library footprint geometry.
- J401 microSD card overhangs the board edge when inserted (card outline outside the
  courtyard) â€” see 3.3.
- The E22 footprint's courtyard is a plain 16.29 x 20.49 rectangle; the module was put
  at x = 37.75 (not 37.6) so that both the LDO channel (U1 right edge 25.95 to module
  left edge 29.96, 3.86 mm for the 3.39 mm-wide SOT-23-5) and the RF chain (module
  right edge 46.25 to J301 courtyard notch 53.15) clear 0.25 mm gaps.
- Silkscreen: reference texts were left at their library positions; see DRC warnings
  above. Not moved/hidden in this stage.
- J6 footprint: `JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical` has oval/roundrect pads 1.2 x 1.75
  with 0.75 mm drill â€” the same two hole positions as the horizontal part, so the PCB
  hole pattern did not change.

## 6. Not done / unverified

- **Not routed** (no tracks, no vias, no copper pours) â€” next stage.
- No silkscreen text cleanup / reference re-placement.
- E22 pad size and pin geometry (assumption, see section 5).
- Mounting-hole positions (10.5 / 47.5 mm) and the 2.6 mm screw-head keepout radius are
  the assumptions you allowed; not checked against a mechanical drawing.
- **25 mm clear height above the board inside the can is an ASSUMPTION** (user-approved);
  the vertical J6 plug + wire bend relies on it. Not checked against a real can.
- 66 mm can inner diameter taken from `docs/stage1_plan.md`; the board fits with 1.62 mm
  at the vertices and 4.0 mm at the flats.
- Thermal: LDO U6 sits 1.9 mm below the IMU and 4 mm from the LoRa module; the boost is
  7.3 mm from the ADC divider on the bottom side. Judged acceptable for placement, not
  verified thermally.
- The 3D / mechanical check (connector overhangs, card insertion, screw heads) was not
  run beyond the 2D can-circle checks in section 3.
- Decoupling-cap-to-pin assignment follows the intended mapping (C20->pin 64/pin 1,
  C21->pin 19, C22->pin 32, C23->pin 48, C24->pin 64, C25 bulk, C26/C27->pin 13 VDDA,
  C28->pin 7 NRST, C29/C30->Y1/pins 3/4, C301..C303->U301 pin 9, C401..C403->J401 pin 4,
  C4/C5->U6 VBAT_SYS pins, C8/C9->U6 +3V3 pin, C14->U8 pin 3, C3->U9 pin 5,
  C501/C502/C504->U501, C503/C505->U502). The netlist does not distinguish individual
  +3V3 caps, so the mapping is a placement choice, not a netlist fact.
- The bottom-side parts are mirrored by KiCad (they are on B.Cu); their pad-1 side is
  therefore the mirror of the top-side geometry. The distances quoted above were
  measured on the built board, so they are the real ones.

---

## Appendix A â€” top-side placement (71 parts)

| Ref | Value | Footprint | x | y | rot |
|---|---|---|---|---|---|
| J4 | SWD | PinHeader_2x05_P2.54mm_Vertical | 24.00 | 54.70 | 90 |
| J8 | I2C | PinHeader_1x04_P2.54mm_Vertical | 33.50 | 51.92 | 0 |
| J5 | UART | PinHeader_1x04_P2.54mm_Vertical | 38.00 | 51.92 | 0 |
| U501 | BME280 | Bosch_LGA-8_2.5x2.5mm_P0.65mm_ClockwisePinNumbering | 14.60 | 50.50 | 0 |
| BZ1 | Passive piezo | Buzzer_12x9.5RM7.6 | 22.50 | 45.00 | 0 |
| TP3 | VBAT_SYS | TestPoint_Pad_D1.5mm | 33.90 | 43.80 | 0 |
| TP4 | +3V3 | TestPoint_Pad_D1.5mm | 36.70 | 43.80 | 0 |
| TP6 | GND | TestPoint_Pad_D1.5mm | 39.50 | 43.80 | 0 |
| TP9 | DBG_TX | TestPoint_Pad_D1.5mm | 42.30 | 43.80 | 0 |
| TP10 | DBG_RX | TestPoint_Pad_D1.5mm | 45.10 | 43.80 | 0 |
| Q4 | S8050 | SOT-23 | 30.70 | 43.20 | 90 |
| TP1 | BOOT0 | TestPoint_Pad_D1.5mm | 53.00 | 42.00 | 0 |
| U401 | W25Q128JVS | SOIC-8_5.3x5.3mm_P1.27mm | 11.00 | 41.50 | 0 |
| R5 | 470 | R_0603_1608Metric | 39.90 | 41.50 | 0 |
| R4 | 470 | R_0603_1608Metric | 43.20 | 41.50 | 0 |
| R24 | 1k | R_0603_1608Metric | 46.50 | 41.50 | 0 |
| R25 | 1k | R_0603_1608Metric | 49.80 | 41.50 | 0 |
| R26 | 1k | R_0603_1608Metric | 30.00 | 39.75 | 0 |
| R27 | 10k | R_0603_1608Metric | 33.30 | 39.75 | 0 |
| R28 | 1k | R_0603_1608Metric | 36.60 | 39.75 | 0 |
| LED1 | LED | LED_0603_1608Metric | 39.90 | 39.75 | 0 |
| LED2 | LED | LED_0603_1608Metric | 43.20 | 39.75 | 0 |
| LED3 | LED_ACT | LED_0603_1608Metric | 46.50 | 39.75 | 0 |
| LED4 | LED_FLT | LED_0603_1608Metric | 49.80 | 39.75 | 0 |
| FB1 | 600R@100MHz | L_0603_1608Metric | 10.60 | 37.40 | 0 |
| R302 | 0R | R_0603_1608Metric | 49.70 | 35.93 | 0 |
| J301 | U.FL antenna | U.FL_Hirose_U.FL-R-SMT-1_Vertical | 55.69 | 35.93 | 0 |
| SW1 | JS202011CQN | SW_CK_JS202011CQN_DPDT_Straight | 3.10 | 35.50 | 90 |
| C304 | DNP | C_0603_1608Metric | 47.25 | 35.16 | 90 |
| C305 | DNP | C_0603_1608Metric | 52.15 | 35.16 | 90 |
| Y1 | 32.768kHz | Crystal_SMD_3215-2Pin_3.2x1.5mm | 10.30 | 35.10 | 0 |
| C30 | 10pF | C_0603_1608Metric | 7.20 | 35.00 | 90 |
| C29 | 10pF | C_0603_1608Metric | 10.50 | 32.90 | 0 |
| TP8 | I2C1_SDA | TestPoint_Pad_D1.5mm | 48.70 | 31.60 | 0 |
| TP5 | +5V | TestPoint_Pad_D1.5mm | 51.50 | 31.60 | 0 |
| U1 | STM32L476RGT6 | LQFP-64_10x10mm_P0.5mm | 19.25 | 31.50 | 0 |
| U502 | ICM-42670-P | LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y | 28.05 | 30.20 | 90 |
| R21 | 10k | R_0603_1608Metric | 48.80 | 29.00 | 0 |
| TP7 | I2C1_SCL | TestPoint_Pad_D1.5mm | 51.80 | 28.70 | 0 |
| U301 | E22-900M22S | E22-900M22S | 37.75 | 28.20 | 180 |
| D2 | SMAJ5.0A | D_SMA | 10.60 | 27.90 | 270 |
| R13 | 100k | R_0603_1608Metric | 47.40 | 26.50 | 90 |
| U6 | AP2112K-3.3 | SOT-23-5 | 28.00 | 26.04 | 90 |
| Q6 | 2N7002 | SOT-23 | 50.30 | 25.50 | 0 |
| J1 | USB-C 16P | USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal | 3.92 | 24.00 | 90 |
| J7 | EXPANSION | PinHeader_1x05_P2.54mm_Vertical | 55.73 | 24.00 | 180 |
| R12 | 1k | R_0603_1608Metric | 47.40 | 23.30 | 90 |
| C6 | 10uF | C_0805_2012Metric | 13.58 | 23.13 | 0 |
| C10 | 22uF | C_0805_2012Metric | 17.22 | 23.13 | 0 |
| C7 | 100nF | C_0603_1608Metric | 10.16 | 22.90 | 0 |
| C11 | 100nF | C_0603_1608Metric | 20.64 | 22.90 | 0 |
| R16 | 73.2k | R_0603_1608Metric | 23.84 | 22.90 | 0 |
| R17 | 10k | R_0603_1608Metric | 27.04 | 22.90 | 0 |
| Q5 | AO3401A | SOT-23 | 50.30 | 21.40 | 0 |
| R11 | 10k | R_0603_1608Metric | 47.40 | 20.00 | 90 |
| L1 | 4.7uH | L_2512_6332Metric_Pad1.52x3.35mm_HandSolder | 12.70 | 19.90 | 0 |
| D1 | SS34 | D_SMA | 20.45 | 19.90 | 0 |
| U7 | MT3608 | SOT-23-6 | 26.30 | 19.90 | 0 |
| C12 | 10uF | C_0805_2012Metric | 50.30 | 18.45 | 0 |
| Q7 | AO3401A | SOT-23 | 51.75 | 15.50 | 0 |
| U8 | MCP73831-2-OT | SOT-23-5 | 47.00 | 15.30 | 0 |
| U9 | DW01A | SOT-23-6 | 35.30 | 15.00 | 0 |
| Q3 | AO3401A | SOT-23 | 39.60 | 15.00 | 0 |
| TP2 | BATT_P | TestPoint_Pad_D1.5mm | 43.20 | 12.00 | 0 |
| Q1 | FS8205A | TSSOP-8_4.4x3mm_P0.65mm | 37.20 | 11.30 | 0 |
| R18 | 100k | R_0603_1608Metric | 43.40 | 8.60 | 90 |
| R7 | 1k | R_0603_1608Metric | 41.60 | 7.75 | 90 |
| J401 | microSD | microSD_HC_Hirose_DM3AT-SF-PEJM5 | 25.00 | 7.18 | 0 |
| J6 | JST-PH 2P | JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical | 37.00 | 6.40 | 0 |
| R10 | 100k | R_0603_1608Metric | 43.40 | 5.40 | 90 |
| R6 | 470 | R_0603_1608Metric | 41.60 | 4.40 | 90 |

## Appendix B â€” bottom-side placement (45 parts, all R/C)

| Ref | Value | Footprint | x | y | rot |
|---|---|---|---|---|---|
| C501 | 100nF | C_0603_1608Metric | 15.00 | 48.90 | 0 |
| C502 | 100nF | C_0603_1608Metric | 15.00 | 47.10 | 0 |
| C504 | 2.2uF | C_0603_1608Metric | 15.00 | 45.30 | 0 |
| R23 | 10k | R_0603_1608Metric | 10.50 | 43.70 | 0 |
| R402 | 10k | R_0603_1608Metric | 10.50 | 42.00 | 0 |
| R401 | 10k | R_0603_1608Metric | 10.50 | 40.00 | 0 |
| C20 | 100nF | C_0603_1608Metric | 14.70 | 36.40 | 0 |
| C24 | 100nF | C_0603_1608Metric | 17.90 | 36.40 | 0 |
| R501 | 4.7k | R_0603_1608Metric | 21.10 | 36.40 | 0 |
| R502 | 4.7k | R_0603_1608Metric | 24.30 | 36.40 | 0 |
| R20 | 100k | R_0603_1608Metric | 17.90 | 34.60 | 0 |
| C23 | 100nF | C_0603_1608Metric | 24.30 | 34.60 | 0 |
| C28 | 100nF | C_0603_1608Metric | 14.90 | 32.60 | 0 |
| C25 | 4.7uF | C_0603_1608Metric | 18.20 | 32.60 | 0 |
| C503 | 100nF | C_0603_1608Metric | 29.80 | 32.20 | 0 |
| C505 | 10nF | C_0603_1608Metric | 26.50 | 32.00 | 0 |
| C26 | 1uF | C_0603_1608Metric | 14.90 | 29.90 | 0 |
| C13 | 100nF | C_0603_1608Metric | 18.20 | 29.90 | 0 |
| C5 | 100nF | C_0603_1608Metric | 27.00 | 29.40 | 0 |
| C303 | 100uF 10V | C_1210_3225Metric | 31.75 | 29.30 | 0 |
| C27 | 10nF | C_0603_1608Metric | 14.90 | 28.20 | 0 |
| C4 | 10uF | C_0805_2012Metric | 27.00 | 27.40 | 0 |
| R15 | 680k | R_0603_1608Metric | 14.90 | 26.50 | 0 |
| C302 | 10uF | C_0805_2012Metric | 30.90 | 26.20 | 0 |
| C21 | 100nF | C_0603_1608Metric | 18.20 | 25.60 | 0 |
| C22 | 100nF | C_0603_1608Metric | 23.20 | 25.60 | 0 |
| C1 | 10uF | C_0805_2012Metric | 2.30 | 25.30 | 0 |
| R1 | 5.1k | R_0603_1608Metric | 5.80 | 25.30 | 0 |
| C8 | 10uF | C_0805_2012Metric | 27.00 | 25.20 | 0 |
| R14 | 1M | R_0603_1608Metric | 14.90 | 24.80 | 0 |
| C301 | 100nF | C_0603_1608Metric | 30.70 | 24.00 | 0 |
| R2 | 5.1k | R_0603_1608Metric | 5.80 | 23.30 | 0 |
| C9 | 100nF | C_0603_1608Metric | 27.00 | 23.20 | 0 |
| C2 | 100nF | C_0603_1608Metric | 2.30 | 22.30 | 0 |
| R3 | 2k | R_0603_1608Metric | 48.60 | 17.40 | 0 |
| C14 | 10uF | C_0805_2012Metric | 45.00 | 16.20 | 0 |
| R403 | 47k | R_0603_1608Metric | 20.00 | 14.90 | 0 |
| R405 | 47k | R_0603_1608Metric | 23.20 | 14.90 | 0 |
| R22 | 10k | R_0603_1608Metric | 26.40 | 14.90 | 0 |
| R404 | 47k | R_0603_1608Metric | 29.60 | 14.90 | 0 |
| C401 | 100nF | C_0603_1608Metric | 24.00 | 13.10 | 0 |
| C402 | 100nF | C_0603_1608Metric | 27.20 | 13.10 | 0 |
| C3 | 100nF | C_0603_1608Metric | 36.40 | 12.90 | 0 |
| C403 | 22uF | C_0805_2012Metric | 25.50 | 11.00 | 0 |
| R406 | 47k | R_0603_1608Metric | 18.60 | 6.10 | 0 |

## Appendix C â€” mounting holes and keepouts

| Ref | Footprint | x | y | Keepout |
|---|---|---|---|---|
| H1 | MountingHole_2.7mm_M2.5 | 10.50 | 10.50 | rule area r 2.6 mm, no tracks/vias/pours |
| H2 | MountingHole_2.7mm_M2.5 | 47.50 | 10.50 | rule area r 2.6 mm, no tracks/vias/pours |
| H3 | MountingHole_2.7mm_M2.5 | 10.50 | 47.50 | rule area r 2.6 mm, no tracks/vias/pours |
| H4 | MountingHole_2.7mm_M2.5 | 47.50 | 47.50 | rule area r 2.6 mm, no tracks/vias/pours |

---

# PCB Stage 2 â€” Routing notes

## 1. Backup and record (before any routing)

- Pristine pre-route board saved as `full/cansat_preroute.kicad_pcb`.
- Net / pad record saved to `generated/pcb/preroute_record.json` (73 nets, 409 pads, padâ†’net lists).
- Schematic, nets, values and footprints were not edited. Placement unchanged.
- Net classes added to `full/cansat.kicad_pro`: `PWR_1A0` (track 1.0 mm, via 0.6/0.3, clearance 0.2),
  `PWR_3V3` (track 0.5 mm), `RF_50R` (track 1.7 mm); assignments as required.
- Custom DRC rules `full/cansat.kicad_dru` â€” only the two allowed exceptions:
  `U502` own pads 0.15 mm clearance (`memberOfFootprint('U502')` both sides);
  `J1` internal hole clearance 0.19 mm (`memberOfFootprint('J1')` both sides).
  No check was disabled, ignored or downgraded.

## 2. Routing order and DRC after each step

| Step | Content | DRC file | Copper errors |
|---|---|---|---|
| 1 | RF CPWG (`LORA_ANT_MOD`, `LORA_ANT`) | `drc_step1_rf.json` | 0 |
| 2 | Crystal (`OSC32_IN`, `OSC32_OUT`) | `drc_step3_boost.json` | 0 |
| 3 | Boost (`SW_X`, `B5_OUT`) | `drc_step3_boost.json` | 0 |
| 4 | Power nets | `drc_step4c2.json`, `drc_step6_*` | 0 |
| 5 | Signals (57 nets) | `drc_step5.json` | 0 |
| 6 | GND zones + stitching | `drc_step6_bridge.json`, `drc_final.json` | 0 |

The 13 clearance + 4 hole_clearance errors present in the pre-route baseline
(`drc_preroute_parity.json`) are exactly U502 own-pad (0.15â€“0.175 mm) and J1 hole
(0.1944 mm) items, i.e. the two allowed exceptions now covered by the custom rules.

## 3. RF line (step 1)

- 50 Î© grounded coplanar waveguide on F.Cu, **no vias**: 1.70 mm trace, 0.30 mm gap,
  necked to 0.90 mm at pads.
- **Assumed dielectric: FR-4, Er = 4.3, h = 1.6 mm, 1 oz copper** (assumption, not
  measured). Width/gap computed with the analytic CPWG conformal-mapping model
  (`tools/stage2/cpwg_analytic.py`), Z0 â‰ˆ 50 Î© at 1.70/0.30 mm.
- Ground reference: B.Cu GND pour continuous under the RF line + F.Cu GND pour on
  both sides (gap 0.30 mm). No other signal is routed under the RF line
  (B.Cu RF corridor keepout (43.5,18.5)-(58,25.5), F.Cu (44,20.8)-(58,23.4) checked).

## 4. Crystal (step 2)

- `OSC32_IN`: Y1.1 â†’ C29.1 and â†’ U1.3; `OSC32_OUT`: Y1.2 â†’ C30.1 and â†’ U1.4.
  All on F.Cu, 0.20 mm, short; no other signal (and no via) in the crystal box
  (5.5â€“15.5, 20â€“27.5). GND pour is present under the crystal as guard.

## 5. Boost (step 3)

- `SW_X` 1.0 mm (0.6 mm neck at U7.1) routed below D1; `B5_OUT` 1.0 mm
  D1.1 / C11.1 / R16.1. Loop kept as short as the approved placement allows.

## 6. Power (step 4)

- Widths: 1.0 mm for `BATT_P, BATT_N, CELL_P, BAT_MID, VBAT_SYS, SW_X, B5_OUT, +5V, VBUS`
  (narrowing only at pads); `+3V3` 0.5 mm.
- Fully routed: `BATT_P`, `BATT_N`, `CELL_P`, `BAT_MID`, `SW_X`, `B5_OUT`, `+5V`.
- `VBAT_SYS`: 11 of 12 pads (U6.3 left unconnected â€” no clean path to that pin).
- `VBUS`: J1.A4/B9 â†’ D2.1 is connected, but J1.A9/B4 (2 pads), R4.1, U8.4, C2.1, C1.1
  are not joined. **The USB VBUS feed J1 â†’ D2/C1/C2/R4/U8 is incomplete.**
- `+3V3`: only the 8-pad chain J4/J5/J8 â€“ R21 â€“ TP4 â€“ C503 â€“ J7 is connected.
  Two LineExplore passes (45 s/net and 420 s/net) failed; the second also placed
  2 tracks in the J401 keepout and was discarded. 45 of 53 `+3V3` pads are unrouted
  and listed in `generated/pcb/unrouted_final.json`.
- Vias: 0.6 mm pad / 0.3 mm drill, never inside pads or keepouts (audited with the
  exact pad polygons; 161 vias checked, 0 overlaps).

## 7. Signals (step 5)

- 57 signal nets routed with the LineExplore engine (`tools/stage2/route_pass.py`,
  local copy `tools/stage2/engine_le` with a via-off-pads guard added to
  `search_model.py` / `path_search.py`).
- 35 nets fully routed; 22 nets left partly/fully unrouted (no clean path):
  5V_EN, BOOT0, CS_FLASH, CS_LORA, DBG_RX, DBG_TX, EXP_RX, EXP_TX, FLASH_MISO,
  I2C1_SCL, I2C1_SDA, IMU_INT, LED_ACT, LED_FLT, LORA_BUSY, LORA_MISO, LORA_MOSI,
  LORA_SCK, NRST, Q7_G, SD_MISO, SWDIO.
- Signal width 0.20 mm. Track width census: 0.2 mm Ã—279, 0.4 mm Ã—6 (necks),
  0.5 mm Ã—41, 0.6 mm Ã—12 (necks), 0.9 mm Ã—4 (RF pad necks), 1.0 mm Ã—116,
  1.7 mm Ã—2 (RF line).

## 8. GND zones and stitching (step 6)

- `GND_F` F.Cu: clearance 0.22 mm, min thickness 0.25 mm, solid pad connection,
  priority 0, filled **1630.5 mmÂ²**.
- `GND_B` B.Cu: clearance 0.20 mm, min thickness 0.25 mm, solid pad connection,
  priority 0, filled **1941.8 mmÂ²**.
- Thermal relief was tried first (gap 0.25/0.20/0.15, spoke 0.4/0.3/0.25) but left
  13â€“22 `starved_thermal` errors on pads the pour reaches from one side only;
  **solid pad connection** was chosen (valid for a ground plane; rework needs a
  hotter iron).
- **82 stitching vias** 0.6/0.3 on a 3 mm grid, only where both pours are present
  (28 candidates outside the pour removed; `generated/pcb/stitch_vias.json`).
- **14 additional GND vias** bridge pour islands (`tools/stage2/step6_bridge.py`).
- **6 GND pads remain isolated** in small pour pockets: LED1.1, Q6.2, U502.1,
  C29.2, U7.2, C505.2. Two repair attempts (bridge vias, 0.2 mm escape tracks)
  found no legal via/track spot; C29.2 is enclosed by the OSC32_IN/OSC32_OUT
  crystal loop.

## 9. Final DRC (`docs/drc_report.txt`)

**SUPERSEDED (27 Dec 2026):** this section describes an old intermediate routing state. The final board has 0 DRC violations and 0 unconnected items (submission/drc_final.rpt). Statements below such as '95 unconnected' and 'will not power up as routed' no longer apply.

`kicad-cli pcb drc --severity-all --schematic-parity` on the refilled/filled board:

| Check | Count |
|---|---|
| shorting_items | 0 |
| tracks_crossing | 0 |
| clearance | 0 |
| hole_clearance | 0 |
| items_not_allowed / via_dangling / starved_thermal / isolated_copper | 0 |
| **unconnected items** | **95** |
| warnings: silk_edge_clearance / silk_overlap / silk_over_copper | 5 / 71 / 99 |
| warnings: footprint_symbol_mismatch (local override) | 184 |

- The silkscreen warnings are identical to the pre-route baseline (inherited from
  the approved placement) and were not introduced by routing.
- The 184 `footprint_symbol_mismatch` warnings ("Local override") are the
  pre-existing footprint library-ID vs symbol footprint-ID difference.
- No DRC exclusions were set; the only relaxations are the two `.kicad_dru` rules.
- **95 unconnected items** = `+3V3` 45, signals 38 (22 nets), GND 6, VBUS 5 (J1 VBUS
  feed), VBAT_SYS 1 (U6.3). Full pad list in `generated/pcb/unrouted_final.json`.
- Nets and pad assignments after routing: **73 nets, 409 pads, 0 differences**
  vs `generated/pcb/preroute_record.json`.

## 10. Not done / unverified

**SUPERSEDED (27 Dec 2026):** the list below describes the intermediate state. In the final board all nets are routed (0 unconnected, 0 DRC violations). Gerbers and a drill file were exported to submission/gerbers on 26 Dec 2026 and have not been checked by a fabricator. Still unverified: the E22 pad size, the stackup, the 50 ohm antenna width, the relaxed 0.15 mm / 0.4 mm design rules, VBAT_SYS at 0.3 mm, and all hardware behaviour. See docs/design_document.md.

- `+3V3` distribution and the USB VBUS feed are incomplete (see section 6/9) â€” the
  board will not power up as routed.
- 22 signal nets unrouted; list above.
- No Gerbers generated (as instructed).
- CPWG impedance is analytic only (no field solver, no stack-up measurement).
- Electrical / thermal / signal-integrity simulation was not run in stage 2.

---

# 4-Layer conversion (2026-12-25)

**SUPERSEDED (27 Dec 2026):** the 4-layer notes below are an intermediate log. The blocked power pads were later connected by re-routing the board with Freerouting; the final board reports 0 unconnected items and 0 DRC violations.

## Step 1 â€” Backup and rules (2026-12-25)

- Backup of the 2-layer routed board saved as `full/cansat_pre4layer_backup.kicad_pcb` (1004973 bytes, same size as the working board). Working board `full/cansat.kicad_pcb` untouched by this step.
- Rules (read from `full/cansat.kicad_pro`, design_rules):
  - Default clearance: **0.20 mm** (net classes PWR_1A0, PWR_3V3, RF_50R also 0.20). Board min clearance rule 0.0 mm for area, but effective net-class clearance 0.20 mm.
  - Track widths: Default **0.20 mm**, PWR_3V3 **0.50 mm**, PWR_1A0 **1.00 mm**, RF_50R **1.70 mm**. Min track width 0.20 mm.
  - Vias: default **0.6 mm pad / 0.3 mm drill** (annular 0.15 mm). No class overrides (PWR/RF same 0.6/0.3). Min via size 0.5 mm.
  - Min copper-edge clearance 0.5 mm, min hole clearance 0.25 mm.
  - `full/cansat.kicad_dru` exceptions unchanged: U502 own pads 0.15 mm, J1 hole 0.19 mm (memberOfFootprint).
- Current board: 2 layers, 171 vias, ~280 segments (grep shows 10 `(segment` at top-level per earlier count 10 lines matching 'segment' at col 0... see step 2 notes â€” exact track count via pcbnew not yet recorded this stage), 12 zones (4 rule areas + GND_F + GND_B + 6 more).

## Step 1 (continued) â€” current copper census

- Tracks: 460 segments (F.Cu 308, B.Cu 152). Widths: 0.2 mm x279, 1.0 mm x116, 0.5 mm x41, 0.6 mm x12, 0.9 mm x4, 1.7 mm x2 (RF), 0.4 mm x6 â€” matches the stage-2 census.
- Vias: 161 (all 0.6 mm pad / 0.3 mm drill, all routed layers F.Cu<->B.Cu). Net census: GND 96, BATT_P 9, VBAT_SYS 8, B5_OUT 6, BATT_N 3, CS_SD 3, VCC_DW 3, +5V 2, BAT_MID 2, G2_DRV 2, SD_MOSI 2, LORA_RXEN 2, LORA_NRST 2, LORA_DIO1 2, BUZ_C 2, CHG_STAT 2, CS_DW 2, CC1_RD 1, CC2_RD 1, +3V3 1, SD_DAT2 1, SD_MISO 1, SD_DAT1 1, SD_DETECT 1, VDDA 1, VBAT_ADC 1, BOOT0 1, FLASH_WP 1, FLASH_HOLD 1, IPROG 1.
- Zones: GND_F (F.Cu) and GND_B (B.Cu), both solid-pad-connection, plus 4 screw_head_keepout rule zones on F.Cu+B.Cu.
- Vias currently span F.Cu<->B.Cu only (layers "F.Cu" "B.Cu"); after adding inner layers this needs extending to all four copper layers.

## Step 2 â€” 4-layer conversion (scratch test)

- Scratch copy `C:/Users/Deep/AppData/Local/agent-eda/cache/scratch/work4l.kicad_pcb` tested with `SetCopperLayerCount(4)` â€” reloads cleanly as 4 copper layers.
- Design rules (0.2 mm clearance, 0.2/0.5/1.0/1.7 mm track widths, 0.6/0.3 via) unchanged. No design rule was loosened.
- Layers after conversion: 0=F.Cu, 4=In1.Cu, 6=In2.Cu, 2=B.Cu (KiCad 4-layer order: F, In1, In2, B â€” yes, 4-layer stackup is F / In1 / In2 / B).

## Step 2 â€” 4-layer conversion + planes (2026-12-25)

- `full/cansat.kicad_pcb` converted 2->4 layers (F.Cu + In1.Cu + In2.Cu + B.Cu); `SetCopperLayerCount(4)`.
- Working `full/cansat.kicad_pcb` backed up before each step as `full/cansat_pre4layer_planes.kicad_pcb` (pre-plane) and `full/cansat_pre4layer_backup.kicad_pcb` (pre-conversion).
- All 161 through vias extended to all 4 copper layers (`SetLayerSet(LSET.AllCuMask())`). Their `(layers ...)` now span F.Cu/In1.Cu/In2.Cu/B.Cu.
- Removed the two old outer GND pours (GND_F F.Cu, GND_B B.Cu) â€” per the stackup they are signal layers now. Rule-area keepout zones (4 screw_head_keepout, F+B) retained unchanged.
- Added two new solid-plane zones (octagon outline, exactly the same 8-edge polygon as before):
  - `GND_In1` on **In1.Cu** (net GND), solid pad connection (ZONE_CONNECTION_FULL), clearance 0.25 mm, min_thickness 0.25 mm, priority 0, filled 2493.8 mm2.
  - `P3V3_In2` on **In2.Cu** (net +3V3), solid pad connection, clearance 0.25 mm, min_thickness 0.25 mm, priority 0, filled 2389.0 mm2.
- Board saved. 6 zones now: 2 inner planes + 4 screw-head keepout rule areas.
- F.Cu / B.Cu are now signal-only (no GND pour). Existing RF line and all copper/tracks/vias/footprints unchanged.

## Step 3 â€” SMD +3V3/GND stub+via connection (IN PROGRESS â€” blocked, user decision needed)

### Cleanup of 2Lâ†’4L conversion collateral
- Removing the old outer GND pours (step 2) left orphaned copper: via ends of deleted
  tracks plus stub tracks with floating ends. Ran DRC â†’ delete every `via_dangling` /
  `track_dangling` item â†’ repeat, to convergence: **0 dangling vias, 0 dangling tracks**.
- Working files: `generated/pcb/step3_pass1b.kicad_pcb` (post-plane input) â†’
  `step3_cleanup_work.kicad_pcb` â†’ promoted to `step3_pass1c.kicad_pcb` (+ `.kicad_prl`,
  `.kicad_pro`). Unconnected items after cleanup: **111**.

### Stub router (`tools/stage2/step3_b.py`)
- Targets: SMD (no-drill) pads on GND / +3V3 that lack a â‰¤1.5 mm stub-to-via.
- Searches 24 directions Ã— 7 distances for a via; enforces: no via inside any pad
  (margins scale with via size: same-net = via radius so the annular ring may touch a
  pad edge but never enter it â€” "no vias inside pads"; other-net = via radius + 0.2 mm
  clearance), board outline, J401 antenna keepout strips + `top_keepout` rect +
  screw-head keepout circles, track/via clearance using actual track widths, stub
  centerline clearance, stub-vs-via spacing.

### Two router bugs found and fixed (root cause of the earlier 8/103 result)
1. **Pad layer**: the router used `p.GetLayer()`, which returns F.Cu (0) for every pad
   even on bottom-side footprints. 62 of the 140 SMD power pads are on B.Cu footprints,
   so their stubs were drawn on the wrong layer and clearance was checked against the
   wrong layer. Fixed to use `fp.GetLayer()` (the footprint's true side). This also
   corrected target detection: bottom-side pads that already had a B.Cu stub-to-via are
   no longer re-targeted (103 â†’ 69 genuine targets).
2. **Net/layer-blind clearance**: the stub-vs-track and stub-vs-pad checks ignored net
   and layer, so a GND stub crossing a GND track (same net â€” legal) or crossing a B.Cu
   track (different layer â€” legal) was flagged as a violation. The closest-miss analysis
   (`tools/stage2/diag_closest.py`) showed 81 of 95 failures were this false `stub-clr`,
   not pad density. Fixed: a stub only avoids *different-net, same-layer* copper; vias
   (through-hole) only avoid *different-net* copper on any layer. The real DRC rules
   (0.2 mm between different-net same-layer copper) are unchanged.

### Result with the existing 0.6 mm / 0.3 mm via (after the fixes)
- **32 of 69** genuine target pads placed (stub + via); bottom-side pads now correctly
  get B.Cu stubs. Placed stubs are **DRC-clean**: the 32-stub board has the *identical*
  violation set as the pre-stub board (13 clearance + 4 hole_clearance + 175 silkscreen,
  all pre-existing from stage 2). Unconnected 111 â†’ **83**.
- The earlier "8/103, smaller vias do not fix it" conclusion was an artifact of the two
  bugs above and is superseded.

### Remaining 37 (at 0.6 mm) â€” need a user decision on via size
- **35 pad-bbox**: no via fits without overlapping a pad bbox. Concentrated in dense
  packages â€” U502 (IMU QFN, 6 pins), U1 (QFP, 7 pins), U6/U301/U7/Q1/R17/LED1/J1.B1,
  and 11 bottom-side decoupling caps. The via position itself is blocked (not the stub
  path), so a routed/bent stub would not help; only a smaller via frees more room.
- **2 keepout**: C403.1 / C403.2 sit in the J401 antenna RF keepout â€” vias prohibited.
- Via-size dry runs (fixed, via-size-aware margins; NOT applied to the board):
  0.6/0.3 â†’ 32 placed; 0.5/0.25 â†’ 35; 0.45/0.2 â†’ 39; 0.4/0.2 â†’ 44 (25 still walled in).

### User decision on via size (2026-12-26)
User approved **0.4 mm pad / 0.2 mm drill** vias, but **only where a 0.6 mm via does
not fit**; existing 0.6 mm vias stay. No via at the pad for pads that still can't take
one â€” route out to a via in free space or a neighbouring same-net pad's via.

**Design-rule change (disclosed):** to permit 0.4/0.2 mm vias the sibling `.kicad_pro`
minimums were lowered: `min_via_diameter` 0.5 â†’ 0.4 and `min_through_hole_diameter`
0.3 â†’ 0.2. `min_via_annular_width` (0.1) is met exactly ((0.4âˆ’0.2)/2 = 0.1). Copper
clearances (0.2 mm) were NOT relaxed. **A 0.2 mm drill requires an HDI-capable
fabricator â€” flagged for a fabricator capability check.**

### Step 3 result (4-layer stackup) â€” 47 of 70 power pads connected
- 0.6/0.3 mm stubs: **32** connected (step3_b, layer/net-corrected).
- 0.4/0.2 mm stubs: **+11** (step3_b re-run from the clean 32-stub board; target
  detection fixed so already-connected pads are not re-targeted). Step3_b total
  **43**, no redundant vias (177 vias, +11 over the 0.6 mm board).
- Route-out (stub from pad to an *existing* same-net via, no new vias): **+2**
  (U301.10, C303.2), then **+2** more (C401.2, TP6.1) from a DRC-driven target list.
- **Total connected: 47.** Every pass added **zero** new DRC violations and 0 shorts.
- Stackup confirmed correct: copper only on F.Cu (0) and B.Cu (2); In1 (4) = solid GND
  plane (filled), In2 (6) = +3V3 plane (filled); **no tracks on the inner layers.**
  (The 4 unfilled `layer -1` zones are the non-copper keep-outs.)

### Remaining 23 unconnected power pads â€” BLOCKED, user decision needed
- **21 path-blocked** (dense QFP/QFN fields): U502 Ã—6, U1 Ã—6, U6.2, U7.2, LED1.1,
  C10.2, C23.1, C302.2, C505.2, R501.1, R17.2, and others. No room for a via or
  dogbone beside the pin; "no vias inside pads" rules out via-in-pad.
- **2 keep-out**: C403.1 / C403.2 (J401 antenna RF keep-out) â€” must stay open.
- **CRITICAL:** U502 (IMU) has **0 of 6** power pins connected â€” it is completely
  unpowered. U1 (MCU) has only **4 of 10** (pins 1/32/47/64 connected). Functional
  failure caused by dense QFP/QFN power pins + the no-via-in-pad rule.
- Asked the user how to proceed (via-in-pad / accept / move parts) â€” **no response
  (timed out)**. No unapproved change made.

### Current DRC (step3_stubs5, refill, no parity)
- **83 distinct unconnected pads** = 23 power + 60 signal (across ~25 nets, for steps
  4â€“5). 70 unconnected *items* (pair-reporting artifact). **0 shorts, 0 parity issues.**
- Pre-existing violations unchanged: 13 clearance (U502 QFP pad-to-pad) + 4
  hole_clearance (J1 shield vs NPTH) + 175 silkscreen. None introduced by step 3.

## Correction (28 Dec 2026)
Earlier routing sections mention 1.0 mm power tracks. They do not describe the current board. Measured on full/cansat.kicad_pcb: VBAT_SYS tracks are 0.3 mm; other checked power tracks are mainly 0.3 to 0.5 mm, with short narrower pieces. Current capacity and voltage drop are not verified by simulation or test.
